import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

from .corpus import integrate_corpus
from .models import SimulationConfig


OUTPUT_NAMES = {
    "analysis": "analysis.jsonl",
    "audit": "audit.jsonl",
    "summary": "summary.json",
}


def _records(path: Path) -> Tuple[List[dict], List[int]]:
    records: List[dict] = []
    source_lines: List[int] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                value = json.loads(line)
            except json.JSONDecodeError as error:
                raise ValueError(f"{path}:{line_number}: invalid JSON: {error.msg}") from error
            if not isinstance(value, dict):
                raise ValueError(f"{path}:{line_number}: each JSONL row must be an object")
            records.append(value)
            source_lines.append(line_number)
    if not records:
        raise ValueError(f"{path}: no corpus records found")
    return records, source_lines


def _paths(output_dir: Path) -> Dict[str, Path]:
    return {name: output_dir / filename for name, filename in OUTPUT_NAMES.items()}


def _write_jsonl(path: Path, rows: List[dict], mode: str) -> None:
    with path.open(mode, encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="structure-costs-corpus",
        description="Validate, audit, analyze, and summarize a versioned response corpus.",
    )
    parser.add_argument("input", type=Path, help="Corpus input JSONL file")
    parser.add_argument(
        "--output-dir",
        "-o",
        type=Path,
        required=True,
        help="Directory for analysis.jsonl, audit.jsonl, and summary.json",
    )
    parser.add_argument("--force", action="store_true", help="Replace existing output files")
    parser.add_argument("--wpm", type=float, default=180.0, help="Assumed speaking rate")
    parser.add_argument(
        "--pause-ms", type=int, default=250, help="Pause inserted between speech events"
    )
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.wpm <= 0:
        raise SystemExit("--wpm must be greater than zero")
    if args.pause_ms < 0:
        raise SystemExit("--pause-ms cannot be negative")

    paths = _paths(args.output_dir)
    existing = [path for path in paths.values() if path.exists()]
    if existing and not args.force:
        names = ", ".join(str(path) for path in existing)
        print(
            f"error: output file(s) already exist: {names}; use --force to replace",
            file=sys.stderr,
        )
        return 2

    try:
        records, source_lines = _records(args.input)
        config = SimulationConfig(
            words_per_minute=args.wpm,
            pause_after_event_ms=args.pause_ms,
        )
        analyses, audits, summary = integrate_corpus(
            records, config, source_lines=source_lines
        )
        args.output_dir.mkdir(parents=True, exist_ok=True)
        mode = "w" if args.force else "x"
        _write_jsonl(paths["analysis"], analyses, mode)
        _write_jsonl(paths["audit"], audits, mode)
        with paths["summary"].open(mode, encoding="utf-8") as handle:
            json.dump(summary, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    except (OSError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2

    print(
        f"integrated {summary['records_total']} record(s): "
        f"{summary['records_analyzed']} analyzed, "
        f"{summary['status_counts'].get('review_required', 0)} require review, "
        f"{summary['status_counts'].get('error', 0)} error(s)"
    )
    return 1 if summary["status_counts"].get("error", 0) else 0


if __name__ == "__main__":
    raise SystemExit(main())
