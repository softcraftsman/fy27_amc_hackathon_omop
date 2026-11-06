"""Offline deployment tests: all Fabric/SQL calls are in-memory fakes."""
import base64
import csv
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import urllib.error

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("deploy_workshop", TOOLS / "deploy_workshop.py")
deploy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deploy)


class Response:
    def __init__(self, data, status=200, headers=None):
        self.data, self.status, self.headers = data, status, headers or {}

    def read(self, size=-1):
        return json.dumps(self.data).encode()[:size if size >= 0 else None]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class TransportTests(unittest.TestCase):
    def client(self, replies, apply=False):
        calls = []
        ticks = [0]

        def open_request(request, **kwargs):
            calls.append(request)
            response = replies.pop(0)
            if isinstance(response, Exception):
                raise response
            return response

        def sleep(seconds):
            ticks[0] += seconds

        api = deploy.Fabric(apply, lambda audience: "memory-only-token",
                            open_request, sleep, lambda: ticks[0], timeout=30)
        return api, calls

    def test_paging_token_and_all_request_headers(self):
        api, calls = self.client([
            Response({"value": [{"id": "first"}], "continuationToken": "a+b"}),
            Response({"value": [{"id": "second"}]})])
        self.assertEqual(len(api.pages("workspaces?roles=Admin")), 2)
        self.assertIn("continuationToken=a%2Bb", calls[1].full_url)
        for request in calls:
            self.assertEqual(request.get_header("X-ms-fabric-skill"), "spark-cli")
            self.assertEqual(request.get_header("Authorization"), "Bearer memory-only-token")

    def test_get_retry_and_lro_polls_have_headers(self):
        error = urllib.error.HTTPError(deploy.API, 429, "secret error", {}, io.BytesIO(b"business row"))
        api, calls = self.client([
            Response({}, 202, {"Location": "/v1/operations/operation"}),
            error, Response({"status": "Running"}), Response({"status": "Succeeded"}),
            Response({"id": "physical-item"})], apply=True)
        result = api.mutate("POST", "workspaces/w/items", {}, result=True)
        self.assertEqual(result["id"], "physical-item")
        self.assertTrue(calls[-1].full_url.endswith("/operations/operation/result"))
        self.assertEqual([call.method for call in calls].count("POST"), 1)
        self.assertTrue(all(call.get_header("X-ms-fabric-skill") == "spark-cli" for call in calls))

    def test_post_is_not_retried_or_body_disclosed(self):
        error = urllib.error.HTTPError(deploy.API, 503, "private", {}, io.BytesIO(b"business row"))
        api, calls = self.client([error], apply=True)
        with self.assertRaisesRegex(deploy.DeploymentError, "HTTP 503") as caught:
            api.request("POST", "workspaces/w/items", {})
        self.assertNotIn("business", str(caught.exception))
        self.assertEqual(len(calls), 1)

    def test_operation_id_uses_canonical_host_and_preserves_owning_skill(self):
        operation_id = str(deploy.uuid.UUID(int=42))
        api, calls = self.client([
            Response({}, 202, {
                "Location": "https://regional.analysis.windows.net/untrusted",
                "x-ms-operation-id": operation_id}),
            Response({"status": "Succeeded"}), Response({"id": "created-item"})], apply=True)
        api.skill = "fabriciq-ontology-cli"
        self.assertEqual(api.mutate("POST", "workspaces/w/items", {}, result=True)["id"], "created-item")
        self.assertEqual(calls[1].full_url, deploy.API + "/operations/" + operation_id)
        self.assertEqual(calls[2].full_url, deploy.API + "/operations/" + operation_id + "/result")
        self.assertTrue(all(call.get_header("X-ms-fabric-skill") == "fabriciq-ontology-cli"
                            for call in calls))
        self.assertEqual(sum(call.method == "POST" for call in calls), 1)

    def test_invalid_operation_id_fails_without_following_location_or_retrying_post(self):
        api, calls = self.client([Response({}, 202, {
            "Location": "/v1/operations/otherwise-valid",
            "x-ms-operation-id": "../workspaces"})], apply=True)
        with self.assertRaisesRegex(deploy.DeploymentError, "Invalid LRO operation ID"):
            api.mutate("POST", "workspaces/w/items", {})
        self.assertEqual(len(calls), 1)

    def test_read_only_rejects_post_before_token_or_network(self):
        api, calls = self.client([])
        with self.assertRaises(deploy.DeploymentError):
            api.request("POST", "workspaces/w/items", {})
        self.assertFalse(calls)
        self.assertIsNone(api.token)

    def test_continuation_cannot_leak_token_to_other_host(self):
        api, calls = self.client([Response({"value": [], "continuationUri": "https://evil.example/v1/x"})])
        with self.assertRaises(deploy.DeploymentError):
            api.pages("workspaces")
        self.assertEqual(len(calls), 1)

    def test_lro_timeout_is_bounded_without_post_retry(self):
        api, calls = self.client(
            [Response({}, 202, {"Location": deploy.API + "/operations/op"})] +
            [Response({"status": "Running"}) for _ in range(6)], apply=True)
        with self.assertRaisesRegex(deploy.DeploymentError, "deadline"):
            api.mutate("POST", "workspaces/w/items", {})
        self.assertEqual(sum(call.method == "POST" for call in calls), 1)


