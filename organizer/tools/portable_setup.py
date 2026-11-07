"""Two review-first setup pipelines: Fabric data execution and local consumers.

Planning is offline. --apply requires the fingerprint printed for identical inputs.
No tenant settings, permissions, schedules, publishing or source resets are managed.
"""
from __future__ import annotations

import argparse
import ast
import base64
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import tempfile

import deploy_workshop as deploy
import reference_consumers
import stage_cms


ROOT = deploy.ROOT
PIPELINE = "AMC - Run Data Steps"
LAB = "AMC_OMOP_Lab_Reference"
LAB_NOTEBOOK = "08 - Prepare OMOP Lab Reference"
LAB_MODEL = "AMC OMOP Lab Reference"
DATA_STEPS = ("provision", "stage-cms", "deploy", "run")
CONSUMER_STEPS = ("lab", "models", "reports", "agents", "ontology-preview", "ontology-apply", "validate")
TERMINAL = ("Completed", "Failed", "Cancelled", "Canceled", "Deduped")
MANUAL_GATES = [
    "Provide licensed Athena files and source access in the destination tenant.",
    "Review source connections/credentials if refresh fails; no credential retry.",
    "Review/apply Prep data for AI and Verified Answers in the supported Fabric UI.",
    "Review ontology preview, explicitly apply separately, then materialize/refresh its graph in Fabric.",
    "Rehearse reports, accessibility and draft-agent answers; inspect generated queries in Fabric.",
    "Agents stay unpublished; no app, schedule, permissions or tenant settings are changed.",
]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed


def data_pipeline(workspace_id, notebook_ids):
    """Success-only chain; skipped steps succeed, failures stop downstream steps."""
    deploy.require(set(notebook_ids) == set(range(1, 8)), "Seven resolved notebook IDs are required.")
    guards = {
        "name": "Authorize range", "type": "IfCondition", "dependsOn": [],
        "typeProperties": {
            "expression": {"type": "Expression", "value":
                "@and(pipeline().parameters.allowDataWrites, and(greaterOrEquals(pipeline().parameters.startStep, 1), "
                "and(lessOrEquals(pipeline().parameters.endStep, 7), "
                "lessOrEquals(pipeline().parameters.startStep, pipeline().parameters.endStep))))"},
            "ifTrueActivities": [],
            "ifFalseActivities": [{
                "name": "Reject unapproved run", "type": "Fail",
                "typeProperties": {"errorCode": "ReviewRequired",
                                   "message": "Review source prerequisites and range; explicitly set allowDataWrites=true."},
            }],
        },
    }
    activities = [guards]
    previous = guards["name"]
    for number in range(1, 8):
        name = f"Step {number:02}"
        activity = {
            "name": name, "type": "IfCondition",
            "dependsOn": [{"activity": previous, "dependencyConditions": ["Succeeded"]}],
            "typeProperties": {
                "expression": {"type": "Expression", "value":
                    f"@and(lessOrEquals(pipeline().parameters.startStep, {number}), "
                    f"greaterOrEquals(pipeline().parameters.endStep, {number}))"},
                "ifFalseActivities": [],
                "ifTrueActivities": [{
                    "name": f"Run {number:02}", "type": "TridentNotebook",
                    "dependsOn": [],
                    "policy": {"timeout": "0.12:00:00", "retry": 0, "retryIntervalInSeconds": 30,
                               "secureInput": True, "secureOutput": True},
                    "typeProperties": {"workspaceId": workspace_id, "notebookId": notebook_ids[number],
                                       **({"notebookParameters": {"stage": {"value": "build", "type": "string"}}}
                                          if number == 6 else {})},
                }],
            },
        }
        activities.append(activity)
        previous = name
    return {"properties": {
        "parameters": {
            "startStep": {"type": "Int", "defaultValue": 1},
            "endStep": {"type": "Int", "defaultValue": 7},
            "allowDataWrites": {"type": "Bool", "defaultValue": False},
        },
        "activities": activities,
    }}


def configuration(path):
    config = deploy.read_json(path)
    deploy.require(set(config) <= {"workspace", "value_set", "variables"}, "Unknown setup configuration key.")
    workspace = config.get("workspace")
    deploy.require(isinstance(workspace, str) and workspace.strip(), "A target workspace name is required.")
    variables = config.get("variables", {})
    deploy.require(isinstance(variables, dict), "variables must be a configuration object.")
    required = {"omop_athena_url", "omop_vocabulary_version", "synthea_reference_date", "cms_source_mode"}
    deploy.require(required <= set(variables), "Explicit Athena, vocabulary, Synthea date and CMS source settings required.")
    # Preserve configurations from the earlier runner, but deploy the notebook's canonical value.
    if variables["cms_source_mode"] == "api":
        variables = {**variables, "cms_source_mode": "direct"}
    deploy.require(variables["cms_source_mode"] in ("direct", "staged"),
                   "CMS source mode must be direct or staged.")
    deploy.require(not re.search(r"[?#]", variables["omop_athena_url"])
                   and variables["omop_athena_url"].startswith("https://"),
                   "Athena location must be an unsigned HTTPS location; never put tokens in configuration.")
    deploy.require("REPLACE" not in json.dumps(variables), "Replace example configuration placeholders.")
    deploy.require("omop_enabled" not in variables or variables["omop_enabled"] is True,
                   "The complete solution requires Boolean omop_enabled=true.")
    variables = {**variables, "environment_name": workspace, "omop_enabled": True}
    return workspace, config.get("value_set", deploy.WORKSPACE), variables


