"""Offline artifact regeneration tests using disposable repository-local copies."""

import json
import shutil
import sys
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import generate_omop_artifacts as generator  # noqa: E402


class ConfigurationRegenerationTests(unittest.TestCase):
    def setUp(self):
        self.copy = generator.ROOT / f".artifact-regression-{uuid.uuid4().hex}"
        self.addCleanup(shutil.rmtree, self.copy, ignore_errors=True)
        shutil.copytree(generator.LIBRARY, self.copy)
        patcher = patch.object(generator, "LIBRARY", self.copy)
        patcher.start()
        self.addCleanup(patcher.stop)

    def read(self, relative):
        return json.loads((self.copy / relative).read_text(encoding="utf-8"))

    def save(self, relative, value):
        (self.copy / relative).write_text(json.dumps(value), encoding="utf-8")

    def regenerate_twice(self):
        generator.generate_configuration()
        before = {path: path.read_bytes() for path in self.copy.rglob("*.json")}
        generator.generate_configuration()
        self.assertEqual(before, {path: path.read_bytes() for path in self.copy.rglob("*.json")})

    def test_preserves_reviewed_target_defaults_custom_values_and_baseline(self):
        definition = self.read("variables.json")
        defaults = {entry["name"]: entry for entry in definition["variables"]}
        defaults["omop_assessment_date"]["value"] = "2026-09-25"
        defaults["omop_assessment_date"]["note"] = "Reviewed default date."
        self.save("variables.json", definition)
        target_path = Path("valueSets") / "AMC-HDAA-DE.json"
        target = self.read(target_path)
        reviewed = {
            "omop_assessment_date": "2026-09-30",
            "synthea_reference_date": "20260930",
            "synthea_patients_per_market": 275,
            "synthea_markets": '[{"city":"Reviewed City","seed":771}]',
            "synthea_force_reload": True,
            "omop_enabled": False,
        }
        target["variableOverrides"] = [
            entry for entry in target["variableOverrides"] if entry["name"] not in reviewed
        ] + [{"name": name, "value": value} for name, value in reviewed.items()]
        target["variableOverrides"].append({
            "name": "custom_review_setting", "value": "preserve",
            "note": "Additional metadata must survive.",
        })
        target["variableOverrides"] = [
            entry for entry in target["variableOverrides"]
            if entry["name"] != "omop_vocabulary_version"
        ]
        self.save(target_path, target)
        original_sets = {
            path.name: json.loads(path.read_text(encoding="utf-8"))
            for path in (self.copy / "valueSets").glob("*.json")
            if path.name != target_path.name
        }
        settings = self.read("settings.json")
        self.regenerate_twice()
        actual = self.read(target_path)
        overrides = {entry["name"]: entry["value"] for entry in actual["variableOverrides"]}
        values = {**{name: entry["value"] for name, entry in defaults.items()}, **overrides}
        for name, value in reviewed.items():
            self.assertEqual(values[name], value, name)
        self.assertIn(target["variableOverrides"][-1], actual["variableOverrides"])
        self.assertEqual(values["omop_vocabulary_version"], defaults["omop_vocabulary_version"]["value"])
        self.assertNotIn("omop_vocabulary_version", overrides)
        self.assertNotIn("synthea_force_reload", overrides)
        self.assertNotIn("omop_enabled", overrides)
        self.assertEqual(self.read("variables.json"), definition)
        self.assertEqual(self.read("settings.json"), settings)
        for name, value in original_sets.items():
            actual_set = self.read(Path("valueSets") / name)
            self.assertEqual(
                {**{key: entry["value"] for key, entry in defaults.items()},
                 **{entry["name"]: entry["value"] for entry in actual_set["variableOverrides"]}},
                {**{key: entry["value"] for key, entry in defaults.items()},
                 **{entry["name"]: entry["value"] for entry in value["variableOverrides"]}},
            )

    def test_first_creation_adds_proposed_target_and_missing_definitions_only(self):
        target_path = self.copy / "valueSets" / "AMC-HDAA-DE.json"
        target_path.unlink()
        definition = self.read("variables.json")
        definition["variables"] = [
            entry for entry in definition["variables"] if entry["name"] != "omop_enabled"
        ]
        self.save("variables.json", definition)
        baseline_path = Path("valueSets") / "FauxUni.json"
        baseline = self.read(baseline_path)
        baseline["variableOverrides"] = [
            entry for entry in baseline["variableOverrides"] if entry["name"] != "omop_enabled"
        ]
        self.save(baseline_path, baseline)
        self.regenerate_twice()
        target = {
            entry["name"]: entry["value"]
            for entry in self.read(Path("valueSets") / "AMC-HDAA-DE.json")["variableOverrides"]
        }
        self.assertTrue(target["omop_enabled"])
        self.assertFalse(target["synthea_force_reload"])
        self.assertEqual(target["synthea_reference_date"], "20261001")
        self.assertEqual(target["environment_name"], "AMC-HDAA-DE")
        baseline_values = {
            entry["name"]: entry["value"]
            for entry in self.read(baseline_path)["variableOverrides"]
        }
        self.assertNotIn("omop_enabled", baseline_values)
        defaults = {entry["name"]: entry["value"] for entry in self.read("variables.json")["variables"]}
        self.assertIs(defaults["omop_enabled"], False)

    def test_removes_redundant_overrides_and_keeps_inheriting_changed_defaults(self):
        baseline_path = Path("valueSets") / "FauxUni.json"
        baseline = self.read(baseline_path)
        baseline["variableOverrides"] = [
            {"name": "synthea_patients_per_market", "value": 1000},
            {"name": "omop_enabled", "value": False},
        ]
        self.save(baseline_path, baseline)
        target_path = Path("valueSets") / "AMC-HDAA-DE.json"
        target = self.read(target_path)
        target["variableOverrides"] = []
        self.save(target_path, target)
        self.regenerate_twice()
        self.assertEqual(self.read(baseline_path)["variableOverrides"], [])
        self.assertEqual(self.read(target_path)["variableOverrides"], [])
        definition = self.read("variables.json")
        for entry in definition["variables"]:
            if entry["name"] == "synthea_patients_per_market":
                entry["value"] = 2000
        self.save("variables.json", definition)
        self.regenerate_twice()
        self.assertEqual(self.read(baseline_path)["variableOverrides"], [])
        self.assertEqual(self.read(target_path)["variableOverrides"], [])


class PureRenderingTests(unittest.TestCase):
    def test_notebook_rendering_is_deterministic_and_does_not_write(self):
        with patch.object(generator, "write", side_effect=AssertionError("unexpected write")):
            first = generator.render_notebooks()
            second = generator.render_notebooks()
        self.assertEqual(first, second)
        self.assertEqual(len(first), 4)
        for path, source in first.items():
            if path.name == "notebook-content.py":
                compile(source, str(path), "exec")


if __name__ == "__main__":
    unittest.main()
