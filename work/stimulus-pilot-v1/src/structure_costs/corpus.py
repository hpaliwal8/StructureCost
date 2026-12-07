"""Corpus integration, provenance validation, and aggregate audit reporting."""

import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import datetime
from statistics import mean, median
from typing import Any, DefaultDict, Dict, Iterable, List, Optional, Sequence, Tuple

from .audit import scan_markdown
from .models import Diagnostic, SimulationConfig
from .parser import CONTROL_ROLES
from .pipeline import analyze_record
from .review import semantic_blocks, validate_human_review


CORPUS_SCHEMA_VERSION = "0.1.0"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
TOP_LEVEL_FIELDS = {
    "record_id",
    "prompt",
    "response_markdown",
    "response_semantic_dom",
    "human_review",
    "target",
    "metadata",
}
REQUIRED_METADATA_FIELDS = (
    "corpus_version",
    "source",
    "model_label",
    "collected_at",
    "prompt_category",
    "conversation_context",
    "response_selection",
    "capture_method",
    "contains_personal_data",
)
SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}


def response_sha256(response_markdown: str) -> str:
    return hashlib.sha256(response_markdown.encode("utf-8")).hexdigest()


def canonical_json_sha256(value: Any) -> str:
    canonical = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _diagnostic(code: str, severity: str, message: str) -> Diagnostic:
    return Diagnostic(code=code, severity=severity, message=message)


