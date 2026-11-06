"""Portable setup tests use fake Fabric/Power BI services; never run live jobs."""
import base64
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch


TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
spec = importlib.util.spec_from_file_location("portable_setup", TOOLS / "portable_setup.py")
portable = importlib.util.module_from_spec(spec)
spec.loader.exec_module(portable)
deploy = portable.deploy


class FakeFabric:
    apply = True
    timeout = 60
    skill = "pipeline-migration"

    def __init__(self):
        self.items, self.definitions, self.jobs, self.calls = [], {}, {}, []
        self.workspace = "Target Workshop"
        self.ticks = 0
        self.fail_job = False
        self.ambiguous = False

    def clock(self):
        return self.ticks

    def sleep(self, seconds):
        self.ticks += seconds

    def url(self, path):
        return deploy.Fabric.url(path)

    def pages(self, path):
        if path == "workspaces":
            return [{"id": "target-workspace", "displayName": self.workspace}]
        if path == "capacities":
            return [{"id": "capacity", "state": "Active", "sku": "F8"}]
        if path.endswith("/items"):
            return self.items.copy()
        if path.endswith("/jobs/instances"):
            return self.jobs.get(path.split("/")[3], []).copy()
        raise AssertionError(path)

    def get(self, path):
        if "/lakehouses/" in path:
            return {"properties": {"defaultSchema": "dbo", "sqlEndpointProperties": {
                "id": "target-endpoint", "provisioningStatus": "Success",
                "connectionString": "target.datawarehouse.fabric.microsoft.com",
            }}}
        if "/jobs/instances/" in path:
            return next(job for job in self.jobs[path.split("/")[3]] if job["id"] == path.rsplit("/", 1)[-1])
        if "/ontologies/" in path:
            return {"properties": {"generation": 2}}
        return {"capacityId": "capacity"}

    def mutate(self, method, path, body, result=False):
        self.calls.append((method, path, body))
        if path.split("?")[0].endswith("/getDefinition"):
            if "/notebooks/" in path:
                if not path.endswith("?format=ipynb"):
                    return {"definition": {"parts": [deploy.part("notebook-content.py", "# Fabric notebook")]}}
            return {"definition": self.definitions[path.split("/")[3]]}
        if path.endswith("/updateDefinition"):
            self.definitions[path.split("/")[3]] = body["definition"]
            return {}
        if method == "PATCH":
            item = next(item for item in self.items if item["id"] == path.rsplit("/", 1)[-1])
            item.update(body)
            return item
        kind = {"items": body.get("type"), "semanticModels": "SemanticModel",
                "reports": "Report", "dataAgents": "DataAgent", "notebooks": "Notebook",
                "ontologies": "Ontology"}[path.rsplit("/", 1)[-1]]
        item = {"id": "item-" + str(len(self.items) + 1), "displayName": body["displayName"],
                "type": kind, "description": body["description"]}
        self.items.append(item)
        if "definition" in body:
            self.definitions[item["id"]] = body["definition"]
        return item

    def request(self, method, path, body):
        self.calls.append((method, path, body))
        if self.ambiguous:
            raise deploy.DeploymentError("Accepted response lost")
        item_id = path.split("/")[3]
        started = datetime.now(timezone.utc) - timedelta(seconds=10)
        ended = started + timedelta(seconds=5)
        job = {"id": "job-" + item_id, "status": "Failed" if self.fail_job else "Completed",
               "jobType": "Pipeline" if "jobType=Pipeline" in path else "RunNotebook",
               "startTimeUtc": started.isoformat(), "endTimeUtc": ended.isoformat()}
        self.jobs.setdefault(item_id, []).append(job)
        if job["jobType"] == "Pipeline" and not self.fail_job:
            params = body["executionData"]["parameters"]
            definition = self.definitions[item_id]
            pipeline = json.loads(base64.b64decode(definition["parts"][0]["payload"]))
            for number in range(params["startStep"], params["endStep"] + 1):
                notebook = pipeline["properties"]["activities"][number]["typeProperties"]["ifTrueActivities"][0]
                notebook_id = notebook["typeProperties"]["notebookId"]
                self.jobs.setdefault(notebook_id, []).append({
                    **job, "id": "child-" + notebook_id, "jobType": "PipelineRunNotebook",
                    "startTimeUtc": (started + timedelta(seconds=1)).isoformat(),
                    "endTimeUtc": (ended - timedelta(seconds=1)).isoformat(),
                })
        return 202, {"location": deploy.API + "/" + path.split("?")[0] + "/" + job["id"]}, {}


