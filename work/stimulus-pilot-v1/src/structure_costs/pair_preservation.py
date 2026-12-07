"""Exact edit validation for the heading-promotion development experiment."""

from copy import deepcopy
from typing import Any, Dict, List


def resolve_pointer(document: Any, pointer: str) -> Any:
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        raise ValueError("Edit paths must be non-empty JSON pointers")
    current = document
    for part in pointer[1:].split("/"):
        part = part.replace("~1", "/").replace("~0", "~")
        try:
            if isinstance(current, list):
                if not part.isdigit() or str(int(part)) != part:
                    raise ValueError("Invalid array index")
                current = current[int(part)]
            else:
                current = current[part]
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise ValueError(f"Edit path does not resolve: {pointer}") from error
    return current


def _changed_paths(before: Any, after: Any, path: str = "") -> List[str]:
    if type(before) is not type(after):
        return [path or "/"]
    if isinstance(before, dict):
        changes = []
        for key in sorted(set(before) | set(after)):
            child = path + "/" + key.replace("~", "~0").replace("/", "~1")
            if key not in before or key not in after:
                changes.append(child)
            else:
                changes.extend(_changed_paths(before[key], after[key], child))
        return changes
    if isinstance(before, list):
        if len(before) != len(after):
            return [path or "/"]
        return [change for index, (a, b) in enumerate(zip(before, after))
                for change in _changed_paths(a, b, f"{path}/{index}")]
    return [] if before == after else [path or "/"]


def validate_heading_promotions(
    original: Dict[str, Any], restructured: Dict[str, Any], promotions: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """Allow only explicitly declared paragraph-to-heading changes.

    No text normalization is used here. Segment objects, punctuation, order,
    links, controls, and every undeclared field must remain exactly equal.
    Unedited templates are valid drafts, never completed stimuli.
    """
    from .session_capture import render_semantic_dom

    if not isinstance(original, dict) or not isinstance(restructured, dict):
        raise ValueError("Both semantic variants must be objects")
    render_semantic_dom(original)
    render_semantic_dom(restructured)
    if not isinstance(promotions, list):
        raise ValueError("allowed_heading_promotions must be an array")
    restored = deepcopy(restructured)
    seen = set()
    applied, pending = [], []
    for edit in promotions:
        if not isinstance(edit, dict) or set(edit) != {"path", "level"}:
            raise ValueError("Each heading promotion requires exactly path and level")
        path, level = edit["path"], edit["level"]
        if not isinstance(path, str):
            raise ValueError("Heading promotion path must be a string")
        if path in seen:
            raise ValueError(f"Duplicate heading promotion: {path}")
        seen.add(path)
        if not isinstance(level, int) or isinstance(level, bool) or not 1 <= level <= 6:
            raise ValueError("Heading levels must be integers from 1 to 6")
        before = resolve_pointer(original, path)
        after = resolve_pointer(restructured, path)
        if not isinstance(before, dict) or before.get("type") != "paragraph":
            raise ValueError(f"Promotion source must be a paragraph: {path}")
        if not isinstance(after, dict):
            raise ValueError(f"Promotion target must remain a block: {path}")
        if after.get("type") == "heading" and after.get("level") == level:
            block = resolve_pointer(restored, path)
            block["type"] = "paragraph"
            del block["level"]
            applied.append(dict(edit))
        elif after.get("type") == "paragraph":
            pending.append(dict(edit))
        else:
            raise ValueError(f"Only the declared heading level {level} is allowed at {path}")
    changes = _changed_paths(original, restored)
    if changes:
        raise ValueError("Unapproved content or structure changes at: " + ", ".join(changes[:8]))
    complete = bool(promotions) and not pending
    return {
        "method": "exact_semantic_tree_except_declared_heading_promotions",
        "content_and_other_fields_preserved": True,
        "applied_heading_promotions": applied,
        "pending_heading_promotions": pending,
        "all_planned_edits_applied": complete,
        "status": "ready_for_manual_review" if complete else (
            "partially_edited" if applied else "awaiting_manual_edit"
        ),
        "semantic_equivalence_verified": False,
        "manual_review_required": True,
    }
