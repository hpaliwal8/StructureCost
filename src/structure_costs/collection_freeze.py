"""Freeze a collection batch only from fresh, matching preflight evidence."""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .session_capture import (
    SessionCaptureError,
    canonical_json_sha256,
    load_json,
    load_prompt_bank,
    validate_settings,
)


PREFLIGHT_VERSION = "chatgpt-session-preflight-v1"
FREEZE_VERSION = "session-collection-freeze-v1"
PREFLIGHT_FIELDS = {
    "preflight_version",
    "verified_at",
    "surface",
    "selected_model",
    "reasoning_effort",
    "generation_mode",
    "chat_mode",
    "personalization",
}
CONDITION_FIELDS = {
    "surface": "Chat",
    "selected_model": "GPT-6",
    "reasoning_effort": "Medium",
    "generation_mode": "standard",
    "chat_mode": "temporary_chat",
    "personalization": "unpersonalized",
}


def _timestamp(value: Any) -> Optional[datetime]:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed


def validate_preflight_evidence(
    evidence: Any,
    *,
    now: Optional[datetime] = None,
    maximum_age: timedelta = timedelta(minutes=30),
) -> List[str]:
    errors: List[str] = []
    if not isinstance(evidence, dict):
        return ["preflight evidence must be an object"]
    missing = sorted(PREFLIGHT_FIELDS - set(evidence))
    unexpected = sorted(set(evidence) - PREFLIGHT_FIELDS)
    if missing:
        errors.append(f"preflight evidence is missing field(s): {', '.join(missing)}")
    if unexpected:
        errors.append(
            f"preflight evidence has unexpected field(s): {', '.join(unexpected)}"
        )
    if evidence.get("preflight_version") != PREFLIGHT_VERSION:
        errors.append(f"preflight_version must be {PREFLIGHT_VERSION}")
    for field, expected in CONDITION_FIELDS.items():
        if evidence.get(field) != expected:
            errors.append(f"{field} must be {expected}")

    verified_at = _timestamp(evidence.get("verified_at"))
    if verified_at is None:
        errors.append("verified_at must be an ISO 8601 timestamp with a timezone")
    else:
        reference = now or datetime.now(timezone.utc)
        if reference.tzinfo is None or reference.utcoffset() is None:
            raise ValueError("now must include a timezone")
        age = reference.astimezone(timezone.utc) - verified_at.astimezone(timezone.utc)
        if age < -timedelta(minutes=5):
            errors.append("verified_at is more than five minutes in the future")
        elif age > maximum_age:
            errors.append("preflight evidence is older than 30 minutes")
    return errors


def build_freeze_values(
    settings: Dict[str, Any],
    evidence: Dict[str, Any],
    *,
    observed_browser: str,
    observed_operating_system: str,
    now: Optional[datetime] = None,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    errors = validate_settings(settings)
    errors.extend(validate_preflight_evidence(evidence, now=now))
    if settings.get("status") != "draft":
        errors.append("settings status must be draft before freezing")
    for field in CONDITION_FIELDS:
        if settings.get(field) != evidence.get(field):
            errors.append(f"preflight {field} does not match settings")
    if settings.get("browser") != observed_browser:
        errors.append(
            f"browser does not match settings: observed {observed_browser!r}"
        )
    if settings.get("operating_system") != observed_operating_system:
        errors.append(
            "operating system does not match settings: "
            f"observed {observed_operating_system!r}"
        )
    if errors:
        raise SessionCaptureError("; ".join(errors))

    frozen = dict(settings)
    frozen["status"] = "frozen"
    frozen_at = now or datetime.now(timezone.utc)
    record = {
        "freeze_version": FREEZE_VERSION,
        "corpus_version": frozen["corpus_version"],
        "frozen_at": frozen_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "preflight_evidence": evidence,
        "browser": observed_browser,
        "operating_system": observed_operating_system,
        "settings_sha256": canonical_json_sha256(frozen),
    }
    return frozen, record


def _local_environment() -> Tuple[str, str]:
    chrome = subprocess.run(
        [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "--version",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    values = {}
    for line in subprocess.run(
        ["sw_vers"], check=True, capture_output=True, text=True
    ).stdout.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            values[key.strip()] = value.strip()
    operating_system = (
        f"macOS {values['ProductVersion']} ({values['BuildVersion']})"
    )
    return chrome, operating_system


def _validate_main_bank(main_path: Path, source_path: Path) -> None:
    main = load_prompt_bank(main_path)
    source = load_prompt_bank(source_path)
    expected = [row for row in source if row.get("pilot") is False]
    if main != expected:
        raise SessionCaptureError(
            "main prompt bank does not exactly match the approved non-pilot source rows"
        )
    if len(main) != 90:
        raise SessionCaptureError(f"main prompt bank must contain 90 rows, found {len(main)}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="structure-costs-freeze-main",
        description="Freeze the main collection settings from fresh browser preflight evidence.",
    )
    parser.add_argument(
        "--evidence",
        type=Path,
        default=Path("data/raw/main-v1-preflight-evidence.json"),
    )
    parser.add_argument(
        "--settings",
        type=Path,
        default=Path("data/session-collection-settings-main-v1.json"),
    )
    parser.add_argument(
        "--prompt-bank",
        type=Path,
        default=Path("data/prompt-bank-main-v1.jsonl"),
    )
    parser.add_argument(
        "--source-bank",
        type=Path,
        default=Path("data/prompt-bank-v1.jsonl"),
    )
    parser.add_argument(
        "--capture-dir",
        type=Path,
        default=Path("data/raw/session-captures/main-v1"),
    )
    parser.add_argument(
        "--freeze-record",
        type=Path,
        default=Path("data/main-v1-freeze-record.json"),
    )
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.freeze_record.exists():
            raise SessionCaptureError(
                f"freeze record already exists: {args.freeze_record}"
            )
        captures = sorted(args.capture_dir.glob("*.json"))
        if captures:
            raise SessionCaptureError(
                "formal captures already exist; settings must be frozen first"
            )
        _validate_main_bank(args.prompt_bank, args.source_bank)
        settings = load_json(args.settings)
        evidence = load_json(args.evidence)
        browser, operating_system = _local_environment()
        frozen, record = build_freeze_values(
            settings,
            evidence,
            observed_browser=browser,
            observed_operating_system=operating_system,
        )

        args.freeze_record.parent.mkdir(parents=True, exist_ok=True)
        with args.freeze_record.open("x", encoding="utf-8") as handle:
            json.dump(record, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        temporary = args.settings.with_suffix(args.settings.suffix + ".tmp")
        temporary.write_text(
            json.dumps(frozen, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary, args.settings)
    except (KeyError, OSError, subprocess.SubprocessError, SessionCaptureError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"froze {args.settings} and wrote {args.freeze_record}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
