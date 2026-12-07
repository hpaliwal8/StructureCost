import copy
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from structure_costs.comparison import analyze_pair
from structure_costs.pair_cli import main
from structure_costs.session_capture import CAPTURE_VERSION, render_semantic_dom
from tests.test_comparison import PAIR


def semantic_pair(edited=True):
    dom = {"version": CAPTURE_VERSION, "blocks": [
        {"type": "heading", "level": 2, "segments": [{"type": "text", "text": "Packing"}]},
        {"type": "paragraph", "segments": [{"type": "text", "text": "1. This is literal numbered prose."}]},
        {"type": "paragraph", "segments": [{"type": "strong", "text": "Rain gear"}]},
        {"type": "paragraph", "segments": [{"type": "text", "text": "Waterproof jacket. Read the "},
                                              {"type": "link", "text": "guide", "href": "https://example.org/guide"}]},
        {"type": "control", "role": "checkbox", "name": "Packing reviewed Ω 確認", "checked": False,
         "disabled": False, "value": None, "value_min": None, "value_max": None},
    ]}
    changed = copy.deepcopy(dom)
    if edited:
        changed["blocks"][2].update(type="heading", level=3)
    return {"pair_id": "synthetic-semantic-test", "target": {"exact_text": "Waterproof jacket"},
            "original": {"response_semantic_dom": dom, "response_markdown": render_semantic_dom(dom)},
            "restructured": {"response_semantic_dom": changed, "response_markdown": render_semantic_dom(changed)},
            "metadata": {"allowed_heading_promotions": [{"path": "/blocks/2", "level": 3}]}}


class SemanticComparisonTests(unittest.TestCase):
    def test_both_conditions_keep_semantics_and_input_is_unchanged(self):
        pair = semantic_pair()
        before = copy.deepcopy(pair)
        result = analyze_pair(pair)
        self.assertEqual(pair, before)
        self.assertEqual(result["schema_version"], "0.2.0")
        for condition in ("original", "restructured"):
            self.assertEqual(result[condition]["source"]["structure_source"], "captured_semantic_dom")
            self.assertNotIn("list", result[condition]["metrics"]["element_counts"])
            self.assertEqual(result[condition]["metrics"]["element_counts"]["control"], 1)
        screen = result["comparison"]["content_preservation_screen"]
        self.assertTrue(screen["exact_token_sequence_match"])
        self.assertTrue(screen["exact_content_text_match"])
        edits = result["comparison"]["semantic_edit_screen"]
        self.assertTrue(edits["all_planned_edits_applied"])
        self.assertEqual(edits["status"], "ready_for_manual_review")
        self.assertFalse(edits["semantic_equivalence_verified"])

    def test_mixed_representations_and_invalid_versions_are_rejected(self):
        for condition in ("original", "restructured"):
            pair = semantic_pair()
            del pair[condition]["response_semantic_dom"]
            with self.assertRaisesRegex(ValueError, "Both conditions"):
                analyze_pair(pair)
        pair = semantic_pair()
        pair["original"]["response_semantic_dom"]["version"] = "unknown"
        with self.assertRaisesRegex(ValueError, "supported semantic"):
            analyze_pair(pair)

    def test_stale_markdown_derivative_is_rejected(self):
        pair = semantic_pair()
        pair["restructured"]["response_markdown"] = "Waterproof jacket."
        with self.assertRaisesRegex(ValueError, "does not match"):
            analyze_pair(pair)

    def test_word_case_punctuation_links_controls_and_order_are_protected(self):
        for mutation in ("word", "case", "punctuation", "link", "state", "label", "order", "extra_block"):
            pair = semantic_pair()
            blocks = pair["restructured"]["response_semantic_dom"]["blocks"]
            if mutation == "word": blocks[3]["segments"][0]["text"] += "Extra."
            elif mutation == "case": blocks[3]["segments"][0]["text"] = blocks[3]["segments"][0]["text"].lower()
            elif mutation == "punctuation": blocks[3]["segments"][0]["text"] = blocks[3]["segments"][0]["text"].replace(".", "!")
            elif mutation == "link": blocks[3]["segments"][1]["href"] = "https://example.org/changed"
            elif mutation == "state": blocks[4]["checked"] = True
            elif mutation == "label": blocks[4]["name"] = "Packing finished"
            elif mutation == "order": blocks[0], blocks[1] = blocks[1], blocks[0]
            elif mutation == "extra_block": blocks.append(copy.deepcopy(blocks[3]))
            with self.subTest(mutation=mutation), self.assertRaisesRegex(ValueError, "Unapproved content or structure"):
                analyze_pair(pair)

    def test_unlisted_heading_or_wrong_level_is_rejected(self):
        pair = semantic_pair()
        pair["metadata"]["allowed_heading_promotions"] = []
        with self.assertRaisesRegex(ValueError, "Unapproved"):
            analyze_pair(pair)
        pair = semantic_pair()
        pair["restructured"]["response_semantic_dom"]["blocks"][2]["level"] = 4
        with self.assertRaisesRegex(ValueError, "declared heading level"):
            analyze_pair(pair)

    def test_identical_template_is_not_a_completed_edit(self):
        result = analyze_pair(semantic_pair(edited=False))
        screen = result["comparison"]["semantic_edit_screen"]
        self.assertEqual(screen["status"], "awaiting_manual_edit")
        self.assertFalse(screen["all_planned_edits_applied"])

    def test_partial_edit_is_reported(self):
        pair = semantic_pair()
        pair["metadata"]["allowed_heading_promotions"].append({"path": "/blocks/1", "level": 3})
        screen = analyze_pair(pair)["comparison"]["semantic_edit_screen"]
        self.assertEqual(screen["status"], "partially_edited")
        self.assertFalse(screen["all_planned_edits_applied"])

    def test_legacy_lexical_screen_detects_reordering(self):
        pair = copy.deepcopy(PAIR)
        pair["restructured"]["response_markdown"] = "Waterproof jacket. Intro. Packing."
        result = analyze_pair(pair)
        screen = result["comparison"]["content_preservation_screen"]
        self.assertTrue(screen["exact_token_multiset_match"])
        self.assertFalse(screen["exact_token_sequence_match"])
        self.assertIsNone(result["comparison"]["semantic_edit_screen"])

    def test_cli_requires_edits_and_preserves_existing_output_on_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "input.jsonl"
            out = Path(directory) / "output.jsonl"
            p.write_text(json.dumps(semantic_pair(edited=False)) + "\n")
            out.write_text("existing output\n")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(p), "-o", str(out), "--force", "--require-edits"]), 2)
            self.assertEqual(out.read_text(), "existing output\n")
            p.write_text(json.dumps(semantic_pair()) + "\n")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(p), "-o", str(out)]), 2)
                self.assertEqual(main([str(p), "-o", str(p), "--force"]), 2)
            self.assertEqual(main([str(p), "-o", str(out), "--force", "--require-edits"]), 0)
            self.assertTrue(json.loads(out.read_text())["comparison"]["semantic_edit_screen"]["all_planned_edits_applied"])

    def test_cli_validates_entire_input_before_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "input.jsonl"
            out = Path(directory) / "output.jsonl"
            p.write_text(json.dumps(semantic_pair()) + "\n" + "invalid JSON\n")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main([str(p), "-o", str(out)]), 2)
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