def _nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def validate_corpus_record(record: Dict[str, Any]) -> List[Diagnostic]:
    """Validate the stricter corpus profile without third-party dependencies."""

    diagnostics: List[Diagnostic] = []
    unexpected = sorted(set(record) - TOP_LEVEL_FIELDS)
    if unexpected:
        diagnostics.append(
            _diagnostic(
                "unexpected_top_level_fields",
                "error",
                f"Unexpected top-level field(s): {', '.join(unexpected)}.",
            )
        )

    if not _nonempty_string(record.get("record_id")):
        diagnostics.append(
            _diagnostic("invalid_record_id", "error", "record_id must be a non-empty string.")
        )
    if not _nonempty_string(record.get("prompt")):
        diagnostics.append(
            _diagnostic("invalid_prompt", "error", "prompt must be a non-empty string.")
        )
    if not _nonempty_string(record.get("response_markdown")):
        diagnostics.append(
            _diagnostic(
                "invalid_response_markdown",
                "error",
                "response_markdown must be a non-empty string.",
            )
        )

    target = record.get("target")
    if target is not None:
        if not isinstance(target, dict) or not _nonempty_string(target.get("exact_text")):
            diagnostics.append(
                _diagnostic(
                    "invalid_target", "error", "target must contain non-empty exact_text."
                )
            )
        else:
            occurrence = target.get("occurrence", 1)
            if (
                not isinstance(occurrence, int)
                or isinstance(occurrence, bool)
                or occurrence < 1
            ):
                diagnostics.append(
                    _diagnostic(
                        "invalid_target_occurrence",
                        "error",
                        "target occurrence must be an integer of at least 1.",
                    )
                )

    metadata = record.get("metadata")
    if not isinstance(metadata, dict):
        diagnostics.append(
            _diagnostic("invalid_metadata", "error", "metadata must be an object.")
        )
        return diagnostics

    missing_metadata = [key for key in REQUIRED_METADATA_FIELDS if key not in metadata]
    if missing_metadata:
        diagnostics.append(
            _diagnostic(
                "missing_provenance",
                "error",
                f"Missing metadata field(s): {', '.join(missing_metadata)}.",
            )
        )

    string_fields = [
        field
        for field in REQUIRED_METADATA_FIELDS
        if field not in {"collected_at", "contains_personal_data"}
    ]
    invalid_strings = [
        field
        for field in string_fields
        if field in metadata and not _nonempty_string(metadata[field])
    ]
    if invalid_strings:
        diagnostics.append(
            _diagnostic(
                "invalid_provenance_values",
                "error",
                f"Metadata field(s) must be non-empty strings: {', '.join(invalid_strings)}.",
            )
        )

    if "collected_at" in metadata and not _valid_timestamp(metadata["collected_at"]):
        diagnostics.append(
            _diagnostic(
                "invalid_collected_at",
                "error",
                "collected_at must be an ISO 8601 timestamp with a timezone offset.",
            )
        )
    if "contains_personal_data" in metadata:
        personal_data = metadata["contains_personal_data"]
        if not isinstance(personal_data, bool):
            diagnostics.append(
                _diagnostic(
                    "invalid_personal_data_flag",
                    "error",
                    "contains_personal_data must be a boolean.",
                )
            )
        elif personal_data:
            diagnostics.append(
                _diagnostic(
                    "personal_data_flagged",
                    "error",
                    "The record is flagged as containing personal data and cannot "
                    "enter the corpus.",
                )
            )

    human_review = record.get("human_review")
    if human_review is not None:
        review_errors = validate_human_review(human_review)
        if review_errors:
            diagnostics.append(
                _diagnostic(
                    "invalid_human_review",
                    "error",
                    "; ".join(review_errors) + ".",
                )
            )
        else:
            review_status = human_review["status"]
            if review_status == "pending":
                diagnostics.append(
                    _diagnostic(
                        "pending_human_review",
                        "warning",
                        "Complete the local human_review fields before approving this response.",
                    )
                )
            elif review_status == "needs_changes":
                diagnostics.append(
                    _diagnostic(
                        "human_review_needs_changes",
                        "warning",
                        "The human reviewer marked this response as needing changes.",
                    )
                )
            elif review_status == "excluded":
                diagnostics.append(
                    _diagnostic(
                        "human_review_excluded",
                        "error",
                        "The human reviewer excluded this response from the corpus.",
                    )
                )
    else:
        personal_data_review = metadata.get("personal_data_review")
        if metadata.get("capture_method") == "chatgpt_session_semantic_dom_v1":
            diagnostics.append(
                _diagnostic(
                    "missing_human_review",
                    "error",
                    "Session-capture records must contain an editable human_review object.",
                )
            )
        elif personal_data_review is not None:
            if personal_data_review not in {"pending", "complete"}:
                diagnostics.append(
                    _diagnostic(
                        "invalid_personal_data_review",
                        "error",
                        "personal_data_review must be pending or complete.",
                    )
                )
            elif personal_data_review == "pending":
                diagnostics.append(
                    _diagnostic(
                        "pending_personal_data_review",
                        "warning",
                        "Review the prompt and response for personal data before freezing the corpus.",
                    )
                )

    declared_hash = metadata.get("response_sha256")
    if declared_hash is None:
        diagnostics.append(
            _diagnostic(
                "missing_declared_hash",
                "warning",
                "Add response_sha256 before freezing this corpus version.",
            )
        )
    elif (
        not isinstance(declared_hash, str) or SHA256_RE.fullmatch(declared_hash) is None
    ):
        diagnostics.append(
            _diagnostic(
                "invalid_declared_hash",
                "error",
                "response_sha256 must contain 64 lowercase hexadecimal characters.",
            )
        )

    if metadata.get("capture_method") == "chatgpt_session_semantic_dom_v1":
        semantic_dom = record.get("response_semantic_dom")
        declared_semantic_hash = metadata.get("response_semantic_dom_sha256")
        expected_session_condition = {
            "model_label": "GPT-6",
            "reasoning_effort": "Medium",
            "generation_mode": "standard",
            "surface": "Chat",
            "chat_mode": "temporary_chat",
            "personalization": "unpersonalized",
        }
        mismatches = [
            f"{field}={metadata.get(field)!r} (expected {expected!r})"
            for field, expected in expected_session_condition.items()
            if metadata.get(field) != expected
        ]
        if mismatches:
            diagnostics.append(
                _diagnostic(
                    "invalid_session_condition",
                    "error",
                    "Session collection condition mismatch: " + "; ".join(mismatches) + ".",
                )
            )
        if not isinstance(semantic_dom, dict):
            diagnostics.append(
                _diagnostic(
                    "missing_response_semantic_dom",
                    "error",
                    "Session captures must preserve response_semantic_dom.",
                )
            )
        if (
            not isinstance(declared_semantic_hash, str)
            or SHA256_RE.fullmatch(declared_semantic_hash) is None
        ):
            diagnostics.append(
                _diagnostic(
                    "invalid_semantic_dom_hash",
                    "error",
                    "response_semantic_dom_sha256 must contain 64 lowercase hexadecimal characters.",
                )
            )
        elif (
            isinstance(semantic_dom, dict)
            and canonical_json_sha256(semantic_dom) != declared_semantic_hash
        ):
            diagnostics.append(
                _diagnostic(
                    "semantic_dom_hash_mismatch",
                    "error",
                    "Declared response_semantic_dom_sha256 does not match the preserved capture.",
                )
            )
        if isinstance(semantic_dom, dict):
            unsupported_control_roles = sorted(
                {
                    str(block.get("role", "")).casefold()
                    for block in semantic_blocks(semantic_dom.get("blocks"))
                    if block.get("type") == "control"
                    and str(block.get("role", "")).casefold() not in CONTROL_ROLES
                }
            )
            if unsupported_control_roles:
                diagnostics.append(
                    _diagnostic(
                        "unsupported_interactive_control_role",
                        "warning",
                        "The Markdown simulator does not model control role(s): "
                        + ", ".join(unsupported_control_roles)
                        + ".",
                    )
                )
    return diagnostics


