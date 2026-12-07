"""A deliberately small, auditable parser for the MVP's Markdown subset.

This is not a CommonMark implementation. The supported grammar and known
limitations are documented in README.md so corpus ingestion can reject or
flag constructs outside the study's annotation scheme.
"""

import re
from typing import List, Optional, Sequence, Tuple

from .models import InlineElement, Node, SourceSpan


HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
LIST_RE = re.compile(r"^(\s*)([-+*]|\d+[.)])\s+(.+)$")
FENCE_RE = re.compile(r"^\s*(```+|~~~+)\s*([^\s]*)\s*$")
BLOCK_QUOTE_RE = re.compile(r"^\s{0,3}> ?(.*)$")
SETEXT_RE = re.compile(r"^\s*(?:=+|-{3,})\s*$")
THEMATIC_BREAK_RE = re.compile(
    r"^\s{0,3}(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$"
)
TABLE_DIVIDER_RE = re.compile(
    r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?\s*$"
)
LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+['\"][^'\"]*['\"])?\)")
BOLD_RE = re.compile(r"(?:\*\*|__)(.+?)(?:\*\*|__)")
CONTROL_ROLES = {
    "button",
    "checkbox",
    "combobox",
    "input",
    "radio",
    "searchbox",
    "select",
    "slider",
    "spinbutton",
    "switch",
    "textarea",
}
CONTROL_START_RE = re.compile(
    rf"^\s*\[(?P<role>{'|'.join(sorted(CONTROL_ROLES))})(?::(?:\s|$)|\]\s*$)",
    re.IGNORECASE,
)
CONTROL_RE = re.compile(
    rf"^\s*\[(?P<role>{'|'.join(sorted(CONTROL_ROLES))})(?::\s*(?P<details>.*))?\]\s*$",
    re.IGNORECASE | re.DOTALL,
)


def is_setext_underline(lines: Sequence[str], index: int) -> bool:
    previous = lines[index - 1] if index > 0 else ""
    return bool(
        SETEXT_RE.match(lines[index])
        and previous.strip()
        and "|" not in previous
        and not (
            LIST_RE.match(previous)
            or BLOCK_QUOTE_RE.match(previous)
            or re.match(r"^\s*#{1,6}(?:\s|$)", previous)
            or re.match(r"^\s*(?:`{3,}|~{3,})", previous)
            or THEMATIC_BREAK_RE.match(previous)
        )
    )


def is_thematic_break(lines: Sequence[str], index: int) -> bool:
    return bool(THEMATIC_BREAK_RE.match(lines[index])) and not is_setext_underline(lines, index)


