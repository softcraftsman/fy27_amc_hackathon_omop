"""Regression checks for a shared Git root with non-destructive verification."""

import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid


TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("verify_platform", TOOLS / "verify_platform.py")
verify = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verify)


class SharedWorkspaceVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.workspace = self.root / "fabric_workspace"
        self.generator = SimpleNamespace(
            MODELING_ROOT=self.workspace,
            DEFAULT_TARGET={"workspace": "reference", "lakehouse": "Gold",
                            "server": "reference.example", "database": "GoldDatabase"},
            NAMESPACE=uuid.NAMESPACE_URL,
            resolve_target=lambda argv: {},
            apply_target=lambda target: None,
            generate_artifacts=self.render,
        )
        self.render()
        self.notebook = self.workspace / "Example.Notebook" / "notebook-content.py"
        self.notebook.parent.mkdir()
        self.notebook.write_text("unchanged = True\n", encoding="utf-8")

    def render(self):
        root = self.generator.MODELING_ROOT
        model = root / "Example.SemanticModel" / "definition.tmdl"
        ontology = root / "Example.Ontology" / "definition.json"
        model.parent.mkdir(parents=True, exist_ok=True)
        ontology.parent.mkdir(parents=True, exist_ok=True)
        model.write_text("model Example\n", encoding="utf-8")
        ontology.write_text("{}", encoding="utf-8")

    def snapshot(self):
        return {path.relative_to(self.workspace): path.read_bytes()
                for path in self.workspace.rglob("*") if path.is_file()}

    def check_determinism(self):
        result = verify.Results(False)
        with patch.object(verify, "WORKSPACE_ROOT", self.workspace), \
                patch.object(verify, "load_generator_module", return_value=self.generator), \
                contextlib.redirect_stdout(io.StringIO()):
            verify.check_generator_determinism(result)
        return result

    def test_comparison_preserves_all_workspace_files_and_notebook_identity(self):
        before = self.snapshot()
        identity = self.notebook.stat().st_ino
        result = self.check_determinism()
        self.assertFalse(result.failures)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.notebook.stat().st_ino, identity)

    def test_detects_model_drift_without_overwriting_local_edits(self):
        model = self.workspace / "Example.SemanticModel" / "definition.tmdl"
        model.write_text("model LocallyEdited\n", encoding="utf-8")
        before = self.snapshot()
        result = self.check_determinism()
        self.assertTrue(any("generator-determinism" in failure for failure in result.failures))
        self.assertEqual(self.snapshot(), before)

    def test_generator_failure_does_not_touch_workspace(self):
        before = self.snapshot()
        with patch.object(self.generator, "generate_artifacts", side_effect=ValueError("failed render")):
            result = self.check_determinism()
        self.assertTrue(any("generator-runs" in failure for failure in result.failures))
        self.assertEqual(self.snapshot(), before)

    def test_amc_renames_preserve_item_and_connection_lineage_identities(self):
        generator = verify.load_generator_module()
        names = {
            "AMC Shared Foundation": ("SemanticModel", "Multi-AMC Shared Foundation"),
            "AMC CMS Stars Reference": ("SemanticModel", "Multi-AMC CMS Stars Reference"),
            "AMC_Shared_Ontology": ("Ontology", "MultiAMC_Shared_Ontology"),
        }
        with patch.object(generator, "MODELING_ROOT", self.workspace):
            generator.generate_artifacts()
            first = self.snapshot()
            generator.generate_artifacts()
            self.assertEqual(first, self.snapshot())
        for name, (kind, previous_name) in names.items():
            folder = self.workspace / f"{name}.{kind}"
            metadata = json.loads((folder / ".platform").read_text(encoding="utf-8"))
            self.assertEqual(metadata["metadata"]["displayName"], name)
            self.assertEqual(metadata["config"]["logicalId"],
                             generator.stable_uuid(f"{kind}:{previous_name}"))
            if kind == "SemanticModel":
                expression = (folder / "definition" / "expressions.tmdl").read_text(encoding="utf-8")
                self.assertIn(generator.stable_uuid("expression:" + previous_name), expression)
        self.assertEqual(self.notebook.read_text(encoding="utf-8"), "unchanged = True\n")

    def test_portability_still_checks_notebooks_beside_exempt_model_items(self):
        reference = str(uuid.uuid4())
        self.notebook.write_text(f"workspace_id = '{reference}'\n", encoding="utf-8")
        model = self.workspace / "Example.SemanticModel" / "binding.json"
        model.write_text(f'{{"workspace_id": "{reference}"}}', encoding="utf-8")
        result = verify.Results(False)
        with patch.object(verify, "REPO_ROOT", self.root), \
                patch.object(verify, "WORKSPACE_ROOT", self.workspace), \
                contextlib.redirect_stdout(io.StringIO()):
            verify.check_portability(result, self.generator)
        failures = [failure for failure in result.failures if "no-stray-tenant-guids" in failure]
        self.assertEqual(len(result.failures), 1)
        self.assertEqual(len(failures), 1)
        self.assertIn("Example.Notebook", failures[0])
        self.assertNotIn("Example.SemanticModel", failures[0])


if __name__ == "__main__":
    unittest.main()
