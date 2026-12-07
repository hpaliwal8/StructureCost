import re
from collections import Counter
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .models import Node, SimulationConfig, SpeechEvent
from .simulator import walk_nodes, word_count


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().casefold()


def find_target_node(document: Node, exact_text: str, occurrence: int = 1) -> Node:
    if occurrence < 1:
        raise ValueError("target occurrence must be at least 1")
    needle = _normalise(exact_text)
    if not needle:
        raise ValueError("target exact_text cannot be empty")
    candidates = [
        node
        for node in walk_nodes(document)
        if node.kind in {"heading", "paragraph", "list_item", "table_cell", "code_block", "control"}
        and needle in _normalise(node.text)
    ]
    if len(candidates) < occurrence:
        raise ValueError(
            f"target text was requested at occurrence {occurrence}, but only {len(candidates)} matching node(s) were found"
        )
    return candidates[occurrence - 1]


def _seconds(events: Iterable[SpeechEvent], config: SimulationConfig) -> float:
    event_list = list(events)
    speech_seconds = sum(word_count(event.spoken_text) for event in event_list) / config.words_per_minute * 60
    pause_seconds = max(0, len(event_list) - 1) * config.pause_after_event_ms / 1000
    return round(speech_seconds + pause_seconds, 3)


def structural_metrics(document: Node) -> Dict[str, Any]:
    nodes = list(walk_nodes(document))
    counts = Counter(node.kind for node in nodes if node.kind != "document")
    lists = [node for node in nodes if node.kind == "list"]
    inline_counts = Counter(
        element.kind for node in nodes for element in node.inline_elements
    )
    return {
        "element_counts": dict(sorted(counts.items())),
        "inline_element_counts": dict(sorted(inline_counts.items())),
        "max_list_depth": max((node.depth for node in lists), default=0),
        "total_source_words": sum(
            word_count(node.text)
            for node in nodes
            if node.kind in {"heading", "paragraph", "list_item", "table_cell", "code_block", "control"}
        ),
    }


def _content_events(events: List[SpeechEvent]) -> List[SpeechEvent]:
    return [event for event in events if not event.is_structural_announcement]


def _heading_navigation_actions(
    events: List[SpeechEvent], target_event: SpeechEvent
) -> Dict[str, int]:
    contents = _content_events(events)
    target_content_index = next(i for i, event in enumerate(contents) if event.index == target_event.index)
    headings_before = [
        (i, event)
        for i, event in enumerate(contents[: target_content_index + 1])
        if event.node_kind == "heading"
    ]
    if not headings_before:
        return {
            "next_heading_actions": 0,
            "next_content_unit_actions": target_content_index,
            "total_actions": target_content_index,
        }
    heading_content_index, _ = headings_before[-1]
    return {
        "next_heading_actions": len(headings_before),
        "next_content_unit_actions": target_content_index - heading_content_index,
        "total_actions": len(headings_before) + target_content_index - heading_content_index,
    }


def compute_metrics(
    document: Node,
    events: List[SpeechEvent],
    config: SimulationConfig,
    target: Optional[Dict[str, Any]] = None,
) -> Tuple[Dict[str, Any], Optional[Dict[str, Any]]]:
    structure = structural_metrics(document)
    structure.update(
        {
            "simulated_spoken_words": sum(word_count(event.spoken_text) for event in events),
            "estimated_listening_seconds": _seconds(events, config),
            "structural_announcement_events": sum(
                event.is_structural_announcement for event in events
            ),
            "announced_inline_cues": sum(
                1
                for node in walk_nodes(document)
                for element in node.inline_elements
                if (element.kind == "link" and config.announce_links)
                or (element.kind == "bold_label" and config.announce_bold_labels)
            ),
            "speech_events": len(events),
        }
    )
    if target is None:
        return structure, None

    node = find_target_node(
        document,
        exact_text=target["exact_text"],
        occurrence=int(target.get("occurrence", 1)),
    )
    needle = _normalise(target["exact_text"])
    matching_events = [
        event
        for event in events
        if event.node_id == node.id
        and not event.is_structural_announcement
        and needle in _normalise(event.source_text)
    ]
    if not matching_events:
        raise ValueError(f"target node {node.id} produced no content speech event")
    target_event = matching_events[0]
    before = events[: target_event.index]
    contents = _content_events(events)
    content_index = next(i for i, event in enumerate(contents) if event.index == target_event.index)
    heading_strategy = _heading_navigation_actions(events, target_event)
    spoken_target_position = _normalise(target_event.spoken_text).find(needle)
    spoken_prefix = (
        _normalise(target_event.spoken_text)[:spoken_target_position]
        if spoken_target_position >= 0
        else ""
    )
    words_in_prior_events = sum(word_count(event.spoken_text) for event in before)
    words_within_target_event = word_count(spoken_prefix)
    seconds_before_target = (
        (words_in_prior_events + words_within_target_event)
        / config.words_per_minute
        * 60
        + len(before) * config.pause_after_event_ms / 1000
    )
    target_metrics = {
        "target_id": target.get("target_id"),
        "exact_text": target["exact_text"],
        "matched_node_id": node.id,
        "matched_node_kind": node.kind,
        "matched_source": None if node.source is None else {
            "start_line": node.source.start_line,
            "end_line": node.source.end_line,
        },
        "linear_distance": {
            "spoken_words_before_target": words_in_prior_events + words_within_target_event,
            "spoken_words_within_target_event_before_target": words_within_target_event,
            "estimated_seconds_before_target": round(seconds_before_target, 3),
            "speech_events_before_target": len(before),
            "structural_announcements_before_target": sum(
                event.is_structural_announcement for event in before
            ),
        },
        "navigation_distance": {
            "sequential_next_unit_actions": content_index,
            "heading_then_sequential": heading_strategy,
            "best_of_modeled_strategies": min(content_index, heading_strategy["total_actions"]),
        },
    }
    return structure, target_metrics
