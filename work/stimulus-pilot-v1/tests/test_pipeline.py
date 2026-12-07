import json
import tempfile
import unittest
from pathlib import Path

from structure_costs.cli import main
from structure_costs.models import SimulationConfig
from structure_costs.pipeline import analyze_record


RECORD = {
    "record_id": "case-1",
    "prompt": "Find a value",
    "response_markdown": "# Summary\n\nIntro words.\n\n- One\n  - The target is 42\n\n| Key | Value |\n| --- | --- |\n| Later | 99 |",
    "target": {"target_id": "answer", "exact_text": "target is 42"},
}


class PipelineTests(unittest.TestCase):
    def test_analysis_is_explicitly_not_nvda_validated(self):
        result = analyze_record(RECORD)
        self.assertFalse(result["simulator"]["validated_against_nvda"])
        self.assertIn("not measurements", result["simulator"]["disclaimer"])
        self.assertEqual(result["source"]["response_markdown"], RECORD["response_markdown"])

    def test_target_distances_are_interpretable(self):
        result = analyze_record(RECORD, SimulationConfig(words_per_minute=120, pause_after_event_ms=0))
        target = result["target_metrics"]
        self.assertEqual(target["matched_node_kind"], "list_item")
        self.assertGreater(target["linear_distance"]["spoken_words_before_target"], 0)
        self.assertGreater(target["linear_distance"]["structural_announcements_before_target"], 0)
        self.assertGreaterEqual(target["navigation_distance"]["sequential_next_unit_actions"], 1)

    def test_target_distance_includes_words_earlier_in_same_block(self):
        record = {
            "record_id": "within-block",
            "response_markdown": "Before before target value after.",
            "target": {"exact_text": "target value"},
        }
        target = analyze_record(
            record, SimulationConfig(words_per_minute=60, pause_after_event_ms=0)
        )["target_metrics"]
        self.assertEqual(target["linear_distance"]["spoken_words_before_target"], 2)
        self.assertEqual(target["linear_distance"]["estimated_seconds_before_target"], 2.0)

    def test_target_in_second_code_line_uses_that_event(self):
        record = {
            "record_id": "code-target",
            "response_markdown": "```text\nfirst line\nsecond target\n```",
            "target": {"exact_text": "second target"},
        }
        target = analyze_record(record)["target_metrics"]
        self.assertEqual(target["linear_distance"]["speech_events_before_target"], 2)

    def test_structural_counts(self):
        metrics = analyze_record(RECORD)["metrics"]
        self.assertEqual(metrics["max_list_depth"], 2)
        self.assertEqual(metrics["element_counts"]["heading"], 1)
        self.assertEqual(metrics["element_counts"]["table_cell"], 4)

    def test_control_can_be_an_information_target(self):
        record = {
            "record_id": "control-target",
            "response_markdown": "Intro.\n\n[checkbox: Submit the report; not checked]",
            "target": {"exact_text": "Submit the report"},
        }
        result = analyze_record(record)
        self.assertEqual(result["target_metrics"]["matched_node_kind"], "control")
        self.assertEqual(result["metrics"]["element_counts"]["control"], 1)

    def test_missing_target_fails_loudly(self):
        bad = dict(RECORD)
        bad["target"] = {"exact_text": "not present"}
        with self.assertRaisesRegex(ValueError, "only 0 matching"):
            analyze_record(bad)

    def test_cli_writes_jsonl(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "input.jsonl"
            output_path = Path(directory) / "output.jsonl"
            input_path.write_text(json.dumps(RECORD) + "\n", encoding="utf-8")
            self.assertEqual(main([str(input_path), "-o", str(output_path)]), 0)
            row = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(row["record_id"], "case-1")

    def test_invalid_simulation_config_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "greater than zero"):
            SimulationConfig(words_per_minute=0)


if __name__ == "__main__":
    unittest.main()