def _normalise_inline_text(markdown: str) -> str:
    text = LINK_RE.sub(lambda match: match.group(1), markdown)
    text = BOLD_RE.sub(lambda match: match.group(1), text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return re.sub(r"\s+", " ", text).strip()


def _inline_elements(markdown: str) -> List[InlineElement]:
    elements: List[InlineElement] = []
    for match in LINK_RE.finditer(markdown):
        elements.append(
            InlineElement(
                kind="link",
                text=match.group(1),
                destination=match.group(2),
                start=match.start(),
                end=match.end(),
            )
        )
    for match in BOLD_RE.finditer(markdown):
        content = match.group(1).strip()
        before = markdown[: match.start()].strip()
        if content.endswith(":") or not before:
            elements.append(
                InlineElement(
                    kind="bold_label",
                    text=content,
                    start=match.start(),
                    end=match.end(),
                )
            )
    return sorted(elements, key=lambda item: (item.start, item.end))


def _split_table_row(line: str) -> List[str]:
    value = line.strip()
    if value.startswith("|"):
        value = value[1:]
    if value.endswith("|"):
        value = value[:-1]
    # Escaped pipes are restored after splitting. Markup is preserved here so
    # cells can retain inline annotations as well as normalized text.
    cells = re.split(r"(?<!\\)\|", value)
    return [cell.replace(r"\|", "|").strip() for cell in cells]


class MarkdownStructureParser:
    def __init__(self) -> None:
        self._counter = 0

    def _id(self) -> str:
        self._counter += 1
        return f"n{self._counter:04d}"

    def _node(
        self,
        kind: str,
        text: str = "",
        depth: int = 0,
        start_line: Optional[int] = None,
        end_line: Optional[int] = None,
        attributes: Optional[dict] = None,
        raw_inline: Optional[str] = None,
        children: Optional[List[Node]] = None,
    ) -> Node:
        span = None
        if start_line is not None and end_line is not None:
            span = SourceSpan(start_line=start_line, end_line=end_line)
        return Node(
            id=self._id(),
            kind=kind,
            text=text,
            depth=depth,
            source=span,
            attributes=attributes or {},
            inline_elements=_inline_elements(raw_inline or ""),
            children=children or [],
        )

    @staticmethod
    def _starts_block(lines: Sequence[str], index: int) -> bool:
        line = lines[index]
        if not line.strip():
            return True
        if (
            HEADING_RE.match(line)
            or FENCE_RE.match(line)
            or LIST_RE.match(line)
            or BLOCK_QUOTE_RE.match(line)
            or CONTROL_START_RE.match(line)
            or is_thematic_break(lines, index)
        ):
            return True
        return index + 1 < len(lines) and TABLE_DIVIDER_RE.match(lines[index + 1]) is not None

    def _reidentify(self, node: Node, line_offset: int) -> None:
        """Move a recursively parsed fragment into this parser's ID/line space."""

        node.id = self._id()
        if node.source is not None:
            node.source.start_line += line_offset
            node.source.end_line += line_offset
        for child in node.children:
            self._reidentify(child, line_offset)

    def parse(self, markdown: str) -> Node:
        self._counter = 0
        lines = markdown.splitlines()
        document = self._node(
            "document",
            start_line=1 if lines else 0,
            end_line=len(lines),
        )
        index = 0
        while index < len(lines):
            line = lines[index]
            if not line.strip():
                index += 1
                continue

            fence = FENCE_RE.match(line)
            if fence:
                node, index = self._parse_code(lines, index, fence.group(1), fence.group(2))
                document.children.append(node)
                continue

            if is_thematic_break(lines, index):
                document.children.append(
                    self._node("thematic_break", start_line=index + 1, end_line=index + 1)
                )
                index += 1
                continue

            heading = HEADING_RE.match(line)
            if heading:
                raw = heading.group(2)
                document.children.append(
                    self._node(
                        "heading",
                        text=_normalise_inline_text(raw),
                        depth=len(heading.group(1)),
                        start_line=index + 1,
                        end_line=index + 1,
                        attributes={"level": len(heading.group(1))},
                        raw_inline=raw,
                    )
                )
                index += 1
                continue

            if BLOCK_QUOTE_RE.match(line):
                node, index = self._parse_block_quote(lines, index)
                document.children.append(node)
                continue

            if CONTROL_START_RE.match(line):
                node, index = self._parse_control(lines, index)
                document.children.append(node)
                continue

            if index + 1 < len(lines) and TABLE_DIVIDER_RE.match(lines[index + 1]):
                node, index = self._parse_table(lines, index)
                document.children.append(node)
                continue

            if LIST_RE.match(line):
                node, index = self._parse_list(lines, index)
                document.children.append(node)
                continue

            start = index
            paragraph_lines = [line.strip()]
            index += 1
            while index < len(lines) and not self._starts_block(lines, index):
                paragraph_lines.append(lines[index].strip())
                index += 1
            raw = " ".join(paragraph_lines)
            document.children.append(
                self._node(
                    "paragraph",
                    text=_normalise_inline_text(raw),
                    start_line=start + 1,
                    end_line=index,
                    raw_inline=raw,
                )
            )
        return document

    def _parse_block_quote(
        self, lines: Sequence[str], start: int
    ) -> Tuple[Node, int]:
        index = start
        inner_lines: List[str] = []
        while index < len(lines):
            match = BLOCK_QUOTE_RE.match(lines[index])
            if match is None:
                break
            inner_lines.append(match.group(1))
            index += 1

        inner_document = MarkdownStructureParser().parse("\n".join(inner_lines))
        quote = self._node(
            "block_quote",
            depth=1,
            start_line=start + 1,
            end_line=index,
        )
        for child in inner_document.children:
            self._reidentify(child, start)
            quote.children.append(child)
        return quote, index

    def _parse_control(
        self, lines: Sequence[str], start: int
    ) -> Tuple[Node, int]:
        marker_lines = [lines[start].strip()]
        index = start + 1
        while not re.search(r"\]\s*$", marker_lines[-1]) and index < len(lines):
            # Captured accessible names may contain blank lines. Look through
            # those, but never consume the start of another structural block.
            if lines[index].strip() and self._starts_block(lines, index):
                break
            marker_lines.append(lines[index].strip())
            index += 1
        marker = " ".join(marker_lines)
        match = CONTROL_RE.match(marker)
        if match is None:
            # CONTROL_START_RE is deliberately stricter than ordinary bracketed
            # prose. If a marker is incomplete, retain it as readable content.
            return (
                self._node(
                    "paragraph",
                    text=_normalise_inline_text(lines[start]),
                    start_line=start + 1,
                    end_line=start + 1,
                    raw_inline=lines[start],
                ),
                start + 1,
            )

        attributes = {
            "role": match.group("role").casefold(),
            "name": None,
            "value": None,
            "value_min": None,
            "value_max": None,
            "disabled": False,
            "checked": None,
        }
        parts = match.group("details").split("; ") if match.group("details") else []
        while parts:
            part = parts[-1]
            if part == "not checked":
                attributes["checked"] = False
            elif part == "checked":
                attributes["checked"] = True
            elif part == "disabled":
                attributes["disabled"] = True
            elif part.startswith("maximum "):
                attributes["value_max"] = part[len("maximum ") :]
            elif part.startswith("minimum "):
                attributes["value_min"] = part[len("minimum ") :]
            elif part.startswith("value "):
                attributes["value"] = part[len("value ") :]
            else:
                break
            parts.pop()
        if parts:
            attributes["name"] = re.sub(r"\s+", " ", "; ".join(parts)).strip()

        text = attributes["name"] or attributes["value"] or ""
        return (
            self._node(
                "control",
                text=_normalise_inline_text(text),
                start_line=start + 1,
                end_line=index,
                attributes=attributes,
            ),
            index,
        )

    def _parse_code(
        self, lines: Sequence[str], start: int, fence: str, language: str
    ) -> Tuple[Node, int]:
        index = start + 1
        body: List[str] = []
        closed = False
        while index < len(lines):
            if lines[index].lstrip().startswith(fence[0] * len(fence)):
                closed = True
                index += 1
                break
            body.append(lines[index])
            index += 1
        node = self._node(
            "code_block",
            text="\n".join(body),
            start_line=start + 1,
            end_line=index,
            attributes={"language": language or None, "closed_fence": closed},
        )
        return node, index

    def _parse_table(self, lines: Sequence[str], start: int) -> Tuple[Node, int]:
        row_lines = [lines[start]]
        index = start + 2  # Skip the Markdown alignment divider.
        while index < len(lines) and "|" in lines[index] and lines[index].strip():
            row_lines.append(lines[index])
            index += 1
        rows: List[Node] = []
        max_columns = 0
        for row_index, raw in enumerate(row_lines):
            cells = _split_table_row(raw)
            max_columns = max(max_columns, len(cells))
            cell_nodes = [
                self._node(
                    "table_cell",
                    text=_normalise_inline_text(cell),
                    depth=1,
                    start_line=start + 1 if row_index == 0 else start + row_index + 2,
                    end_line=start + 1 if row_index == 0 else start + row_index + 2,
                    attributes={"column": column_index + 1},
                    raw_inline=cell,
                )
                for column_index, cell in enumerate(cells)
            ]
            rows.append(
                self._node(
                    "table_row",
                    depth=1,
                    start_line=start + 1 if row_index == 0 else start + row_index + 2,
                    end_line=start + 1 if row_index == 0 else start + row_index + 2,
                    attributes={"row": row_index + 1, "role": "header" if row_index == 0 else "body"},
                    children=cell_nodes,
                )
            )
        return (
            self._node(
                "table",
                start_line=start + 1,
                end_line=index,
                attributes={"rows": len(rows), "columns": max_columns},
                children=rows,
            ),
            index,
        )

    def _parse_list(self, lines: Sequence[str], start: int) -> Tuple[Node, int]:
        first = LIST_RE.match(lines[start])
        assert first is not None
        root_indent = len(first.group(1).replace("\t", "    "))
        ordered = first.group(2)[0].isdigit()
        root = self._node(
            "list",
            depth=1,
            start_line=start + 1,
            end_line=start + 1,
            attributes={"ordered": ordered},
        )
        stack: List[Tuple[int, Node]] = [(root_indent, root)]
        last_item: Optional[Node] = None
        index = start
        while index < len(lines):
            if is_thematic_break(lines, index):
                break
            match = LIST_RE.match(lines[index])
            if match is None:
                break
            indent = len(match.group(1).replace("\t", "    "))
            marker = match.group(2)
            raw = match.group(3)
            while len(stack) > 1 and indent < stack[-1][0]:
                stack.pop()
            if indent > stack[-1][0]:
                if last_item is None:
                    break
                nested = self._node(
                    "list",
                    depth=len(stack) + 1,
                    start_line=index + 1,
                    end_line=index + 1,
                    attributes={"ordered": marker[0].isdigit()},
                )
                last_item.children.append(nested)
                stack.append((indent, nested))
            elif indent != stack[-1][0]:
                break
            item = self._node(
                "list_item",
                text=_normalise_inline_text(raw),
                depth=len(stack),
                start_line=index + 1,
                end_line=index + 1,
                attributes={"marker": marker},
                raw_inline=raw,
            )
            stack[-1][1].children.append(item)
            stack[-1][1].source.end_line = index + 1
            root.source.end_line = index + 1
            last_item = item
            index += 1
        return root, index


def parse_markdown(markdown: str) -> Node:
    return MarkdownStructureParser().parse(markdown)
