import copy
import unittest

from structure_costs.corpus_amendment import build_amended_records
from structure_costs.session_capture import SessionCaptureError, make_corpus_record
from tests.test_session_capture import capture, frozen_settings, prompt_row


class CorpusAmendmentTests(unittest.TestCase):
    def fixtures(self):
        settings = frozen_settings()
        settings["corpus_version"] = "corpus-main-v1"
        prompts = [
            prompt_row("base-01", "Base prompt?"),
            prompt_row("supplemental-01", "Supplemental prompt?"),
        ]
        base_capture = capture("Base prompt?", "base-01")
        supplemental_capture = capture("Supplemental prompt?", "supplemental-01")
        base_record = make_corpus_record(prompts[0], base_capture, settings)
        return settings, prompts, base_capture, supplemental_capture, base_record

    def test_builds_new_version_without_relabeling_collection_settings(self):
        settings, prompts, base_capture, supplemental_capture, base_record = self.fixtures()
        records = build_amended_records(
            prompts,
            {"base-01": base_capture},
            {"supplemental-01": supplemental_capture},
            [base_record],
            settings,
            amendment_id="amendment-test",
            base_version="corpus-main-v1",
            new_version="corpus-main-v1-amendment-test",
            expected_supplemental_ids=("supplemental-01",),
        )
        self.assertEqual([row["record_id"] for row in records], ["base-01", "supplemental-01"])
        self.assertEqual(
            {row["metadata"]["corpus_version"] for row in records},
            {"corpus-main-v1-amendment-test"},
        )
        self.assertEqual(
            records[0]["metadata"]["collection_settings_sha256"],
            base_record["metadata"]["collection_settings_sha256"],
        )
        self.assertEqual(records[0]["metadata"]["source_capture_batch"], "main-v1")
        self.assertEqual(
            records[1]["metadata"]["source_capture_batch"],
            "main-v1-supplemental-2026-11-04",
        )

    def test_rejects_unapproved_supplemental_scope(self):
        settings, prompts, base_capture, supplemental_capture, base_record = self.fixtures()
        with self.assertRaisesRegex(SessionCaptureError, "approved amendment"):
            build_amended_records(
                prompts,
                {"base-01": base_capture},
                {"supplemental-01": supplemental_capture},
                [copy.deepcopy(base_record)],
                settings,
                amendment_id="amendment-test",
                base_version="corpus-main-v1",
                new_version="corpus-main-v1-amendment-test",
                expected_supplemental_ids=("different-01",),
            )

    def test_rejects_capture_overlap(self):
        settings, prompts, base_capture, supplemental_capture, base_record = self.fixtures()
        with self.assertRaisesRegex(SessionCaptureError, "overlap"):
            build_amended_records(
                prompts,
                {"base-01": base_capture, "supplemental-01": supplemental_capture},
                {"supplemental-01": supplemental_capture},
                [copy.deepcopy(base_record)],
                settings,
                amendment_id="amendment-test",
                base_version="corpus-main-v1",
                new_version="corpus-main-v1-amendment-test",
                expected_supplemental_ids=("supplemental-01",),
            )


if __name__ == "__main__":
    unittest.main()
