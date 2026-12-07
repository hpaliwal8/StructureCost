"""Build the analysis tree from an authoritative semantic response capture.

The Markdown derivative supplies source-line coordinates, not block semantics.
In particular, literal numbered paragraphs must not acquire list semantics.
"""

import re
from typing import Any, Dict, List

from .models import InlineElement, Node, SourceSpan


def _text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


class SemanticStructureParser:
    def __init__(self, render_block, render_segments):
        self.render_block = render_block
        self.render_segments = render_segments
        self.counter = 0

    def node(self, kind, start, end, **kwargs):
        self.counter += 1
        return Node(
            id=f"n{self.counter:04d}", kind=kind,
            source=SourceSpan(start, end), **kwargs,
        )

    def inline(self, segments):
        text = "".join("\n" if s["type"] == "line_break" else s["text"] for s in segments)
        elements = []
        prefix = ""
        for segment in segments:
            rendered = self.render_segments([segment])
            kind = segment["type"]
            if kind == "link":
                elements.append(InlineElement(
                    kind="link", text=segment["text"], destination=segment["href"],
                    start=len(prefix), end=len(prefix) + len(rendered),
                ))
            elif kind == "strong" and (
                segment["text"].strip().endswith(":") or not prefix.strip()
            ):
                elements.append(InlineElement(
                    kind="bold_label", text=segment["text"].strip(),
                    start=len(prefix), end=len(prefix) + len(rendered),
                ))
            prefix += rendered
        return _text(text), elements

    def sequence(self, blocks, start=1, list_depth=0):
        nodes = []
        for block in blocks:
            nodes.append(self.block(block, start, list_depth))
            start += self.render_block(block).count("\n") + 2
        return nodes

    def block(self, block, start, list_depth=0):
        kind = block["type"]
        end = start + self.render_block(block).count("\n")
        if kind in {"paragraph", "heading"}:
            text, inline = self.inline(block["segments"])
            return self.node(
                kind, start, end, text=text, inline_elements=inline,
                depth=block["level"] if kind == "heading" else 0,
                attributes={"level": block["level"]} if kind == "heading" else {},
            )
        if kind == "thematic_break":
            return self.node(kind, start, end)
        if kind == "control":
            attributes = {key: block.get(key) for key in (
                "role", "name", "value", "value_min", "value_max", "disabled", "checked"
            )}
            attributes["name"] = _text(attributes["name"]) if attributes["name"] else None
            for key in ("value", "value_min", "value_max"):
                if attributes[key] is not None:
                    attributes[key] = str(attributes[key])
            return self.node(
                kind, start, end, attributes=attributes,
                text=_text(attributes["name"] or attributes["value"] or ""),
            )
        if kind == "code":
            return self.node(
                "code_block", start, end, text=block["text"],
                attributes={"language": block.get("language") or None, "closed_fence": True},
            )
        if kind == "quote":
            node = self.node("block_quote", start, end, depth=1)
            node.children = self.sequence(block["blocks"], start, list_depth)
            return node
        if kind == "list":
            depth = list_depth + 1
            node = self.node("list", start, end, depth=depth, attributes={"ordered": block["ordered"]})
            line = start
            for index, item in enumerate(block["items"]):
                fragments = [self.render_block(b) for b in item["blocks"]]
                item_end = line + sum(fragment.count("\n") + 1 for fragment in fragments) - 1
                marker = f"{block.get('start', 1) + index}." if block["ordered"] else "-"
                child = self.node("list_item", line, item_end, depth=depth, attributes={"marker": marker})
                for position, (item_block, fragment) in enumerate(zip(item["blocks"], fragments)):
                    if position == 0 and item_block["type"] == "paragraph":
                        child.text, child.inline_elements = self.inline(item_block["segments"])
                    else:
                        child.children.append(self.block(item_block, line, depth))
                    line += fragment.count("\n") + 1
                node.children.append(child)
            return node
        if kind == "table":
            node = self.node("table", start, end, attributes={
                "rows": len(block["rows"]), "columns": len(block["rows"][0]),
            })
            for index, cells in enumerate(block["rows"]):
                line = start if index == 0 else start + index + 1
                row = self.node("table_row", line, line, depth=1, attributes={
                    "row": index + 1, "role": "header" if index < block["header_rows"] else "body",
                })
                for column, segments in enumerate(cells, start=1):
                    text, inline = self.inline(segments)
                    row.children.append(self.node(
                        "table_cell", line, line, depth=1, text=text, inline_elements=inline,
                        attributes={"column": column},
                    ))
                node.children.append(row)
            return node
        raise ValueError(f"Unsupported semantic block: {kind}")


def parse_semantic_dom(semantic_dom: Dict[str, Any], markdown: str) -> Node:
    # Import at call time: session_capture shares corpus validation helpers,
    # while the analysis pipeline is itself imported by corpus integration.
    from .session_capture import _render_block, _render_segments, render_semantic_dom

    rendered = render_semantic_dom(semantic_dom)
    if rendered != markdown:
        raise ValueError("Markdown derivative does not match the authoritative semantic capture")
    parser = SemanticStructureParser(_render_block, _render_segments)
    document = parser.node("document", 1 if markdown else 0, len(markdown.splitlines()))
    document.children = parser.sequence(semantic_dom["blocks"])
    return document
