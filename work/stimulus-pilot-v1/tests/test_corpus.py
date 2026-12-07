import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from structure_costs.corpus import canonical_json_sha256, integrate_corpus, response_sha256
from structure_costs.corpus_cli import main
from structure_costs.pipeline import analyze_record
from structure_costs.session_capture import make_corpus_record
from tests.test_session_capture import capture, frozen_settings, prompt_row


def corpus_record(record_id="record-1", response="## Answer\n\nPlain response.", version="v1"):
    return {
        "record_id": record_id,
        "prompt": "Give me an answer.",
        "response_markdown": response,
        "metadata": {
            "corpus_version": version,
            "source": "synthetic_fixture",
            "model_label": "not_applicable_fixture",
            "collected_at": "2026-10-01T10:00:00-04:00",
            "prompt_category": "test",
            "conversation_context": "fresh_chat",
            "response_selection": "first_response",
            "capture_method": "hand_authored_fixture",
            "contains_personal_data": False,
            "response_sha256": response_sha256(response),
        },
    }


def approved_human_review(interactive="not_applicable"):
    return {
        "status": "approved",
        "reviewer": "Test Reviewer",
        "reviewed_at": "2026-10-24T17:00:00-04:00",
        "personal_data": "none",
        "capture_accuracy": "pass",
        "interactive_elements": interactive,
        "notes": None,
    }


