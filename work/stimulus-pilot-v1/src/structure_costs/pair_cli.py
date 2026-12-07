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
    parser.add_argument("--force", action="store_true", help="Replace an existing output after all pairs validate")
    parser.add_argument("--require-edits", action="store_true", help="Require every declared semantic heading promotion to be applied")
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
    try:
        if args.output and args.output.resolve() == args.input.resolve():
            raise ValueError("Output must not overwrite the input file")
        if args.output and args.output.exists() and not args.force:
            raise ValueError("Output already exists; choose a new path or use --force")
        seen_pair_ids = set()
        results = []
        for pair in _pairs(args.input):
            result = analyze_pair(pair, config)
            pair_id = result["pair_id"]
            if pair_id in seen_pair_ids:
                raise ValueError(f"duplicate pair_id: {pair_id}")
            seen_pair_ids.add(pair_id)
            screen = result["comparison"]["semantic_edit_screen"]
            if args.require_edits and (screen is None or not screen["all_planned_edits_applied"]):
                raise ValueError(f"{pair_id}: declared semantic edits are not complete")
            results.append(result)
        if not results:
            raise ValueError("No pairs found")
        content = "".join(json.dumps(result, ensure_ascii=False) + "\n" for result in results)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            with args.output.open("w" if args.force else "x", encoding="utf-8") as destination:
                destination.write(content)
        else:
            sys.stdout.write(content)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