def _status(diagnostics: Sequence[Diagnostic]) -> str:
    severities = {diagnostic.severity for diagnostic in diagnostics}
    if "error" in severities:
        return "error"
    if "warning" in severities:
        return "review_required"
    return "pass"


def _sorted_diagnostics(diagnostics: Iterable[Diagnostic]) -> List[Diagnostic]:
    return sorted(
        diagnostics,
        key=lambda item: (
            SEVERITY_ORDER.get(item.severity, 99),
            item.line_start if item.line_start is not None else 0,
            item.code,
        ),
    )


def _capture_structure_diagnostics(
    record: Dict[str, Any], analysis: Dict[str, Any]
) -> List[Diagnostic]:
    """Check captured controls and separators against the derived parse.

    This is a focused preservation check, not a claim of full DOM equivalence.
    Compare ordered control identities and states, not only aggregate counts.
    """
    semantic_dom = record.get("response_semantic_dom")
    if not isinstance(semantic_dom, dict):
        return []
    blocks = list(semantic_blocks(semantic_dom.get("blocks")))

    def nodes(node):
        yield node
        for child in node.get("children", []):
            yield from nodes(child)

    def text(value):
        return re.sub(r"\s+", " ", str(value)).strip() if value is not None else ""

    def signature(value):
        return (
            text(value.get("role")).casefold(),
            *(text(value.get(key)) for key in ("name", "value", "value_min", "value_max")),
            value.get("disabled", False),
            value.get("checked"),
        )

    parsed = list(nodes(analysis["document"]))
    captured_controls = [
        signature(block) for block in blocks
        if block.get("type") == "control" and block.get("role") in CONTROL_ROLES
    ]
    parsed_controls = [
        signature(node["attributes"]) for node in parsed if node["kind"] == "control"
    ]
    diagnostics = []
    if captured_controls != parsed_controls:
        diagnostics.append(_diagnostic(
            "captured_control_mismatch", "warning",
            "Captured and parsed controls differ in order, labels, or state "
            f"({len(captured_controls)} captured; {len(parsed_controls)} parsed).",
        ))
    captured_breaks = sum(block.get("type") == "thematic_break" for block in blocks)
    parsed_breaks = sum(node["kind"] == "thematic_break" for node in parsed)
    if captured_breaks != parsed_breaks:
        diagnostics.append(_diagnostic(
            "captured_thematic_break_mismatch", "warning",
            f"Captured and parsed separator counts differ ({captured_breaks} captured; "
            f"{parsed_breaks} parsed).",
        ))
    return diagnostics


def _metric_distribution(values: Sequence[float]) -> Dict[str, Any]:
    if not values:
        return {"count": 0, "minimum": None, "median": None, "mean": None, "maximum": None}
    return {
        "count": len(values),
        "minimum": min(values),
        "median": round(median(values), 3),
        "mean": round(mean(values), 3),
        "maximum": max(values),
    }


