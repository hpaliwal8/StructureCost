"""Import semantic ChatGPT web captures without API credentials."""

import hashlib
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .corpus import response_sha256
from .review import validate_human_review


CAPTURE_VERSION = "chatgpt-session-semantic-dom-v1"
CAPTURE_METHOD = "chatgpt_session_semantic_dom_v1"
SETTINGS_VERSION = "session-collection-settings-v1"
SETTINGS_FIELDS = {
    "settings_version",
    "status",
    "corpus_version",
    "source",
    "product",
    "interface",
    "surface",
    "selected_model",
    "reasoning_effort",
    "generation_mode",
    "browser",
    "operating_system",
    "chat_mode",
    "personalization",
    "conversation_context",
    "response_selection",
    "capture_method",
    "timezone",
}
INLINE_TYPES = {"text", "link", "strong", "emphasis", "inline_code", "line_break"}
BLOCK_TYPES = {
    "heading",
    "paragraph",
    "list",
    "table",
    "code",
    "quote",
    "thematic_break",
    "control",
}


class SessionCaptureError(ValueError):
    """A user-facing validation or import failure."""


def load_json(path: Path) -> Dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SessionCaptureError(f"{path}: invalid JSON: {error.msg}") from error
    except OSError as error:
        raise SessionCaptureError(str(error)) from error
    if not isinstance(value, dict):
        raise SessionCaptureError(f"{path}: expected one JSON object")
    return value