def build_plan(args):
    workspace, selected, overrides = configuration(args.config)
    plan, variables, values, notebooks = deploy.local_plan(
        ROOT, "all", selected, workspace_name=workspace, target_overrides=overrides)
    available = DATA_STEPS if args.pipeline == "data" else CONSUMER_STEPS
    requested = args.steps or (("provision", "deploy") if args.pipeline == "data"
                               else ("lab", "models", "reports", "agents", "ontology-preview", "validate"))
    deploy.require(set(requested) <= set(available) and len(set(requested)) == len(requested),
                   "Invalid or duplicate steps for this pipeline.")
    steps = [step for step in available if step in requested]
    deploy.require("ontology-apply" not in steps or steps == ["ontology-apply"],
                   "Ontology application is a separate preview-confirmed step.")
    deploy.require(1 <= args.start_step <= args.end_step <= 7, "Step range must be within 01–07.")
    inputs = [Path(__file__), ROOT / "organizer" / "tools" / "reference_consumers.py",
              ROOT / "organizer" / "tools" / "stage_cms.py"]
    inputs += list((ROOT / "organizer" / "templates").rglob("*"))
    inputs += [ROOT / "hackathon_guidance" / name
               for name in ("03_lab1_omop_notebook.md", "04_lab2_omop_analytical_tables.md")]
    source_hashes = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                     for path in inputs if path.is_file()}
    plan.update({
        "pipeline": args.pipeline, "steps": steps, "range": [args.start_step, args.end_step],
        "initialize_baseline": args.initialize_baseline, "run_label": args.run_label,
        "capacity_confirmed": getattr(args, "capacity_confirmed", False),
        "timeout_seconds": args.timeout_seconds, "sql_transport": args.sql_transport,
        "source_hashes": source_hashes, "manual_gates": MANUAL_GATES,
        "ontology_confirmation": args.ontology_preview_sha256,
        "ontology_yes": args.confirm_ontology,
        "state_directory": str(args.state_directory.resolve()),
        "cms_source_directory": str(args.cms_source_directory.resolve()) if args.cms_source_directory else None,
    })
    if "stage-cms" in steps:
        deploy.require(args.cms_source_directory and values["cms_source_mode"] == "staged",
                       "stage-cms requires staged mode and --cms-source-directory.")
        payload, _, destination = stage_cms.build_package(
            args.cms_source_directory, values["cms_metadata_api"], values.get("cms_release_pin", ""))
        deploy.require(values["cms_staged_package"] == destination,
                       "Set cms_staged_package to the content-addressed destination printed by stage_cms.py's offline plan.")
        plan["cms_package_sha256"] = hashlib.sha256(payload).hexdigest()
    plan["fingerprint"] = digest(plan)
    return plan, variables, values, notebooks


class State:
    """Local operational metadata only. Exclusive process lock prevents duplicate submissions."""

    def __init__(self, folder, workspace_id):
        self.folder = folder / workspace_id
        self.path = self.folder / "state.json"
        self.data = deploy.read_json(self.path) if self.path.is_file() else {}

    def save(self):
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(json.dumps(self.data, indent=2) + "\n", encoding="utf-8")
        temporary.replace(self.path)

    @contextmanager
    def lock(self):
        self.folder.mkdir(parents=True, exist_ok=True)
        lock = self.folder / "running.lock"
        try:
            handle = lock.open("x", encoding="utf-8")
        except FileExistsError:
            raise deploy.DeploymentError("Setup lock exists; inspect active process/jobs before removing the exact lock file.") from None
        try:
            with handle:
                handle.write(utc())
            self.data = deploy.read_json(self.path) if self.path.is_file() else {}
            yield
        finally:
            lock.unlink()


