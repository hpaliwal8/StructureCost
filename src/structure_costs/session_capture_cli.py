"""Convert reviewed ChatGPT session DOM captures into corpus rows."""

import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

from .session_capture import (
    SessionCaptureError,
    load_json,
    load_prompt_bank,
    make_corpus_record,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="structure-costs-session-import",
        description=(
            "Validate semantic ChatGPT web captures and convert them to corpus JSONL rows. "
            "This command does not contact ChatGPT or use an API key."
        ),
    )
    parser.add_argument(
        "captures",
        nargs="+",
        type=Path,
        help="one or more JSON captures produced from rendered responses",
    )
    parser.add_argument("--prompt-bank", required=True, type=Path, help="approved prompt-bank JSONL")
    parser.add_argument("--settings", required=True, type=Path, help="frozen session settings JSON")
    parser.add_argument("--output", required=True, type=Path, help="new corpus JSONL file")
    parser.add_argument(
        "--force",
        action="store_true",
        help="replace an existing corpus file after local human-review edits",
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.output.exists() and not args.force:
        print(f"error: output already exists: {args.output}", file=sys.stderr)
        return 2
    try:
        settings = load_json(args.settings)
        prompts = load_prompt_bank(args.prompt_bank)
        prompt_by_id = {row["prompt_id"]: row for row in prompts}
        captures = [load_json(path) for path in args.captures]
        capture_ids = [capture.get("prompt_id") for capture in captures]
        duplicates = sorted(
            {prompt_id for prompt_id in capture_ids if capture_ids.count(prompt_id) > 1},
            key=str,
        )
        if duplicates:
            raise SessionCaptureError(
                f"duplicate capture prompt_id(s): {', '.join(map(str, duplicates))}"
            )
        unknown = [prompt_id for prompt_id in capture_ids if prompt_id not in prompt_by_id]
        if unknown:
            raise SessionCaptureError(
                f"capture prompt_id(s) not in the approved bank: {', '.join(map(str, unknown))}"
            )
        capture_by_id = {capture["prompt_id"]: capture for capture in captures}
        records = [
            make_corpus_record(prompt, capture_by_id[prompt["prompt_id"]], settings)
            for prompt in prompts
            if prompt["prompt_id"] in capture_by_id
        ]
        args.output.parent.mkdir(parents=True, exist_ok=True)
        mode = "w" if args.force else "x"
        with args.output.open(mode, encoding="utf-8") as handle:
            handle.write(
                "".join(
                    json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n"
                    for record in records
                )
            )
    except (OSError, SessionCaptureError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"wrote {len(records)} validated corpus row(s) to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