class ArtifactTests(unittest.TestCase):
    def test_materialized_defaults_preserve_all_sets_and_no_format(self):
        folder = deploy.ROOT / "fabric_workspace" / "AMC-OMOP.VariableLibrary"
        definition, values = deploy.variable_definition(folder, deploy.WORKSPACE)
        decoded = {entry["path"]: json.loads(base64.b64decode(entry["payload"]))
                   for entry in definition["parts"]}
        self.assertNotIn("format", definition)
        defaults = {row["name"]: row["value"] for row in decoded["variables.json"]["variables"]}
        self.assertTrue(defaults["omop_enabled"])
        self.assertEqual(defaults["synthea_reference_date"], "20261001")
        self.assertEqual(values["environment_name"], deploy.WORKSPACE)
        original_defaults = {
            entry["name"]: entry["value"]
            for entry in deploy.read_json(folder / "variables.json")["variables"]
        }
        for path in (folder / "valueSets").glob("*.json"):
            original = deploy.read_json(path)
            rebased = decoded["valueSets/" + path.name]
            self.assertEqual(rebased["name"], original["name"])
            self.assertEqual(
                {**defaults, **{entry["name"]: entry["value"] for entry in rebased["variableOverrides"]}},
                {**original_defaults,
                 **{entry["name"]: entry["value"] for entry in original["variableOverrides"]}},
            )
            for entry in rebased["variableOverrides"]:
                self.assertNotEqual(entry["value"], defaults[entry["name"]])
        self.assertEqual(decoded["valueSets/AMC-HDAA-DE.json"]["variableOverrides"], [])

    def test_ipynb_retains_cells_and_tags_and_replaces_logical_dependencies(self):
        source = """# Fabric notebook source
# METADATA ********************
# META {"dependencies":{"lakehouse":{"default_lakehouse":"logical-old","known_lakehouses":[{"id":"stale"}]}}}
# MARKDOWN ********************
# # Heading
# Description
# CELL ********************
x = 1
# METADATA ********************
# META {"tags":["parameters"]}
# CELL ********************
print(x)
"""
        notebook = deploy.notebook_document(source, "physical-workspace",
                                            {"Bronze": "physical-bronze", "Gold": "physical-gold"}, "Gold")
        self.assertEqual(notebook["cells"][0]["source"], ["# Heading\n", "Description\n"])
        self.assertEqual(notebook["cells"][1]["metadata"]["tags"], ["parameters"])
        self.assertIsNone(notebook["cells"][1]["execution_count"])
        self.assertEqual(notebook["cells"][1]["outputs"], [])
        self.assertEqual(notebook["cells"][2]["source"], ["print(x)\n"])
        self.assertNotIn("logical-old", json.dumps(notebook))
        self.assertNotIn("stale", json.dumps(notebook))
        self.assertEqual(notebook["metadata"]["dependencies"]["lakehouse"]["default_lakehouse"],
                         "physical-gold")

    def test_local_plan_no_auth_network_or_writes(self):
        with patch.object(deploy, "azure_token", side_effect=AssertionError("auth prohibited")), \
             patch.object(deploy.Fabric, "request", side_effect=AssertionError("network prohibited")), \
             patch.object(Path, "write_text", side_effect=AssertionError("writes prohibited")), \
             patch.object(Path, "mkdir", side_effect=AssertionError("writes prohibited")), \
             patch("sys.stdout", new=io.StringIO()):
            self.assertEqual(deploy.main(["--stage", "all", "--initialize-baseline", "--dry-run"]), 0)

    def test_wrong_review_hash_blocks_before_discovery(self):
        with patch.object(deploy.Fabric, "request", side_effect=AssertionError("network prohibited")), \
             patch("sys.stdout", new=io.StringIO()):
            with self.assertRaisesRegex(deploy.DeploymentError, "review required"):
                deploy.main(["--apply", "--reviewed-plan-sha256", "wrong"])

    def test_runtime_guard_preserves_future_import_and_blocks_wrong_active_set(self):
        _, _, values, notebooks = deploy.local_plan(deploy.ROOT, "provision", deploy.WORKSPACE)
        definition = deploy.notebook_definition(
            notebooks[6], "workspace", {values[key]: "physical" for key in deploy.LAKEHOUSE_KEYS},
            values["omop_lakehouse_name"], values)
        document = json.loads(base64.b64decode(definition["parts"][0]["payload"]))
        code = ["".join(cell["source"]) for cell in document["cells"] if cell["cell_type"] == "code"]
        self.assertTrue(code[0].lstrip().startswith("from __future__ import"))
        self.assertTrue(code[1].startswith("_deployment_expected"))
        config = SimpleNamespace(**values)
        utilities = SimpleNamespace(variableLibrary=SimpleNamespace(getLibrary=lambda name: config))
        exec(compile(code[1], "<deployment-guard>", "exec"), {"notebookutils": utilities})
        config.environment_name = "FauxUni"
        with self.assertRaisesRegex(ValueError, "active value set"):
            exec(compile(code[1], "<deployment-guard>", "exec"), {"notebookutils": utilities})

    def test_source_drift_blocks_plan_without_writing_artifacts(self):
        original_read = Path.read_text

        def changed_source(path, *args, **kwargs):
            text = original_read(path, *args, **kwargs)
            return text + "\n# unregenerated source change\n" if path.name == "omop_spark.py" else text

        with patch.object(Path, "read_text", changed_source), \
             patch.object(Path, "write_text", side_effect=AssertionError("writes prohibited")), \
             patch.object(Path, "mkdir", side_effect=AssertionError("writes prohibited")):
            with self.assertRaisesRegex(deploy.DeploymentError, "source/artifact drift"):
                deploy.local_plan(deploy.ROOT, "provision", deploy.WORKSPACE)

    def test_review_fingerprint_includes_omop_generator_and_modules(self):
        before = deploy.local_plan(deploy.ROOT, "provision", deploy.WORKSPACE)[0]["fingerprint"]
        original_read = Path.read_bytes
        for name in ("generate_omop_artifacts.py", "omop_spark.py", "omop_workshop.py"):
            def changed_source(path, target=name):
                data = original_read(path)
                return data + b"\n# changed source revision\n" if path.name == target else data
            with self.subTest(source=name), patch.object(Path, "read_bytes", changed_source):
                after = deploy.local_plan(deploy.ROOT, "provision", deploy.WORKSPACE)[0]["fingerprint"]
                self.assertNotEqual(before, after)


