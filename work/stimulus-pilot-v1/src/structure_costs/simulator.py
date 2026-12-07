"""Generic traversal simulator.

The event stream is a research instrument, not an implementation of NVDA.
Every synthetic announcement is controlled by SimulationConfig.
"""

import re
from typing import Iterable, List

from .models import Node, SimulationConfig, SpeechEvent


WORD_RE = re.compile(r"\b[\w'-]+\b")


def word_count(text: str) -> int:
    return len(WORD_RE.findall(text))


def walk_nodes(node: Node) -> Iterable[Node]:
    yield node
    for child in node.children:
        yield from walk_nodes(child)


class TraversalSimulator:
    def __init__(self, config: SimulationConfig = SimulationConfig()) -> None:
        self.config = config
        self.events: List[SpeechEvent] = []

    def _event(
        self,
        node: Node,
        event_kind: str,
        spoken_text: str,
        source_text: str = "",
        announcement: bool = False,
    ) -> None:
        if not spoken_text:
            return
        self.events.append(
            SpeechEvent(
                index=len(self.events),
                node_id=node.id,
                node_kind=node.kind,
                event_kind=event_kind,
                spoken_text=spoken_text,
                source_text=source_text,
                is_structural_announcement=announcement,
            )
        )

    def _spoken_inline(self, node: Node) -> str:
        text = node.text
        if self.config.announce_links:
            # This simplified rendering intentionally does not model cursor-level
            # placement; it makes link overhead explicit and reproducible.
            cursor = 0
            for element in node.inline_elements:
                if element.kind == "link" and element.text:
                    position = text.find(element.text, cursor)
                    if position >= 0:
                        replacement = f"link {element.text}"
                        text = text[:position] + replacement + text[position + len(element.text):]
                        cursor = position + len(replacement)
        if self.config.announce_bold_labels:
            for element in node.inline_elements:
                if element.kind == "bold_label" and element.text:
                    text = text.replace(element.text, f"bold {element.text}", 1)
        return text

    def simulate(self, document: Node) -> List[SpeechEvent]:
        self.events = []
        for child in document.children:
            self._visit(child)
        return self.events

    def _visit(self, node: Node) -> None:
        if node.kind == "heading":
            if self.config.announce_headings:
                self._event(node, "announcement", f"heading level {node.depth}", announcement=True)
            self._event(node, "content", self._spoken_inline(node), source_text=node.text)
            return
        if node.kind == "paragraph":
            self._event(node, "content", self._spoken_inline(node), source_text=node.text)
            return
        if node.kind == "thematic_break":
            if self.config.announce_thematic_breaks:
                self._event(node, "announcement", "separator", announcement=True)
            return
        if node.kind == "list":
            if self.config.announce_lists:
                self._event(
                    node,
                    "announcement",
                    f"{'numbered' if node.attributes.get('ordered') else 'bullet'} list with {len(node.children)} items",
                    announcement=True,
                )
            for child in node.children:
                self._visit(child)
            return
        if node.kind == "list_item":
            if self.config.announce_list_items:
                self._event(node, "announcement", f"list item level {node.depth}", announcement=True)
            self._event(node, "content", self._spoken_inline(node), source_text=node.text)
            for child in node.children:
                self._visit(child)
            return
        if node.kind == "table":
            if self.config.announce_tables:
                self._event(
                    node,
                    "announcement",
                    f"table with {node.attributes['rows']} rows and {node.attributes['columns']} columns",
                    announcement=True,
                )
            for row in node.children:
                self._visit(row)
            return
        if node.kind == "table_row":
            for cell in node.children:
                if self.config.announce_table_coordinates:
                    self._event(
                        cell,
                        "announcement",
                        f"row {node.attributes['row']} column {cell.attributes['column']}",
                        announcement=True,
                    )
                self._visit(cell)
            return
        if node.kind == "table_cell":
            self._event(node, "content", self._spoken_inline(node), source_text=node.text)
            return
        if node.kind == "code_block":
            if self.config.announce_code_blocks:
                self._event(node, "announcement", "code block", announcement=True)
            for line_number, line in enumerate(node.text.splitlines() or [""], start=1):
                self._event(node, f"code_line_{line_number}", line, source_text=line)
            return
        if node.kind == "block_quote":
            if self.config.announce_block_quotes:
                self._event(node, "announcement", "block quote", announcement=True)
            for child in node.children:
                self._visit(child)
            if self.config.announce_block_quotes:
                self._event(node, "announcement", "end block quote", announcement=True)
            return
        if node.kind == "control":
            if self.config.announce_controls:
                cues = [node.attributes["role"]]
                if node.attributes.get("checked") is not None:
                    cues.append(
                        "checked" if node.attributes["checked"] else "not checked"
                    )
                if node.attributes.get("value") is not None:
                    cues.append(f"value {node.attributes['value']}")
                if node.attributes.get("value_min") is not None:
                    cues.append(f"minimum {node.attributes['value_min']}")
                if node.attributes.get("value_max") is not None:
                    cues.append(f"maximum {node.attributes['value_max']}")
                if node.attributes.get("disabled"):
                    cues.append("disabled")
                self._event(
                    node,
                    "announcement",
                    " ".join(cues),
                    announcement=True,
                )
            self._event(node, "content", node.text, source_text=node.text)
            return
        for child in node.children:
            self._visit(child)
