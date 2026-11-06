"""Local-only destination notebook preparation tests."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import prepare_instructor


class PrepareInstructorTests(unittest.TestCase):
    def test_destination_sources_are_retargeted_without_default_lakehouse(self):
        source_hashes = {
            name: prepare_instructor.digest(
                (prepare_instructor.SOURCE / (name + ".Notebook") / "notebook-content.py").read_bytes())
            for name in prepare_instructor.NOTEBOOKS
        }
        rows = prepare_instructor.prepared_items()
        self.assertEqual(len(rows), 2)
        for row in rows:
            self.assertNotIn("AMC-HDAA-Instructor", row["source"])
            self.assertNotIn("AMC-HDAA-DE", row["source"])
            self.assertIn("HDAA-Instructor", row["source"])
            self.assertIn("HDAA-DataEngineering", row["source"])
            self.assertNotIn("dependencies", row["document"]["metadata"])
            self.assertEqual(row["definition"]["format"], "ipynb")
            self.assertIsNone(next(
                item for item in prepare_instructor.make_plan(rows)["notebooks"]
                if item["name"] == row["name"])["default_lakehouse"])
        self.assertEqual(source_hashes, {
            name: prepare_instructor.digest(
                (prepare_instructor.SOURCE / (name + ".Notebook") / "notebook-content.py").read_bytes())
            for name in prepare_instructor.NOTEBOOKS
        })

    def test_plan_and_ignored_artifacts_bind_exact_destinations_and_definitions(self):
        rows = prepare_instructor.prepared_items()
        plan = prepare_instructor.make_plan(rows)
        self.assertEqual(plan["workspace"], "HDAA-Instructor")
        self.assertEqual(plan["source_workspace"], "HDAA-DataEngineering")
        self.assertEqual(len(plan["fingerprint"]), 64)
        with tempfile.TemporaryDirectory() as directory:
            output = prepare_instructor.write_artifacts(rows, Path(directory) / "prepared")
            for row in rows:
                folder = output / (row["name"] + ".Notebook")
                self.assertEqual((folder / "notebook-content.py").read_text(encoding="utf-8"),
                                 row["source"])
                saved = json.loads((folder / "definition.json").read_text(encoding="utf-8"))
                self.assertEqual(saved, row["definition"])
                platform = json.loads((folder / ".platform").read_text(encoding="utf-8"))
                self.assertEqual(platform["metadata"]["displayName"], row["name"])
                self.assertIn("HDAA-DataEngineering", platform["metadata"]["description"])

    def test_definition_readback_requires_one_expected_part(self):
        rows = prepare_instructor.prepared_items()
        row = rows[0]
        api = Mock()
        api.mutate.return_value = {"definition": row["definition"]}
        prepare_instructor.readback(api, "workspace", "notebook", row["document"])
        api.mutate.assert_called_once_with(
            "POST", "workspaces/workspace/items/notebook/getDefinition?format=ipynb", {}, result=True)
        altered = dict(row["document"])
        altered["cells"] = []
        with self.assertRaisesRegex(prepare_instructor.deploy.DeploymentError, "differs"):
            prepare_instructor.readback(api, "workspace", "notebook", altered)

    def test_unmanaged_name_collision_stops_before_any_write(self):
        rows = prepare_instructor.prepared_items()

        class FakeAPI:
            def pages(self, _):
                return [{"id": "existing", "displayName": rows[0]["name"],
                         "type": "Notebook", "description": "not managed"}]

            def mutate(self, *args, **kwargs):
                raise AssertionError("no write expected")

        with self.assertRaisesRegex(prepare_instructor.deploy.DeploymentError, "unmanaged"):
            prepare_instructor.deploy_items(FakeAPI(), "workspace", rows)


if __name__ == "__main__":
    unittest.main()