def load_prompt_bank(path: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    seen_ids = set()
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as error:
                    raise SessionCaptureError(
                        f"{path}:{line_number}: invalid JSON: {error.msg}"
                    ) from error
                if not isinstance(row, dict):
                    raise SessionCaptureError(
                        f"{path}:{line_number}: each JSONL row must be an object"
                    )
                for field in ("prompt_id", "prompt", "domain", "task_type", "status"):
                    if not isinstance(row.get(field), str) or not row[field].strip():
                        raise SessionCaptureError(
                            f"{path}:{line_number}: {field} must be a non-empty string"
                        )
                if row["status"] != "approved":
                    raise SessionCaptureError(
                        f"{path}:{line_number}: {row['prompt_id']} is not approved"
                    )
                if row["prompt_id"] in seen_ids:
                    raise SessionCaptureError(
                        f"{path}:{line_number}: duplicate prompt_id {row['prompt_id']}"
                    )
                seen_ids.add(row["prompt_id"])
                rows.append(row)
    except OSError as error:
        raise SessionCaptureError(str(error)) from error
    if not rows:
        raise SessionCaptureError(f"{path}: no prompt records found")
    return rows


def canonical_json_sha256(value: Any) -> str:
    canonical = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return timestamp.tzinfo is not None and timestamp.utcoffset() is not None


def validate_settings(settings: Dict[str, Any], require_frozen: bool = False) -> List[str]:
    errors: List[str] = []
    missing = sorted(SETTINGS_FIELDS - set(settings))
    unexpected = sorted(set(settings) - SETTINGS_FIELDS)
    if missing:
        errors.append(f"missing setting(s): {', '.join(missing)}")
    if unexpected:
        errors.append(f"unexpected setting(s): {', '.join(unexpected)}")

    expected = {
        "settings_version": SETTINGS_VERSION,
        "source": "chatgpt_web_session",
        "product": "ChatGPT",
        "interface": "web",
        "surface": "Chat",
        "selected_model": "GPT-6",
        "reasoning_effort": "Medium",
        "generation_mode": "standard",
        "chat_mode": "temporary_chat",
        "personalization": "unpersonalized",
        "conversation_context": "fresh_temporary_unpersonalized_chat",
        "response_selection": "first_complete_response",
        "capture_method": CAPTURE_METHOD,
    }
    for field, value in expected.items():
        if settings.get(field) != value:
            errors.append(f"{field} must be {value}")
    if settings.get("status") not in {"draft", "frozen"}:
        errors.append("status must be draft or frozen")
    if require_frozen and settings.get("status") != "frozen":
        errors.append("settings must be frozen before importing formal captures")
    for field in SETTINGS_FIELDS - {"status"}:
        if not _nonempty_string(settings.get(field)):
            errors.append(f"{field} must be a non-empty string")

    timezone = settings.get("timezone")
    if _nonempty_string(timezone):
        try:
            ZoneInfo(timezone)
        except ZoneInfoNotFoundError:
            errors.append(f"unknown timezone: {timezone}")
    return errors


def _validate_segments(segments: Any, path: str, errors: List[str]) -> None:
    if not isinstance(segments, list):
        errors.append(f"{path} must be an array")
        return
    for index, segment in enumerate(segments):
        segment_path = f"{path}[{index}]"
        if not isinstance(segment, dict):
            errors.append(f"{segment_path} must be an object")
            continue
        segment_type = segment.get("type")
        if segment_type not in INLINE_TYPES:
            errors.append(f"{segment_path}.type is unsupported: {segment_type!r}")
            continue
        allowed = {
            "line_break": {"type"},
            "link": {"type", "text", "href"},
        }.get(segment_type, {"type", "text"})
        unexpected = sorted(set(segment) - allowed)
        if unexpected:
            errors.append(
                f"{segment_path} has unexpected field(s): {', '.join(unexpected)}"
            )
        if segment_type == "line_break":
            continue
        if not isinstance(segment.get("text"), str):
            errors.append(f"{segment_path}.text must be a string")
        if segment_type == "link" and not _nonempty_string(segment.get("href")):
            errors.append(f"{segment_path}.href must be a non-empty string")


def _validate_blocks(blocks: Any, path: str, errors: List[str]) -> None:
    if not isinstance(blocks, list) or not blocks:
        errors.append(f"{path} must be a non-empty array")
        return
    for index, block in enumerate(blocks):
        block_path = f"{path}[{index}]"
        if not isinstance(block, dict):
            errors.append(f"{block_path} must be an object")
            continue
        block_type = block.get("type")
        if block_type not in BLOCK_TYPES:
            errors.append(f"{block_path}.type is unsupported: {block_type!r}")
            continue
        allowed = {
            "heading": {"type", "level", "segments"},
            "paragraph": {"type", "segments"},
            "list": {"type", "ordered", "start", "items"},
            "table": {"type", "header_rows", "rows"},
            "code": {"type", "language", "text"},
            "quote": {"type", "blocks"},
            "thematic_break": {"type"},
            "control": {
                "type",
                "role",
                "name",
                "value",
                "value_min",
                "value_max",
                "disabled",
                "checked",
            },
        }[block_type]
        unexpected = sorted(set(block) - allowed)
        if unexpected:
            errors.append(
                f"{block_path} has unexpected field(s): {', '.join(unexpected)}"
            )
        if block_type in {"heading", "paragraph"}:
            _validate_segments(block.get("segments"), f"{block_path}.segments", errors)
        if block_type == "heading":
            level = block.get("level")
            if not isinstance(level, int) or isinstance(level, bool) or not 1 <= level <= 6:
                errors.append(f"{block_path}.level must be an integer from 1 through 6")
        elif block_type == "list":
            if not isinstance(block.get("ordered"), bool):
                errors.append(f"{block_path}.ordered must be a boolean")
            items = block.get("items")
            if not isinstance(items, list) or not items:
                errors.append(f"{block_path}.items must be a non-empty array")
            else:
                for item_index, item in enumerate(items):
                    item_path = f"{block_path}.items[{item_index}]"
                    if not isinstance(item, dict):
                        errors.append(f"{item_path} must be an object")
                    else:
                        unexpected_item_fields = sorted(set(item) - {"blocks"})
                        if unexpected_item_fields:
                            errors.append(
                                f"{item_path} has unexpected field(s): "
                                + ", ".join(unexpected_item_fields)
                            )
                        _validate_blocks(item.get("blocks"), f"{item_path}.blocks", errors)
        elif block_type == "table":
            if block.get("header_rows") != 1:
                errors.append(f"{block_path}.header_rows must be 1")
            rows = block.get("rows")
            if not isinstance(rows, list) or not rows:
                errors.append(f"{block_path}.rows must be a non-empty array")
            else:
                width = None
                for row_index, row in enumerate(rows):
                    row_path = f"{block_path}.rows[{row_index}]"
                    if not isinstance(row, list) or not row:
                        errors.append(f"{row_path} must be a non-empty array")
                        continue
                    if width is None:
                        width = len(row)
                    elif len(row) != width:
                        errors.append(f"{row_path} must have {width} cells")
                    for cell_index, cell in enumerate(row):
                        _validate_segments(cell, f"{row_path}[{cell_index}]", errors)
        elif block_type == "code":
            if not isinstance(block.get("text"), str):
                errors.append(f"{block_path}.text must be a string")
            language = block.get("language")
            if language is not None and not isinstance(language, str):
                errors.append(f"{block_path}.language must be a string or null")
        elif block_type == "quote":
            _validate_blocks(block.get("blocks"), f"{block_path}.blocks", errors)
        elif block_type == "control":
            if not _nonempty_string(block.get("role")):
                errors.append(f"{block_path}.role must be a non-empty string")
            for field in ("name", "value", "value_min", "value_max"):
                if block.get(field) is not None and not isinstance(block.get(field), str):
                    errors.append(f"{block_path}.{field} must be a string or null")
            if not isinstance(block.get("disabled"), bool):
                errors.append(f"{block_path}.disabled must be a boolean")
            if block.get("checked") is not None and not isinstance(
                block.get("checked"), bool
            ):
                errors.append(f"{block_path}.checked must be a boolean or null")


def validate_capture(capture: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    required = {
        "capture_version",
        "prompt_id",
        "prompt",
        "collected_at",
        "surface",
        "selected_model",
        "reasoning_effort",
        "generation_mode",
        "chat_mode",
        "personalization",
        "response_status",
        "response_semantic_dom",
        "human_review",
    }
    missing = sorted(required - set(capture))
    if missing:
        errors.append(f"missing capture field(s): {', '.join(missing)}")
    unexpected = sorted(set(capture) - required)
    if unexpected:
        errors.append(f"unexpected capture field(s): {', '.join(unexpected)}")
    if capture.get("capture_version") != CAPTURE_VERSION:
        errors.append(f"capture_version must be {CAPTURE_VERSION}")
    for field in (
        "prompt_id",
        "prompt",
        "surface",
        "selected_model",
        "reasoning_effort",
        "generation_mode",
        "chat_mode",
        "personalization",
    ):
        if not _nonempty_string(capture.get(field)):
            errors.append(f"{field} must be a non-empty string")
    if capture.get("response_status") != "complete":
        errors.append("response_status must be complete")
    if not _valid_timestamp(capture.get("collected_at")):
        errors.append("collected_at must be an ISO 8601 timestamp with a timezone offset")

    semantic_dom = capture.get("response_semantic_dom")
    if not isinstance(semantic_dom, dict):
        errors.append("response_semantic_dom must be an object")
    else:
        unexpected_semantic_fields = sorted(set(semantic_dom) - {"version", "blocks"})
        if unexpected_semantic_fields:
            errors.append(
                "response_semantic_dom has unexpected field(s): "
                + ", ".join(unexpected_semantic_fields)
            )
        if semantic_dom.get("version") != CAPTURE_VERSION:
            errors.append(f"response_semantic_dom.version must be {CAPTURE_VERSION}")
        _validate_blocks(semantic_dom.get("blocks"), "response_semantic_dom.blocks", errors)
    errors.extend(validate_human_review(capture.get("human_review")))
    return errors


def _escape_link_text(text: str) -> str:
    return text.replace("\\", "\\\\").replace("]", "\\]")


def _render_segments(segments: Iterable[Dict[str, Any]]) -> str:
    rendered: List[str] = []
    for segment in segments:
        segment_type = segment["type"]
        if segment_type == "line_break":
            rendered.append("\n")
            continue
        text = segment["text"]
        if segment_type == "text":
            rendered.append(text)
        elif segment_type == "link":
            rendered.append(f"[{_escape_link_text(text)}]({segment['href']})")
        elif segment_type == "strong":
            rendered.append(f"**{text}**")
        elif segment_type == "emphasis":
            rendered.append(f"*{text}*")
        elif segment_type == "inline_code":
            delimiter = "``" if "`" in text else "`"
            rendered.append(f"{delimiter}{text}{delimiter}")
    return "".join(rendered)


def _indent(text: str, spaces: int) -> str:
    prefix = " " * spaces
    return "\n".join(prefix + line if line else prefix.rstrip() for line in text.splitlines())


def _render_list(block: Dict[str, Any]) -> str:
    lines: List[str] = []
    start = block.get("start", 1)
    for index, item in enumerate(block["items"]):
        marker = f"{start + index}." if block["ordered"] else "-"
        item_parts = [_render_block(child) for child in item["blocks"]]
        first = item_parts[0]
        first_lines = first.splitlines() or [""]
        lines.append(f"{marker} {first_lines[0]}")
        continuation_indent = len(marker) + 1
        lines.extend(" " * continuation_indent + line for line in first_lines[1:])
        for child in item_parts[1:]:
            lines.extend(_indent(child, 2).splitlines())
    return "\n".join(lines)


def _render_table(block: Dict[str, Any]) -> str:
    rows = block["rows"]
    rendered_rows = [
        [
            _render_segments(cell).replace("|", "\\|").replace("\n", " ")
            for cell in row
        ]
        for row in rows
    ]
    width = len(rendered_rows[0])
    output = ["| " + " | ".join(rendered_rows[0]) + " |"]
    output.append("| " + " | ".join("---" for _ in range(width)) + " |")
    output.extend("| " + " | ".join(row) + " |" for row in rendered_rows[1:])
    return "\n".join(output)


def _render_block(block: Dict[str, Any]) -> str:
    block_type = block["type"]
    if block_type == "heading":
        return "#" * block["level"] + " " + _render_segments(block["segments"])
    if block_type == "paragraph":
        return _render_segments(block["segments"])
    if block_type == "list":
        return _render_list(block)
    if block_type == "table":
        return _render_table(block)
    if block_type == "code":
        text = block["text"]
        # Count backtick runs without relying on a Markdown parser.
        run = 0
        max_run = 0
        for character in text:
            if character == "`":
                run += 1
                max_run = max(max_run, run)
            else:
                run = 0
        fence = "`" * max(3, max_run + 1)
        language = block.get("language") or ""
        closing_gap = "" if text.endswith("\n") else "\n"
        return f"{fence}{language}\n{text}{closing_gap}{fence}"
    if block_type == "quote":
        quoted = render_semantic_dom({"version": CAPTURE_VERSION, "blocks": block["blocks"]})
        return "\n".join(f"> {line}" if line else ">" for line in quoted.splitlines())
    if block_type == "thematic_break":
        return "---"
    if block_type == "control":
        details = []
        if block.get("name"):
            details.append(block["name"])
        if block.get("value") is not None:
            details.append(f"value {block['value']}")
        if block.get("value_min") is not None:
            details.append(f"minimum {block['value_min']}")
        if block.get("value_max") is not None:
            details.append(f"maximum {block['value_max']}")
        if block["disabled"]:
            details.append("disabled")
        if block.get("checked") is not None:
            details.append("checked" if block["checked"] else "not checked")
        suffix = f": {'; '.join(details)}" if details else ""
        return f"[{block['role']}{suffix}]"
    raise SessionCaptureError(f"unsupported block type: {block_type!r}")


def render_semantic_dom(semantic_dom: Dict[str, Any]) -> str:
    errors: List[str] = []
    if semantic_dom.get("version") != CAPTURE_VERSION:
        errors.append(f"version must be {CAPTURE_VERSION}")
    _validate_blocks(semantic_dom.get("blocks"), "blocks", errors)
    if errors:
        raise SessionCaptureError("; ".join(errors))
    return "\n\n".join(_render_block(block) for block in semantic_dom["blocks"])


def make_corpus_record(
    prompt_row: Dict[str, Any],
    capture: Dict[str, Any],
    settings: Dict[str, Any],
) -> Dict[str, Any]:
    settings_errors = validate_settings(settings, require_frozen=True)
    capture_errors = validate_capture(capture)
    errors = settings_errors + capture_errors
    if prompt_row.get("status") != "approved":
        errors.append("prompt row must be approved")
    if capture.get("prompt_id") != prompt_row.get("prompt_id"):
        errors.append("capture prompt_id does not match the prompt bank")
    if capture.get("prompt") != prompt_row.get("prompt"):
        errors.append("captured prompt does not exactly match the prompt bank")
    for field in (
        "surface",
        "selected_model",
        "reasoning_effort",
        "generation_mode",
        "chat_mode",
        "personalization",
    ):
        if capture.get(field) != settings.get(field):
            errors.append(f"captured {field} does not match the frozen session settings")
    if errors:
        raise SessionCaptureError("; ".join(errors))

    semantic_dom = capture["response_semantic_dom"]
    response_markdown = render_semantic_dom(semantic_dom)
    return {
        "record_id": prompt_row["prompt_id"],
        "prompt": prompt_row["prompt"],
        "response_markdown": response_markdown,
        "response_semantic_dom": semantic_dom,
        "human_review": capture["human_review"],
        "metadata": {
            "corpus_version": settings["corpus_version"],
            "source": settings["source"],
            "model_label": capture["selected_model"],
            "reasoning_effort": capture["reasoning_effort"],
            "generation_mode": capture["generation_mode"],
            "collected_at": capture["collected_at"],
            "prompt_category": prompt_row["domain"],
            "prompt_task_type": prompt_row["task_type"],
            "conversation_context": settings["conversation_context"],
            "response_selection": settings["response_selection"],
            "capture_method": settings["capture_method"],
            "contains_personal_data": False,
            "response_sha256": response_sha256(response_markdown),
            "response_semantic_dom_sha256": canonical_json_sha256(semantic_dom),
            "collection_settings_version": settings["settings_version"],
            "collection_settings_sha256": canonical_json_sha256(settings),
            "product": settings["product"],
            "interface": settings["interface"],
            "surface": capture["surface"],
            "browser": settings["browser"],
            "operating_system": settings["operating_system"],
            "chat_mode": capture["chat_mode"],
            "personalization": capture["personalization"],
            "capture_note": (
                "response_markdown is a deterministic derivative of response_semantic_dom; "
                "it is not claimed to be the model's original Markdown source"
            ),
        },
    }
