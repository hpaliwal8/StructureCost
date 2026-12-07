import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from structure_costs.corpus import canonical_json_sha256, response_sha256
from structure_costs.prepare_pilot import main, validate_templates
from tests.test_semantic_comparison import semantic_pair


def fixture(root, edited=False):
    pair = semantic_pair(edited)
    stimuli = root / "stimuli"
    stimuli.mkdir()
    source = {"record_id": "source-1", "prompt": "What should I pack?", **pair["original"]}
    corpus = root / "corpus.jsonl"
    corpus.write_text(json.dumps(source) + "\n")
    task = {
        "pair_id": pair["pair_id"], "record_id": source["record_id"],
        "original_file": "original.json", "manual_file": "manual.json",
        "source_semantic_dom_sha256": canonical_json_sha256(source["response_semantic_dom"]),
        "source_response_sha256": response_sha256(source["response_markdown"]),
        "planned_heading_promotions": pair["metadata"]["allowed_heading_promotions"],
        "target": pair["target"], "answer_segment_pointer": "/blocks/3/segments/0",
        "task_question": "What clothing is listed for rain?", "answer_key": "Waterproof jacket.",
        "scoring_rule": "Require waterproof jacket.", "content_equivalence_review": {"status": "pending"},
    }
    (stimuli / "task.json").write_text(json.dumps(task))
    (stimuli / "original.json").write_text(json.dumps(source["response_semantic_dom"]))
    (stimuli / "manual.json").write_text(json.dumps(pair["restructured"]["response_semantic_dom"]))
    definition = {k: v for k, v in task.items() if k not in {"status", "content_equivalence_review"}}
    selection = {
        "baseline_corpus_sha256": hashlib.sha256(corpus.read_bytes()).hexdigest(),
        "case_ids": [pair["pair_id"]],
        "tasks": [{"pair_id": pair["pair_id"], "task_file": "task.json",
                   "task_definition_sha256": canonical_json_sha256(definition)}],
    }
    (stimuli / "selection.json").write_text(json.dumps(selection))
    return stimuli, corpus


class PreparePilotTests(unittest.TestCase):
    def test_untouched_draft_validates_without_computing_deltas(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            stimuli, corpus = fixture(root)
            pairs, report = validate_templates(stimuli, corpus)
            self.assertEqual(len(pairs), 1)
            self.assertEqual(report["ready_for_manual_review"], 0)
            self.assertFalse(report["condition_deltas_computed"])
            self.assertEqual(report["cases"][0]["status"], "awaiting_manual_edit")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--stimuli", str(stimuli), "--corpus", str(corpus), "--check"]), 0)

    def test_unedited_draft_cannot_be_exported_as_completed_pair(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            stimuli, corpus = fixture(root)
            out = root / "output"
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(["--stimuli", str(stimuli), "--corpus", str(corpus), "--output-dir", str(out)]), 2)
            self.assertFalse(out.exists())

    def test_edited_synthetic_fixture_assembles_and_still_requires_human_review(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            stimuli, corpus = fixture(root, edited=True)
            out = root / "output"
            args = ["--stimuli", str(stimuli), "--corpus", str(corpus), "--output-dir", str(out)]
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(args), 0)
            analysis = json.loads((out / "analysis.jsonl").read_text(encoding="utf-8"))
            self.assertEqual(analysis["original"]["document"]["children"][4]["attributes"]["name"], "Packing reviewed Ω 確認")
            self.assertTrue(analysis["comparison"]["semantic_edit_screen"]["manual_review_required"])
            self.assertFalse(analysis["metadata"]["final_study_eligible"])
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 2)

    def test_original_edits_are_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            stimuli, corpus = fixture(Path(d))
            p = stimuli / "original.json"
            doc = json.loads(p.read_text()); doc["blocks"][1]["segments"][0]["text"] = "Changed"
            p.write_text(json.dumps(doc))
            with self.assertRaisesRegex(ValueError, "original differs"):
                validate_templates(stimuli, corpus)

    def test_frozen_corpus_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            stimuli, corpus = fixture(Path(d))
            corpus.write_text(corpus.read_text() + "\n")
            with self.assertRaisesRegex(ValueError, "checksum differs"):
                validate_templates(stimuli, corpus)

    def test_task_or_edit_policy_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            stimuli, corpus = fixture(Path(d))
            p = stimuli / "task.json"
            task = json.loads(p.read_text()); task["task_question"] = "A different task"
            p.write_text(json.dumps(task))
            with self.assertRaisesRegex(ValueError, "changed since selection"):
                validate_templates(stimuli, corpus)


if __name__ == "__main__":
    unittest.main()
