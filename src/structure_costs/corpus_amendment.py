"""Build a separately versioned corpus amendment from immutable capture batches."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from .corpus import validate_corpus_record
from .session_capture import (
    SessionCaptureError,
    canonical_json_sha256,
    load_json,
    load_prompt_bank,
    make_corpus_record,
    validate_settings,
)


AMENDMENT_VERSION = "corpus-amendment-v1"
DEFAULT_AMENDMENT_ID = "main-v1-amendment-1"
DEFAULT_BASE_VERSION = "corpus-main-v1"
DEFAULT_NEW_VERSION = "corpus-main-v1-amendment-1"
DEFAULT_SUPPLEMENTAL_IDS = (
    "home-procedure-01",
    "home-comparison-01",
)


def _load_jsonl(path: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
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
                rows.append(row)
    except OSError as error:
        raise SessionCaptureError(str(error)) from error
    if not rows:
        raise SessionCaptureError(f"{path}: no records found")
    return rows


def _capture_map(paths: Iterable[Path], label: str) -> Dict[str, Dict[str, Any]]:
    captures: Dict[str, Dict[str, Any]] = {}
    for path in sorted(paths):
        capture = load_json(path)
        prompt_id = capture.get("prompt_id")
        if not isinstance(prompt_id, str) or not prompt_id:
            raise SessionCaptureError(f"{path}: capture has no valid prompt_id")
        if prompt_id in captures:
            raise SessionCaptureError(f"{label}: duplicate capture prompt_id {prompt_id}")
        captures[prompt_id] = capture
    if not captures:
        raise SessionCaptureError(f"{label}: no capture files found")
    return captures


def _record_ids(records: Sequence[Dict[str, Any]], label: str) -> List[str]:
    values: List[str] = []
    for index, record in enumerate(records, start=1):
        record_id = record.get("record_id")
        if not isinstance(record_id, str) or not record_id:
            raise SessionCaptureError(f"{label}:{index}: record_id must be a non-empty string")
        values.append(record_id)
    duplicates = sorted({value for value in values if values.count(value) > 1})
    if duplicates:
        raise SessionCaptureError(
            f"{label}: duplicate record_id(s): {', '.join(duplicates)}"
        )
    return values


def build_amended_records(
    prompts: Sequence[Dict[str, Any]],
    base_captures: Dict[str, Dict[str, Any]],
    supplemental_captures: Dict[str, Dict[str, Any]],
    base_records: Sequence[Dict[str, Any]],
    settings: Dict[str, Any],
    *,
    amendment_id: str = DEFAULT_AMENDMENT_ID,
    base_version: str = DEFAULT_BASE_VERSION,
    new_version: str = DEFAULT_NEW_VERSION,
    expected_supplemental_ids: Sequence[str] = DEFAULT_SUPPLEMENTAL_IDS,
) -> List[Dict[str, Any]]:
    errors = validate_settings(settings, require_frozen=True)
    if settings.get("corpus_version") != base_version:
        errors.append(
            f"base settings corpus_version must be {base_version}, "
            f"found {settings.get('corpus_version')!r}"
        )
    if not amendment_id.strip():
        errors.append("amendment_id must be a non-empty string")
    if not new_version.strip() or new_version == base_version:
        errors.append("new_version must be non-empty and differ from the base version")
    if errors:
        raise SessionCaptureError("; ".join(errors))

    prompt_ids = [row["prompt_id"] for row in prompts]
    if len(prompt_ids) != len(set(prompt_ids)):
        raise SessionCaptureError("prompt bank contains duplicate prompt_id values")
    prompt_by_id = {row["prompt_id"]: row for row in prompts}

    base_ids = set(base_captures)
    supplemental_ids = set(supplemental_captures)
    expected_supplemental = set(expected_supplemental_ids)
    if base_ids & supplemental_ids:
        overlap = ", ".join(sorted(base_ids & supplemental_ids))
        raise SessionCaptureError(f"capture batches overlap: {overlap}")
    if supplemental_ids != expected_supplemental:
        raise SessionCaptureError(
            "supplemental capture IDs do not match the approved amendment: "
            f"expected {sorted(expected_supplemental)}, found {sorted(supplemental_ids)}"
        )
    combined_ids = base_ids | supplemental_ids
    if combined_ids != set(prompt_ids):
        missing = sorted(set(prompt_ids) - combined_ids)
        unknown = sorted(combined_ids - set(prompt_ids))
        raise SessionCaptureError(
            f"capture coverage mismatch; missing={missing}, unknown={unknown}"
        )

    base_record_ids = set(_record_ids(base_records, "base corpus"))
    if base_record_ids != base_ids:
        raise SessionCaptureError(
            "base corpus IDs do not match the immutable base capture set"
        )
    versions = {
        record.get("metadata", {}).get("corpus_version")
        for record in base_records
        if isinstance(record.get("metadata"), dict)
    }
    if versions != {base_version}:
        raise SessionCaptureError(
            f"base corpus must contain only {base_version}; found {sorted(map(str, versions))}"
        )

    records: List[Dict[str, Any]] = []
    for prompt_id in prompt_ids:
        batch = (
            "main-v1-supplemental-2026-11-04"
            if prompt_id in supplemental_captures
            else "main-v1"
        )
        capture = (
            supplemental_captures[prompt_id]
            if prompt_id in supplemental_captures
            else base_captures[prompt_id]
        )
        record = make_corpus_record(prompt_by_id[prompt_id], capture, settings)
        record["metadata"]["corpus_version"] = new_version
        record["metadata"]["release_amendment_id"] = amendment_id
        record["metadata"]["release_base_corpus_version"] = base_version
        record["metadata"]["source_capture_batch"] = batch
        blocking = [
            diagnostic
            for diagnostic in validate_corpus_record(record)
            if diagnostic.severity == "error"
        ]
        if blocking:
            messages = "; ".join(diagnostic.message for diagnostic in blocking)
            raise SessionCaptureError(f"{prompt_id}: amended record is invalid: {messages}")
        records.append(record)
    return records


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _content_sha256(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _valid_timestamp(value: str) -> bool:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


def _capture_manifest_entries(
    base_dir: Path,
    supplemental_dir: Path,
    records: Sequence[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    entries: List[Dict[str, Any]] = []
    for record in records:
        prompt_id = record["record_id"]
        batch = record["metadata"]["source_capture_batch"]
        directory = supplemental_dir if batch != "main-v1" else base_dir
        path = directory / f"{prompt_id}.json"
        entries.append(
            {
                "prompt_id": prompt_id,
                "source_capture_batch": batch,
                "path": str(path),
                "file_sha256": _file_sha256(path),
                "response_semantic_dom_sha256": record["metadata"][
                    "response_semantic_dom_sha256"
                ],
                "collected_at": record["metadata"]["collected_at"],
                "human_review_status": record["human_review"]["status"],
            }
        )
    return entries


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="structure-costs-amend-corpus",
        description=(
            "Build a new corpus release from the immutable main capture set and "
            "an explicitly approved supplemental capture set."
        ),
    )
    parser.add_argument("--prompt-bank", type=Path, default=Path("data/prompt-bank-main-v1.jsonl"))
    parser.add_argument("--settings", type=Path, default=Path("data/session-collection-settings-main-v1.json"))
    parser.add_argument("--base-corpus", type=Path, default=Path("data/raw/corpus-main-v1.jsonl"))
    parser.add_argument("--base-capture-dir", type=Path, default=Path("data/raw/session-captures/main-v1"))
    parser.add_argument(
        "--supplemental-capture-dir",
        type=Path,
        default=Path("data/raw/session-captures/main-v1-supplemental-2026-11-04"),
    )
    parser.add_argument("--deviation-log", type=Path, default=Path("data/raw/collection-deviations-main-v1.jsonl"))
    parser.add_argument(
        "--supplemental-record",
        type=Path,
        default=Path("data/main-v1-supplemental-retry-2026-11-04.md"),
    )
    parser.add_argument("--output", type=Path, default=Path("data/raw/corpus-main-v1-amendment-1.jsonl"))
    parser.add_argument("--manifest", type=Path, default=Path("data/main-v1-amendment-1.json"))
    parser.add_argument("--amendment-id", default=DEFAULT_AMENDMENT_ID)
    parser.add_argument("--base-version", default=DEFAULT_BASE_VERSION)
    parser.add_argument("--new-version", default=DEFAULT_NEW_VERSION)
    parser.add_argument("--created-at")
    parser.add_argument("--force", action="store_true")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if not args.force:
        existing = [path for path in (args.output, args.manifest) if path.exists()]
        if existing:
            print(
                "error: output already exists: " + ", ".join(map(str, existing)),
                file=sys.stderr,
            )
            return 2
    created_at = args.created_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    if not _valid_timestamp(created_at):
        print("error: created_at must be an ISO 8601 timestamp with a timezone", file=sys.stderr)
        return 2

    try:
        prompts = load_prompt_bank(args.prompt_bank)
        settings = load_json(args.settings)
        base_records = _load_jsonl(args.base_corpus)
        base_captures = _capture_map(args.base_capture_dir.glob("*.json"), "base captures")
        supplemental_captures = _capture_map(
            args.supplemental_capture_dir.glob("*.json"), "supplemental captures"
        )
        records = build_amended_records(
            prompts,
            base_captures,
            supplemental_captures,
            base_records,
            settings,
            amendment_id=args.amendment_id,
            base_version=args.base_version,
            new_version=args.new_version,
        )
        corpus_content = "".join(
            json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
            for record in records
        )
        capture_entries = _capture_manifest_entries(
            args.base_capture_dir, args.supplemental_capture_dir, records
        )
        status_counts = Counter(entry["human_review_status"] for entry in capture_entries)
        batch_counts = Counter(entry["source_capture_batch"] for entry in capture_entries)
        manifest = {
            "amendment_version": AMENDMENT_VERSION,
            "amendment_id": args.amendment_id,
            "created_at": created_at,
            "base_corpus_version": args.base_version,
            "new_corpus_version": args.new_version,
            "status": (
                "built_human_review_complete"
                if status_counts.get("approved", 0) == len(records)
                else "built_pending_human_review"
            ),
            "rationale": (
                "Include one user-directed supplemental response for each of the two prompts "
                "excluded from the frozen main-v1 attempt window, without changing main-v1."
            ),
            "protocol_change": {
                "scope": list(DEFAULT_SUPPLEMENTAL_IDS),
                "change": (
                    "Allow exactly one post-completion supplemental attempt for each scoped "
                    "prompt under the unchanged visible collection condition."
                ),
                "original_failure_history_retained": True,
                "base_corpus_mutated": False,
            },
            "records_total": len(records),
            "source_capture_counts": dict(sorted(batch_counts.items())),
            "human_review_status_counts": dict(sorted(status_counts.items())),
            "inputs": {
                "prompt_bank": {"path": str(args.prompt_bank), "sha256": _file_sha256(args.prompt_bank)},
                "collection_settings": {
                    "path": str(args.settings),
                    "sha256": canonical_json_sha256(settings),
                },
                "base_corpus": {"path": str(args.base_corpus), "sha256": _file_sha256(args.base_corpus)},
                "base_deviation_log": {
                    "path": str(args.deviation_log),
                    "sha256": _file_sha256(args.deviation_log),
                },
                "supplemental_attempt_record": {
                    "path": str(args.supplemental_record),
                    "sha256": _file_sha256(args.supplemental_record),
                },
            },
            "output": {
                "path": str(args.output),
                "sha256": _content_sha256(corpus_content),
            },
            "captures": capture_entries,
        }

        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        output_mode = "w" if args.force else "x"
        with args.output.open(output_mode, encoding="utf-8") as handle:
            handle.write(corpus_content)
        with args.manifest.open(output_mode, encoding="utf-8") as handle:
            json.dump(manifest, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    except (OSError, SessionCaptureError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    print(
        f"wrote {len(records)} amended record(s) to {args.output} and {args.manifest}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
