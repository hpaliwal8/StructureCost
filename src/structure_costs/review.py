"""Human-review state shared by captures, corpus records, and audits."""

from datetime import datetime
from typing import Any, Dict, Iterable, List


HUMAN_REVIEW_FIELDS = {
    "status",
    "reviewer",
    "reviewed_at",
    "personal_data",
    "capture_accuracy",
    "interactive_elements",
    "notes",
}


def _valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return timestamp.tzinfo is not None and timestamp.utcoffset() is not None


def semantic_blocks(blocks: Any) -> Iterable[Dict[str, Any]]:
    if not isinstance(blocks, list):
        return
    for block in blocks:
        if not isinstance(block, dict):
            continue
        yield block
        if block.get("type") == "quote":
            yield from semantic_blocks(block.get("blocks"))
        elif block.get("type") == "list":
            for item in block.get("items", []):
                if isinstance(item, dict):
                    yield from semantic_blocks(item.get("blocks"))


def has_interactive_controls(semantic_dom: Any) -> bool:
    return isinstance(semantic_dom, dict) and any(
        block.get("type") == "control"
        for block in semantic_blocks(semantic_dom.get("blocks"))
    )


def default_human_review(semantic_dom: Any) -> Dict[str, Any]:
    return {
        "status": "pending",
        "reviewer": None,
        "reviewed_at": None,
        "personal_data": "pending",
        "capture_accuracy": "pending",
        "interactive_elements": (
            "pending" if has_interactive_controls(semantic_dom) else "not_applicable"
        ),
        "notes": None,
    }


def validate_human_review(value: Any, path: str = "human_review") -> List[str]:
    errors: List[str] = []
    if not isinstance(value, dict):
        return [f"{path} must be an object"]

    missing = sorted(HUMAN_REVIEW_FIELDS - set(value))
    unexpected = sorted(set(value) - HUMAN_REVIEW_FIELDS)
    if missing:
        errors.append(f"{path} is missing field(s): {', '.join(missing)}")
    if unexpected:
        errors.append(f"{path} has unexpected field(s): {', '.join(unexpected)}")

    status = value.get("status")
    if status not in {"pending", "approved", "needs_changes", "excluded"}:
        errors.append(
            f"{path}.status must be pending, approved, needs_changes, or excluded"
        )
    reviewer = value.get("reviewer")
    if reviewer is not None and (
        not isinstance(reviewer, str) or not reviewer.strip()
    ):
        errors.append(f"{path}.reviewer must be a non-empty string or null")
    reviewed_at = value.get("reviewed_at")
    if reviewed_at is not None and not _valid_timestamp(reviewed_at):
        errors.append(
            f"{path}.reviewed_at must be an ISO 8601 timestamp with a timezone or null"
        )
    if value.get("personal_data") not in {"pending", "none", "found"}:
        errors.append(f"{path}.personal_data must be pending, none, or found")
    if value.get("capture_accuracy") not in {"pending", "pass", "issue"}:
        errors.append(f"{path}.capture_accuracy must be pending, pass, or issue")
    if value.get("interactive_elements") not in {
        "pending",
        "pass",
        "issue",
        "not_applicable",
    }:
        errors.append(
            f"{path}.interactive_elements must be pending, pass, issue, or not_applicable"
        )
    notes = value.get("notes")
    if notes is not None and not isinstance(notes, str):
        errors.append(f"{path}.notes must be a string or null")

    if status == "approved":
        if not isinstance(reviewer, str) or not reviewer.strip():
            errors.append(f"{path}.reviewer is required when status is approved")
        if not _valid_timestamp(reviewed_at):
            errors.append(f"{path}.reviewed_at is required when status is approved")
        if value.get("personal_data") != "none":
            errors.append(f"{path}.personal_data must be none when status is approved")
        if value.get("capture_accuracy") != "pass":
            errors.append(f"{path}.capture_accuracy must be pass when status is approved")
        if value.get("interactive_elements") not in {"pass", "not_applicable"}:
            errors.append(
                f"{path}.interactive_elements must be pass or not_applicable when status is approved"
            )
    if status in {"needs_changes", "excluded"} and (
        not isinstance(notes, str) or not notes.strip()
    ):
        errors.append(f"{path}.notes is required when status is {status}")
    if value.get("personal_data") == "found" and status != "excluded":
        errors.append(f"{path}.status must be excluded when personal_data is found")
    return errors
