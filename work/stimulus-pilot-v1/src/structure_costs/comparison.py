"""Paired analysis for original and restructured study stimuli.

The comparison is deliberately descriptive. It reports differences under the
same synthetic traversal policy and a conservative lexical screen; neither is
evidence of semantic equivalence or participant performance.
"""

import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Tuple

from .models import SimulationConfig
from .pair_preservation import validate_heading_promotions
from .pipeline import analyze_record


TOKEN_RE = re.compile(r"\b[\w'-]+\b")
CONTENT_NODE_KINDS = {
    "heading",
    "paragraph",
    "list_item",
    "table_cell",
    "code_block",
    "control",
}


def _validate_pair(pair: Dict[str, Any]) -> None:
    if not isinstance(pair, dict):
        raise ValueError("pair must be an object")
    missing = [key for key in ("pair_id", "target", "original", "restructured") if key not in pair]
    if missing:
        raise ValueError(f"pair is missing required field(s): {', '.join(missing)}")
    if not isinstance(pair["pair_id"], str) or not pair["pair_id"].strip():
        raise ValueError("pair_id must be a non-empty string")
    if not isinstance(pair.get("metadata", {}), dict):
        raise ValueError("pair metadata must be an object")
    target = pair["target"]
    if not isinstance(target, dict) or not isinstance(target.get("exact_text"), str):
        raise ValueError("target must contain string field exact_text")
    if not target["exact_text"].strip():
        raise ValueError("target exact_text cannot be empty")
    occurrence = target.get("occurrence", 1)
    if not isinstance(occurrence, int) or isinstance(occurrence, bool) or occurrence < 1:
        raise ValueError("target occurrence must be an integer of at least 1")
    for condition in ("original", "restructured"):
        variant = pair[condition]
        if not isinstance(variant, dict):
            raise ValueError(f"{condition} must be an object")
        if not isinstance(variant.get("response_markdown"), str):
            raise ValueError(f"{condition} must contain string field response_markdown")
        metadata = variant.get("metadata", {})
        if not isinstance(metadata, dict):
            raise ValueError(f"{condition} metadata must be an object")
    captured = ["response_semantic_dom" in pair[condition] for condition in ("original", "restructured")]
    if any(captured) and not all(captured):
        raise ValueError("Both conditions must use semantic captures, or both must use Markdown only")
    if all(captured):
        for condition in ("original", "restructured"):
            dom = pair[condition]["response_semantic_dom"]
            if not isinstance(dom, dict) or dom.get("version") != "chatgpt-session-semantic-dom-v1":
                raise ValueError(f"{condition} must contain a supported semantic capture")


def _analysis_record(pair: Dict[str, Any], condition: str) -> Dict[str, Any]:
    variant = pair[condition]
    variant_metadata = dict(variant.get("metadata", {}))
    variant_metadata.update({"pair_id": pair["pair_id"], "condition": condition})
    record = {
        "record_id": f"{pair['pair_id']}:{condition}",
        "prompt": pair.get("prompt"),
        "response_markdown": variant["response_markdown"],
        "target": pair["target"],
        "metadata": variant_metadata,
    }
    if "response_semantic_dom" in variant:
        record["response_semantic_dom"] = variant["response_semantic_dom"]
    return record


def _walk_nodes(node: Dict[str, Any]):
    yield node
    for child in node["children"]:
        yield from _walk_nodes(child)


def _content_text(document: Dict[str, Any]) -> str:
    return "\n".join(
        node["text"] for node in _walk_nodes(document) if node["kind"] in CONTENT_NODE_KINDS
    )


def _counter_entries(counter: Counter, limit: int = 20) -> List[Dict[str, Any]]:
    return [
        {"token": token, "count": count}
        for token, count in sorted(counter.items(), key=lambda item: (-item[1], item[0]))[:limit]
    ]