def _summary(
    records: Sequence[Dict[str, Any]],
    analyses: Sequence[Dict[str, Any]],
    audits: Sequence[Dict[str, Any]],
    duplicate_groups: Sequence[Dict[str, Any]],
    config: SimulationConfig,
) -> Dict[str, Any]:
    status_counts = Counter(audit["automated_status"] for audit in audits)
    diagnostic_counts = Counter(
        diagnostic["code"] for audit in audits for diagnostic in audit["diagnostics"]
    )
    element_totals: Counter = Counter()
    element_presence: Counter = Counter()
    inline_totals: Counter = Counter()
    inline_presence: Counter = Counter()
    metric_values: DefaultDict[str, List[float]] = defaultdict(list)

    for analysis in analyses:
        metrics = analysis["metrics"]
        elements = metrics["element_counts"]
        inline = metrics["inline_element_counts"]
        element_totals.update(elements)
        element_presence.update(elements.keys())
        inline_totals.update(inline)
        inline_presence.update(inline.keys())
        for metric in (
            "total_source_words",
            "simulated_spoken_words",
            "estimated_listening_seconds",
            "structural_announcement_events",
            "speech_events",
            "max_list_depth",
        ):
            metric_values[metric].append(metrics[metric])

    versions = sorted(
        {
            record.get("metadata", {}).get("corpus_version")
            for record in records
            if isinstance(record.get("metadata"), dict)
            and _nonempty_string(record["metadata"].get("corpus_version"))
        }
    )
    categories = Counter(
        record.get("metadata", {}).get("prompt_category")
        for record in records
        if isinstance(record.get("metadata"), dict)
        and _nonempty_string(record["metadata"].get("prompt_category"))
    )
    return {
        "schema_version": CORPUS_SCHEMA_VERSION,
        "corpus_versions": versions,
        "records_total": len(records),
        "records_analyzed": len(analyses),
        "records_with_targets": sum(isinstance(record.get("target"), dict) for record in records),
        "unique_response_hashes": len(
            {
                audit["computed_response_sha256"]
                for audit in audits
                if audit["computed_response_sha256"] is not None
            }
        ),
        "status_counts": dict(sorted(status_counts.items())),
        "diagnostic_counts": dict(sorted(diagnostic_counts.items())),
        "prompt_category_counts": dict(sorted(categories.items())),
        "duplicate_response_groups": list(duplicate_groups),
        "element_totals": dict(sorted(element_totals.items())),
        "element_presence_counts": dict(sorted(element_presence.items())),
        "inline_element_totals": dict(sorted(inline_totals.items())),
        "inline_element_presence_counts": dict(sorted(inline_presence.items())),
        "metric_distributions": {
            metric: _metric_distribution(values)
            for metric, values in sorted(metric_values.items())
        },
        "manual_review_queue": [
            {"record_id": audit["record_id"], "source_line": audit["source_line"]}
            for audit in audits
            if audit["automated_status"] != "pass"
        ],
        "simulator_config": config.to_dict(),
        "disclaimer": (
            "Corpus diagnostics assess provenance and parser coverage. They do not validate "
            "the synthetic traversal against NVDA or predict participant performance."
        ),
    }