class FakePowerBI:
    queries = []
    responses = []
    refresh_posts = 0

    def __init__(self, _):
        pass

    url = staticmethod(portable.PowerBI.url)
    refresh_location = staticmethod(portable.PowerBI.refresh_location)

    def request(self, method, path, body):
        type(self).refresh_posts += 1
        return 202, {"location": self.url(path) + "/00000000-0000-0000-0000-000000000001"}, {}

    def get(self, _):
        return {"status": "Completed"}

    def get_query(self, workspace, model, dax):
        self.queries.append((workspace, model, dax))
        if self.responses:
            return self.responses.pop(0)
        return {"results": [{"tables": [{"rows": [{"[check]": True}]}]}]}


class PortableSetupTests(unittest.TestCase):
    def test_refresh_location_uses_canonical_host_and_rejects_wrong_resource(self):
        base = "groups/workspace/datasets/model/refreshes"
        request_id = "00000000-0000-0000-0000-000000000001"
        path = "/v1.0/myorg/" + base + "/" + request_id
        self.assertEqual(portable.PowerBI.refresh_location(
            base, "https://regional.example.com" + path), portable.PowerBI.url(base + "/" + request_id))
        for location in [
            "http://regional.example.com" + path,
            "https://regional.example.com" + path + "?token=unexpected",
            "https://regional.example.com" + path.replace("/model/", "/other/"),
            "https://user@regional.example.com" + path,
            "https://regional.example.com" + path + "/extra",
        ]:
            with self.subTest(location=location), self.assertRaises(deploy.DeploymentError):
                portable.PowerBI.refresh_location(base, location)

    def test_cms_api_alias_deploys_canonical_direct_mode(self):
        config = json.loads(self.config.read_text())
        for mode in ["api", "direct", "staged"]:
            config["variables"]["cms_source_mode"] = mode
            self.config.write_text(json.dumps(config))
            _, _, variables = portable.configuration(self.config)
            self.assertEqual(variables["cms_source_mode"], "direct" if mode == "api" else mode)
        config["variables"]["cms_source_mode"] = "invalid"
        self.config.write_text(json.dumps(config))
        with self.assertRaisesRegex(deploy.DeploymentError, "direct or staged"):
            portable.configuration(self.config)

    def test_operator_capacity_confirmation_skips_capacity_api(self):
        api = FakeFabric()
        setup = portable.Setup(api, {"workspace": api.workspace, "capacity_confirmed": True},
                               {}, {}, {}, Path("unused"))
        original_pages = api.pages
        def pages(path):
            if path == "capacities":
                raise AssertionError("Capacity listing must not be called")
            return original_pages(path)
        with patch.object(api, "pages", side_effect=pages):
            result = setup.discover()
        self.assertEqual(result["capacity_verification"], "operator-confirmed")
        self.assertNotIn("capacity_active", result)
        self.assertNotIn("capacity_sku", result)
        self.assertEqual(api.calls, [])

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.folder = Path(self.temporary.name)
        self.config = self.folder / "target.json"
        self.config.write_text(json.dumps({
            "workspace": "Target Workshop",
            "variables": {
                "omop_athena_url": "https://target.blob.core.windows.net/athena",
                "omop_vocabulary_version": "test-reviewed-release",
                "synthea_reference_date": "20261001", "cms_source_mode": "api",
                "cms_staged_package": "",
            },
        }))
        self.args = SimpleNamespace(
            pipeline="data", config=self.config, steps=None,
            start_step=1, end_step=7, initialize_baseline=True, run_label="initial",
            timeout_seconds=60, sql_transport="odbc", ontology_preview_sha256=None,
            confirm_ontology=None, state_directory=self.folder / "state", cms_source_directory=None,
        )
        self.plan, variables, values, notebooks = portable.build_plan(self.args)
        self.api = FakeFabric()
        self.setup = portable.Setup(self.api, self.plan, variables, values, notebooks,
                                    self.args.state_directory, gold_check=lambda *args: True)
        self.setup.discover()
        self.setup.receipts.folder.mkdir(parents=True)
        FakePowerBI.queries, FakePowerBI.responses, FakePowerBI.refresh_posts = [], [], 0

    def data(self):
        self.setup.provision()
        self.setup.deploy_data()
        self.setup.run_data()

    def lab(self):
        self.data()
        self.setup.prepare_lab()

    def test_planning_is_offline_and_changes_fingerprint_with_target_and_range(self):
        with patch.object(portable.State, "save", side_effect=AssertionError("write")), \
                patch.object(deploy, "azure_token", side_effect=AssertionError("auth")):
            first = portable.build_plan(self.args)[0]["fingerprint"]
            self.args.start_step = 6
            second = portable.build_plan(self.args)[0]["fingerprint"]
        self.assertNotEqual(first, second)
        self.assertEqual(self.setup.values["environment_name"], self.api.workspace)
        self.assertEqual(self.setup.values["omop_athena_url"], "https://target.blob.core.windows.net/athena")
        self.assertNotIn("fuusncstorage", json.dumps(self.setup.values))

    def test_cli_plans_default_partial_and_ontology_sequences_without_auth_or_service_calls(self):
        cases = [
            (["data"], ["provision", "deploy"]),
            (["data", "--steps", "run", "--start-step", "6", "--end-step", "7"], ["run"]),
            (["consumers"], ["lab", "models", "reports", "agents", "ontology-preview", "validate"]),
            (["consumers", "--steps", "ontology-apply", "--ontology-preview-sha256", "reviewed-preview",
              "--confirm-ontology", "yes"], ["ontology-apply"]),
        ]
        with patch.object(deploy, "azure_token", side_effect=AssertionError("auth")), \
                patch.object(deploy, "Fabric", side_effect=AssertionError("service")), \
                patch.object(portable.State, "save", side_effect=AssertionError("state write")):
            for arguments, expected in cases:
                with self.subTest(arguments=arguments), redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(portable.main([*arguments, "--config", str(self.config)]), 0)
                    plan = json.loads(output.getvalue())
                    self.assertEqual(plan["steps"], expected)
                    self.assertEqual(len(plan["fingerprint"]), 64)

    def test_requires_explicit_source_settings_and_rejects_tokens_or_unknown_variables(self):
        config = json.loads(self.config.read_text())
        for change in (
            {"omop_athena_url": "https://target.blob.core.windows.net/athena?sig=not-a-secret"},
            {"misspelled_variable": "value"},
            {"omop_enabled": "true"},
        ):
            changed = json.loads(json.dumps(config))
            changed["variables"].update(change)
            self.config.write_text(json.dumps(changed))
            with self.assertRaises(deploy.DeploymentError):
                portable.build_plan(self.args)

    def test_pipeline_chains_all_seven_success_only_and_disables_automatic_retries(self):
        pipeline = portable.data_pipeline("new-ws", {n: f"new-nb-{n}" for n in range(1, 8)})["properties"]
        self.assertFalse(pipeline["parameters"]["allowDataWrites"]["defaultValue"])
        activities = pipeline["activities"]
        self.assertEqual(activities[0]["typeProperties"]["ifFalseActivities"][0]["type"], "Fail")
        for number in range(1, 8):
            step = activities[number]
            self.assertEqual(step["dependsOn"], [{"activity": activities[number - 1]["name"],
                                                  "dependencyConditions": ["Succeeded"]}])
            self.assertEqual(step["typeProperties"]["ifFalseActivities"], [])
            run = step["typeProperties"]["ifTrueActivities"][0]
            self.assertEqual(run["typeProperties"]["notebookId"], f"new-nb-{number}")
            self.assertEqual(run["typeProperties"]["workspaceId"], "new-ws")
            self.assertEqual(run["policy"]["retry"], 0)
            self.assertTrue(run["policy"]["secureOutput"])
        self.assertEqual(activities[6]["typeProperties"]["ifTrueActivities"][0]["typeProperties"]
                         ["notebookParameters"]["stage"]["value"], "build")

    def test_data_execution_binds_success_to_current_revisions_and_reuses_receipt(self):
        self.data()
        self.assertIsNotNone(self.setup.baseline_complete())
        count = len([call for call in self.api.calls if "?jobType=Pipeline" in call[1]])
        self.setup.run_data()
        self.assertEqual(count, len([call for call in self.api.calls if "?jobType=Pipeline" in call[1]]))
        self.assertEqual(self.setup.receipts.data["data:initial"]["range"], [1, 7])

    def test_reused_run_label_cannot_monitor_different_parameters(self):
        self.data()
        self.setup.plan["range"] = [6, 7]
        with self.assertRaisesRegex(deploy.DeploymentError, "another range"):
            self.setup.run_data()

    def test_pipeline_baseline_still_requires_current_revision_proof(self):
        self.data()
        self.setup.variables = {**self.setup.variables, "reviewed_test_change": True}
        self.setup.provision()
        with self.assertRaisesRegex(deploy.DeploymentError, "reviewed deployed revision"):
            self.setup.baseline_complete()

    def test_submission_ambiguity_is_persistent_and_never_resubmitted(self):
        self.setup.provision()
        self.api.ambiguous = True
        with self.assertRaises(deploy.DeploymentError):
            self.setup.run_data()
        self.api.ambiguous = False
        calls = len(self.api.calls)
        with self.assertRaisesRegex(deploy.DeploymentError, "no job ID"):
            self.setup.run_data()
        self.assertFalse(any("?jobType=" in call[1] for call in self.api.calls[calls:]))

    def test_failed_data_run_does_not_create_success_proof_or_retry(self):
        self.setup.provision()
        self.api.fail_job = True
        with self.assertRaisesRegex(deploy.DeploymentError, "no automatic retry"):
            self.setup.run_data()
        before = len(self.api.calls)
        with self.assertRaises(deploy.DeploymentError):
            self.setup.run_data()
        self.assertFalse(any("?jobType=" in call[1] for call in self.api.calls[before:]))
        with self.assertRaises(deploy.DeploymentError):
            self.setup.baseline_complete()

    def test_partial_omop_requires_completed_foundation_and_baseline_consent(self):
        self.setup.provision()
        self.setup.plan["initialize_baseline"] = False
        with self.assertRaisesRegex(deploy.DeploymentError, "initialize-baseline"):
            self.setup.run_data()
        self.setup.plan["range"] = [6, 7]
        with self.assertRaises(deploy.DeploymentError):
            self.setup.run_data()

    def test_unexecuted_lab_recovers_only_after_matching_ipynb_readback(self):
        self.data()
        lakehouse = self.setup.artifact(portable.LAB, "Lakehouse")
        definition = self.setup.lab_definition(lakehouse)
        self.setup.create_consumer(portable.LAB_NOTEBOOK, "Notebook", definition)
        item = self.setup.managed(portable.LAB_NOTEBOOK, "Notebook")
        self.setup.save_state(item, {})
        self.setup.create_consumer(portable.LAB_NOTEBOOK, "Notebook", definition)
        self.assertEqual(self.setup.state(item)["revision"], self.setup.definition_revision(definition))
        self.assertTrue(any(path.endswith("/getDefinition?format=ipynb")
                            for _, path, _ in self.api.calls))
        self.assertFalse(self.api.jobs.get(item["id"]))

    def test_unproven_lab_recovery_rejects_changed_source_bindings_or_execution(self):
        self.data()
        lakehouse = self.setup.artifact(portable.LAB, "Lakehouse")
        definition = self.setup.lab_definition(lakehouse)
        self.setup.create_consumer(portable.LAB_NOTEBOOK, "Notebook", definition)
        item = self.setup.managed(portable.LAB_NOTEBOOK, "Notebook")
        self.setup.save_state(item, {})
        for change in ("source", "binding", "execution"):
            with self.subTest(change=change):
                document = json.loads(base64.b64decode(definition["parts"][0]["payload"]))
                if change == "source":
                    document["cells"][0]["source"] = ["changed\n"]
                elif change == "binding":
                    document["metadata"]["dependencies"]["lakehouse"]["default_lakehouse"] = "other"
                else:
                    self.api.jobs[item["id"]] = [{"id": "historical", "status": "Completed"}]
                self.api.definitions[item["id"]] = {
                    "parts": [deploy.part("notebook-content.ipynb", json.dumps(document))]
                }
                before = len(self.api.calls)
                with self.assertRaises(deploy.DeploymentError):
                    self.setup.create_consumer(portable.LAB_NOTEBOOK, "Notebook", definition)
                self.assertEqual(self.setup.state(item), {})
                self.assertFalse(any(not path.split("?")[0].endswith("/getDefinition")
                                     for _, path, _ in self.api.calls[before:]))

    def test_write_once_lab_reuses_success_and_preserves_four_table_guards(self):
        self.lab()
        item = self.setup.managed(portable.LAB_NOTEBOOK, "Notebook")
        document = json.loads(base64.b64decode(self.api.definitions[item["id"]]["parts"][0]["payload"]))
        code = "\n".join("".join(c["source"]) for c in document["cells"] if c["cell_type"] == "code")
        self.assertIn('.mode("errorifexists")', code)
        self.assertIn("assert not spark.catalog.tableExists", code)
        self.assertIn("handoff_ready", code)
        self.assertIn("abfss://target-workspace@", code)
        count = len([call for call in self.api.calls if "?jobType=RunNotebook" in call[1]])
        self.setup.prepare_lab()
        self.assertEqual(count, len([call for call in self.api.calls if "?jobType=RunNotebook" in call[1]]))

    def test_model_sources_reports_and_agent_scopes_use_only_discovered_target_ids(self):
        self.lab()
        with patch.object(self.setup, "lab_sql_ready"), patch.object(portable, "PowerBI", FakePowerBI):
            self.setup.models()
            self.setup.consumers("Report")
            self.setup.consumers("DataAgent")
        models = [item for item in self.api.items if item["type"] == "SemanticModel"]
        reports = [item for item in self.api.items if item["type"] == "Report"]
        agents = [item for item in self.api.items if item["type"] == "DataAgent"]
        self.assertEqual((len(models), len(reports), len(agents)), (3, 3, 2))
        self.assertEqual(FakePowerBI.refresh_posts, 3)
        for item in models:
            definition = self.api.definitions[item["id"]]
            expr = next(p for p in definition["parts"] if p["path"] == "definition/expressions.tmdl")
            self.assertIn("https://onelake.dfs.fabric.microsoft.com/target-workspace/item-",
                          base64.b64decode(expr["payload"]).decode())
        for item in agents:
            paths = [p["path"] for p in self.api.definitions[item["id"]]["parts"]]
            self.assertFalse(any("/published/" in path for path in paths))
        shared = next(item for item in agents if item["displayName"] == "AMC Shared Reference Agent")
        sources = [json.loads(base64.b64decode(p["payload"]))
                   for p in self.api.definitions[shared["id"]]["parts"] if p["path"].endswith("datasource.json")]
        self.assertEqual(len(sources), 2)
        foundation = next(s for s in sources if s["displayName"] == deploy.MODELS[0])
        tables = {v["display_name"] for v in foundation["elements"]}
        self.assertNotIn("dim_patient", tables)
        self.assertNotIn("dim_provider", tables)
        self.assertTrue(all(source["workspaceId"] == "target-workspace" for source in sources))
        before = len(self.api.calls)
        with patch.object(self.setup, "lab_sql_ready"), patch.object(portable, "PowerBI", FakePowerBI):
            self.setup.models()
            self.setup.consumers("DataAgent")
        self.assertEqual(len(models), len([i for i in self.api.items if i["type"] == "SemanticModel"]))
        self.assertFalse(any(call[1].endswith("/updateDefinition") for call in self.api.calls[before:]))
        self.assertEqual(FakePowerBI.refresh_posts, 3)
        self.setup.plan["run_label"] = "reviewed-refresh"
        with patch.object(portable, "PowerBI", FakePowerBI):
            for model in models:
                self.setup.refresh(model)
        self.assertEqual(FakePowerBI.refresh_posts, 6)

    def test_existing_unowned_and_modified_consumers_are_not_overwritten(self):
        self.api.items.append({"id": "foreign", "displayName": portable.LAB_MODEL,
                               "type": "SemanticModel", "description": "User-authored Prep for AI"})
        self.setup.items = self.api.items
        with self.assertRaisesRegex(deploy.DeploymentError, "not owned"):
            self.setup.preflight_consumers()
        self.api.items[0]["description"] = self.setup.owner
        with self.assertRaisesRegex(deploy.DeploymentError, "preserved unchanged"):
            self.setup.create_consumer(portable.LAB_MODEL, "SemanticModel", {"parts": []})
        self.assertEqual(self.api.calls, [])

    def test_ontology_preview_is_read_only_and_apply_is_separately_confirmed_once(self):
        self.data()
        with redirect_stdout(io.StringIO()):
            self.setup.ontology_preview()
        preview = self.setup.receipts.data["ontology-preview"]
        self.assertIsNone(self.setup.managed(deploy.ONTOLOGY, "Ontology"))
        with self.assertRaisesRegex(deploy.DeploymentError, "explicit yes"):
            self.setup.ontology_apply(preview["sha256"], None)
        with patch.object(self.setup, "variables", {"changed": "configuration"}), \
                self.assertRaisesRegex(deploy.DeploymentError, "Configuration changed"):
            self.setup.ontology_apply(preview["sha256"], "yes")
        self.setup.ontology_apply(preview["sha256"], "yes")
        self.assertIsNotNone(self.setup.managed(deploy.ONTOLOGY, "Ontology"))
        before = len(self.api.calls)
        with self.assertRaises(deploy.DeploymentError):
            self.setup.ontology_apply(preview["sha256"], "yes")
        self.assertFalse(any(call[1].endswith("/updateDefinition") for call in self.api.calls[before:]))

    def test_state_lock_blocks_concurrent_execution_and_leaves_existing_lock(self):
        with self.setup.receipts.lock():
            with self.assertRaisesRegex(deploy.DeploymentError, "lock exists"):
                with self.setup.receipts.lock():
                    self.fail("Concurrent lock accepted")
            self.assertTrue((self.setup.receipts.folder / "running.lock").exists())
        self.assertFalse((self.setup.receipts.folder / "running.lock").exists())

    def test_state_reloads_receipts_after_acquiring_lock(self):
        stale = portable.State(self.args.state_directory, self.setup.ws)
        with self.setup.receipts.lock():
            self.setup.receipts.data["accepted-job"] = {"job_id": "job-before-lock"}
            self.setup.receipts.save()
        with stale.lock():
            self.assertEqual(stale.data["accepted-job"]["job_id"], "job-before-lock")
            stale.data["another-job"] = {"job_id": "job-after-lock"}
            stale.save()
        persisted = deploy.read_json(stale.path)
        self.assertIn("accepted-job", persisted)
        self.assertIn("another-job", persisted)

    def test_lab_template_expression_matches_partitions_and_no_ai_state_is_copied(self):
        template = deploy.read_json(portable.ROOT / "organizer" / "templates" / "omop-lab-model.json")
        expression = template["definition/expressions.tmdl"].splitlines()[0].split()[1]
        for path, text in template.items():
            if path.startswith("definition/tables/"):
                self.assertIn("expressionSource: " + expression, text)
        self.assertEqual(template["definition/relationships.tmdl"].count("\nrelationship "), 1)
        self.assertNotIn("candidate_readiness.", template["definition/relationships.tmdl"])
        self.assertNotIn("VerifiedAnswers", json.dumps(template))
        self.assertNotIn("aiInstructions", json.dumps(template))
        self.assertNotIn("94a2059d", json.dumps(template))

    def test_lab_sql_gate_stops_before_model_creation_when_schema_is_missing(self):
        self.lab()
        with patch.object(portable, "sql_columns", return_value=set()), \
                self.assertRaisesRegex(deploy.DeploymentError, "not synchronized"):
            self.setup.models()
        self.assertFalse(any(item["type"] == "SemanticModel" for item in self.api.items))

    def test_validate_lab_rejects_wrong_denominator_without_disclosing_values(self):
        FakePowerBI.responses = [{"results": [{"tables": [{"rows": [{"[v0]": 999}]}]}]}]
        with self.assertRaisesRegex(deploy.DeploymentError, "values suppressed") as error:
            portable.validate_lab(FakePowerBI(None), "workspace", "model")
        self.assertNotIn("999", str(error.exception))

    @staticmethod
    def lab_responses():
        expected = [
            [10, 10, 10, 5, 2, 3, 2, .4],
            [2, 2, 10, 5, 2, 3, 2, .4],
            [3, 3, 10, 5, 2, 3, 2, .4],
            [5, 5, 10, 5, 2, 3, 2, .4],
            [2, 2, 10, 5, 2, 3, 2, .4],
            [None] * 8,
            [2, 2, 2, 2, 1, None, None, .5],
            [3, 3, 3, 3, 0, None, None, 0],
            [3, 3, 3, None, None, 3, None, None],
        ]
        return [{"results": [{"tables": [{"rows": [{
            f"[v{i}]": value for i, value in enumerate(values)
        }]}]}]} for values in expected]

    def test_full_validation_records_only_counts_and_manual_gates(self):
        self.lab()
        with patch.object(self.setup, "lab_sql_ready"), patch.object(portable, "PowerBI", FakePowerBI):
            self.setup.models()
            FakePowerBI.responses = (
                [{"results": [{"tables": [{"rows": [{"[check]": True}]}]}]}] * 3
                + self.lab_responses()
                + [{"results": [{"tables": [{"rows": [{"[check]": True}]}]}]}]
            )
            self.setup.validate()
        receipt = self.setup.receipts.data["validation"]
        self.assertEqual(receipt["aggregate_queries_passed"], 3)
        self.assertEqual(receipt["lab_truth_table_checks_passed"], 10)
        self.assertEqual(len(FakePowerBI.queries), 13)
        self.assertEqual(FakePowerBI.responses, [])
        self.assertNotIn("rows", receipt)
        self.assertTrue(receipt["manual_gates_remaining"])

    def test_readiness_validation_rejects_empty_and_error_responses(self):
        for response in (
            {"results": []},
            {"results": [{"tables": []}]},
            {"results": [{"tables": [{"rows": []}]}]},
            {"error": {"code": "Test"}, "results": [{"tables": [{"rows": [{"[check]": True}]}]}]},
            {"results": [{"error": {"code": "Test"}, "tables": [{"rows": [{"[check]": True}]}]}]},
        ):
            with self.subTest(response=response):
                FakePowerBI.responses = self.lab_responses() + [response]
                with self.assertRaisesRegex(deploy.DeploymentError, "checks failed; values suppressed"):
                    portable.validate_lab(FakePowerBI(None), "workspace", "model")


if __name__ == "__main__":
    unittest.main()
