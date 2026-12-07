import argparse
import json
import sys
from pathlib import Path
from typing import Iterable

from .models import SimulationConfig
from .pipeline import analyze_record


def _records(path: Path) -> Iterable[dict]:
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
            yield value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="structure-costs",
        description="Parse LLM Markdown and compute transparent structural traversal estimates.",
    )
    parser.add_argument("input", type=Path, help="Input JSONL file")
    parser.add_argument("--output", "-o", type=Path, help="Output JSONL (stdout when omitted)")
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
    config = SimulationConfig(words_per_minute=args.wpm, pause_after_event_ms=args.pause_ms)
    destination = args.output.open("w", encoding="utf-8") if args.output else sys.stdout
    try:
        seen_record_ids = set()
        for record in _records(args.input):
            record_id = record.get("record_id")
            if record_id in seen_record_ids:
                raise ValueError(f"duplicate record_id: {record_id}")
            seen_record_ids.add(record_id)
            destination.write(json.dumps(analyze_record(record, config), ensure_ascii=False) + "\n")
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    finally:
        if args.output:
            destination.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
