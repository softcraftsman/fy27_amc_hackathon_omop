"""Regression checks for a shared Git root with non-destructive verification."""

import ast
import contextlib
import importlib.util
import io
import json
import re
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


class NotebookProvenanceTests(unittest.TestCase):
    def check_provenance(self, notebook, function, synthetic_frames):
        path = TOOLS.parents[1] / "fabric_workspace" / f"{notebook}.Notebook" / "notebook-content.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        definition = next(node for node in tree.body
                          if isinstance(node, ast.FunctionDef) and node.name == function)

        class Frame(dict):
            def withColumn(self, name, value):
                self[name] = value
                return self

        namespace = {
            "DataFrame": Frame, "SYNTHETIC_VERSION": "test-generation",
            "MODEL_VERSION": "test-model", "PUBLICATION_RUN_ID": "test-publication",
            "F": SimpleNamespace(lit=lambda value: value, current_timestamp=lambda: "timestamp"),
        }
        exec(compile(ast.Module(body=[definition], type_ignores=[]), str(path), "exec"), namespace)
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == function]
        self.assertTrue(calls)
        for call in calls:
            frame_name = ast.unparse(call.args[0])
            with self.subTest(notebook=notebook, frame=frame_name, line=call.lineno):
                frame = Frame()
                args = [frame] + [argument.value if isinstance(argument, ast.Constant) else "fixture"
                                  for argument in call.args[1:]]
                kwargs = {keyword.arg: ast.literal_eval(keyword.value) for keyword in call.keywords}
                actual = namespace[function](*args, **kwargs)
                expected = frame_name in synthetic_frames or args[1] == "Multi-AMC synthetic generator"
                self.assertIs(actual["is_synthetic"], expected)
                if function == "add_provenance":
                    self.assertEqual(actual["generation_version"], "test-generation" if expected else None)
                else:
                    self.assertEqual(actual["publication_run_id"], "test-publication")
        with self.assertRaises(TypeError):
            namespace[function](Frame(), "Synthea", "patients")

    def test_silver_synthea_and_derived_rows_are_synthetic_but_cms_is_not(self):
        self.check_provenance("04 - Build Source-Separated Silver", "add_provenance", {
            "source", "provider_reference", "diagnosis_classification", "service_line_mapping",
        })

    def test_gold_synthea_facts_and_dimensions_keep_synthetic_provenance(self):
        self.check_provenance("05 - Build Gold Dimensional Model", "gold_provenance", {
            "dim_date", "dim_patient", "dim_organization", "dim_facility", "dim_service_line",
            "dim_provider", "dim_diagnosis", "dim_payer", "fact_readmission", "fact_mortality",
            "fact_hcahps", "fact_patient_safety", "fact_preventive_care", "fact_access_effectiveness",
        })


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

    def test_direct_lake_models_use_onelake_data_lake_expression(self):
        generator = verify.load_generator_module()
        with patch.object(generator, "MODELING_ROOT", self.workspace):
            generator.generate_artifacts()
        expected_source = (
            "https://onelake.dfs.fabric.microsoft.com/"
            f"{generator.SOURCE_WORKSPACE_ID}/{generator.GOLD_LAKEHOUSE_ID}"
        )
        for name in ("AMC Shared Foundation", "AMC CMS Stars Reference"):
            root = self.workspace / f"{name}.SemanticModel" / "definition"
            expression = (root / "expressions.tmdl").read_text(encoding="utf-8")
            self.assertIn("AzureStorage.DataLake", expression)
            self.assertIn(expected_source, expression)
            self.assertNotIn("Sql.Database(", expression)

    def test_generation_two_ontology_preserves_entities_properties_and_source_bindings(self):
        generator = verify.load_generator_module()
        root = self.workspace / "AMC_Shared_Ontology.Ontology"
        legacy = root / "EntityTypes" / "old" / "definition.json"
        legacy.parent.mkdir(parents=True)
        legacy.write_text("{}", encoding="utf-8")
        with patch.object(generator, "MODELING_ROOT", self.workspace):
            generator.create_ontology()
        self.assertFalse(legacy.exists())
        self.assertFalse(list(root.rglob("*.json")))
        self.assertIn("compatibilityLevel: 1000000", (root / "database.tmdl").read_text())
        model = (root / "model.tmdl").read_text()
        self.assertIn("ref namespace default", model)
        self.assertIn("ref namespace usertypes", model)
        self.assertEqual((root / "namespaces" / "default.tmdl").read_text(),
                         "namespace default\n\tlineageTag: default\n")
        expected_tables = set()
        for entity, (table, properties, key, label) in generator.ONTOLOGY_ENTITIES.items():
            expected_tables.add(table)
            text = (root / "entities" / f"usertypes#{entity}.tmdl").read_text()
            self.assertIn(f"ref entity usertypes#{entity}\n", model)
            self.assertIn(f"\tbackingTable: {table}\n", text)
            self.assertIn(f"\tkeyProperty: {key}\n", text)
            self.assertIn(f"annotation AMC_DisplayNameProperty = {label}", text)
            blocks = re.findall(r"\tproperty (\w+)\n(.*?)(?=\n\tproperty |\Z)", text, re.S)
            self.assertEqual([name for name, _ in blocks], properties)
            types = dict(generator.TABLES[table][1])
            table_text = (root / "tables" / f"{table}.tmdl").read_text()
            self.assertIn(f"ref table {table}\n", model)
            self.assertIn(f"schemaName: {generator.TABLES[table][0]}", table_text)
            self.assertIn(f"entityName: {table}", table_text)
            self.assertIn("mode: directLake", table_text)
            self.assertIn(f"annotation ONT_WorkspaceId = {generator.SOURCE_WORKSPACE_ID}", table_text)
            self.assertIn(f"annotation ONT_ItemId = {generator.GOLD_LAKEHOUSE_ID}", table_text)
            self.assertIn("annotation ONT_ItemKind = Lakehouse", table_text)
            key_block = re.search(rf"\tcolumn {key}\n(.*?)(?=\n\tcolumn |\n\tpartition )",
                                  table_text, re.S)[1]
            self.assertIn("\t\tisKey\n", key_block)
            self.assertNotIn("dataCategory: Time", table_text)
            self.assertNotIn("\tmeasure ", table_text)
            for name, block in blocks:
                self.assertIn(f"dataType: {generator.tmdl_type(types[name])}", block)
                self.assertIn(f"valueColumn: {table}.{name}", block)
                self.assertIn(f"\tcolumn {name}\n", table_text)
        self.assertEqual({path.stem for path in (root / "tables").glob("*.tmdl")}, expected_tables)
        self.assertEqual(len(list((root / "entities").glob("*.tmdl"))),
                         len(generator.ONTOLOGY_ENTITIES))
        expression = (root / "expressions.tmdl").read_text()
        self.assertIn(
            f'Sql.Database("{generator.GOLD_SQL_SERVER}", "{generator.GOLD_DATABASE}")',
            expression)
        self.assertNotIn("AzureStorage.DataLake", expression)
        date_table = generator.table_tmdl("dim_date")
        self.assertIn("dataCategory: Time", date_table)
        self.assertIn("\tcolumn full_date\n\t\tdataType: dateTime", date_table)
        full_date = re.search(r"\tcolumn full_date\n(.*?)(?=\n\tcolumn )", date_table, re.S)[1]
        self.assertIn("\t\tisKey\n", full_date)
        self.assertEqual(self.notebook.read_text(), "unchanged = True\n")

    def test_generation_two_relationships_preserve_contextualization_joins_and_direction(self):
        generator = verify.load_generator_module()
        with patch.object(generator, "MODELING_ROOT", self.workspace):
            generator.create_ontology()
        root = self.workspace / "AMC_Shared_Ontology.Ontology"
        joins = (root / "relationships.tmdl").read_text()
        relationships = (root / "entityRelationships.tmdl").read_text()
        join_blocks = dict(re.findall(r"relationship '([^']+)'\n(.*?)(?=\nrelationship |\Z)",
                                      joins, re.S))
        entity_blocks = dict(re.findall(
            r"entityRelationship usertypes#(\w+)\n(.*?)(?=\nentityRelationship |\Z)",
            relationships, re.S))
        self.assertEqual(len(join_blocks), len(generator.ONTOLOGY_RELATIONSHIPS))
        self.assertEqual(len(entity_blocks), len(generator.ONTOLOGY_RELATIONSHIPS))
        for name, source, target, binding, source_column, target_column in generator.ONTOLOGY_RELATIONSHIPS:
            block = entity_blocks[name.replace(" ", "_")]
            self.assertIn(f"fromEntity: usertypes#{source}\n", block)
            self.assertIn(f"toEntity: usertypes#{target}\n", block)
            relationship_id = re.search(r"relationship: '([^']+)'", block)[1]
            join = join_blocks[relationship_id]
            self.assertEqual("\tisActive: false" in join,
                             name == "Provider belongs to Service Line")
            source_table, _, source_key, _ = generator.ONTOLOGY_ENTITIES[source]
            target_table, _, target_key, _ = generator.ONTOLOGY_ENTITIES[target]
            if binding == source_table:
                expected_from = f"{binding}.{target_column}"
                expected_to = f"{target_table}.{target_key}"
            else:
                expected_from = f"{binding}.{source_column}"
                expected_to = f"{source_table}.{source_key}"
            self.assertIn(f"fromColumn: {expected_from}\n", join)
            self.assertIn(f"toColumn: {expected_to}", join)
            for endpoint in (expected_from, expected_to):
                table, column = endpoint.split(".")
                self.assertIn(column, dict(generator.TABLES[table][1]))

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