class Setup(deploy.Deployment):
    def __init__(self, api, plan, variables, values, notebooks, state_directory, **kwargs):
        super().__init__(api, plan, variables, values, notebooks, **kwargs)
        self.state_directory = state_directory
        self.receipts = None

    def discover(self):
        result = super().discover()
        self.receipts = State(self.state_directory, self.ws)
        return result

    def managed(self, name, kind):
        collisions = [item for item in self.items if item.get("displayName") == name]
        item = deploy.unique(collisions, name, kind, optional=True)
        allowed_pair = (name in ("AMC CMS Stars Reference", LAB_MODEL)
                        and kind in ("SemanticModel", "Report")
                        and all(entry.get("type") in ("SemanticModel", "Report") for entry in collisions))
        deploy.require(not collisions or item is not None or allowed_pair,
                       "Managed artifact name collides with an unexpected item type.")
        if item:
            deploy.require(item.get("description", "").startswith(self.owner),
                           "Existing artifact is not owned by this setup; preserving it unchanged.")
        return item

    def artifact(self, name, kind, definition=None):
        existing = self.managed(name, kind)
        revision = self.definition_revision(definition) if definition else None
        if existing and definition:
            deploy.require(self.state(existing).get("revision") == revision,
                           "Existing artifact differs or lacks reviewed revision proof; preserving it unchanged.")
        return self.upsert(name, kind, definition)

    def preflight_consumers(self):
        for name, kind in [(LAB, "Lakehouse"), (LAB_NOTEBOOK, "Notebook"), (LAB_MODEL, "SemanticModel"),
                           ("AMC Shared Foundation Reference", "Report"), ("AMC CMS Stars Reference", "Report"),
                           ("AMC OMOP Lab Reference", "Report"), ("AMC Shared Reference Agent", "DataAgent"),
                           ("AMC OMOP Lab Reference Agent", "DataAgent"), (PIPELINE, "DataPipeline")]:
            self.managed(name, kind)

    def deploy_data(self):
        ids = {}
        for number, path in self.notebooks.items():
            if number not in range(1, 8):
                continue
            item = self.managed(path.name.removesuffix(".Notebook"), "Notebook")
            deploy.require(item is not None, "Provision notebooks before deploying the data pipeline.")
            self.require_revision(number, item)
            ids[number] = item["id"]
        definition = {"parts": [deploy.part("pipeline-content.json", json.dumps(data_pipeline(self.ws, ids)))]}
        with self.skill("pipeline-migration"):
            self.artifact(PIPELINE, "DataPipeline", definition)

    @contextmanager
    def skill(self, name):
        previous = self.api.skill
        self.api.skill = name
        try:
            yield
        finally:
            self.api.skill = previous

    def job(self, item, job_type, key, execution_data=None):
        base = f"workspaces/{self.ws}/items/{item['id']}/jobs/instances"
        revision = self.state(item).get("revision")
        deploy.require(revision, "Job item has no deployment revision proof.")
        receipt = self.receipts.data.get(key)
        invocation = digest(execution_data or {})
        if receipt is None:
            deploy.require(not any(job.get("status") not in TERMINAL for job in self.api.pages(base)),
                           "Item has an active job; inspect instead of submitting another.")
            receipt = {"item_id": item["id"], "revision": revision, "submission_started": utc(),
                       "invocation": invocation}
            self.receipts.data[key] = receipt
            self.receipts.save()
            _, headers, response = self.api.request("POST", base + "?jobType=" + job_type,
                                                   {"executionData": execution_data or {}})
            job_id = (response or {}).get("id")
            if not job_id and headers.get("location"):
                location = self.api.url(headers["location"])
                deploy.require(location.startswith(self.api.url(base) + "/"), "Unexpected job location; inspect before retry.")
                job_id = location.rstrip("/").rsplit("/", 1)[-1]
            deploy.require(job_id, "Submission ambiguous; inspect job history. Receipt prevents automatic resubmission.")
            receipt["job_id"] = job_id
            self.receipts.save()
        deploy.require(receipt["item_id"] == item["id"] and receipt["revision"] == revision,
                       "Job receipt belongs to a different item/revision.")
        deploy.require(receipt.get("invocation") == invocation, "Run label already refers to different parameters.")
        deploy.require(receipt.get("job_id"), "Submission receipt has no job ID; inspect job history, never blindly resubmit.")
        deadline = self.api.clock() + self.api.timeout
        while self.api.clock() < deadline:
            result = self.api.get(base + "/" + receipt["job_id"])
            receipt["status"] = result["status"]
            self.receipts.save()
            if result["status"] == "Completed":
                return result
            deploy.require(result["status"] not in TERMINAL, "Job failed/cancelled; no automatic retry. Review diagnostics in Fabric.")
            self.api.sleep(15)
        raise deploy.DeploymentError("Job still active or unknown; resume with identical arguments to monitor, not resubmit.")

    def run_data(self):
        start, end = self.plan["range"]
        deploy.require(start > 5 or self.plan["initialize_baseline"],
                       "Running baseline steps requires --initialize-baseline.")
        if start >= 6:
            self.gold_ready()
        for number in range(start, end + 1):
            item = self.managed(self.notebooks[number].name.removesuffix(".Notebook"), "Notebook")
            deploy.require(item, "Required notebook is missing.")
            self.require_revision(number, item)
        self.deploy_data()
        item = self.managed(PIPELINE, "DataPipeline")
        key = "data:" + self.plan["run_label"]
        previous = self.receipts.data.get(key)
        deploy.require(not previous or previous.get("range") in (None, [start, end]),
                       "Run label already refers to another range; choose a different reviewed label.")
        with self.skill("pipeline-migration"):
            job = self.job(item, "Pipeline", key, {"parameters": {
                "startStep": start, "endStep": end, "allowDataWrites": True,
            }})
        self.receipts.data[key]["range"] = [start, end]
        self.receipts.save()
        # Bind notebook success to this bounded pipeline run and current deployed revision.
        started, ended = timestamp(job["startTimeUtc"]), timestamp(job["endTimeUtc"])
        for number in range(start, end + 1):
            notebook = self.managed(self.notebooks[number].name.removesuffix(".Notebook"), "Notebook")
            matches = [entry for entry in self.api.pages(
                f"workspaces/{self.ws}/items/{notebook['id']}/jobs/instances")
                if entry.get("jobType") in ("RunNotebook", "PipelineRunNotebook")
                and entry.get("status") == "Completed"
                and entry.get("startTimeUtc") and entry.get("endTimeUtc")
                and started <= timestamp(entry["startTimeUtc"]) <= timestamp(entry["endTimeUtc"]) <= ended]
            deploy.require(len(matches) == 1, "Pipeline notebook evidence missing/ambiguous; no consumer handoff.")
            revision = self.require_revision(number, notebook)
            self.save_state(notebook, {"revision": revision, "job_id": matches[0]["id"], "job_revision": revision})

    def stage_cms(self, source):
        deploy.require(self.values["cms_source_mode"] == "staged" and source, "CMS staging inputs required.")
        for item in self.items:
            if item.get("type") == "Notebook" and item.get("description", "").startswith(self.owner):
                jobs = self.api.pages(f"workspaces/{self.ws}/items/{item['id']}/jobs/instances")
                deploy.require(all(job.get("status") in TERMINAL for job in jobs),
                               "Managed notebook active; do not stage during a run.")
        payload, files, destination = stage_cms.build_package(
            source, self.values["cms_metadata_api"], self.values.get("cms_release_pin", ""))
        deploy.require(hashlib.sha256(payload).hexdigest() == self.plan["cms_package_sha256"]
                       and destination == self.values["cms_staged_package"], "CMS inputs changed after review.")
        lakehouse = self.lakehouses()[self.values["bronze_lakehouse_name"]]
        stage_cms.stage_package(stage_cms.OneLake(self.ws, lakehouse), payload, files, destination)

    def endpoint(self, lakehouse_id):
        deadline = self.api.clock() + self.api.timeout
        while self.api.clock() < deadline:
            detail = self.api.get(f"workspaces/{self.ws}/lakehouses/{lakehouse_id}")
            properties = detail.get("properties", {})
            deploy.require(properties.get("defaultSchema"), "Schema-enabled lakehouse required.")
            endpoint = properties.get("sqlEndpointProperties", {})
            if endpoint.get("provisioningStatus") in ("Success", "Succeeded") and endpoint.get("connectionString"):
                return endpoint
            self.api.sleep(15)
        raise deploy.DeploymentError("Lakehouse SQL endpoint not ready; no downstream artifact deployed.")

    def lab_definition(self, lakehouse_id):
        source_id = self.lakehouses()[self.values["omop_lakehouse_name"]]
        deploy.require(lakehouse_id != source_id, "Lab destination cannot be the source.")
        guide = (ROOT / "organizer" / "omop-lab-reference-preparation.md").read_text(encoding="utf-8")
        blocks = re.findall(r"```python\n(.*?)\n```", guide, re.S)
        deploy.require(len(blocks) == 8, "Lab guidance changed; review its notebook scaffolding.")
        blocks[0] = (
            'environment = "dev"\n'
            f'source_tables_uri = "abfss://{self.ws}@onelake.dfs.fabric.microsoft.com/{source_id}/Tables"\n'
            f'team_tables_uri = "abfss://{self.ws}@onelake.dfs.fabric.microsoft.com/{lakehouse_id}/Tables"\n'
            "team_target_confirmed = True\n")
        headings = [
            "Isolated teaching destination", "Guard source and destination",
            "Pin a complete publication", "Verify evidence families",
            "Check the supported scenario", "Project four lab inputs",
            "Validate grain and missing evidence", "Write once and verify readback",
        ]
        cells = []
        for heading, block in zip(headings, blocks):
            ast.parse(block)
            cells.extend([
                {"cell_type": "markdown", "metadata": {}, "source": [
                    f"## {heading}\n", "\n",
                    "Preserve the published Lab 1 safeguards. Fictional FIT and synthetic readiness "
                    "are separate populations. Existing outputs stop this write-once notebook.\n"]},
                {"cell_type": "code", "metadata": {}, "execution_count": None,
                 "outputs": [], "source": (block + "\n").splitlines(True)},
            ])
        cells.append({"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
                      "source": ['assert handoff_ready is True\n',
                                 'notebookutils.notebook.exit("Four lab tables validated")\n']})
        notebook = {"nbformat": 4, "nbformat_minor": 5, "cells": cells, "metadata": {
            "kernelspec": {"display_name": "Synapse PySpark", "language": "python", "name": "synapse_pyspark"},
            "language_info": {"name": "python"},
            "dependencies": {"lakehouse": {
                "default_lakehouse": lakehouse_id, "default_lakehouse_name": LAB,
                "default_lakehouse_workspace_id": self.ws, "known_lakehouses": [{"id": lakehouse_id}],
            }},
        }}
        return {"format": "ipynb", "parts": [deploy.part("notebook-content.ipynb", json.dumps(notebook))]}

    def prepare_lab(self):
        self.gold_ready()
        lakehouse = self.artifact(LAB, "Lakehouse")
        definition = self.lab_definition(lakehouse)
        # Notebook 08 is not an ordinal managed by Deployment.notebook_revision.
        self.create_consumer(LAB_NOTEBOOK, "Notebook", definition)
        item = self.managed(LAB_NOTEBOOK, "Notebook")
        if "lab-write-once" not in self.receipts.data:
            deploy.require(not self.api.pages(f"workspaces/{self.ws}/items/{item['id']}/jobs/instances"),
                           "Lab notebook already has history without a receipt; inspect, do not overwrite or rerun.")
        self.job(item, "RunNotebook", "lab-write-once")
        self.endpoint(lakehouse)

    def create_consumer(self, name, kind, definition):
        """Create-only definitions: never replace existing user-authored model/agent state."""
        existing = self.managed(name, kind)
        revision = self.definition_revision(definition)
        if existing:
            if kind == "Notebook" and not self.state(existing):
                deploy.require(not self.api.pages(
                    f"workspaces/{self.ws}/items/{existing['id']}/jobs/instances"),
                    "Unproven lab notebook has execution history; inspect, do not adopt or rerun.")
                self.verify_consumer(existing, kind, definition)
                self.save_state(existing, {"revision": revision})
            deploy.require(self.state(existing).get("revision") == revision,
                           "Existing consumer differs or is unproven; preserved unchanged. Use a new reviewed artifact.")
            return existing["id"]
        collection = {"SemanticModel": "semanticModels", "Report": "reports",
                      "DataAgent": "dataAgents", "Notebook": "notebooks"}[kind]
        self.api.mutate("POST", f"workspaces/{self.ws}/{collection}",
                        {"displayName": name, "description": self.owner, "definition": definition})
        self.items = self.api.pages(f"workspaces/{self.ws}/items")
        item = self.managed(name, kind)
        deploy.require(item, "Created consumer not discoverable; inspect before retry.")
        self.verify_consumer(item, kind, definition)
        self.save_state(item, {"revision": revision})
        return item["id"]

    def verify_consumer(self, item, kind, definition):
        actual = self.get_definition(kind, item)
        received = {p["path"].replace("semantic_model-", "semantic-model-"):
                    base64.b64decode(p["payload"]).decode().replace("\r\n", "\n")
                    for p in actual["definition"]["parts"]}
        expected = {p["path"]: base64.b64decode(p["payload"]).decode().replace("\r\n", "\n")
                    for p in definition["parts"]}
        deploy.require(set(expected) <= set(received), "Consumer readback missing required definition parts.")
        if kind == "Notebook":
            wanted = json.loads(expected["notebook-content.ipynb"])
            got = json.loads(received["notebook-content.ipynb"])
            cells = lambda document: [
                (cell["cell_type"], "".join(cell["source"]).replace("\r\n", "\n"), cell.get("metadata", {}))
                for cell in document["cells"]
            ]
            deploy.require(cells(got) == cells(wanted)
                           and got.get("metadata") == wanted.get("metadata"),
                           "Notebook source/bindings readback mismatch; preserving it unchanged.")
        elif kind == "DataAgent":
            deploy.require(not any("/published/" in path or path.endswith("publish_info.json") for path in received),
                           "Agent is not draft-only; inspect in Fabric.")
            for path in expected:
                wanted, got = json.loads(expected[path]), json.loads(received[path])
                if path.endswith("stage_config.json"):
                    deploy.require(got.get("aiInstructions") == wanted["aiInstructions"], "Agent instructions readback mismatch.")
                if path.endswith("datasource.json"):
                    deploy.require(got.get("artifactId") == wanted["artifactId"]
                                   and got.get("workspaceId") == self.ws,
                                   "Agent source readback mismatch.")
                    selected = lambda source: {v["display_name"] for v in source["elements"] if v.get("is_selected")}
                    deploy.require(selected(got) == selected(wanted), "Agent table scope readback mismatch.")
        elif kind == "Report":
            connection = json.loads(received["definition.pbir"])["datasetReference"]["byConnection"]["connectionString"]
            desired = json.loads(expected["definition.pbir"])["datasetReference"]["byConnection"]["connectionString"]
            deploy.require(desired.split("=")[-1].lower() in connection.lower(), "Report model binding mismatch.")
        elif kind == "SemanticModel":
            expressions = received.get("definition/expressions.tmdl", "")
            wanted = expected.get("definition/expressions.tmdl", "")
            urls = re.findall(r"https://onelake\.dfs\.fabric\.microsoft\.com/[^\" ]+", wanted)
            deploy.require(urls and all(url in expressions for url in urls), "Model source readback mismatch.")

    def lab_complete(self):
        item = self.managed(LAB_NOTEBOOK, "Notebook")
        receipt = self.receipts.data.get("lab-write-once", {})
        deploy.require(item and receipt.get("status") == "Completed" and receipt.get("item_id") == item["id"],
                       "Complete the write-once lab step before consumers.")
        current = self.api.get(f"workspaces/{self.ws}/items/{item['id']}/jobs/instances/{receipt['job_id']}")
        deploy.require(current.get("status") == "Completed", "Lab job completion no longer verified.")
        return self.managed(LAB, "Lakehouse")["id"]

    def lab_sql_ready(self, lakehouse_id):
        endpoint = self.endpoint(lakehouse_id)
        template = deploy.read_json(ROOT / "organizer" / "templates" / "omop-lab-model.json")
        expected = {
            ("lab", path.rsplit("/", 1)[-1].removesuffix(".tmdl"), column)
            for path, text in template.items() if path.startswith("definition/tables/")
            for column in re.findall(r"^\tcolumn (\w+)$", text, re.M)
        }
        target = {"source_workspace_id": self.ws, "gold_database": endpoint["id"],
                  "gold_sql_server": endpoint["connectionString"]}
        deadline = self.api.clock() + min(self.api.timeout, 600)
        while self.api.clock() < deadline:
            if expected <= sql_columns(target, self.plan["sql_transport"]):
                return
            self.api.sleep(15)
        raise deploy.DeploymentError("Lab SQL schemas/columns not synchronized; no model deployed. Do not rerun notebook 08.")

    def models(self):
        target = self.gold_ready()
        lakehouse = self.lab_complete()
        self.lab_sql_ready(lakehouse)
        generator = deploy.load_generator(ROOT)
        with tempfile.TemporaryDirectory() as temporary, self.skill("semantic-model-authoring"):
            generator.MODELING_ROOT = Path(temporary)
            generator.apply_target(target)
            for name, tables in zip(deploy.MODELS, (generator.FOUNDATION_TABLES, generator.CMS_TABLES)):
                generator.create_semantic_model(name + ".SemanticModel", name, "Governed teaching reference.", tables)
                self.create_consumer(name, "SemanticModel",
                                     deploy.folder_definition(Path(temporary) / (name + ".SemanticModel"), "TMDL"))
            template = deploy.read_json(ROOT / "organizer" / "templates" / "omop-lab-model.json")
            parts = [deploy.part(path, text.replace("{{WORKSPACE_ID}}", self.ws)
                                 .replace("{{LAB_LAKEHOUSE_ID}}", lakehouse))
                     for path, text in template.items()]
            self.create_consumer(LAB_MODEL, "SemanticModel", {"format": "TMDL", "parts": parts})
        for name in (*deploy.MODELS, LAB_MODEL):
            self.refresh(self.managed(name, "SemanticModel"))

    def refresh(self, model):
        client = PowerBI(self.api)
        base = f"groups/{self.ws}/datasets/{model['id']}/refreshes"
        key = "refresh:" + model["id"] + ":" + self.state(model)["revision"] + ":" + self.plan["run_label"]
        receipt = self.receipts.data.get(key)
        if receipt is None:
            receipt = {"submission_started": utc()}
            self.receipts.data[key] = receipt
            self.receipts.save()
            _, headers, _ = client.request("POST", base, {"type": "full", "commitMode": "transactional"})
            location = headers.get("location")
            receipt["location"] = client.refresh_location(base, location)
            self.receipts.save()
        deploy.require(receipt.get("location"), "Refresh receipt ambiguous; inspect connections/history before retry.")
        deadline = self.api.clock() + self.api.timeout
        while self.api.clock() < deadline:
            status = client.get(receipt["location"]).get("status")
            receipt["status"] = status
            self.receipts.save()
            if status == "Completed":
                return
            deploy.require(status not in ("Failed", "Cancelled", "Disabled"),
                           "Refresh failed; configure connections/credentials in Fabric. No refresh retry.")
            self.api.sleep(15)
        raise deploy.DeploymentError("Refresh not completed; resume monitoring the same request.")

    def consumers(self, kind):
        self.gold_ready()
        self.lab_complete()
        models = [self.managed(name, "SemanticModel") for name in deploy.MODELS]
        lab = self.managed(LAB_MODEL, "SemanticModel")
        deploy.require(all(models) and lab, "All three models must exist before reports/agents.")
        with tempfile.TemporaryDirectory() as temporary:
            assets = reference_consumers.render(temporary, self.ws, models, lab)
            for item_kind, name, folder in assets:
                if item_kind != kind:
                    continue
                with self.skill("semantic-model-authoring" if kind == "Report" else "fabriciq"):
                    self.create_consumer(name, kind, deploy.folder_definition(folder))

    def ontology_definition(self):
        generator = deploy.load_generator(ROOT)
        generator.apply_target(self.gold_ready())
        with tempfile.TemporaryDirectory() as temporary:
            generator.MODELING_ROOT = Path(temporary)
            generator.create_ontology(source_annotations={
                "ONT_WorkspaceName": self.workspace_name,
                "ONT_ItemName": self.values["gold_lakehouse_name"],
                "ONT_SqlDatabase": self.values["gold_lakehouse_name"], "ONT_PinnedAtUtc": utc(),
            })
            return deploy.folder_definition(Path(temporary) / (deploy.ONTOLOGY + ".Ontology"), include_platform=True)

    def get_definition(self, kind, item):
        collection = {"Ontology": "ontologies", "SemanticModel": "semanticModels", "Report": "reports",
                      "DataAgent": "dataAgents", "Notebook": "notebooks"}.get(kind, "items")
        suffix = "?format=ipynb" if kind == "Notebook" else ""
        return self.api.mutate("POST", f"workspaces/{self.ws}/{collection}/{item['id']}/getDefinition" + suffix, {},
                               result=True)

    def ontology_preview(self):
        with self.skill("fabriciq-ontology-cli"):
            item = self.managed(deploy.ONTOLOGY, "Ontology")
            if item:
                detail = self.api.get(f"workspaces/{self.ws}/ontologies/{item['id']}")
                deploy.require(detail.get("properties", {}).get("generation") == 2,
                               "Existing ontology is not generation two; migrate through Fabric.")
            before = self.get_definition("Ontology", item) if item else None
            after = self.ontology_definition()
        preview = {"workspace_id": self.ws, "ontology_id": item["id"] if item else None,
                   "before_sha256": digest(before), "definition": after,
                   "source_fingerprint": self.plan["source_hashes"],
                   "configuration_sha256": digest(self.variables),
                   "action": "update" if item else "create",
                   "summary": "16 entities, 33 relationships; Gold SQL connector and source annotations; entity-aligned date key."}
        preview["sha256"] = digest(preview)
        self.receipts.data["ontology-preview"] = preview
        self.receipts.save()
        old_parts = {p["path"]: p["payload"] for p in (before or {}).get("definition", {}).get("parts", [])}
        new_parts = {p["path"]: p["payload"] for p in after["parts"]}
        changes = {
            "added": sorted(set(new_parts) - set(old_parts)),
            "removed": sorted(set(old_parts) - set(new_parts)),
            "changed": sorted(path for path in set(old_parts) & set(new_parts)
                              if old_parts[path] != new_parts[path]),
        }
        print(json.dumps({"ontology_preview_sha256": preview["sha256"], "action": preview["action"],
                          "summary": preview["summary"],
                          "changes": changes,
                          "full_preview": str(self.receipts.path),
                          "confirmation": "Review complete before/after definitions, then a separate ontology-apply with explicit yes."}))
        before_path = self.receipts.folder / "ontology-before.json"
        before_path.write_text(json.dumps(before, indent=2), encoding="utf-8")

    def ontology_apply(self, expected, confirmation):
        deploy.require(confirmation == "yes", "Ontology requires explicit yes after preview.")
        preview = self.receipts.data.get("ontology-preview")
        deploy.require(preview and preview["sha256"] == expected, "Review the exact ontology preview first.")
        deploy.require(preview["source_fingerprint"] == self.plan["source_hashes"], "Source changed after preview.")
        deploy.require(preview["configuration_sha256"] == digest(self.variables), "Configuration changed after preview.")
        with self.skill("fabriciq-ontology-cli"):
            item = self.managed(deploy.ONTOLOGY, "Ontology")
            deploy.require((item["id"] if item else None) == preview["ontology_id"], "Ontology identity changed; preview again.")
            current = self.get_definition("Ontology", item) if item else None
            deploy.require(digest(current) == preview["before_sha256"], "Live ontology changed; preview again.")
            key = "ontology-attempt:" + expected
            deploy.require(key not in self.receipts.data, "This ontology confirmation was already attempted; inspect readback, not retry.")
            self.receipts.data[key] = {"started": utc()}
            self.receipts.save()
            if item:
                self.api.mutate("POST", f"workspaces/{self.ws}/ontologies/{item['id']}/updateDefinition",
                                {"definition": preview["definition"]})
            else:
                self.api.mutate("POST", f"workspaces/{self.ws}/ontologies", {
                    "displayName": deploy.ONTOLOGY, "description": self.owner, "definition": preview["definition"]})
                self.items = self.api.pages(f"workspaces/{self.ws}/items")
                item = self.managed(deploy.ONTOLOGY, "Ontology")
            deploy.require(item, "Ontology not discoverable; inspect accepted attempt.")
            actual = self.get_definition("Ontology", item)
            parts = {p["path"]: base64.b64decode(p["payload"]).decode().replace("\r\n", "\n")
                     for p in actual["definition"]["parts"]}
            deploy.require(len([p for p in parts if p.startswith("entities/")]) == 16,
                           "Ontology entity readback mismatch.")
            deploy.require(len(re.findall(r"^entityRelationship ", parts["entityRelationships.tmdl"], re.M)) == 33,
                           "Ontology relationship readback mismatch.")
            self.receipts.data[key]["status"] = "definition_verified_graph_user_action_required"
            self.receipts.save()

    def validate(self):
        self.gold_ready()
        self.lab_complete()
        client = PowerBI(self.api)
        for name in (*deploy.MODELS, LAB_MODEL):
            model = self.managed(name, "SemanticModel")
            deploy.require(model, "Missing model.")
            measure = "FIT Assessment Count" if name == LAB_MODEL else "Facility Count"
            response = client.get_query(self.ws, model["id"], f'EVALUATE ROW("check", [{measure}] > 0)')
            tables = response.get("results", [{}])[0].get("tables", [])
            deploy.require(not response.get("error")
                           and not any(result.get("error") for result in response.get("results", []))
                           and len(tables) == 1 and len(tables[0].get("rows", [])) == 1
                           and tables[0]["rows"][0].get("[check]") is True,
                           "Model aggregate validation failed; result values suppressed.")
        lab = self.managed(LAB_MODEL, "SemanticModel")
        checks = validate_lab(client, self.ws, lab["id"])
        self.receipts.data["validation"] = {
            "timestamp": utc(), "aggregate_queries_passed": 3,
            "lab_truth_table_checks_passed": checks,
            "manual_gates_remaining": MANUAL_GATES,
        }
        self.receipts.save()


