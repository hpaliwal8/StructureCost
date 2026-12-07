"""Static diagnostics for Markdown outside the parser's supported subset."""

import re
from typing import List, Optional

from .models import Diagnostic
from .parser import is_setext_underline


GENERIC_FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
BLOCK_QUOTE_RE = re.compile(r"^\s*>")
TASK_LIST_RE = re.compile(r"^\s*[-+*]\s+\[[ xX]\]\s+")
EMPTY_HEADING_RE = re.compile(r"^\s*#{1,6}\s*$")
EMPTY_LIST_ITEM_RE = re.compile(r"^\s*(?:[-+*]|\d+[.)])\s*$")
LIST_ITEM_RE = re.compile(r"^(\s*)(?:[-+*]|\d+[.)])\s+\S")
RAW_HTML_RE = re.compile(r"</?[A-Za-z][^>]*>")
AUTOLINK_RE = re.compile(r"<(?:https?://|mailto:)[^>]+>")
INLINE_CODE_PIPE_RE = re.compile(r"`[^`\n]*\|[^`\n]*`")


def _diagnostic(
    code: str,
    severity: str,
    message: str,
    line_start: Optional[int] = None,
    line_end: Optional[int] = None,
) -> Diagnostic:
    return Diagnostic(
        code=code,
        severity=severity,
        message=message,
        line_start=line_start,
        line_end=line_end if line_end is not None else line_start,
    )


def scan_markdown(markdown: str) -> List[Diagnostic]:
    """Return deterministic diagnostics without changing the source text.

    The scan is intentionally conservative: warnings identify constructs that
    need review; they do not claim the Markdown is invalid.
    """

    lines = markdown.splitlines()
    diagnostics: List[Diagnostic] = []
    fence_character: Optional[str] = None
    fence_length = 0
    fence_start_line: Optional[int] = None

    for index, line in enumerate(lines):
        line_number = index + 1
        fence = GENERIC_FENCE_RE.match(line)
        if fence:
            marker = fence.group(1)
            remainder = fence.group(2).strip()
            if fence_character is None:
                fence_character = marker[0]
                fence_length = len(marker)
                fence_start_line = line_number
                if remainder and any(character.isspace() for character in remainder):
                    diagnostics.append(
                        _diagnostic(
                            "unsupported_fence_info",
                            "warning",
                            "Fenced code info strings containing whitespace are "
                            "outside the parser subset.",
                            line_number,
                        )
                    )
                continue
            if marker[0] == fence_character and len(marker) >= fence_length:
                fence_character = None
                fence_length = 0
                fence_start_line = None
            continue

        if fence_character is not None:
            continue

        previous = lines[index - 1] if index > 0 else ""
        if is_setext_underline(lines, index):
            diagnostics.append(
                _diagnostic(
                    "unsupported_setext_heading",
                    "warning",
                    "Setext headings are parsed as paragraph text by the current parser.",
                    max(1, line_number - 1),
                    line_number,
                )
            )

        if TASK_LIST_RE.match(line):
            diagnostics.append(
                _diagnostic(
                    "unsupported_task_list",
                    "warning",
                    "Task-list state is not represented by the current parser.",
                    line_number,
                )
            )
        if EMPTY_HEADING_RE.match(line):
            diagnostics.append(
                _diagnostic(
                    "empty_heading",
                    "warning",
                    "An empty heading is not recognized as a heading.",
                    line_number,
                )
            )
        if EMPTY_LIST_ITEM_RE.match(line):
            diagnostics.append(
                _diagnostic(
                    "empty_list_item",
                    "warning",
                    "An empty list item is outside the parser subset.",
                    line_number,
                )
            )
        if line.startswith("\t"):
            diagnostics.append(
                _diagnostic(
                    "tab_indentation",
                    "warning",
                    "Leading tab indentation requires manual review.",
                    line_number,
                )
            )
        if AUTOLINK_RE.search(line):
            diagnostics.append(
                _diagnostic(
                    "unsupported_autolink",
                    "warning",
                    "Angle-bracket autolinks are not represented as links by the current parser.",
                    line_number,
                )
            )
        elif RAW_HTML_RE.search(line):
            diagnostics.append(
                _diagnostic(
                    "unsupported_raw_html",
                    "warning",
                    "Raw HTML is not interpreted by the current parser.",
                    line_number,
                )
            )
        if INLINE_CODE_PIPE_RE.search(line):
            diagnostics.append(
                _diagnostic(
                    "ambiguous_table_pipe",
                    "warning",
                    "A pipe inside inline code may be split as a table column.",
                    line_number,
                )
            )
        if (
            index > 0
            and re.match(r"^\s{2,}\S", line)
            and LIST_ITEM_RE.match(previous)
            and not LIST_ITEM_RE.match(line)
        ):
            diagnostics.append(
                _diagnostic(
                    "unsupported_list_continuation",
                    "warning",
                    "Indented list-item continuation text is not attached to the preceding item.",
                    line_number,
                )
            )

    if fence_character is not None:
        diagnostics.append(
            _diagnostic(
                "unclosed_code_fence",
                "error",
                "The code fence is not closed, so the remaining parse is unreliable.",
                fence_start_line,
                len(lines) or fence_start_line,
            )
        )

    return sorted(
        diagnostics,
        key=lambda item: (
            item.line_start if item.line_start is not None else 0,
            item.line_end if item.line_end is not None else 0,
            item.code,
        ),
    )