class CorpusIntegrationTests(unittest.TestCase):
    def test_capture_controls_are_checked_for_loss_state_and_order(self):
        source = capture()
        source["response_semantic_dom"]["blocks"] = [
            {"type": "control", "role": "checkbox", "name": name,
             "value": None, "value_min": None, "value_max": None,
             "disabled": False, "checked": False}
            for name in ("First\n\nMonthly", "Second")
        ]
        record = make_corpus_record(prompt_row(), source, frozen_settings())
        record["human_review"] = approved_human_review("pass")
        self.assertEqual(integrate_corpus([record])[1][0]["automated_status"], "pass")
        for response in (
            "[checkbox: First Monthly; not checked]",
            "[checkbox: First Monthly; checked]\n\n[checkbox: Second; not checked]",
            "[checkbox: Second; not checked]\n\n[checkbox: First Monthly; not checked]",
        ):
            with self.subTest(response=response):
                faulty_analysis = analyze_record({"record_id": record["record_id"], "response_markdown": response})
                with patch("structure_costs.corpus.analyze_record", return_value=faulty_analysis):
                    _, audits, summary = integrate_corpus([record])
                self.assertEqual(audits[0]["automated_status"], "review_required")
                self.assertEqual(summary["diagnostic_counts"], {"captured_control_mismatch": 1})

    def test_captured_separator_loss_is_flagged(self):
        source = capture()
        source["response_semantic_dom"]["blocks"] = [{"type": "thematic_break"}]
        record = make_corpus_record(prompt_row(), source, frozen_settings())
        record["human_review"] = approved_human_review()
        self.assertEqual(integrate_corpus([record])[1][0]["automated_status"], "pass")
        faulty_analysis = analyze_record({"record_id": record["record_id"], "response_markdown": "Separator was lost."})
        with patch("structure_costs.corpus.analyze_record", return_value=faulty_analysis):
            _, audits, summary = integrate_corpus([record])
        self.assertEqual(audits[0]["automated_status"], "review_required")
        self.assertEqual(summary["diagnostic_counts"], {"captured_thematic_break_mismatch": 1})

    def test_session_derivative_cannot_drift_even_with_a_recomputed_hash(self):
        record = make_corpus_record(prompt_row(), capture(), frozen_settings())
        record["human_review"] = approved_human_review("pass")
        record["response_markdown"] = "Replacement text."
        record["metadata"]["response_sha256"] = response_sha256(record["response_markdown"])
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(analyses, [])
        self.assertEqual(audits[0]["automated_status"], "error")
        self.assertEqual(summary["diagnostic_counts"], {"analysis_failed": 1})

    def test_clean_record_is_analyzed_and_summarized(self):
        analyses, audits, summary = integrate_corpus([corpus_record()])
        self.assertEqual(len(analyses), 1)
        self.assertEqual(audits[0]["automated_status"], "pass")
        self.assertTrue(audits[0]["analysis_generated"])
        self.assertEqual(summary["records_analyzed"], 1)
        self.assertEqual(summary["element_presence_counts"]["heading"], 1)
        self.assertEqual(summary["manual_review_queue"], [])

    def test_supported_block_quote_is_analyzed_without_review_warning(self):
        record = corpus_record(response="> Quoted response")
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(len(analyses), 1)
        self.assertEqual(audits[0]["automated_status"], "pass")
        self.assertEqual(summary["element_presence_counts"]["block_quote"], 1)
        self.assertEqual(summary["manual_review_queue"], [])

    def test_hash_mismatch_blocks_analysis(self):
        record = corpus_record()
        record["metadata"]["response_sha256"] = "0" * 64
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(analyses, [])
        self.assertEqual(audits[0]["automated_status"], "error")
        self.assertFalse(audits[0]["declared_hash_matches"])
        self.assertEqual(summary["diagnostic_counts"]["response_hash_mismatch"], 1)

    def test_missing_hash_is_analyzable_but_not_a_clean_pass(self):
        record = corpus_record()
        del record["metadata"]["response_sha256"]
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(len(analyses), 1)
        self.assertEqual(audits[0]["automated_status"], "review_required")
        self.assertEqual(summary["diagnostic_counts"]["missing_declared_hash"], 1)

    def test_pending_personal_data_review_requires_manual_review(self):
        record = corpus_record()
        record["metadata"]["personal_data_review"] = "pending"
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(len(analyses), 1)
        self.assertEqual(audits[0]["automated_status"], "review_required")
        self.assertEqual(summary["diagnostic_counts"]["pending_personal_data_review"], 1)

    def test_local_human_review_controls_approval_status(self):
        record = corpus_record()
        record["human_review"] = {
            "status": "pending",
            "reviewer": None,
            "reviewed_at": None,
            "personal_data": "pending",
            "capture_accuracy": "pending",
            "interactive_elements": "not_applicable",
            "notes": None,
        }
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(len(analyses), 1)
        self.assertEqual(audits[0]["automated_status"], "review_required")
        self.assertEqual(summary["diagnostic_counts"]["pending_human_review"], 1)
        self.assertEqual(audits[0]["manual_review"], record["human_review"])

        record["human_review"] = approved_human_review()
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(len(analyses), 1)
        self.assertEqual(audits[0]["automated_status"], "pass")
        self.assertEqual(summary["manual_review_queue"], [])

    def test_session_capture_requires_preserved_semantic_dom_and_matching_hash(self):
        record = corpus_record()
        record["metadata"]["capture_method"] = "chatgpt_session_semantic_dom_v1"
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(analyses, [])
        self.assertEqual(audits[0]["automated_status"], "error")
        self.assertEqual(summary["diagnostic_counts"]["missing_response_semantic_dom"], 1)

        semantic_dom = {"version": "test", "blocks": [{"type": "paragraph"}]}
        record["response_semantic_dom"] = semantic_dom
        record["human_review"] = approved_human_review()
        record["metadata"]["response_semantic_dom_sha256"] = canonical_json_sha256(
            semantic_dom
        )
        record["metadata"].update(
            {
                "model_label": "GPT-6",
                "reasoning_effort": "Medium",
                "generation_mode": "standard",
                "surface": "Chat",
                "chat_mode": "temporary_chat",
                "personalization": "unpersonalized",
            }
        )
        analyses, audits, _ = integrate_corpus([record])
        self.assertEqual(len(analyses), 1)
        self.assertEqual(audits[0]["automated_status"], "pass")

    def test_session_capture_rejects_wrong_model_or_mode(self):
        record = corpus_record()
        semantic_dom = {"version": "test", "blocks": [{"type": "paragraph"}]}
        record["response_semantic_dom"] = semantic_dom
        record["metadata"].update(
            {
                "capture_method": "chatgpt_session_semantic_dom_v1",
                "response_semantic_dom_sha256": canonical_json_sha256(semantic_dom),
                "model_label": "GPT-5.6 Sol",
                "reasoning_effort": "High",
                "generation_mode": "pro",
                "surface": "Chat",
                "chat_mode": "temporary_chat",
                "personalization": "unpersonalized",
            }
        )
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(analyses, [])
        self.assertEqual(audits[0]["automated_status"], "error")
        self.assertEqual(summary["diagnostic_counts"]["invalid_session_condition"], 1)

    def test_session_capture_warns_for_unmodeled_control_role(self):
        record = corpus_record(response="[menuitem: Open item]")
        semantic_dom = {
            "version": "test",
            "blocks": [{"type": "control", "role": "menuitem"}],
        }
        record["response_semantic_dom"] = semantic_dom
        record["human_review"] = approved_human_review("pass")
        record["metadata"].update(
            {
                "capture_method": "chatgpt_session_semantic_dom_v1",
                "response_semantic_dom_sha256": canonical_json_sha256(semantic_dom),
                "model_label": "GPT-6",
                "reasoning_effort": "Medium",
                "generation_mode": "standard",
                "surface": "Chat",
                "chat_mode": "temporary_chat",
                "personalization": "unpersonalized",
            }
        )
        analyses, audits, summary = integrate_corpus([record])
        self.assertEqual(len(analyses), 1)
        self.assertEqual(audits[0]["automated_status"], "review_required")
        self.assertEqual(
            summary["diagnostic_counts"]["unsupported_interactive_control_role"], 1
        )

    def test_duplicate_response_is_reported_for_each_record(self):
        records = [corpus_record("one"), corpus_record("two")]
        analyses, audits, summary = integrate_corpus(records)
        self.assertEqual(len(analyses), 2)
        self.assertTrue(all(audit["automated_status"] == "review_required" for audit in audits))
        self.assertEqual(len(summary["duplicate_response_groups"]), 1)
        self.assertEqual(summary["diagnostic_counts"]["duplicate_response"], 2)

    def test_mixed_versions_block_analysis(self):
        records = [corpus_record("one", version="v1"), corpus_record("two", version="v2")]
        analyses, audits, summary = integrate_corpus(records)
        self.assertEqual(analyses, [])
        self.assertTrue(all(audit["automated_status"] == "error" for audit in audits))
        self.assertEqual(summary["corpus_versions"], ["v1", "v2"])

    def test_corpus_cli_writes_outputs_without_silent_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            input_path = root / "corpus.jsonl"
            output_dir = root / "derived"
            input_path.write_text("\n\n" + json.dumps(corpus_record()) + "\n", encoding="utf-8")

            with redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(input_path), "-o", str(output_dir)]), 0)
            self.assertTrue((output_dir / "analysis.jsonl").is_file())
            self.assertTrue((output_dir / "audit.jsonl").is_file())
            summary = json.loads((output_dir / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["records_total"], 1)
            audit = json.loads((output_dir / "audit.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(audit["source_line"], 3)
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(input_path), "-o", str(output_dir)]), 2)
            with redirect_stdout(io.StringIO()):
                self.assertEqual(
                    main([str(input_path), "-o", str(output_dir), "--force"]), 0
                )

    def test_corpus_cli_writes_audit_artifacts_before_returning_error_status(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            input_path = root / "corpus.jsonl"
            output_dir = root / "derived"
            record = corpus_record()
            record["metadata"]["response_sha256"] = "0" * 64
            input_path.write_text(json.dumps(record) + "\n", encoding="utf-8")

            with redirect_stdout(io.StringIO()):
                self.assertEqual(main([str(input_path), "-o", str(output_dir)]), 1)
            audit = json.loads((output_dir / "audit.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(audit["automated_status"], "error")
            self.assertEqual((output_dir / "analysis.jsonl").read_text(encoding="utf-8"), "")


if __name__ == "__main__":
    unittest.main()
