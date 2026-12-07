import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path

from structure_costs.collection_freeze import (
    build_freeze_values,
    validate_preflight_evidence,
)
from structure_costs.corpus import integrate_corpus
from structure_costs.session_capture import (
    CAPTURE_VERSION,
    SessionCaptureError,
    canonical_json_sha256,
    make_corpus_record,
    render_semantic_dom,
    validate_capture,
    validate_settings,
)
from structure_costs.session_capture_cli import main
from structure_costs.review import default_human_review


def frozen_settings():
    return {
        "settings_version": "session-collection-settings-v1",
        "status": "frozen",
        "corpus_version": "corpus-pilot-v1",
        "source": "chatgpt_web_session",
        "product": "ChatGPT",
        "interface": "web",
        "surface": "Chat",
        "selected_model": "GPT-6",
        "reasoning_effort": "Medium",
        "generation_mode": "standard",
        "browser": "Google Chrome test",
        "operating_system": "macOS test",
        "chat_mode": "temporary_chat",
        "personalization": "unpersonalized",
        "conversation_context": "fresh_temporary_unpersonalized_chat",
        "response_selection": "first_complete_response",
        "capture_method": "chatgpt_session_semantic_dom_v1",
        "timezone": "America/New_York",
    }


def prompt_row(prompt_id="home-explanation-01", prompt="Explain the test."):
    return {
        "bank_version": "prompt-bank-v1",
        "prompt_id": prompt_id,
        "domain": "home_daily_life",
        "task_type": "explanation",
        "prompt": prompt,
        "pilot": True,
        "status": "approved",
    }


def semantic_dom():
    paragraph = lambda text: {  # noqa: E731 - compact nested fixture
        "type": "paragraph",
        "segments": [{"type": "text", "text": text}],
    }
    return {
        "version": CAPTURE_VERSION,
        "blocks": [
            {
                "type": "heading",
                "level": 2,
                "segments": [{"type": "text", "text": "Checklist"}],
            },
            {
                "type": "list",
                "ordered": False,
                "start": 1,
                "items": [
                    {"blocks": [paragraph("First item")]},
                    {
                        "blocks": [
                            paragraph("Second item"),
                            {
                                "type": "list",
                                "ordered": False,
                                "start": 1,
                                "items": [{"blocks": [paragraph("Nested bullet")]}],
                            },
                        ]
                    },
                ],
            },
            {
                "type": "paragraph",
                "segments": [
                    {
                        "type": "link",
                        "text": "Example Website",
                        "href": "https://example.com/?utm_source=chatgpt.com",
                    }
                ],
            },
            {
                "type": "table",
                "header_rows": 1,
                "rows": [
                    [
                        [{"type": "text", "text": "Column 1"}],
                        [{"type": "text", "text": "Column 2"}],
                    ],
                    [
                        [{"type": "text", "text": "Value 1"}],
                        [{"type": "text", "text": "Value 2"}],
                    ],
                ],
            },
            {
                "type": "code",
                "language": "python",
                "text": "greeting = 'hello'\nprint(greeting)",
            },
            {
                "type": "control",
                "role": "slider",
                "name": "Example amount",
                "value": "800",
                "value_min": "0",
                "value_max": "2000",
                "disabled": False,
                "checked": None,
            },
        ],
    }


def capture(prompt=None, prompt_id="home-explanation-01"):
    prompt = prompt or "Explain the test."
    dom = semantic_dom()
    return {
        "capture_version": CAPTURE_VERSION,
        "prompt_id": prompt_id,
        "prompt": prompt,
        "collected_at": "2026-10-24T14:30:00-04:00",
        "surface": "Chat",
        "selected_model": "GPT-6",
        "reasoning_effort": "Medium",
        "generation_mode": "standard",
        "chat_mode": "temporary_chat",
        "personalization": "unpersonalized",
        "response_status": "complete",
        "response_semantic_dom": dom,
        "human_review": default_human_review(dom),
    }