class FakeFabric:
    """A complete fake target workspace: no HTTP, auth, SQL, or jobs execute."""
    apply = True
    timeout = 60

    def __init__(self):
        self.items, self.jobs, self.calls = [], {}, []
        self.ticks = 0
        self.capacity_state = "Active"
        self.endpoint_ready = True

    def clock(self):
        return self.ticks

    def sleep(self, seconds):
        self.ticks += seconds

    def url(self, path):
        return deploy.Fabric.url(path)

    def pages(self, path):
        return self.get(path)["value"]

    def get(self, path):
        self.calls.append(("GET", path, None))
        if path == "workspaces":
            return {"value": [{"displayName": deploy.WORKSPACE, "id": "target-workspace"}]}
        if path == "capacities":
            return {"value": [{"id": "capacity", "state": self.capacity_state, "sku": "F8"}]}
        if path.endswith("/items"):
            return {"value": list(self.items)}
        if "/ontologies/" in path:
            return {"properties": {"generation": 2}}
        if path.endswith("/jobs/instances"):
            item_id = path.split("/")[3]
            return {"value": self.jobs.get(item_id, [])}
        if "/jobs/instances/" in path:
            item_id, job_id = path.split("/")[3], path.split("/")[-1]
            return next(job for job in self.jobs[item_id] if job["id"] == job_id)
        if "/lakehouses/" in path:
            return {"displayName": "GoldLakehouse", "properties": {"defaultSchema": "dbo",
                    "sqlEndpointProperties": {"provisioningStatus": "Success" if self.endpoint_ready else "InProgress",
                                              "connectionString": "fresh.datawarehouse.fabric.microsoft.com",
                                              "id": "fresh-sql-database"}}}
        return {"id": "target-workspace", "capacityId": "capacity"}

    def mutate(self, method, path, body, **kwargs):
        self.calls.append((method, path, body))
        if path.endswith(("/items", "/ontologies")):
            item = {key: value for key, value in body.items() if key != "definition"}
            if path.endswith("/ontologies"):
                item["type"] = "Ontology"
            item["id"] = "physical-" + str(len(self.items) + 1)
            self.items.append(item)
            return item
        return {}

    def request(self, method, path, body=None):
        self.calls.append((method, path, body))
        item_id = path.split("/")[3]
        job = {"id": "job-" + item_id + "-" + str(len(self.jobs.get(item_id, []))),
               "jobType": "RunNotebook", "status": "Completed",
               "startTimeUtc": datetime.now(timezone.utc).isoformat()}
        self.jobs.setdefault(item_id, []).append(job)
        return 202, {"location": deploy.API + "/" + path.split("?")[0] + "/" + job["id"]}, {}


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.plan, variables, values, notebooks = deploy.local_plan(deploy.ROOT, "all", deploy.WORKSPACE)
        self.api = FakeFabric()
        self.deployment = deploy.Deployment(self.api, self.plan, variables, values, notebooks,
                                            gold_check=lambda *args: True)
        self.deployment.discover()

    def prepare_baseline(self):
        self.deployment.provision()
        for number in range(1, 6):
            self.deployment.run_notebook(number)

    def test_capacity_must_be_active(self):
        self.api.capacity_state = "Paused"
        with self.assertRaisesRegex(deploy.DeploymentError, "active capacity"):
            self.deployment.discover()
        self.assertFalse(any(method == "POST" for method, _, _ in self.api.calls))

    def test_unrelated_items_preserved_and_same_name_collision_rejected(self):
        self.api.items.append({"id": "unrelated", "displayName": "Unrelated", "type": "Notebook"})
        self.deployment.discover()
        self.deployment.preflight_ownership()
        self.deployment.provision()
        self.assertIn("unrelated", [item["id"] for item in self.api.items])
        self.assertFalse(any(method == "DELETE" for method, _, _ in self.api.calls))
        self.api.items.append({"id": "old-source", "displayName": deploy.MODELS[0], "type": "SemanticModel"})
        self.deployment.discover()
        with self.assertRaisesRegex(deploy.DeploymentError, "not owned"):
            self.deployment.preflight_ownership()

    def test_provision_is_idempotent_schema_enabled_and_physical_bound(self):
        self.deployment.provision()
        count = len(self.api.items)
        self.deployment.provision()
        self.assertEqual(count, len(self.api.items))
        creates = [body for method, path, body in self.api.calls if method == "POST" and path.endswith("/items")]
        self.assertEqual(len([body for body in creates if body["type"] == "Lakehouse"]), 4)
        for body in creates:
            if body["type"] == "Lakehouse":
                self.assertEqual(body["creationPayload"], {"enableSchemas": True})
            if body["type"] == "Notebook":
                self.assertEqual(body["definition"]["format"], "ipynb")
                self.assertEqual(len(body["definition"]["parts"]), 1)
                document = json.loads(base64.b64decode(body["definition"]["parts"][0]["payload"]))
                self.assertTrue(document["metadata"]["dependencies"]["lakehouse"]["default_lakehouse"].startswith("physical-"))
            self.assertNotEqual(body["type"], "DataPipeline")

    def test_sequential_jobs_capture_ids_and_completed_reused(self):
        self.prepare_baseline()
        starts = [(path, body) for method, path, body in self.api.calls
                  if method == "POST" and "?jobType=RunNotebook" in path]
        self.assertEqual(len(starts), 5)
        self.assertEqual(list(self.deployment.job_ids), [1, 2, 3, 4, 5])
        self.deployment.run_notebook(1)
        self.assertEqual(len([path for method, path, _ in self.api.calls
                              if method == "POST" and "?jobType=" in path]), 5)

    def test_utc_timestamp_without_suffix_reuses_proven_job_without_resubmission(self):
        self.prepare_baseline()
        item = deploy.unique(self.api.items, self.deployment.notebooks[1].name.removesuffix(".Notebook"), "Notebook")
        self.api.jobs[item["id"]][0]["startTimeUtc"] = datetime.now(timezone.utc).replace(tzinfo=None).isoformat()
        before = len(self.api.calls)
        self.deployment.run_notebook(1)
        self.assertFalse(any(method == "POST" for method, _, _ in self.api.calls[before:]))

    def test_recent_existing_job_monitored_without_post(self):
        self.deployment.provision()
        item = deploy.unique(self.api.items, self.deployment.notebooks[1].name.removesuffix(".Notebook"), "Notebook")
        self.api.jobs[item["id"]] = [{"id": "already-running", "status": "Running", "jobType": "PipelineRunNotebook",
                                      "startTimeUtc": datetime.now(timezone.utc).isoformat()}]
        revision = self.deployment.notebook_revision(1)
        self.deployment.save_state(item, {"revision": revision, "job_id": "already-running",
                                          "job_revision": revision})
        original_get = self.api.get

        def complete_after_list(path):
            result = original_get(path)
            if path.endswith("/already-running"):
                self.assertEqual(self.deployment.job_ids[1], "already-running")
                return dict(result, status="Completed")
            return result

        self.api.get = complete_after_list
        self.deployment.run_notebook(1)
        self.assertFalse(any("?jobType=" in path for _, path, _ in self.api.calls))

    def test_changed_notebook_or_config_never_reuses_historical_success(self):
        self.prepare_baseline()
        self.deployment.run_notebook(6)
        for jobs in self.api.jobs.values():
            for job in jobs:
                job["startTimeUtc"] = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
        omop = deploy.unique(self.api.items, self.deployment.notebooks[6].name.removesuffix(".Notebook"), "Notebook")
        baseline = deploy.unique(self.api.items, self.deployment.notebooks[1].name.removesuffix(".Notebook"), "Notebook")
        old_omop_job = self.deployment.state(omop)["job_id"]
        original_definition = deploy.notebook_definition

        def changed_definition(folder, *args, **kwargs):
            definition = original_definition(folder, *args, **kwargs)
            if folder == self.deployment.notebooks[6]:
                document = json.loads(base64.b64decode(definition["parts"][0]["payload"]))
                document["metadata"]["reviewed_revision_test"] = "new"
                definition["parts"][0] = deploy.part("notebook-content.ipynb", json.dumps(document))
            return definition

        with patch.object(deploy, "notebook_definition", changed_definition):
            self.deployment.provision()
            self.assertNotIn("job_id", self.deployment.state(omop))
            self.deployment.run_notebook(6)
            self.assertNotEqual(old_omop_job, self.deployment.state(omop)["job_id"])
        # A configuration update invalidates every old notebook revision until reprovisioned.
        self.deployment.values["synthea_reference_date"] = "20260901"
        for entry in self.deployment.variables["parts"]:
            if entry["path"] == "variables.json":
                defaults = json.loads(base64.b64decode(entry["payload"]))
                next(value for value in defaults["variables"]
                     if value["name"] == "synthea_reference_date")["value"] = "20260901"
                entry["payload"] = deploy.part("variables.json", json.dumps(defaults))["payload"]
        with self.assertRaisesRegex(deploy.DeploymentError, "revision is unproven"):
            self.deployment.run_notebook(1)
        self.deployment.provision()
        before = len(self.api.calls)
        with self.assertRaisesRegex(deploy.DeploymentError, "--rerun-baseline"):
            self.deployment.run_notebook(1)
        self.assertFalse(any(method == "POST" for method, _, _ in self.api.calls[before:]))
        self.assertNotIn("job_id", self.deployment.state(baseline))
        self.plan["rerun_baseline"] = True
        self.deployment.run_notebook(1)
        self.assertIn("job_id", self.deployment.state(baseline))

    def test_unproven_active_job_monitored_but_not_credited_to_new_revision(self):
        self.deployment.provision()
        item = deploy.unique(self.api.items, self.deployment.notebooks[6].name.removesuffix(".Notebook"), "Notebook")
        self.api.jobs[item["id"]] = [{"id": "unproven-running", "status": "Running", "jobType": "RunNotebook",
                                      "startTimeUtc": datetime.now(timezone.utc).isoformat()}]
        original_get = self.api.get

        def complete_after_list(path):
            result = original_get(path)
            return dict(result, status="Completed") if path.endswith("/unproven-running") else result

        self.api.get = complete_after_list
        with self.assertRaisesRegex(deploy.DeploymentError, "without current-revision proof"):
            self.deployment.run_notebook(6)
        self.assertFalse(any("?jobType=" in path for _, path, _ in self.api.calls))

    def test_recent_failure_never_automatically_retried(self):
        self.prepare_baseline()
        item = deploy.unique(self.api.items, self.deployment.notebooks[1].name.removesuffix(".Notebook"), "Notebook")
        self.api.jobs[item["id"]][0]["status"] = "Failed"
        self.plan["retry_failed_jobs"] = True
        before = len(self.api.calls)
        with self.assertRaisesRegex(deploy.DeploymentError, "no automatic retry"):
            self.deployment.run_notebook(1)
        self.assertFalse(any(method == "POST" for method, _, _ in self.api.calls[before:]))
        self.api.jobs[item["id"]][0]["startTimeUtc"] = (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat()
        self.deployment.run_notebook(1)
        self.assertTrue(any(method == "POST" for method, _, _ in self.api.calls[before:]))

    def test_models_require_baseline_and_gold_sync(self):
        self.deployment.provision()
        with self.assertRaisesRegex(deploy.DeploymentError, "Baseline"):
            self.deployment.deploy_models()
        self.prepare_baseline()
        self.deployment.gold_check = lambda *args: False
        before = len(self.api.calls)
        with self.assertRaisesRegex(deploy.DeploymentError, "deadline"):
            self.deployment.deploy_models()
        self.assertFalse(any(method == "POST" for method, _, _ in self.api.calls[before:]))

    def test_generated_consumers_target_new_gold_without_modifying_repo_models(self):
        self.prepare_baseline()
        modeling = deploy.ROOT / "fabric_workspace"
        original = {str(path): path.read_bytes() for path in modeling.rglob("*") if path.is_file()}
        owning_skills = []
        original_upsert = self.deployment.upsert

        def capture_skill(*args, **kwargs):
            owning_skills.append(self.api.skill)
            return original_upsert(*args, **kwargs)

        with patch.object(self.deployment, "upsert", side_effect=capture_skill):
            self.deployment.deploy_models()
        self.assertEqual(owning_skills, [
            "semantic-model-authoring",
            "semantic-model-authoring",
            "fabriciq-ontology-cli",
        ])
        self.assertEqual(self.api.skill, "spark-cli")
        consumers = [body for method, path, body in self.api.calls if method == "POST"
                     and path.endswith("/items") and body["type"] == "SemanticModel"]
        self.assertEqual(len(consumers), 2)
        gold_id = self.deployment.lakehouses()[self.deployment.values["gold_lakehouse_name"]]
        ontology_calls = [body for method, path, body in self.api.calls
                          if method == "POST" and path.endswith("/ontologies")]
        self.assertEqual(len(ontology_calls), 1)
        ontology = ontology_calls[0]
        self.assertNotIn("type", ontology)
        metadata_part = next(entry for entry in ontology["definition"]["parts"]
                             if entry["path"] == ".platform")
        self.assertEqual(json.loads(base64.b64decode(metadata_part["payload"]))["metadata"]["type"], "Ontology")
        self.assertNotIn("format", ontology["definition"])
        ontology_parts = {entry["path"]: base64.b64decode(entry["payload"]).decode()
                          for entry in ontology["definition"]["parts"]}
        self.assertIn("compatibilityLevel: 1000000", ontology_parts["database.tmdl"])
        self.assertIn(
            'Sql.Database("fresh.datawarehouse.fabric.microsoft.com", "fresh-sql-database")',
            ontology_parts["expressions.tmdl"])
        for name, text in ontology_parts.items():
            if not name.startswith("tables/"):
                continue
            self.assertIn("annotation ONT_WorkspaceId = target-workspace", text)
            self.assertIn(f"annotation ONT_ItemId = {gold_id}", text)
            self.assertIn("annotation ONT_ItemKind = Lakehouse", text)
            self.assertIn(f"annotation ONT_WorkspaceName = {deploy.WORKSPACE}", text)
            self.assertIn("annotation ONT_ItemName = GoldLakehouse", text)
            self.assertIn("annotation ONT_SqlDatabase = GoldLakehouse", text)
            self.assertIn("annotation ONT_SqlEndpoint = fresh.datawarehouse.fabric.microsoft.com", text)
            pinned = re.search(r"annotation ONT_PinnedAtUtc = (.+)", text)[1]
            self.assertIsNotNone(datetime.fromisoformat(pinned).utcoffset())
        self.assertFalse(any(path.startswith(("EntityTypes/", "RelationshipTypes/"))
                             for path in ontology_parts))
        for model in consumers:
            expression = next(entry for entry in model["definition"]["parts"]
                              if entry["path"] == "definition/expressions.tmdl")
            text = base64.b64decode(expression["payload"]).decode()
            self.assertIn(
                f"https://onelake.dfs.fabric.microsoft.com/target-workspace/{gold_id}", text)
            self.assertNotIn("Sql.Database(", text)
        self.assertEqual(original, {str(path): path.read_bytes() for path in modeling.rglob("*") if path.is_file()})
        self.assertFalse(list((deploy.ROOT / "organizer").glob(".deploy-workshop-*")))

    def test_existing_generation_two_ontology_updates_through_typed_endpoint(self):
        self.prepare_baseline()
        self.api.items.append({"id": "existing-ontology", "displayName": deploy.ONTOLOGY,
                               "type": "Ontology", "description": deploy.OWNER})
        self.deployment.items = list(self.api.items)
        self.deployment.deploy_models()
        updates = [body for method, path, body in self.api.calls
                   if method == "POST" and path.endswith("/ontologies/existing-ontology/updateDefinition")]
        self.assertEqual(len(updates), 1)
        self.assertNotIn("format", updates[0]["definition"])

    def test_existing_legacy_or_unknown_ontology_blocks_consumer_writes(self):
        self.prepare_baseline()
        self.api.items.append({"id": "existing-ontology", "displayName": deploy.ONTOLOGY,
                               "type": "Ontology", "description": deploy.OWNER})
        self.deployment.items = list(self.api.items)
        original_get = self.api.get
        for generation in (1, None):
            def ontology_detail(path):
                if path.endswith("/ontologies/existing-ontology"):
                    return {"properties": {"generation": generation}}
                return original_get(path)
            before = len(self.api.calls)
            with self.subTest(generation=generation), \
                    patch.object(self.api, "get", side_effect=ontology_detail):
                with self.assertRaisesRegex(deploy.DeploymentError, "migration/copy"):
                    self.deployment.deploy_models()
            self.assertFalse(any(method in ("POST", "PATCH")
                                 for method, _, _ in self.api.calls[before:]))


class SqlGateTests(unittest.TestCase):
    def gate(self, state="COMPLETE", stale=False, missing_column=False, bad_run_rows=0,
             fail_validation=False, model_version="expected-version", transport="odbc",
             states_count=1, completion=1, row_count=10, run_id="current-run",
             timestamp=None, naive_not_before=False):
        now = datetime.now(timezone.utc)
        queries = []
        generator = SimpleNamespace(TABLES={"dim_test": ("conformed", [("key", "long")])},
                                    PROVENANCE_COLUMNS=[("publication_run_id", "string")])
        values = {"gold_model_version": "expected-version"}
        target = {"gold_sql_server": "fresh.datawarehouse.fabric.microsoft.com",
                  "gold_database": "fresh-database",
                  "publication_not_before": (now - timedelta(minutes=5)).isoformat()}
        if naive_not_before:
            target["publication_not_before"] = (now - timedelta(minutes=5)).replace(tzinfo=None).isoformat()
        if transport == "mcp":
            target.update(source_workspace_id=str(deploy.uuid.UUID(int=42)),
                          gold_database=str(deploy.uuid.UUID(int=43)))

        class Cursor:
            timeout = None

            def execute(self, query, *parameters):
                queries.append(query)
                if "SELECT publication_state" in query:
                    self.rows = [(state, run_id, model_version,
                                  timestamp or (now - timedelta(hours=1) if stale else now).replace(
                                      tzinfo=None))] * states_count
                elif "validation_status = 'FAIL'" in query:
                    self.rows = [(1 if fail_validation else 0,)]
                elif "metric_group = 'publication'" in query:
                    self.rows = [(completion,)]
                elif "INFORMATION_SCHEMA" in query:
                    self.rows = [("conformed", "dim_test", "publication_run_id")]
                    if not missing_column:
                        self.rows.append(("conformed", "dim_test", "key"))
                else:
                    self.rows = [(row_count, bad_run_rows)]
                return self

            def fetchall(self):
                return self.rows

            def fetchone(self):
                return self.rows[0]

        class Connection:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                pass

            def cursor(self):
                return Cursor()

        def connect(*args, **kwargs):
            self.assertEqual(transport, "odbc", "MCP must never fall back to ODBC")
            return Connection()
        fake_driver = SimpleNamespace(connect=connect, Error=RuntimeError)
        def open_mcp(request, **kwargs):
            message = json.loads(request.data)
            method = message["method"]
            if method == "initialize":
                result = {"protocolVersion": "2025-03-26"}
            elif method == "notifications/initialized":
                return Response({}, status=202)
            elif method == "tools/list":
                result = McpSqlTests.tools()
            else:
                self.assertEqual(method, "tools/call")
                arguments = message["params"]["arguments"]
                self.assertEqual(arguments["itemId"], target["gold_database"])
                self.assertEqual(arguments["workspaceId"], target["source_workspace_id"])
                rows = Cursor().execute(arguments["query"]).fetchall()
                # Empty publication still has its four-column CSV header.
                width = len(rows[0]) if rows else 4
                result = McpSqlTests.result(rows, width=width)
            return Response({"jsonrpc": "2.0", "id": message["id"], "result": result},
                            headers={"Content-Type": "application/json"})

        with patch.dict(sys.modules, {"pyodbc": fake_driver}), \
             patch.object(deploy, "azure_token", return_value="in-memory-only"), \
             patch.object(deploy.urllib.request, "build_opener",
                          return_value=SimpleNamespace(open=open_mcp)), \
             patch.object(deploy.time, "sleep"):
            result = (deploy.mcp_gold_gate if transport == "mcp" else deploy.sql_gold_gate)(
                target, generator, values)
        self.assertTrue(all(query.startswith("SELECT") for query in queries))
        return result

    def test_only_current_complete_fully_synchronized_publication_is_ready(self):
        for transport in ("odbc", "mcp"):
            self.assertTrue(self.gate(transport=transport))
            self.assertTrue(self.gate(transport=transport, naive_not_before=True))
            for changes in ({"state": "FAILED"}, {"state": "IN_PROGRESS"}, {"stale": True},
                            {"missing_column": True}, {"bad_run_rows": 1}, {"states_count": 0},
                            {"states_count": 2}, {"completion": 0}, {"completion": 2},
                            {"row_count": 0}, {"run_id": ""},
                            {"fail_validation": True}, {"model_version": "stale-version"}):
                with self.subTest(transport=transport, changes=changes):
                    self.assertFalse(self.gate(transport=transport, **changes))
            # Offset timestamps must be compared as instants, not relabeled UTC.
            stamp = (datetime.now(timezone.utc) - timedelta(hours=1)).astimezone(
                timezone(timedelta(hours=2)))
            self.assertFalse(self.gate(transport=transport, timestamp=stamp))
        self.assertTrue(self.gate(transport="mcp", run_id="apostrophe's ?; DROP TABLE [x]--"))


class McpSqlTests(unittest.TestCase):
    @staticmethod
    def tools():
        return {"tools": [{"name": "execute_query", "inputSchema": {
            "type": "object", "properties": {
                key: {"type": "string"} for key in ("workspaceId", "itemId", "query")}}}]}

    @staticmethod
    def result(rows, width=None):
        stream = io.StringIO(newline="")
        writer = csv.writer(stream)
        writer.writerow(["column"] * (width or len(rows[0])))
        writer.writerows(rows)
        return {"content": [{"type": "text", "text": f"Query returned {len(rows)} rows."},
                            {"type": "resource", "resource": {
                                "uri": "memory://result", "mimeType": "text/csv",
                                "text": stream.getvalue()}}]}

    def client(self, result=None, listing=None, failure=None, sse=False, transform=None):
        calls = []
        token_audiences = []
        target = {"source_workspace_id": str(deploy.uuid.UUID(int=42)),
                  "gold_database": str(deploy.uuid.UUID(int=43)),
                  "gold_lakehouse_id": str(deploy.uuid.UUID(int=44))}
        def opener(request, **kwargs):
            self.assertEqual(kwargs["timeout"], 30)
            calls.append(request)
            message = json.loads(request.data)
            method = message["method"]
            if method == "initialize":
                reply_result = {"protocolVersion": "2025-03-26"}
            elif method == "notifications/initialized":
                return Response({}, status=202)
            elif method == "tools/list":
                reply_result = self.tools() if listing is None else listing
            else:
                self.assertEqual(method, "tools/call")
                self.assertEqual(message["params"]["arguments"]["itemId"], target["gold_database"])
                self.assertEqual(message["params"]["arguments"]["workspaceId"], target["source_workspace_id"])
                if failure:
                    raise failure
                reply_result = result
            reply = {"jsonrpc": "2.0", "id": message["id"], "result": reply_result}
            if transform:
                reply = transform(method, reply)
            response = Response(reply, headers={
                "Content-Type": "application/json", "Mcp-Session-Id": "technical-session"})
            if sse:
                response.headers["Content-Type"] = "text/event-stream"
                raw = io.BytesIO((": keepalive\n\n"
                                 "data: " + json.dumps(reply) + "\n\n").encode())
                response.readline = raw.readline
            return response
        def token(audience):
            token_audiences.append(audience)
            return "memory-only"
        client = deploy.McpSqlCursor(target, opener=opener, token_provider=token)
        self.assertEqual(token_audiences, ["https://api.fabric.microsoft.com"])
        return client, calls

    def test_json_and_sse_handshake_session_headers_and_bound_literals(self):
        for sse in (False, True):
            client, calls = self.client(result=self.result([(0,)]), sse=sse)
            self.assertEqual(client.execute(deploy.VALIDATION_SQL, "run's ?;--").fetchone(), (0,))
            message = json.loads(calls[-1].data)
            self.assertIn("'run''s ?;--'", message["params"]["arguments"]["query"])
            self.assertEqual([json.loads(call.data)["method"] for call in calls],
                             ["initialize", "notifications/initialized", "tools/list", "tools/call"])
            for call in calls:
                self.assertEqual(call.full_url, deploy.McpSqlCursor.URL)
                self.assertEqual(call.get_header("X-ms-fabric-skill"), "sqldw-cli")
                self.assertEqual(call.get_header("Authorization"), "Bearer memory-only")
            for call in calls[1:]:
                self.assertEqual(call.get_header("Mcp-session-id"), "technical-session")
                self.assertEqual(call.get_header("Mcp-protocol-version"), "2025-03-26")

    def test_readiness_aggregates_alias_columns_for_sql_endpoint_csv_headers(self):
        for query, params, aliases in (
            (deploy.VALIDATION_SQL, ("run",), ("validation_issue_count",)),
            (deploy.COMPLETION_SQL, ("run",), ("publication_completion_count",)),
            (deploy.COUNTS_SQL.format(schema="conformed", table="dim_date"), ("run",),
             ("published_row_count", "other_run_row_count")),
        ):
            with self.subTest(query=query):
                client, calls = self.client(result=self.result([(0,) * len(aliases)]))
                client.execute(query, *params)
                sql = json.loads(calls[-1].data)["params"]["arguments"]["query"].lower()
                for alias in aliases:
                    self.assertIn(f"as {alias}", sql)

    def test_missing_ambiguous_failed_and_malformed_results_fail_closed(self):
        valid = self.result([(0,)])
        cases = [
            {}, {"isError": True, "content": [{"type": "text", "text": "PRIVATE SQL"}]},
            {"content": []}, {"content": valid["content"] + valid["content"]},
            self.result([], width=1), self.result([(0,), (0,)]),
            self.result([("False",)]), self.result([("",)]), self.result([("-1",)]),
            self.result([(0, 0)]), self.result([(0,)] * 10000),
            {"content": [{"type": "resource", "resource": {
                "mimeType": "text/csv", "text": 'a\n"unterminated'}}]},
            {"content": [{"type": "resource", "resource": {
                "mimeType": "text/csv", "text": "a,b\n0\n"}}]},
            {"content": [{"type": "resource", "resource": {
                "mimeType": "application/json", "text": "PRIVATE"}}]},
            {"content": [valid["content"][1], {"type": "text", "text": "Query returned 2 rows."}]},
        ]
        for result in cases:
            with self.subTest(result_type=type(result)):
                client, _ = self.client(result=result)
                with self.assertRaises(deploy.DeploymentError) as caught:
                    client.execute(deploy.VALIDATION_SQL, "run")
                self.assertNotIn("PRIVATE", str(caught.exception))

    def test_invalid_tool_discovery_and_arbitrary_statements_are_rejected(self):
        for listing in ({"tools": []}, {"tools": self.tools()["tools"] * 2},
                        {"tools": [{"name": "execute_query"}]},
                        dict(self.tools(), nextCursor="next")):
            with self.assertRaises(deploy.DeploymentError):
                self.client(listing=listing)
        client, calls = self.client(result=self.result([(0,)]))
        for query, params in (("SELECT 1", ()), ("DELETE FROM x", ()),
                              (deploy.VALIDATION_SQL, (None,)),
                              (deploy.VALIDATION_SQL, ("run", "extra"))):
            with self.assertRaises(deploy.DeploymentError):
                client.execute(query, *params)
        self.assertEqual(len(calls), 3)

    def test_bad_rpc_envelopes_protocol_and_timestamp_fail_closed(self):
        corruptions = [
            lambda reply: dict(reply, id=reply["id"] + 1),
            lambda reply: dict(reply, id=str(reply["id"])),
            lambda reply: dict(reply, jsonrpc="1.0"),
            lambda reply: dict(reply, error={"message": "PRIVATE SQL"}),
            lambda reply: [],
        ]
        for sse in (False, True):
            for corrupt in corruptions:
                def transform(method, reply):
                    return corrupt(reply) if method == "tools/call" else reply
                client, _ = self.client(result=self.result([(0,)]), sse=sse, transform=transform)
                with self.assertRaises(deploy.DeploymentError) as caught:
                    client.execute(deploy.VALIDATION_SQL, "run")
                self.assertNotIn("PRIVATE", str(caught.exception))
        with self.assertRaises(deploy.DeploymentError):
            self.client(transform=lambda method, reply: dict(
                reply, result={"protocolVersion": "unknown"}) if method == "initialize" else reply)
        client, _ = self.client(result=self.result([("COMPLETE", "run", "version", "PRIVATE")]))
        with self.assertRaisesRegex(deploy.DeploymentError, "types are invalid"):
            client.execute(deploy.PUBLICATION_SQL)

    def test_http_failure_is_sanitized_and_never_retried(self):
        for status in (302, 401, 403, 429, 503):
            error = urllib.error.HTTPError(deploy.McpSqlCursor.URL, status, "PRIVATE", {},
                                           io.BytesIO(b"PRIVATE SQL AND ROW"))
            client, calls = self.client(failure=error)
            with self.assertRaisesRegex(deploy.DeploymentError, f"HTTP {status}") as caught:
                client.execute(deploy.VALIDATION_SQL, "run")
            self.assertNotIn("PRIVATE", str(caught.exception))
            self.assertEqual(len(calls), 4)
        self.assertIsNone(deploy.NoRedirect().redirect_request(
            None, None, 302, "", {}, "https://untrusted.invalid"))

    def test_cli_mcp_dry_run_offline_identity_and_transport_selection(self):
        plans = []
        with patch.object(deploy, "azure_token", side_effect=AssertionError("auth prohibited")), \
             patch.object(deploy.McpSqlCursor, "rpc", side_effect=AssertionError("network prohibited")), \
             patch.object(deploy.Fabric, "request", side_effect=AssertionError("network prohibited")):
            for args in ([], ["--sql-transport", "odbc"], ["--sql-transport", "mcp"]):
                output = io.StringIO()
                with patch("sys.stdout", new=output):
                    self.assertEqual(deploy.main(["--dry-run"] + args), 0)
                plans.append(json.loads(output.getvalue()))
        self.assertEqual(plans[0]["fingerprint"], plans[1]["fingerprint"])
        self.assertNotEqual(plans[0]["fingerprint"], plans[2]["fingerprint"])
        self.assertEqual(plans[2]["sql_transport"], "mcp")
        for plan, expected in ((plans[0], deploy.sql_gold_gate), (plans[2], deploy.mcp_gold_gate)):
            self.assertIs(deploy.Deployment(None, plan, None, {}, {}).gold_check, expected)
        with patch("sys.stdout", new=io.StringIO()), \
             patch.object(deploy.Fabric, "request", side_effect=AssertionError("network prohibited")):
            with self.assertRaisesRegex(deploy.DeploymentError, "review required"):
                deploy.main(["--apply", "--sql-transport", "mcp",
                             "--reviewed-plan-sha256", plans[0]["fingerprint"]])


if __name__ == "__main__":
    unittest.main()
