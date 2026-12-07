import json
import tempfile
import unittest
from pathlib import Path

from structure_costs.comparison import analyze_pair
from structure_costs.pair_cli import main


PAIR = {
    "pair_id": "packing-1",
    "prompt": "What should I pack?",
    "target": {"target_id": "jacket", "exact_text": "Waterproof jacket"},
    "original": {
        "response_markdown": "# Packing\n\n- Intro\n- Waterproof jacket",
    },
    "restructured": {
        "response_markdown": "Packing. Intro. Waterproof jacket.",
    },
}


class ComparisonTests(unittest.TestCase):
    def test_pair_reports_directional_deltas(self):
        result = analyze_pair(PAIR)
        comparison = result["comparison"]
        self.assertEqual(comparison["direction"], "restructured_minus_original")
        self.assertLess(
            comparison["whole_response_deltas"]["structural_announcement_events"], 0
        )
        self.assertLess(
            comparison["target_deltas"]["estimated_seconds_before_target"], 0
        )

    def test_content_screen_ignores_structure_but_not_missing_words(self):
        matching = analyze_pair(PAIR)["comparison"]["content_preservation_screen"]
        self.assertTrue(matching["exact_token_multiset_match"])
        self.assertFalse(matching["semantic_equivalence_verified"])
        self.assertTrue(matching["manual_review_required"])

        changed = dict(PAIR)
        changed["restructured"] = {"response_markdown": "Packing. Waterproof jacket."}
        screen = analyze_pair(changed)["comparison"]["content_preservation_screen"]
        self.assertFalse(screen["exact_token_multiset_match"])
        self.assertEqual(screen["possible_omissions"], [{"token": "intro", "count": 1}])

    def test_target_must_exist_in_both_variants(self):
        changed = dict(PAIR)
        changed["restructured"] = {"response_markdown": "Packing. Intro."}
        with self.assertRaisesRegex(ValueError, "only 0 matching"):
            analyze_pair(changed)

    def test_pair_cli_writes_jsonl(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "pairs.jsonl"
            output_path = Path(directory) / "analysis.jsonl"
            input_path.write_text(json.dumps(PAIR) + "\n", encoding="utf-8")
            self.assertEqual(main([str(input_path), "-o", str(output_path)]), 0)
            row = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(row["pair_id"], "packing-1")

    def test_pair_validation_rejects_invalid_occurrence(self):
        changed = dict(PAIR)
        changed["target"] = {"exact_text": "Waterproof jacket", "occurrence": 0}
        with self.assertRaisesRegex(ValueError, "at least 1"):
            analyze_pair(changed)


if __name__ == "__main__":
    unittest.main()
