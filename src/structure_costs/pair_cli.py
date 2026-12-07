import argparse
import json
import sys
from pathlib import Path
from typing import Iterable

from .comparison import analyze_pair
from .models import SimulationConfig


def _pairs(path: Path) -> Iterable[dict]:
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
        prog="structure-costs-compare",
        description="Compare original and restructured target-bearing response pairs.",
    )
    parser.add_argument("input", type=Path, help="Paired input JSONL file")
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
        seen_pair_ids = set()
        for pair in _pairs(args.input):
            pair_id = pair.get("pair_id")
            if pair_id in seen_pair_ids:
                raise ValueError(f"duplicate pair_id: {pair_id}")
            seen_pair_ids.add(pair_id)
            destination.write(json.dumps(analyze_pair(pair, config), ensure_ascii=False) + "\n")
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    finally:
        if args.output:
            destination.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