def _lexical_screen(original_document: Dict[str, Any], restructured_document: Dict[str, Any]) -> Dict[str, Any]:
    original_text = _content_text(original_document)
    restructured_text = _content_text(restructured_document)
    original_tokens = [token.casefold() for token in TOKEN_RE.findall(original_text)]
    restructured_tokens = [token.casefold() for token in TOKEN_RE.findall(restructured_text)]
    original = Counter(original_tokens)
    restructured = Counter(restructured_tokens)
    overlap = sum((original & restructured).values())
    original_count = sum(original.values())
    restructured_count = sum(restructured.values())
    union = sum((original | restructured).values())
    return {
        "method": "analyzed_content_tokens_v2",
        "original_token_count": original_count,
        "restructured_token_count": restructured_count,
        "token_recall_from_original": round(overlap / original_count, 4)
        if original_count
        else None,
        "token_precision_against_original": round(overlap / restructured_count, 4)
        if restructured_count
        else None,
        "token_jaccard": round(overlap / union, 4) if union else 1.0,
        "exact_token_multiset_match": original == restructured,
        "exact_token_sequence_match": original_tokens == restructured_tokens,
        "exact_content_text_match": original_text == restructured_text,
        "possible_omissions": _counter_entries(original - restructured),
        "possible_additions": _counter_entries(restructured - original),
        "semantic_equivalence_verified": False,
        "manual_review_required": True,
        "disclaimer": (
            "Tokens and text are taken from the same analysis trees used for metrics. "
            "Lexical checks alone cannot establish meaning; semantic pairs additionally "
            "require exact preservation outside declared heading promotions."
        ),
    }


def _value_at(value: Dict[str, Any], path: Tuple[str, ...]) -> Any:
    current: Any = value
    for key in path:
        current = current[key]
    return current


def _deltas(
    original: Dict[str, Any],
    restructured: Dict[str, Any],
    fields: Iterable[Tuple[str, Tuple[str, ...]]],
) -> Dict[str, Any]:
    return {
        name: round(_value_at(restructured, path) - _value_at(original, path), 3)
        for name, path in fields
    }


WHOLE_RESPONSE_FIELDS = (
    ("total_source_words", ("metrics", "total_source_words")),
    ("simulated_spoken_words", ("metrics", "simulated_spoken_words")),
    ("estimated_listening_seconds", ("metrics", "estimated_listening_seconds")),
    ("structural_announcement_events", ("metrics", "structural_announcement_events")),
    ("speech_events", ("metrics", "speech_events")),
    ("max_list_depth", ("metrics", "max_list_depth")),
)

TARGET_FIELDS = (
    (
        "spoken_words_before_target",
        ("target_metrics", "linear_distance", "spoken_words_before_target"),
    ),
    (
        "estimated_seconds_before_target",
        ("target_metrics", "linear_distance", "estimated_seconds_before_target"),
    ),
    (
        "speech_events_before_target",
        ("target_metrics", "linear_distance", "speech_events_before_target"),
    ),
    (
        "structural_announcements_before_target",
        ("target_metrics", "linear_distance", "structural_announcements_before_target"),
    ),
    (
        "sequential_next_unit_actions",
        ("target_metrics", "navigation_distance", "sequential_next_unit_actions"),
    ),
    (
        "best_of_modeled_strategies",
        ("target_metrics", "navigation_distance", "best_of_modeled_strategies"),
    ),
)


def analyze_pair(
    pair: Dict[str, Any], config: SimulationConfig = SimulationConfig()
) -> Dict[str, Any]:
    """Analyze two target-bearing variants under one simulator configuration."""

    _validate_pair(pair)
    semantic_screen = None
    if "response_semantic_dom" in pair["original"]:
        semantic_screen = validate_heading_promotions(
            pair["original"]["response_semantic_dom"],
            pair["restructured"]["response_semantic_dom"],
            pair.get("metadata", {}).get("allowed_heading_promotions", []),
        )
    original = analyze_record(_analysis_record(pair, "original"), config)
    restructured = analyze_record(_analysis_record(pair, "restructured"), config)
    return {
        "schema_version": "0.2.0",
        "pair_id": pair["pair_id"],
        "prompt": pair.get("prompt"),
        "target": pair["target"],
        "metadata": pair.get("metadata", {}),
        "original": original,
        "restructured": restructured,
        "comparison": {
            "direction": "restructured_minus_original",
            "whole_response_deltas": _deltas(
                original, restructured, WHOLE_RESPONSE_FIELDS
            ),
            "target_deltas": _deltas(original, restructured, TARGET_FIELDS),
            "content_preservation_screen": _lexical_screen(
                original["document"], restructured["document"],
            ),
            "semantic_edit_screen": semantic_screen,
            "structure_source": original["source"]["structure_source"],
            "disclaimer": (
                "Deltas compare synthetic traversal estimates under one declared policy; "
                "they are not observed time, effort, keystrokes, or accessibility effects."
            ),
        },
    }