def integrate_corpus(
    records: Sequence[Dict[str, Any]],
    config: SimulationConfig = SimulationConfig(),
    source_lines: Optional[Sequence[int]] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Dict[str, Any]]:
    """Validate, audit, and analyze an in-memory sequence of corpus records."""

    if source_lines is None:
        source_lines = list(range(1, len(records) + 1))
    if len(source_lines) != len(records):
        raise ValueError("source_lines must contain one entry for every corpus record")
    if any(
        not isinstance(line, int) or isinstance(line, bool) or line < 1
        for line in source_lines
    ):
        raise ValueError("source_lines entries must be positive integers")
    indexed_records = list(zip(source_lines, records))

    record_ids = Counter(
        record.get("record_id")
        for record in records
        if isinstance(record, dict) and _nonempty_string(record.get("record_id"))
    )
    hash_rows: DefaultDict[str, List[Tuple[int, str]]] = defaultdict(list)
    versions = set()
    for source_line, record in indexed_records:
        if not isinstance(record, dict):
            continue
        response = record.get("response_markdown")
        if _nonempty_string(response):
            hash_rows[response_sha256(response)].append(
                (source_line, str(record.get("record_id", "")))
            )
        metadata = record.get("metadata")
        if isinstance(metadata, dict) and _nonempty_string(metadata.get("corpus_version")):
            versions.add(metadata["corpus_version"])

    duplicate_groups = [
        {
            "response_sha256": digest,
            "records": [
                {"source_line": source_line, "record_id": record_id}
                for source_line, record_id in rows
            ],
        }
        for digest, rows in sorted(hash_rows.items())
        if len(rows) > 1
    ]
    duplicate_hashes = {group["response_sha256"] for group in duplicate_groups}

    analyses: List[Dict[str, Any]] = []
    audits: List[Dict[str, Any]] = []
    for source_line, record in indexed_records:
        if not isinstance(record, dict):
            record = {}
        diagnostics = validate_corpus_record(record)
        response = record.get("response_markdown")
        computed_hash: Optional[str] = None
        if isinstance(response, str):
            computed_hash = response_sha256(response)
            diagnostics.extend(scan_markdown(response))

        record_id = record.get("record_id")
        if _nonempty_string(record_id) and record_ids[record_id] > 1:
            diagnostics.append(
                _diagnostic(
                    "duplicate_record_id",
                    "error",
                    f"record_id {record_id!r} occurs {record_ids[record_id]} times.",
                )
            )
        if computed_hash in duplicate_hashes:
            diagnostics.append(
                _diagnostic(
                    "duplicate_response",
                    "warning",
                    "The exact response text occurs in more than one corpus row.",
                )
            )
        if len(versions) > 1:
            diagnostics.append(
                _diagnostic(
                    "mixed_corpus_versions",
                    "error",
                    "One integration run must contain exactly one corpus_version.",
                )
            )

        metadata = record.get("metadata")
        declared_hash = metadata.get("response_sha256") if isinstance(metadata, dict) else None
        if (
            computed_hash is not None
            and isinstance(declared_hash, str)
            and SHA256_RE.fullmatch(declared_hash)
            and declared_hash != computed_hash
        ):
            diagnostics.append(
                _diagnostic(
                    "response_hash_mismatch",
                    "error",
                    "Declared response_sha256 does not match the captured response text.",
                )
            )

        diagnostics = _sorted_diagnostics(diagnostics)
        analysis: Optional[Dict[str, Any]] = None
        if _status(diagnostics) != "error":
            try:
                analysis = analyze_record(record, config)
            except (KeyError, TypeError, ValueError) as error:
                diagnostics.append(
                    _diagnostic("analysis_failed", "error", f"Analysis failed: {error}")
                )
                diagnostics = _sorted_diagnostics(diagnostics)
        if analysis is not None:
            diagnostics.extend(_capture_structure_diagnostics(record, analysis))
            diagnostics = _sorted_diagnostics(diagnostics)
            analyses.append(analysis)

        status = _status(diagnostics)
        audits.append(
            {
                "schema_version": CORPUS_SCHEMA_VERSION,
                "source_line": source_line,
                "record_id": record_id if isinstance(record_id, str) else None,
                "corpus_version": metadata.get("corpus_version")
                if isinstance(metadata, dict)
                else None,
                "computed_response_sha256": computed_hash,
                "declared_hash_matches": (
                    declared_hash == computed_hash
                    if isinstance(declared_hash, str) and computed_hash is not None
                    else None
                ),
                "automated_status": status,
                "analysis_generated": analysis is not None,
                "review_priority": {
                    "error": "high",
                    "review_required": "medium",
                    "pass": "routine",
                }[status],
                "diagnostics": [diagnostic.to_dict() for diagnostic in diagnostics],
                "manual_review": {
                    **(
                        record["human_review"]
                        if isinstance(record.get("human_review"), dict)
                        else {
                            "status": "pending",
                            "reviewer": None,
                            "reviewed_at": None,
                            "personal_data": "pending",
                            "capture_accuracy": "pending",
                            "interactive_elements": "pending",
                            "notes": None,
                        }
                    )
                },
            }
        )

    return analyses, audits, _summary(records, analyses, audits, duplicate_groups, config)