def sql_columns(target, transport):
    if transport == "mcp":
        return set(deploy.McpSqlCursor(target).execute(deploy.COLUMNS_SQL).fetchall())
    try:
        import pyodbc
    except ImportError:
        raise deploy.DeploymentError("SQL readiness requires pyodbc and ODBC Driver 18, or --sql-transport mcp.") from None
    server, database = target["gold_sql_server"], target["gold_database"]
    deploy.require(re.fullmatch(r"[A-Za-z0-9.-]+\.datawarehouse\.fabric\.microsoft\.com", server)
                   and re.fullmatch(r"[A-Za-z0-9_-]+", database), "Unexpected lab SQL endpoint metadata.")
    token = deploy.azure_token("https://database.windows.net").encode("utf-16-le")
    try:
        with pyodbc.connect(
            f"Driver={{ODBC Driver 18 for SQL Server}};Server={server};Database={database};"
            "Encrypt=yes;TrustServerCertificate=no;ApplicationIntent=ReadOnly;",
            attrs_before={1256: struct.pack("<I", len(token)) + token}, timeout=20,
        ) as connection:
            cursor = connection.cursor()
            cursor.timeout = 30
            return {tuple(row) for row in cursor.execute(deploy.COLUMNS_SQL).fetchall()}
    except pyodbc.Error:
        return set()


