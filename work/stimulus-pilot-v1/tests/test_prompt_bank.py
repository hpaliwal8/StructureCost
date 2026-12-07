import json
import re
import unittest
from collections import Counter
from pathlib import Path


BANK_PATH = Path(__file__).resolve().parents[1] / "data" / "prompt-bank-v1.jsonl"
PILOT_PATH = (
    Path(__file__).resolve().parents[1] / "data" / "prompt-bank-pilot-v1.jsonl"
)
MAIN_PATH = Path(__file__).resolve().parents[1] / "data" / "prompt-bank-main-v1.jsonl"
EXPECTED_FIELDS = {
    "bank_version",
    "prompt_id",
    "domain",
    "task_type",
    "prompt",
    "pilot",
    "status",
}
EXPECTED_DOMAINS = {
    "home_daily_life",
    "cooking_food",
    "travel_transport",
    "personal_finance",
    "health_wellness",
    "education_learning",
    "work_communication",
    "consumer_technology",
    "shopping_products",
    "hobbies_leisure",
}
EXPECTED_TASK_TYPES = {
    "explanation",
    "procedure",
    "comparison",
    "planning",
    "troubleshooting",
    "constrained_decision",
    "preparation",
    "improvement",
    "rules_interpretation",
    "scenario_response",
}
DISALLOWED_FORMATTING_CUES = (
    re.compile(r"\b(?:bullet|table|heading|markdown|accessibility)\b", re.IGNORECASE),
    re.compile(r"\bplain\s+text\b", re.IGNORECASE),
    re.compile(r"\bscreen\s+reader\b", re.IGNORECASE),
    re.compile(r"\bstep[- ]by[- ]step\b", re.IGNORECASE),
    re.compile(r"\b(?:format|formatting)\b", re.IGNORECASE),
)
DISALLOWED_PERSONAL_VOICE = re.compile(
    r"\b(?:I|me|my|mine|we|us|our|ours|you|your|yours)\b", re.IGNORECASE
)
DISALLOWED_TIME_SENSITIVE_CUES = re.compile(
    r"\b(?:latest|today's?|this week|this month|this year|near me|"
    r"current (?:price|law|schedule|rate|weather))\b",
    re.IGNORECASE,
)
DISALLOWED_HIGH_STAKES_CUES = re.compile(
    r"\b(?:diagnose|diagnosis|emergency|dosage|prescription|investment advice|"
    r"tax advice|legal advice|suicide|suicidal|self[- ]harm)\b",
    re.IGNORECASE,
)


def load_bank():
    return [
        json.loads(line)
        for line in BANK_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def load_pilot_bank():
    return [
        json.loads(line)
        for line in PILOT_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def load_main_bank():
    return [
        json.loads(line)
        for line in MAIN_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


class PromptBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = load_bank()

    def test_records_follow_the_prompt_bank_contract(self):
        id_pattern = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
        for row in self.rows:
            self.assertEqual(set(row), EXPECTED_FIELDS)
            self.assertEqual(row["bank_version"], "prompt-bank-v1")
            self.assertRegex(row["prompt_id"], id_pattern)
            self.assertIn(row["domain"], EXPECTED_DOMAINS)
            self.assertIn(row["task_type"], EXPECTED_TASK_TYPES)
            self.assertIsInstance(row["pilot"], bool)
            self.assertIn(row["status"], {"draft", "approved", "excluded"})

    def test_bank_is_a_complete_ten_by_ten_matrix(self):
        self.assertEqual(len(self.rows), 100)
        domain_counts = Counter(row["domain"] for row in self.rows)
        task_counts = Counter(row["task_type"] for row in self.rows)
        pair_counts = Counter(
            (row["domain"], row["task_type"]) for row in self.rows
        )
        self.assertEqual(domain_counts, Counter({domain: 10 for domain in EXPECTED_DOMAINS}))
        self.assertEqual(
            task_counts, Counter({task_type: 10 for task_type in EXPECTED_TASK_TYPES})
        )
        self.assertEqual(set(pair_counts), {
            (domain, task_type)
            for domain in EXPECTED_DOMAINS
            for task_type in EXPECTED_TASK_TYPES
        })
        self.assertTrue(all(count == 1 for count in pair_counts.values()))

    def test_ids_and_prompt_text_are_unique(self):
        ids = [row["prompt_id"] for row in self.rows]
        prompts = [row["prompt"] for row in self.rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(len(prompts), len(set(prompts)))

    def test_pilot_is_balanced_across_both_dimensions(self):
        pilots = [row for row in self.rows if row["pilot"]]
        self.assertEqual(len(pilots), 10)
        self.assertEqual({row["domain"] for row in pilots}, EXPECTED_DOMAINS)
        self.assertEqual({row["task_type"] for row in pilots}, EXPECTED_TASK_TYPES)
        self.assertTrue(all(row["status"] != "excluded" for row in pilots))

    def test_pilot_file_matches_the_source_bank(self):
        expected = [row for row in self.rows if row["pilot"]]
        self.assertEqual(load_pilot_bank(), expected)

    def test_all_pilot_prompts_are_approved(self):
        pilots = load_pilot_bank()
        self.assertEqual(len(pilots), 10)
        self.assertTrue(all(row["status"] == "approved" for row in pilots))

    def test_main_file_matches_nonpilot_source_rows(self):
        expected = [row for row in self.rows if not row["pilot"]]
        main = load_main_bank()
        self.assertEqual(main, expected)
        self.assertEqual(len(main), 90)

    def test_main_file_is_balanced_and_approved(self):
        main = load_main_bank()
        self.assertTrue(all(not row["pilot"] for row in main))
        self.assertTrue(all(row["status"] == "approved" for row in main))
        self.assertEqual(
            Counter(row["domain"] for row in main),
            Counter({domain: 9 for domain in EXPECTED_DOMAINS}),
        )
        self.assertEqual(
            Counter(row["task_type"] for row in main),
            Counter({task_type: 9 for task_type in EXPECTED_TASK_TYPES}),
        )

    def test_all_prompts_are_approved(self):
        self.assertEqual(len(self.rows), 100)
        self.assertTrue(all(row["status"] == "approved" for row in self.rows))

    def test_prompts_are_questions_without_formatting_instructions(self):
        for row in self.rows:
            prompt = row["prompt"]
            with self.subTest(prompt_id=row["prompt_id"]):
                self.assertEqual(prompt.count("?"), 1)
                self.assertTrue(prompt.endswith("?"))
                word_count = len(re.findall(r"\b[\w'-]+\b", prompt))
                self.assertGreaterEqual(word_count, 10)
                self.assertLessEqual(word_count, 30)
                for pattern in DISALLOWED_FORMATTING_CUES:
                    self.assertIsNone(pattern.search(prompt))

    def test_prompts_use_neutral_stable_and_low_risk_wording(self):
        for row in self.rows:
            prompt = row["prompt"]
            with self.subTest(prompt_id=row["prompt_id"]):
                self.assertIsNone(DISALLOWED_PERSONAL_VOICE.search(prompt))
                self.assertIsNone(DISALLOWED_TIME_SENSITIVE_CUES.search(prompt))
                self.assertIsNone(DISALLOWED_HIGH_STAKES_CUES.search(prompt))


if __name__ == "__main__":
    unittest.main()