def preflight_evidence(verified_at=None):
    return {
        "preflight_version": "chatgpt-session-preflight-v1",
        "verified_at": verified_at or datetime.now(timezone.utc).isoformat(),
        "surface": "Chat",
        "selected_model": "GPT-6",
        "reasoning_effort": "Medium",
        "generation_mode": "standard",
        "chat_mode": "temporary_chat",
        "personalization": "unpersonalized",
    }


class SessionCaptureTests(unittest.TestCase):
    def test_preflight_evidence_must_be_fresh_and_exact(self):
        now = datetime(2026, 11, 3, 15, 0, tzinfo=timezone.utc)
        evidence = preflight_evidence(now.isoformat())
        self.assertEqual(validate_preflight_evidence(evidence, now=now), [])

        evidence["selected_model"] = "Automatic"
        self.assertIn(
            "selected_model must be GPT-6",
            validate_preflight_evidence(evidence, now=now),
        )

        stale = preflight_evidence((now - timedelta(minutes=31)).isoformat())
        self.assertIn(
            "preflight evidence is older than 30 minutes",
            validate_preflight_evidence(stale, now=now),
        )

    def test_freeze_changes_only_status_and_records_hash(self):
        now = datetime(2026, 11, 3, 15, 0, tzinfo=timezone.utc)
        settings = frozen_settings()
        settings["status"] = "draft"
        frozen, record = build_freeze_values(
            settings,
            preflight_evidence(now.isoformat()),
            observed_browser=settings["browser"],
            observed_operating_system=settings["operating_system"],
            now=now,
        )
        self.assertEqual(frozen, {**settings, "status": "frozen"})
        self.assertEqual(record["corpus_version"], settings["corpus_version"])
        self.assertEqual(record["preflight_evidence"]["selected_model"], "GPT-6")
        self.assertEqual(record["settings_sha256"], canonical_json_sha256(frozen))

    def test_freeze_rejects_environment_mismatch(self):
        now = datetime(2026, 11, 3, 15, 0, tzinfo=timezone.utc)
        settings = frozen_settings()
        settings["status"] = "draft"
        with self.assertRaisesRegex(SessionCaptureError, "browser does not match"):
            build_freeze_values(
                settings,
                preflight_evidence(now.isoformat()),
                observed_browser="Google Chrome changed",
                observed_operating_system=settings["operating_system"],
                now=now,
            )

    def test_main_settings_status_matches_freeze_record(self):
        root = Path(__file__).resolve().parents[1]
        path = root / "data" / "session-collection-settings-main-v1.json"
        freeze_record_path = root / "data" / "main-v1-freeze-record.json"
        settings = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(settings["corpus_version"], "corpus-main-v1")
        self.assertEqual(validate_settings(settings), [])
        if settings["status"] == "draft":
            self.assertFalse(freeze_record_path.exists())
            self.assertIn(
                "settings must be frozen before importing formal captures",
                validate_settings(settings, require_frozen=True),
            )
        else:
            self.assertEqual(settings["status"], "frozen")
            self.assertTrue(freeze_record_path.is_file())
            freeze_record = json.loads(freeze_record_path.read_text(encoding="utf-8"))
            self.assertEqual(
                freeze_record["settings_sha256"], canonical_json_sha256(settings)
            )
            self.assertEqual(validate_settings(settings, require_frozen=True), [])

    def test_renderer_preserves_structure_and_multiline_code(self):
        expected = (
            "## Checklist\n\n"
            "- First item\n"
            "- Second item\n"
            "  - Nested bullet\n\n"
            "[Example Website](https://example.com/?utm_source=chatgpt.com)\n\n"
            "| Column 1 | Column 2 |\n"
            "| --- | --- |\n"
            "| Value 1 | Value 2 |\n\n"
            "```python\n"
            "greeting = 'hello'\n"
            "print(greeting)\n"
            "```\n\n"
            "[slider: Example amount; value 800; minimum 0; maximum 2000]"
        )
        self.assertEqual(render_semantic_dom(semantic_dom()), expected)

    def test_capture_validation_rejects_incomplete_and_unknown_structure(self):
        invalid = capture()
        invalid["response_status"] = "failed"
        invalid["response_semantic_dom"]["blocks"][0]["type"] = "mystery"
        errors = validate_capture(invalid)
        self.assertIn("response_status must be complete", errors)
        self.assertTrue(any("unsupported" in error for error in errors))

    def test_formal_import_requires_frozen_settings_and_exact_prompt(self):
        settings = frozen_settings()
        settings["status"] = "draft"
        self.assertIn(
            "settings must be frozen before importing formal captures",
            validate_settings(settings, require_frozen=True),
        )
        with self.assertRaises(SessionCaptureError):
            make_corpus_record(prompt_row(), capture(prompt="Changed prompt"), frozen_settings())

    def test_formal_import_rejects_wrong_model_effort_or_generation_mode(self):
        for field, value in (
            ("selected_model", "GPT-5.6 Sol"),
            ("reasoning_effort", "High"),
            ("generation_mode", "pro"),
        ):
            with self.subTest(field=field):
                wrong = capture()
                wrong[field] = value
                with self.assertRaises(SessionCaptureError):
                    make_corpus_record(prompt_row(), wrong, frozen_settings())

    def test_corpus_record_hashes_semantic_capture_and_derivative(self):
        record = make_corpus_record(prompt_row(), capture(), frozen_settings())
        self.assertEqual(
            record["metadata"]["response_semantic_dom_sha256"],
            canonical_json_sha256(record["response_semantic_dom"]),
        )
        self.assertEqual(record["human_review"]["status"], "pending")
        self.assertEqual(record["human_review"]["interactive_elements"], "pending")
        analyses, audits, _ = integrate_corpus([record])
        self.assertEqual(len(analyses), 1)
        self.assertEqual(audits[0]["automated_status"], "review_required")
        self.assertFalse(
            any(
                item["code"] == "interactive_response_control"
                for item in audits[0]["diagnostics"]
            )
        )
        self.assertEqual(analyses[0]["metrics"]["element_counts"]["control"], 1)

    def test_changed_semantic_capture_fails_corpus_integrity(self):
        record = make_corpus_record(prompt_row(), capture(), frozen_settings())
        record["response_semantic_dom"]["blocks"][0]["level"] = 3
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(analyses, [])
        self.assertEqual(audits[0]["automated_status"], "error")
        self.assertEqual(summary["diagnostic_counts"]["semantic_dom_hash_mismatch"], 1)

    def test_cli_imports_multiple_captures_in_prompt_bank_order_without_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            first_prompt = prompt_row("first", "First prompt")
            second_prompt = prompt_row("second", "Second prompt")
            bank = root / "bank.jsonl"
            bank.write_text(
                json.dumps(first_prompt) + "\n" + json.dumps(second_prompt) + "\n",
                encoding="utf-8",
            )
            settings_path = root / "settings.json"
            settings_path.write_text(json.dumps(frozen_settings()), encoding="utf-8")
            first_capture = root / "first.json"
            second_capture = root / "second.json"
            first_capture.write_text(
                json.dumps(capture("First prompt", "first")), encoding="utf-8"
            )
            second_capture.write_text(
                json.dumps(capture("Second prompt", "second")), encoding="utf-8"
            )
            output = root / "corpus.jsonl"

            with redirect_stdout(io.StringIO()):
                result = main(
                    [
                        str(second_capture),
                        str(first_capture),
                        "--prompt-bank",
                        str(bank),
                        "--settings",
                        str(settings_path),
                        "--output",
                        str(output),
                    ]
                )
            self.assertEqual(result, 0)
            rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines()]
            self.assertEqual([row["record_id"] for row in rows], ["first", "second"])

            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    main(
                        [
                            str(first_capture),
                            "--prompt-bank",
                            str(bank),
                            "--settings",
                            str(settings_path),
                            "--output",
                            str(output),
                        ]
                    ),
                    2,
                )
            with redirect_stdout(io.StringIO()):
                self.assertEqual(
                    main(
                        [
                            str(first_capture),
                            str(second_capture),
                            "--prompt-bank",
                            str(bank),
                            "--settings",
                            str(settings_path),
                            "--output",
                            str(output),
                            "--force",
                        ]
                    ),
                    0,
                )


if __name__ == "__main__":
    unittest.main()