def validate_lab(client, workspace, model):
    measures = [
        "FIT Assessment Count",
        "FIT Person Count",
        "FIT Population",
        "FIT Assessable",
        "FIT Potential Gaps",
        "FIT Unknown",
        "FIT Not Eligible",
        "FIT Gap Proportion",
    ]
    row = "ROW(" + ", ".join(f'"v{i}", [{name}]' for i, name in enumerate(measures)) + ")"
    cases = [
        (row, [10, 10, 10, 5, 2, 3, 2, .4]),
        (f'CALCULATETABLE({row}, \'dim_classification\'[classification_label] = "Potential gap")',
         [2, 2, 10, 5, 2, 3, 2, .4]),
        (f'CALCULATETABLE({row}, \'dim_classification\'[classification_label] = "Needs evidence review")',
         [3, 3, 10, 5, 2, 3, 2, .4]),
        (f"CALCULATETABLE({row}, 'dim_classification'[is_assessable] = FALSE())",
         [5, 5, 10, 5, 2, 3, 2, .4]),
        (f'CALCULATETABLE({row}, \'fact_fit_assessment\'[classification] = "potential_gap")',
         [2, 2, 10, 5, 2, 3, 2, .4]),
        (f"CALCULATETABLE({row}, 'fact_fit_assessment'[assessment_date] <> DATE(2026,10,1))",
         [None] * 8),
    ]
    for classifications, expected in [
        (["potential_gap", "up_to_date"], [2, 2, 2, 2, 1, None, None, .5]),
        (["up_to_date"], [3, 3, 3, 3, 0, None, None, 0]),
        (["unknown"], [3, 3, 3, None, None, 3, None, None]),
    ]:
        if len(classifications) == 2:
            selected = "UNION(" + ", ".join(
                'TOPN(1, FILTER(ALL(\'fact_fit_assessment\'), \'fact_fit_assessment\'[classification] = "'
                + classification + '"), \'fact_fit_assessment\'[person_id], ASC)'
                for classification in classifications) + ")"
        else:
            selected = ('FILTER(ALL(\'fact_fit_assessment\'), \'fact_fit_assessment\'[classification] = "'
                        + classifications[0] + '")')
        cases.append((
            "VAR _people = SELECTCOLUMNS(" + selected + ', "person_id", \'fact_fit_assessment\'[person_id]) '
            f"RETURN CALCULATETABLE({row}, TREATAS(_people, 'dim_person'[person_id]))", expected))
    for expression, expected in cases:
        response = client.get_query(workspace, model, "EVALUATE " + expression)
        results = response.get("results", [])
        tables = results[0].get("tables", []) if len(results) == 1 else []
        rows = tables[0].get("rows", []) if len(tables) == 1 else []
        deploy.require(not response.get("error") and not any(result.get("error") for result in results)
                       and len(rows) == 1, "Lab validation query failed; result suppressed.")
        actual = [rows[0].get(f"[v{i}]") for i in range(len(expected))]
        deploy.require(all(a is None if e is None else isinstance(a, (int, float)) and math.isclose(a, e)
                           for a, e in zip(actual, expected)),
                       "Lab filter/denominator truth table failed; values suppressed.")
    query = """EVALUATE ROW("check",
        COUNTROWS('candidate_readiness') = 26
        && COUNTROWS(SUMMARIZE('candidate_readiness', 'candidate_readiness'[track],
                              'candidate_readiness'[candidate])) = 26
        && COUNTROWS(FILTER('candidate_readiness',
            NOT ISBLANK('candidate_readiness'[eligibility_count])
            || NOT ISBLANK('candidate_readiness'[exclusion_count])
            || NOT ISBLANK('candidate_readiness'[unknown_eligibility_count]))) = 0
        && CALCULATE(COUNTROWS('candidate_readiness'),
                     'dim_classification'[is_assessable] = FALSE()) = 26)"""
    response = client.get_query(workspace, model, query)
    results = response.get("results", [])
    tables = results[0].get("tables", []) if len(results) == 1 else []
    rows = tables[0].get("rows", []) if len(tables) == 1 else []
    deploy.require(not response.get("error") and not any(result.get("error") for result in results)
                   and len(rows) == 1 and rows[0].get("[check]") is True,
                   "Readiness grain/disconnection/null checks failed; values suppressed.")
    return len(cases) + 1


