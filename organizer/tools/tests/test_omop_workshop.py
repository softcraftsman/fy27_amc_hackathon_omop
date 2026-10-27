"""Synthetic-only regression tests; run with unittest discovery."""

import copy
import hashlib
import sys
import unittest
from collections import Counter
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from omop_workshop import (  # noqa: E402
    PACKAGE_FILES, classify_screening, ready_publication, screening_fixture,
    stable_id, verify_manifest,
)


class ScreeningTests(unittest.TestCase):
    def setUp(self):
        self.patient = {
            "patient_id": "SYNTHETIC-ONLY",
            "birthdate": date(1970, 1, 1),
            "eligibility": "eligible",
            "coverage_start": date(2025, 10, 1),
            "coverage_end": date(2026, 10, 1),
        }

    def event(self, **changes):
        return {
            "patient_id": "SYNTHETIC-ONLY", "event_id": "SYNTHETIC-FIT",
            "date": date(2026, 9, 1), "test": "FIT",
            "intent": "screening", "status": "completed", **changes,
        }

    def classification(self, events=(), **changes):
        return classify_screening({**self.patient, **changes}, events)[0]

    def test_approved_ten_person_fixture_and_distinct_totals(self):
        patients, events = screening_fixture()
        expected = [
            "up_to_date", "potential_gap", "potential_gap", "up_to_date",
            "up_to_date", "unknown", "unknown", "unknown",
            "not_eligible", "not_eligible",
        ]
        actual = [
            classify_screening(
                patient, [e for e in events if e["patient_id"] == patient["patient_id"]]
            )[0] for patient in patients
        ]
        self.assertEqual(actual, expected)
        self.assertEqual(Counter(actual), {
            "up_to_date": 3, "potential_gap": 2, "unknown": 3, "not_eligible": 2,
        })
        self.assertEqual(actual.count("potential_gap") /
                         sum(c in {"up_to_date", "potential_gap"} for c in actual), 0.4)

    def test_completed_year_age_boundaries(self):
        for birth, expected in [
            (date(1981, 10, 1), "potential_gap"),
            (date(1981, 10, 2), "not_eligible"),
            (date(1951, 10, 1), "potential_gap"),
            (date(1950, 10, 2), "potential_gap"),
            (date(1950, 10, 1), "not_eligible"),
        ]:
            with self.subTest(birth=birth):
                self.assertEqual(self.classification(birthdate=birth), expected)

    def test_exclusive_lower_inclusive_upper_and_future_dates(self):
        for when, expected in [
            (date(2025, 9, 30), "potential_gap"),
            (date(2025, 10, 1), "potential_gap"),
            (date(2025, 10, 2), "up_to_date"),
            (date(2026, 10, 1), "up_to_date"),
            (date(2026, 10, 2), "potential_gap"),
        ]:
            with self.subTest(when=when):
                self.assertEqual(self.classification([self.event(date=when)]), expected)
        self.assertEqual(self.classification([
            self.event(date=date(2026, 10, 2), intent="unknown")
        ]), "potential_gap")

    def test_coverage_missing_or_partial_overrides_completed_test(self):
        for changes in [
            {"coverage_start": None}, {"coverage_end": None},
            {"coverage_start": date(2025, 10, 2)},
            {"coverage_end": date(2026, 9, 30)},
        ]:
            with self.subTest(changes=changes):
                self.assertEqual(self.classification([self.event()], **changes), "unknown")
        self.assertEqual(self.classification(
            [self.event()], coverage_start=date(2025, 9, 1),
            coverage_end=date(2026, 11, 1)), "up_to_date")

    def test_eligibility_and_exclusion_have_priority(self):
        self.assertEqual(self.classification(
            [self.event()], eligibility="unknown"), "unknown")
        self.assertEqual(self.classification(
            [self.event()], eligibility="excluded", coverage_start=None), "not_eligible")
        self.assertEqual(self.classification(
            eligibility="unknown", birthdate=date(2010, 1, 1)), "not_eligible")

    def test_diagnostic_other_tests_and_known_noncompletion_do_not_qualify(self):
        for changes in [
            {"intent": "diagnostic"}, {"test": "colonoscopy"},
            {"status": "cancelled"}, {"status": "not_done"},
            {"intent": "diagnostic", "status": "unknown"},
        ]:
            with self.subTest(changes=changes):
                self.assertEqual(self.classification([self.event(**changes)]), "potential_gap")

    def test_unresolved_intent_or_completion_is_unknown(self):
        for changes in [
            {"intent": "unknown"}, {"intent": None},
            {"status": "unknown"}, {"status": None}, {"status": "ordered"},
        ]:
            with self.subTest(changes=changes):
                self.assertEqual(self.classification([self.event(**changes)]), "unknown")

    def test_completed_qualifying_event_overrides_separate_ambiguity(self):
        events = [self.event(), self.event(event_id="SYNTHETIC-AMBIGUOUS", intent="unknown")]
        self.assertEqual(self.classification(events), "up_to_date")
        self.assertEqual(self.classification(list(reversed(events))), "up_to_date")

    def test_identical_event_id_is_deduplicated_and_conflict_rejected(self):
        event = self.event()
        self.assertEqual(classify_screening(self.patient, [event]),
                         classify_screening(self.patient, [event, dict(event)]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            classify_screening(self.patient, [event, self.event(intent="diagnostic")])


class StableIdTests(unittest.TestCase):
    def test_reproducible_positive_namespace_separated_ids(self):
        first = stable_id("synthetic.person", "fictional-1")
        self.assertEqual(first, stable_id("synthetic.person", "fictional-1"))
        self.assertGreater(first, 0)
        self.assertLessEqual(first, 2**63 - 1)
        self.assertNotEqual(first, stable_id("fixture.person", "fictional-1"))
        self.assertNotEqual(first, stable_id("synthetic.visit", "fictional-1"))

    def test_tuple_boundaries_and_separators_cannot_collide(self):
        cases = [("a|b", "c"), ("a", "b|c"), ("ab", "c"), ("a", "bc"),
                 ("a,b", "c"), ('a","b', "c"), ("a", "b", "c")]
        self.assertEqual(len({stable_id("synthetic", *case) for case in cases}), len(cases))

    def test_reject_null_keys_and_missing_namespace(self):
        for namespace, values in [
            ("synthetic", (None,)), ("synthetic", ("a", None)),
            ("", ("a",)), (None, ("a",)),
        ]:
            with self.subTest(namespace=namespace, values=values):
                with self.assertRaises(ValueError):
                    stable_id(namespace, *values)


class PackageAndPublicationTests(unittest.TestCase):
    def manifest(self):
        return {
            "vocabulary_version": "synthetic-test-only",
            "files": {
                f"{name}.csv": {
                    "bytes": len(name.encode()),
                    "sha256": hashlib.sha256(name.encode()).hexdigest(),
                } for name in PACKAGE_FILES
            },
        }

    def test_complete_twelve_file_package_and_identical_pin_accepted(self):
        manifest = self.manifest()
        self.assertEqual(len(manifest["files"]), 12)
        verify_manifest(None, manifest)
        verify_manifest(manifest, copy.deepcopy(manifest))

    def test_missing_or_extra_package_file_rejected(self):
        for change in ("missing", "extra"):
            manifest = self.manifest()
            if change == "missing":
                manifest["files"].pop("CONCEPT.csv")
            else:
                manifest["files"]["UNEXPECTED.csv"] = manifest["files"]["CONCEPT.csv"]
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    verify_manifest(None, manifest)

    def test_invalid_byte_lengths_and_hashes_rejected(self):
        for field, value in [
            ("bytes", 0), ("bytes", -1), ("bytes", True), ("bytes", 1.5),
            ("sha256", ""),
            ("sha256", "a" * 63), ("sha256", "a" * 65),
            ("sha256", "z" * 64), ("sha256", "A" * 64),
        ]:
            manifest = self.manifest()
            manifest["files"]["CONCEPT.csv"][field] = value
            with self.subTest(field=field, value=value):
                with self.assertRaises(ValueError):
                    verify_manifest(None, manifest)

    def test_pin_rejects_hash_size_or_version_change(self):
        previous = self.manifest()
        for change in ("hash", "bytes", "version"):
            current = copy.deepcopy(previous)
            if change == "hash":
                current["files"]["CONCEPT.csv"]["sha256"] = "a" * 64
            elif change == "bytes":
                current["files"]["CONCEPT.csv"]["bytes"] += 1
            else:
                current["vocabulary_version"] += "-changed"
            with self.subTest(change=change):
                with self.assertRaises(ValueError):
                    verify_manifest(previous, current)

    def test_publication_requires_latest_complete_run_and_every_output_lineage(self):
        required = ["cdm.person", "workshop.event_evidence"]
        states = [
            {"sequence": 1, "run_id": "old", "state": "IN_PROGRESS"},
            {"sequence": 2, "run_id": "old", "state": "COMPLETE"},
        ]
        outputs = dict.fromkeys(required, "old")
        self.assertTrue(ready_publication(list(reversed(states)), outputs, required))
        self.assertFalse(ready_publication([], outputs, required))
        for state in ("IN_PROGRESS", "FAILED"):
            with self.subTest(state=state):
                newer = states + [{"sequence": 3, "run_id": "new", "state": state}]
                self.assertFalse(ready_publication(newer, outputs, required))
                self.assertFalse(ready_publication(newer, dict.fromkeys(required, "new"), required))
        for outputs in ({}, {required[0]: "old"}, dict.fromkeys(required, ""),
                        {required[0]: "old", required[1]: "different"}):
            with self.subTest(outputs=outputs):
                self.assertFalse(ready_publication(states, outputs, required))
        states.append({"sequence": 3, "run_id": "old", "state": "FAILED"})
        self.assertFalse(ready_publication(states, dict.fromkeys(required, "old"), required))


if __name__ == "__main__":
    unittest.main()