class PowerBI(deploy.Fabric):
    def __init__(self, api):
        super().__init__(apply=api.apply,
                         token_provider=lambda _: api.token_provider("https://analysis.windows.net/powerbi/api"),
                         sleep=api.sleep, clock=api.clock, timeout=api.timeout, skill="semantic-model-authoring")

    @staticmethod
    def refresh_location(base, location):
        deploy.require(isinstance(location, str), "Refresh accepted without valid location; inspect, no retry.")
        parsed = deploy.urllib.parse.urlsplit(location)
        expected_path = deploy.urllib.parse.urlsplit(PowerBI.url(base)).path + "/"
        deploy.require(parsed.scheme == "https" and parsed.hostname
                       and not parsed.username and not parsed.password and not parsed.query and not parsed.fragment
                       and parsed.path.startswith(expected_path),
                       "Refresh accepted without valid location; inspect, no retry.")
        request_id = parsed.path[len(expected_path):]
        deploy.require(re.fullmatch(r"[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", request_id),
                       "Refresh accepted without valid request ID; inspect, no retry.")
        # Never forward credentials to the regional host returned in Location.
        return PowerBI.url(base + "/" + request_id)

    @staticmethod
    def url(path):
        base = "https://api.powerbi.com/v1.0/myorg/"
        url = path if path.startswith("https://") else base + path
        deploy.require(url.startswith(base) and "#" not in url and "@" not in url,
                       "Refusing unexpected Power BI URL.")
        return url

    def get_query(self, workspace_id, model_id, dax):
        return self.request("POST", f"groups/{workspace_id}/datasets/{model_id}/executeQueries",
                            {"queries": [{"query": dax}], "serializerSettings": {"includeNulls": True}})[2]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pipeline", choices=("data", "consumers"))
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--steps", nargs="+")
    parser.add_argument("--cms-source-directory", type=Path)
    parser.add_argument("--start-step", type=int, default=1)
    parser.add_argument("--end-step", type=int, default=7)
    parser.add_argument("--run-label", default="initial")
    parser.add_argument("--initialize-baseline", action="store_true")
    parser.add_argument("--capacity-confirmed", action="store_true",
                        help="Operator has verified assigned active Fabric capacity; skip capacity API verification.")
    parser.add_argument("--state-directory", type=Path, default=ROOT / ".workspace" / "portable-setup")
    parser.add_argument("--timeout-seconds", type=int, default=7200)
    parser.add_argument("--sql-transport", choices=("odbc", "mcp"), default="odbc")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewed-plan-sha256")
    parser.add_argument("--ontology-preview-sha256")
    parser.add_argument("--confirm-ontology", choices=("yes",))
    args = parser.parse_args(argv)
    deploy.require(30 <= args.timeout_seconds <= 43200, "Timeout must be between 30 seconds and 12 hours.")
    plan, variables, values, notebooks = build_plan(args)
    print(json.dumps(plan, indent=2))
    if not args.apply:
        return 0
    deploy.require(args.reviewed_plan_sha256 == plan["fingerprint"], "Review the identical offline plan before applying.")
    api = deploy.Fabric(apply=True, timeout=args.timeout_seconds, skill="pipeline-migration")
    setup = Setup(api, plan, variables, values, notebooks, args.state_directory)
    print(json.dumps(setup.discover()))
    setup.preflight_ownership()
    setup.preflight_consumers()
    with setup.receipts.lock():
        for step in plan["steps"]:
            print(json.dumps({"step": step, "status": "starting"}), flush=True)
            actions = {
                "provision": setup.provision, "stage-cms": lambda: setup.stage_cms(args.cms_source_directory),
                "deploy": setup.deploy_data, "run": setup.run_data,
                "lab": setup.prepare_lab, "models": setup.models,
                "reports": lambda: setup.consumers("Report"), "agents": lambda: setup.consumers("DataAgent"),
                "ontology-preview": setup.ontology_preview,
                "ontology-apply": lambda: setup.ontology_apply(args.ontology_preview_sha256, args.confirm_ontology),
                "validate": setup.validate,
            }
            with setup.skill("spark-cli" if step in ("provision", "stage-cms", "lab") else "pipeline-migration"):
                actions[step]()
            print(json.dumps({"step": step, "status": "completed"}), flush=True)
    print(json.dumps({"automated_steps_completed": plan["steps"], "manual_gates_remaining": MANUAL_GATES}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except deploy.DeploymentError as error:
        print(f"STOP: {error}")
        raise SystemExit(1)
    except Exception:
        print("STOP: unexpected setup failure; details suppressed. Inspect local receipts and Fabric before retrying.")
        raise SystemExit(1)
