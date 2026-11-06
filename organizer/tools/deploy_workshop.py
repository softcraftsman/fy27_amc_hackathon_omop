"""Review-first, single-workspace Fabric workshop deployment.

No network access or filesystem writes occur in the default local planning mode.
Live writes require --apply and the fingerprint printed by a prior plan.
"""
from __future__ import annotations

import argparse
import base64
import csv
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
API = "https://api.fabric.microsoft.com/v1"
WORKSPACE = "AMC-HDAA-DE"
OWNER = "Managed by deploy_workshop.py (AMC-HDAA-DE)."
LIBRARY = "AMC-OMOP"
MODELS = ("AMC Shared Foundation", "AMC CMS Stars Reference")
ONTOLOGY = "AMC_Shared_Ontology"
LAKEHOUSE_KEYS = ("bronze_lakehouse_name", "silver_lakehouse_name",
                  "gold_lakehouse_name", "omop_lakehouse_name")


class DeploymentError(RuntimeError):
    """A deliberately sanitized, safe-to-display failure."""


def require(condition, message):
    if not condition:
        raise DeploymentError(message)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def part(path, content):
    if not isinstance(content, bytes):
        content = content.encode("utf-8")
    return {"path": path, "payload": base64.b64encode(content).decode("ascii"),
            "payloadType": "InlineBase64"}


def folder_definition(folder, format=None, include_platform=False):
    parts = [part(path.relative_to(folder).as_posix(), path.read_bytes())
             for path in sorted(folder.rglob("*"))
             if path.is_file() and (include_platform or path.name != ".platform")]
    require(bool(parts), "Artifact definition is empty.")
    definition = {"parts": parts}
    if format:
        definition["format"] = format
    return definition


def variable_definition(folder, selected, workspace_name=WORKSPACE, target_overrides=None):
    """Materialize chosen defaults and rebase every set without changing its values."""
    variables = read_json(folder / "variables.json")
    settings = read_json(folder / "settings.json")
    sets = {path.stem: read_json(path) for path in (folder / "valueSets").glob("*.json")}
    require(selected in sets, "Selected target value set is missing; finish artifact generation first.")
    require(sets[selected].get("name") == selected, "Value set name does not match its file.")
    require(set(settings["valueSetsOrder"]) == set(sets), "Value set ordering is incomplete.")
    by_name = {value["name"]: value for value in variables["variables"]}
    require(len(by_name) == len(variables["variables"]), "Duplicate variable names.")
    defaults = {name: value["value"] for name, value in by_name.items()}
    for value_set in sets.values():
        overrides = value_set["variableOverrides"]
        require(len({value["name"] for value in overrides}) == len(overrides),
                "Duplicate value set overrides.")
        require(all(value["name"] in by_name for value in overrides),
                "Value set overrides an unknown variable.")
    overrides = sets[selected]["variableOverrides"]
    for override in overrides:
        by_name[override["name"]]["value"] = override["value"]
    # Optional caller overrides are reviewed inputs, never persisted to the repository.
    for name, value in (target_overrides or {}).items():
        require(name in by_name, "Target override contains an unknown variable.")
        expected = by_name[name]["value"]
        require(type(value) is type(expected), "Target override has an incompatible variable type.")
        by_name[name]["value"] = value
    values = {name: value["value"] for name, value in by_name.items()}
    for value_set in sets.values():
        existing = {entry["name"]: entry for entry in value_set["variableOverrides"]}
        effective = {**defaults, **{name: entry["value"] for name, entry in existing.items()}}
        value_set["variableOverrides"] = [
            dict(existing.get(name, {}), name=name, value=value)
            for name, value in effective.items()
            if type(value) is not type(values[name]) or value != values[name]
        ]
    require(values.get("environment_name") == workspace_name, "Target environment must match the workspace.")
    require(all(isinstance(values.get(key), str) and
                re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", values[key])
                for key in LAKEHOUSE_KEYS), "Four valid configured lakehouse names are required.")
    require(len({values[key] for key in LAKEHOUSE_KEYS}) == 4, "Lakehouse names must be distinct.")
    require(re.fullmatch(r"\d{8}", str(values.get("synthea_reference_date", ""))),
            "Pin synthea_reference_date before deployment review (suggested 20261001).")
    parts = [part("variables.json", json.dumps(variables)), part("settings.json", json.dumps(settings))]
    parts.extend(part(f"valueSets/{name}.json", json.dumps(value)) for name, value in sorted(sets.items()))
    return {"parts": parts}, values


def notebook_document(source, workspace_id, lakehouses, default_name):
    """Convert Fabric Git Python cells, retaining notebook and cell metadata."""
    metadata, cells = {}, []
    current, cell_metadata, kind = [], {}, None
    lines = source.splitlines()
    index = 0

    def finish():
        if kind is None:
            return
        content = list(current)
        while content and not content[-1].strip():
            content.pop()
        if kind == "markdown":
            content = [line[2:] if line.startswith("# ") else
                       ("" if line == "#" else line) for line in content]
        cell = {"cell_type": kind, "metadata": dict(cell_metadata),
                "source": [line + "\n" for line in content]}
        if kind == "code":
            cell.update(outputs=[], execution_count=None)
        cells.append(cell)

    while index < len(lines):
        line = lines[index]
        if line.startswith("# METADATA "):
            block = []
            index += 1
            while index < len(lines) and (not lines[index].strip() or lines[index].startswith("# META ")):
                if lines[index].startswith("# META "):
                    block.append(lines[index][7:])
                index += 1
            value = json.loads("\n".join(block))
            if kind is None:
                metadata.update(value)
            else:
                cell_metadata.update(value)
            continue
        if line.startswith("# CELL ") or line.startswith("# MARKDOWN "):
            finish()
            current, cell_metadata = [], {}
            kind = "code" if line.startswith("# CELL ") else "markdown"
        elif kind is not None:
            current.append(line)
        index += 1
    finish()
    require(bool(cells), "Notebook has no Fabric cells.")
    metadata.setdefault("kernel_info", {"name": "synapse_pyspark"})
    metadata.setdefault("language_info", {"name": "python"})
    metadata.setdefault("kernelspec", {"name": "synapse_pyspark", "display_name": "Synapse PySpark"})
    # Replace the whole lakehouse block: old known_lakehouses/logical IDs cannot leak.
    metadata.setdefault("dependencies", {})["lakehouse"] = {
        "default_lakehouse": lakehouses[default_name],
        "default_lakehouse_name": default_name,
        "default_lakehouse_workspace_id": workspace_id,
        "known_lakehouses": [{"id": item_id} for item_id in lakehouses.values()],
    }
    document = {"nbformat": 4, "nbformat_minor": 4, "metadata": metadata, "cells": cells}
    try:
        import nbformat
    except ImportError:
        pass
    else:
        nbformat.validate(document)
    return document


def notebook_definition(folder, workspace_id, lakehouses, default_name, expected_values=None):
    document = notebook_document((folder / "notebook-content.py").read_text(encoding="utf-8-sig"),
                                 workspace_id, lakehouses, default_name)
    if expected_values is not None:
        # Defaults cannot override a value set subsequently activated in the UI.
        # Fail before any baseline writes rather than running with that stale set.
        guard = (
            f"_deployment_expected = {expected_values!r}\n"
            f"_deployment_config = notebookutils.variableLibrary.getLibrary({LIBRARY!r})\n"
            "for _deployment_name, _deployment_value in _deployment_expected.items():\n"
            "    _deployment_actual = getattr(_deployment_config, _deployment_name)\n"
            "    if isinstance(_deployment_value, bool):\n"
            "        _deployment_matches = str(_deployment_actual).strip().lower() == str(_deployment_value).lower()\n"
            "    else:\n"
            "        _deployment_matches = str(_deployment_actual) == str(_deployment_value)\n"
            "    if not _deployment_matches:\n"
            "        raise ValueError('Target configuration differs; review Variable Library defaults/active value set before running.')\n"
        )
        insertion = next((index for index, cell in enumerate(document["cells"])
                          if cell["cell_type"] == "code"
                          and not "".join(cell["source"]).lstrip().startswith("from __future__ import")),
                         len(document["cells"]))
        document["cells"].insert(insertion, {
            "cell_type": "code", "metadata": {}, "source": guard.splitlines(keepends=True),
            "outputs": [], "execution_count": None})
    definition = {"format": "ipynb",
                  "parts": [part("notebook-content.ipynb", json.dumps(document))]}
    return definition


def load_generator(root):
    spec = importlib.util.spec_from_file_location("deployment_shared_generator",
                                                root / "organizer" / "tools" / "generate_shared_platform.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check_omop_artifacts(root):
    """Render only notebooks in memory: never invoke the generator's writers."""
    path = root / "organizer" / "tools" / "generate_omop_artifacts.py"
    spec = importlib.util.spec_from_file_location("deployment_omop_generator", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    expected = module.render_notebooks()
    for output, content in expected.items():
        require(output.is_file() and output.read_text(encoding="utf-8") == content,
                "OMOP source/artifact drift: regenerate OMOP artifacts before deployment review.")


def local_plan(root, stage, selected, retry_failed=False, workspace_name=WORKSPACE,
               target_overrides=None):
    check_omop_artifacts(root)
    folder = root / "fabric_workspace"
    definition, values = variable_definition(folder / f"{LIBRARY}.VariableLibrary", selected,
                                             workspace_name, target_overrides)
    notebooks = {}
    for path in sorted(folder.glob("*.Notebook")):
        match = re.match(r"^(0[0-7]) - ", path.name)
        if match:
            number = int(match[1])
            require(number not in notebooks, "Multiple notebooks share a managed ordinal.")
            notebooks[number] = path
    require(all(number in notebooks for number in range(1, 8)),
            "Baseline notebooks 01-05 and OMOP 06/07 must exist before review.")
    inputs = [Path(__file__), root / "organizer" / "tools" / "generate_shared_platform.py"]
    inputs.extend(root / "organizer" / "tools" / name for name in
                  ("generate_omop_artifacts.py", "omop_workshop.py", "omop_spark.py"))
    inputs.extend(path for path in (folder / f"{LIBRARY}.VariableLibrary").rglob("*") if path.is_file())
    for path in notebooks.values():
        inputs.extend(file for file in path.rglob("*") if file.is_file())
        # Validate all notebook envelopes offline with non-physical planning markers.
        notebook_definition(path, "DISCOVER_AT_APPLY",
                            {values[key]: "DISCOVER_AT_APPLY" for key in LAKEHOUSE_KEYS},
                            values[default_key(int(path.name[:2]))], values)
    require(str(values.get("omop_enabled", "")).lower() == "true"
            and values.get("omop_cdm_version") == "5.4",
            "Target defaults must enable the approved OMOP CDM 5.4 build.")
    digest = hashlib.sha256()
    digest.update(json.dumps([workspace_name, stage, selected, retry_failed, definition], sort_keys=True).encode())
    for path in sorted(inputs):
        digest.update(str(path.relative_to(root)).encode())
        digest.update(path.read_bytes())
    plan = {
        "workspace": workspace_name, "stage": stage, "value_set": selected,
        "fingerprint": digest.hexdigest(),
        "lakehouses": [values[key] for key in LAKEHOUSE_KEYS],
        "notebooks": [path.name.removesuffix(".Notebook") for path in notebooks.values()],
        "models": list(MODELS), "ontology": ONTOLOGY,
        "synthea_reference_date": values["synthea_reference_date"],
        "writes": "NONE without --apply; inspection is GET/SELECT only",
        "gates": ["active capacity", "managed-item ownership",
                  "01-05 sequential successful jobs", "latest Gold COMPLETE + matching run IDs",
                  "SQL endpoint ready + all model tables/columns synchronized"],
        "excluded": ["Git connections", "stale baseline pipeline", "IAM/network changes",
                     "deletion/reset", "old workspaces", "OMOP consumer schema changes"],
    }
    return plan, definition, values, notebooks


def default_key(number):
    return {0: "omop_lakehouse_name", 1: "bronze_lakehouse_name",
            2: "silver_lakehouse_name", 3: "bronze_lakehouse_name",
            4: "silver_lakehouse_name", 5: "gold_lakehouse_name",
            6: "omop_lakehouse_name", 7: "omop_lakehouse_name"}[number]


def azure_token(resource):
    executable = shutil.which("az")
    require(executable is not None, "Azure CLI is required for live inspection/apply.")
    try:
        result = subprocess.run([executable, "account", "get-access-token", "--resource", resource,
                                 "--query", "accessToken", "--output", "tsv"],
                                capture_output=True, text=True, timeout=90, check=False)
    except (OSError, subprocess.SubprocessError):
        raise DeploymentError("Azure CLI token acquisition failed; output suppressed.") from None
    require(result.returncode == 0 and bool(result.stdout.strip()),
            "Azure CLI authentication failed; output suppressed.")
    return result.stdout.strip()


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Fabric:
    def __init__(self, apply=False, token_provider=azure_token, opener=None,
                 sleep=time.sleep, clock=time.monotonic, timeout=1800, skill="spark-cli"):
        self.apply = apply
        self.skill = skill
        self.token_provider = token_provider
        self.opener = opener or urllib.request.build_opener(NoRedirect()).open
        self.sleep, self.clock, self.timeout = sleep, clock, timeout
        self.token, self.token_time = None, 0

    @staticmethod
    def url(path):
        if path.startswith("/v1/"):
            url = "https://api.fabric.microsoft.com" + path
        elif path.startswith("https://"):
            url = path
        else:
            require("://" not in path and not path.startswith("//"),
                    "Refusing a non-Fabric continuation/operation URL.")
            url = API + "/" + path.lstrip("/")
        parsed = urllib.parse.urlsplit(url)
        require(parsed.scheme == "https" and parsed.netloc == "api.fabric.microsoft.com"
                and parsed.path.startswith("/v1/") and not parsed.fragment,
                "Refusing a non-Fabric continuation/operation URL.")
        return url

    def request(self, method, path, body=None):
        require(method == "GET" or self.apply, "Writes require --apply and deployment review.")
        url = self.url(path)
        for attempt in range(4):
            if not self.token or self.clock() - self.token_time > 2400:
                self.token = self.token_provider("https://api.fabric.microsoft.com")
                self.token_time = self.clock()
            request = urllib.request.Request(
                url, data=None if body is None else json.dumps(body).encode(), method=method,
                headers={"Authorization": f"Bearer {self.token}", "x-ms-fabric-skill": self.skill,
                         "Content-Type": "application/json"})
            try:
                with self.opener(request, timeout=30) as response:
                    raw = response.read()
                    return (response.status, {k.lower(): v for k, v in response.headers.items()},
                            json.loads(raw) if raw else {})
            except urllib.error.HTTPError as error:
                code = error.code
                retry_after = error.headers.get("Retry-After", "") if error.headers else ""
                error.close()
                if method == "GET" and code in (429, 500, 502, 503, 504) and attempt < 3:
                    delay = int(retry_after) if retry_after.isdigit() else 2 ** (attempt + 1)
                    self.sleep(min(max(delay, 1), 30))
                    continue
                raise DeploymentError(f"Fabric {method} failed (HTTP {code}); response suppressed; "
                                      "POST was not retried.") from None
            except (OSError, ValueError):
                raise DeploymentError("Fabric transport/response failure; details suppressed; "
                                      "no mutation retried. Inspect before resubmitting.") from None
        raise DeploymentError("Fabric read retry limit reached.")

    def get(self, path):
        return self.request("GET", path)[2]

    def pages(self, path):
        current, seen, values = self.url(path), set(), []
        for _ in range(1000):
            require(current not in seen, "Repeated pagination URL.")
            seen.add(current)
            page = self.get(current)
            require(isinstance(page.get("value"), list), "Invalid Fabric list response.")
            values.extend(page["value"])
            if page.get("continuationUri"):
                current = self.url(page["continuationUri"])
            elif page.get("continuationToken"):
                parsed = urllib.parse.urlsplit(self.url(path))
                query = urllib.parse.parse_qs(parsed.query)
                query["continuationToken"] = [page["continuationToken"]]
                current = urllib.parse.urlunsplit(parsed._replace(
                    query=urllib.parse.urlencode(query, doseq=True)))
            else:
                return values
        raise DeploymentError("Pagination limit reached.")

    def mutate(self, method, path, body, result=False):
        code, headers, response = self.request(method, path, body)
        if code != 202:
            return response
        operation_id = headers.get("x-ms-operation-id")
        if operation_id:
            try:
                operation_id = str(uuid.UUID(operation_id))
            except ValueError:
                raise DeploymentError("Invalid LRO operation ID; inspect before resubmitting.") from None
            location = f"operations/{operation_id}"
        else:
            location = headers.get("location")
        require(bool(location), "LRO accepted without operation location; inspect before resubmitting.")
        location = self.url(location)
        retry_after = headers.get("retry-after", "")
        delay = min(max(int(retry_after), 5), 30) if retry_after.isdigit() else 5
        deadline = self.clock() + self.timeout
        for _ in range(360):
            require(self.clock() < deadline, "LRO deadline reached; inspect before resubmitting.")
            self.sleep(delay)
            state = self.get(location)
            status = state.get("status")
            if status == "Succeeded":
                return self.get(location.rstrip("/") + "/result") if result else state
            require(status not in ("Failed", "Cancelled", "Canceled"), "Fabric operation failed; details suppressed.")
        raise DeploymentError("LRO polling limit reached.")


def unique(items, name, type=None, optional=False):
    matches = [item for item in items if item.get("displayName") == name
               and (type is None or item.get("type") == type)]
    require(len(matches) == 1 or (optional and not matches), "Named resource is missing or ambiguous.")
    return matches[0] if matches else None


class Deployment:
    def __init__(self, api, plan, variables, values, notebooks, root=ROOT,
                 gold_check=None):
        self.api, self.plan, self.variables = api, plan, variables
        self.values, self.notebooks, self.root = values, notebooks, root
        self.workspace_name = plan["workspace"]
        self.owner = f"Managed by deploy_workshop.py ({self.workspace_name})."
        self.gold_check = gold_check or (
            mcp_gold_gate if plan.get("sql_transport") == "mcp" else sql_gold_gate)
        self.ws, self.items = None, []
        self.job_ids = {}

    def discover(self):
        workspace = unique(self.api.pages("workspaces"), self.workspace_name)
        self.ws = workspace["id"]
        if self.plan.get("capacity_confirmed") is True:
            self.items = self.api.pages(f"workspaces/{self.ws}/items")
            return {"workspace": self.workspace_name, "capacity_verification": "operator-confirmed",
                    "item_count": len(self.items)}
        workspace = self.api.get(f"workspaces/{self.ws}")
        capacity = [item for item in self.api.pages("capacities")
                    if item["id"] == workspace.get("capacityId")]
        require(len(capacity) == 1 and capacity[0].get("state") == "Active",
                "Target workspace must have an assigned active capacity; no capacity changes are made.")
        self.items = self.api.pages(f"workspaces/{self.ws}/items")
        return {"workspace": self.workspace_name, "capacity_active": True,
                "capacity_sku": capacity[0].get("sku"), "item_count": len(self.items)}

    def managed(self, name, type):
        collisions = [item for item in self.items if item.get("displayName") == name]
        item = unique(collisions, name, type, optional=True)
        require(not collisions or item is not None, f"Managed name {name} collides with a different item type.")
        if item:
            require(item.get("description", "").startswith(self.owner),
                    f"Existing item {name} is not owned by this tool; refusing to overwrite.")
        return item

    def preflight_ownership(self):
        names = [(self.values[key], "Lakehouse") for key in LAKEHOUSE_KEYS]
        names += [(LIBRARY, "VariableLibrary")]
        names += [(path.name.removesuffix(".Notebook"), "Notebook") for path in self.notebooks.values()]
        names += [(name, "SemanticModel") for name in MODELS] + [(ONTOLOGY, "Ontology")]
        for name, type in names:
            self.managed(name, type)

    @staticmethod
    def state(item):
        description = item.get("description", "")
        if "\n" not in description:
            return {}
        try:
            state = json.loads(description.split("\n", 1)[1])
            if not isinstance(state, dict):
                return {}
            return {key: state[short] for key, short in
                    (("revision", "r"), ("job_id", "j"), ("job_revision", "jr")) if short in state}
        except ValueError:
            return {}

    def save_state(self, item, state):
        compact = {short: state[key] for key, short in
                   (("revision", "r"), ("job_id", "j"), ("job_revision", "jr")) if key in state}
        description = self.owner + "\n" + json.dumps(compact, sort_keys=True, separators=(",", ":"))
        self.api.mutate("PATCH", f"workspaces/{self.ws}/items/{item['id']}", {"description": description})
        item["description"] = description

    @staticmethod
    def definition_revision(definition):
        return hashlib.sha256(json.dumps(definition, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

    def notebook_revision(self, number):
        definition = notebook_definition(self.notebooks[number], self.ws, self.lakehouses(),
                                         self.values[default_key(number)], self.values)
        return self.definition_revision({"notebook": definition, "configuration": self.variables})

    def require_revision(self, number, item):
        revision = self.notebook_revision(number)
        library = self.managed(LIBRARY, "VariableLibrary")
        require(library is not None and self.state(library).get("revision") == self.definition_revision(self.variables)
                and self.state(item).get("revision") == revision,
                "Reviewed deployed definition/config revision is unproven; provision current artifacts before running.")
        return revision

    def upsert(self, name, type, definition=None):
        require(self.api.apply, "Provisioning requires --apply.")
        item = self.managed(name, type)
        revision = self.definition_revision(definition) if definition else None
        if type == "Notebook":
            number = next(number for number, path in self.notebooks.items()
                          if path.name.removesuffix(".Notebook") == name)
            revision = self.notebook_revision(number)
        collection = "ontologies" if type == "Ontology" else "items"
        if item is None:
            body = {"displayName": name, "type": type, "description": self.owner}
            if type == "Ontology":
                del body["type"]
            if type == "Lakehouse":
                body["creationPayload"] = {"enableSchemas": True}
            if definition:
                body["definition"] = definition
            self.api.mutate("POST", f"workspaces/{self.ws}/{collection}", body)
            # Never use .platform logicalId or an LRO operation ID as the item ID.
            self.items = self.api.pages(f"workspaces/{self.ws}/items")
            item = self.managed(name, type)
            require(item is not None, "Created item not yet discoverable; re-inspect before retry.")
            if revision:
                self.save_state(item, {"revision": revision})
        elif definition and self.state(item).get("revision") != revision:
            # Invalidate old job proof BEFORE an ambiguous/partially successful update.
            self.save_state(item, {})
            self.api.mutate("POST", f"workspaces/{self.ws}/{collection}/{item['id']}/updateDefinition",
                            {"definition": definition})
            self.save_state(item, {"revision": revision})
        if type == "Lakehouse":
            detail = self.api.get(f"workspaces/{self.ws}/lakehouses/{item['id']}")
            require(bool(detail.get("properties", {}).get("defaultSchema")),
                    "Existing/provisioned lakehouse is not confirmed schema-enabled.")
        return item["id"]

    def lakehouses(self):
        return {self.values[key]: unique(self.items, self.values[key], "Lakehouse")["id"]
                for key in LAKEHOUSE_KEYS}

    def provision(self):
        for path in self.notebooks.values():
            item = self.managed(path.name.removesuffix(".Notebook"), "Notebook")
            if item:
                jobs = self.api.pages(f"workspaces/{self.ws}/items/{item['id']}/jobs/instances")
                require(all(job.get("status") in ("Completed", "Failed", "Cancelled", "Canceled", "Deduped")
                            for job in jobs), "A managed notebook is active; do not update configuration/definitions during a run.")
        lakes = {self.values[key]: self.upsert(self.values[key], "Lakehouse") for key in LAKEHOUSE_KEYS}
        self.upsert(LIBRARY, "VariableLibrary", self.variables)
        for number, path in self.notebooks.items():
            definition = notebook_definition(path, self.ws, lakes, self.values[default_key(number)], self.values)
            self.upsert(path.name.removesuffix(".Notebook"), "Notebook", definition)

    def run_notebook(self, number):
        require(self.api.apply, "Runs require --apply.")
        name = self.notebooks[number].name.removesuffix(".Notebook")
        item = unique(self.items, name, "Notebook")
        revision = self.require_revision(number, item)
        state = self.state(item)
        base = f"workspaces/{self.ws}/items/{item['id']}/jobs/instances"
        jobs = [job for job in self.api.pages(base)
                if job.get("jobType") in ("RunNotebook", "PipelineRunNotebook")]
        jobs.sort(key=lambda job: job.get("startTimeUtc", ""), reverse=True)
        now = datetime.now(timezone.utc)
        recent = []
        active = []
        for job in jobs:
            status = job.get("status")
            if status not in ("Completed", "Failed", "Cancelled", "Canceled", "Deduped"):
                active.append(job)
            start = job.get("startTimeUtc")
            if start:
                started = datetime.fromisoformat(start.replace("Z", "+00:00"))
                if started.tzinfo is None:
                    started = started.replace(tzinfo=timezone.utc)
                age = (now - started).total_seconds()
                if age < 300:
                    recent.append(job)
        require(len(active) <= 1, "Multiple active notebook runs; resolve before continuing.")
        chosen = active[0] if active else (recent[0] if recent else (jobs[0] if jobs else None))
        if chosen:
            self.job_ids[number] = chosen["id"]
            proven = state.get("job_id") == chosen["id"] and state.get("job_revision") == revision
            if chosen.get("status") == "Completed":
                if proven:
                    return
                require(not recent, "Recent successful job has no current-revision proof; wait five minutes before a reviewed rerun.")
                require(number == 6 or self.plan.get("rerun_baseline"),
                        "Historical baseline success is not current-revision proof; explicit reviewed --rerun-baseline is required.")
                chosen = None
            elif chosen.get("status") in ("Failed", "Cancelled", "Canceled", "Deduped"):
                require(not recent and self.plan.get("retry_failed_jobs"),
                        "Previous notebook job did not complete; no automatic retry. "
                        "Review failure, wait five minutes, then explicitly review --retry-failed-jobs.")
                chosen = None
        if chosen is None:
            # Jobs' 202 Location is a job instance, NOT a control-plane LRO.
            _, headers, response = self.api.request("POST", base + "?jobType=RunNotebook",
                                                   {"executionData": {}})
            job_id = response.get("id")
            if not job_id and headers.get("location"):
                location = self.api.url(headers["location"])
                expected = self.api.url(base) + "/"
                require(location.startswith(expected), "Unexpected job location; inspect before resubmitting.")
                job_id = urllib.parse.urlsplit(location).path.rsplit("/", 1)[-1]
            require(bool(job_id), "Job accepted without ID; inspect recent jobs before resubmitting.")
            self.job_ids[number] = job_id
            self.save_state(item, {"revision": revision, "job_id": job_id, "job_revision": revision})
        job_id = self.job_ids[number]  # Capture before the first monitoring request.
        deadline = self.api.clock() + self.api.timeout
        for _ in range(720):
            require(self.api.clock() < deadline, "Job deadline reached; job remains running; inspect, do not resubmit.")
            job = self.api.get(base + "/" + job_id)
            status = job.get("status")
            if status == "Completed":
                state = self.state(item)
                require(state.get("job_id") == job_id and state.get("job_revision") == revision,
                        "Monitored historical job completed without current-revision proof; review a new run, do not reuse it.")
                return
            require(status not in ("Failed", "Cancelled", "Canceled", "Deduped"),
                    "Notebook job did not complete; business error details suppressed.")
            self.api.sleep(15)
        raise DeploymentError("Notebook polling limit reached; inspect captured job ID.")

    def baseline_complete(self):
        gold_job = None
        for number in range(1, 6):
            name = self.notebooks[number].name.removesuffix(".Notebook")
            item = unique(self.items, name, "Notebook")
            revision = self.require_revision(number, item)
            jobs = [job for job in self.api.pages(
                f"workspaces/{self.ws}/items/{item['id']}/jobs/instances")
                    if job.get("jobType") in ("RunNotebook", "PipelineRunNotebook")]
            require(bool(jobs), "Baseline 01-05 must complete before OMOP/models.")
            require(all(job.get("status") in ("Completed", "Failed", "Cancelled", "Canceled", "Deduped")
                        for job in jobs), "Baseline has an active job; Gold is not ready.")
            latest = max(jobs, key=lambda job: job.get("startTimeUtc", ""))
            require(latest.get("status") == "Completed", "Latest baseline job is not complete.")
            state = self.state(item)
            require(state.get("job_id") == latest["id"] and state.get("job_revision") == revision,
                    "Baseline success is not bound to the reviewed deployed revision; explicit reviewed baseline rerun required.")
            require(bool(latest.get("startTimeUtc")), "Baseline job is missing its start timestamp.")
            if number == 5:
                gold_job = latest
        return gold_job

    def gold_ready(self):
        gold_job = self.baseline_complete()
        gold_id = self.lakehouses()[self.values["gold_lakehouse_name"]]
        generator = load_generator(self.root)
        deadline = self.api.clock() + min(self.api.timeout, 600)
        for _ in range(40):
            require(self.api.clock() < deadline, "Gold/SQL readiness deadline reached; no consumers deployed.")
            detail = self.api.get(f"workspaces/{self.ws}/lakehouses/{gold_id}")
            endpoint = detail.get("properties", {}).get("sqlEndpointProperties", {})
            if endpoint.get("provisioningStatus") in ("Success", "Succeeded") and endpoint.get("connectionString"):
                target = {"source_workspace_id": self.ws, "gold_lakehouse_id": gold_id,
                          "gold_sql_server": endpoint["connectionString"],
                          "gold_database": endpoint.get("id") or detail["displayName"],
                          "publication_not_before": gold_job["startTimeUtc"]}
                if self.gold_check(target, generator, self.values):
                    return target
            self.api.sleep(15)
        raise DeploymentError("Gold COMPLETE/SQL synchronization gate not ready; no consumers deployed.")

    def deploy_models(self):
        target = self.gold_ready()
        ontology = self.managed(ONTOLOGY, "Ontology")
        generator = load_generator(self.root)
        # Generator deletes its output folders. Redirect BEFORE calling any writer.
        scratch = self.root / "organizer" / (".deploy-workshop-" + uuid.uuid4().hex)
        previous_skill = getattr(self.api, "skill", "spark-cli")
        try:
            if ontology:
                self.api.skill = "fabriciq-ontology-cli"
                detail = self.api.get(f"workspaces/{self.ws}/ontologies/{ontology['id']}")
                require(detail.get("properties", {}).get("generation") == 2,
                        "Existing ontology is not confirmed generation 2; use the Fabric migration/copy workflow.")
            scratch.mkdir()
            generator.MODELING_ROOT = scratch
            generator.apply_target(target)
            generator.create_semantic_model(
                MODELS[0] + ".SemanticModel", MODELS[0],
                "Governed Direct Lake foundation.", generator.FOUNDATION_TABLES)
            generator.create_semantic_model(
                MODELS[1] + ".SemanticModel", MODELS[1],
                "Governed CMS reference.", generator.CMS_TABLES)
            generator.create_ontology(source_annotations={
                "ONT_WorkspaceName": self.workspace_name,
                "ONT_ItemName": self.values["gold_lakehouse_name"],
                "ONT_SqlDatabase": self.values["gold_lakehouse_name"],
                "ONT_PinnedAtUtc": datetime.now(timezone.utc).isoformat(),
            })
            self.api.skill = "semantic-model-authoring"
            for name in MODELS:
                self.upsert(name, "SemanticModel", folder_definition(scratch / (name + ".SemanticModel"), "TMDL"))
            self.api.skill = "fabriciq-ontology-cli"
            # Generation is inferred from parts; this endpoint rejects format="TMDL".
            self.upsert(ONTOLOGY, "Ontology",
                        folder_definition(scratch / (ONTOLOGY + ".Ontology"), include_platform=True))
        finally:
            self.api.skill = previous_skill
            if scratch.exists():
                shutil.rmtree(scratch)


PUBLICATION_SQL = (
    "SELECT publication_state, publication_run_id, model_version, loaded_at "
    "FROM scorecard.publication_state WHERE loaded_at = "
    "(SELECT MAX(loaded_at) FROM scorecard.publication_state)")
VALIDATION_SQL = (
    "SELECT COUNT_BIG(*) AS validation_issue_count FROM scorecard.model_validation "
    "WHERE publication_run_id <> ? OR publication_run_id IS NULL "
    "OR validation_status = 'FAIL'")
COMPLETION_SQL = (
    "SELECT COUNT_BIG(*) AS publication_completion_count FROM scorecard.model_validation "
    "WHERE publication_run_id = ? "
    "AND metric_group = 'publication' AND metric_name = 'run_state' "
    "AND validation_status = 'COMPLETE'")
COLUMNS_SQL = "SELECT TABLE_SCHEMA, TABLE_NAME, COLUMN_NAME FROM INFORMATION_SCHEMA.COLUMNS"
COUNTS_SQL = (
    "SELECT COUNT_BIG(*) AS published_row_count, "
    "COALESCE(SUM(CASE WHEN publication_run_id = ? "
    "THEN CAST(0 AS bigint) ELSE CAST(1 AS bigint) END),0) AS other_run_row_count "
    "FROM [{schema}].[{table}]")


class McpSqlCursor:
    """Narrow SELECT-only cursor over the official Streamable HTTP MCP endpoint.

    Only the gate's fixed statements are accepted. CSV values stay in memory;
    no response bodies, SQL errors, or credentials enter diagnostics.
    """
    URL = API + "/mcp/dataPlane/sqlEndpoint"
    MAX_BYTES = 4 * 1024 * 1024

    def __init__(self, target, opener=None, token_provider=None):
        for key in ("source_workspace_id", "gold_database"):
            try:
                uuid.UUID(target[key])
            except (ValueError, TypeError, KeyError, AttributeError):
                raise DeploymentError("MCP SQL requires discovered workspace and SQL endpoint GUIDs.") from None
        self.workspace, self.item = target["source_workspace_id"], target["gold_database"]
        self.opener = opener or urllib.request.build_opener(NoRedirect()).open
        self.token = (token_provider or azure_token)("https://api.fabric.microsoft.com")
        self.session, self.protocol, self.sequence = None, None, 0
        self.last_call = None
        result = self.rpc("initialize", {
            "protocolVersion": "2025-03-26", "capabilities": {},
            "clientInfo": {"name": "deploy-workshop-gold-gate", "version": "1.0"}})
        require(isinstance(result, dict) and result.get("protocolVersion") in
                ("2024-11-05", "2025-03-26", "2025-06-18"),
                "MCP SQL initialization failed; response suppressed.")
        self.protocol = result["protocolVersion"]
        self.rpc("notifications/initialized", notification=True)
        listing = self.rpc("tools/list", {})
        require(isinstance(listing, dict) and isinstance(listing.get("tools"), list)
                and not listing.get("nextCursor"),
                "MCP SQL tool discovery failed; response suppressed.")
        tools = [tool for tool in listing["tools"]
                 if isinstance(tool, dict) and tool.get("name") == "execute_query"]
        require(len(tools) == 1, "MCP SQL execute_query is missing or ambiguous.")
        schema = tools[0].get("inputSchema", {})
        require(isinstance(schema, dict) and schema.get("type") == "object"
                and isinstance(schema.get("properties"), dict)
                and all(schema["properties"].get(key, {}).get("type") == "string"
                        for key in ("workspaceId", "itemId", "query")),
                "MCP SQL tool schema is invalid; response suppressed.")

    def rpc(self, method, params=None, notification=False):
        self.sequence += 1
        message = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            message["params"] = params
        if not notification:
            message["id"] = self.sequence
        headers = {"Authorization": f"Bearer {self.token}", "x-ms-fabric-skill": "sqldw-cli",
                   "Content-Type": "application/json",
                   "Accept": "application/json, text/event-stream"}
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        if self.protocol:
            headers["MCP-Protocol-Version"] = self.protocol
        request = urllib.request.Request(self.URL, data=json.dumps(message).encode(),
                                         headers=headers, method="POST")
        try:
            with self.opener(request, timeout=30) as response:
                require(response.status in (200, 202, 204), "MCP SQL unexpected HTTP status.")
                session = response.headers.get("Mcp-Session-Id")
                if session:
                    require(len(session) <= 1024 and all(32 < ord(c) < 127 for c in session)
                            and (self.session is None or self.session == session),
                            "MCP SQL session response is invalid.")
                    self.session = session
                if notification:
                    require(response.status in (202, 204), "MCP SQL notification was not acknowledged.")
                    return None
                require(response.status == 200, "MCP SQL reply is missing.")
                content_type = response.headers.get("Content-Type", "").split(";")[0].strip().lower()
                if content_type == "text/event-stream":
                    reply = self.read_sse(response, message["id"])
                else:
                    require(content_type == "application/json", "MCP SQL reply media type is invalid.")
                    raw = response.read(self.MAX_BYTES + 1)
                    require(len(raw) <= self.MAX_BYTES, "MCP SQL reply exceeded safety limit.")
                    reply = json.loads(raw)
                require(isinstance(reply, dict) and reply.get("jsonrpc") == "2.0"
                        and type(reply.get("id")) is int and reply["id"] == message["id"]
                        and "error" not in reply and "result" in reply,
                        "MCP SQL RPC failed; response suppressed.")
                return reply["result"]
        except urllib.error.HTTPError as error:
            code = error.code
            error.close()
            raise DeploymentError(f"MCP SQL failed (HTTP {code}); response suppressed; no request retried.") from None
        except (OSError, ValueError, TypeError):
            raise DeploymentError("MCP SQL transport/response failed; details suppressed; no request retried.") from None

    def read_sse(self, response, request_id):
        total, data = 0, []
        deadline = time.monotonic() + 30
        while total <= self.MAX_BYTES and time.monotonic() < deadline:
            line = response.readline(self.MAX_BYTES - total + 1)
            total += len(line)
            require(total <= self.MAX_BYTES, "MCP SQL event stream exceeded safety limit.")
            if not line:
                break
            line = line.decode("utf-8").rstrip("\r\n")
            if not line and data:
                reply = json.loads("\n".join(data))
                data = []
                if isinstance(reply, dict) and reply.get("id") == request_id:
                    return reply
                require(isinstance(reply, dict) and "id" not in reply and
                        "method" in reply, "MCP SQL event response is invalid.")
            elif line.startswith("data:"):
                data.append(line[5:].lstrip(" "))
        raise DeploymentError("MCP SQL event reply is missing or timed out; response suppressed.")

    @staticmethod
    def csv_rows(result):
        require(isinstance(result, dict) and result.get("isError", False) is False
                and isinstance(result.get("content"), list),
                "MCP SQL query failed; response suppressed.")
        resources = [entry.get("resource") for entry in result["content"]
                     if isinstance(entry, dict) and entry.get("type") == "resource"]
        require(len(resources) == 1 and isinstance(resources[0], dict),
                "MCP SQL CSV result is missing or ambiguous.")
        resource = resources[0]
        require(isinstance(resource.get("mimeType"), str)
                and resource["mimeType"].split(";")[0].strip().lower() == "text/csv"
                and isinstance(resource.get("text"), str),
                "MCP SQL CSV resource is invalid.")
        try:
            rows = list(csv.reader(io.StringIO(resource["text"], newline=""), strict=True))
        except csv.Error:
            raise DeploymentError("MCP SQL CSV is malformed; response suppressed.") from None
        require(bool(rows) and bool(rows[0]) and len(rows) < 10001
                and all(len(row) == len(rows[0]) for row in rows[1:]),
                "MCP SQL CSV shape is invalid or truncated.")
        for entry in result["content"]:
            require(isinstance(entry, dict) and entry.get("type") in ("text", "resource"),
                    "MCP SQL result content is invalid.")
            if entry["type"] == "text":
                text = entry.get("text")
                require(isinstance(text, str), "MCP SQL result metadata is invalid.")
                match = re.fullmatch(r"Query returned (\d+) rows?\.?", text.strip())
                require(match is not None and int(match[1]) == len(rows) - 1,
                        "MCP SQL result row count is invalid.")
        return rows[1:], len(rows[0])

    def execute(self, query, *parameters):
        if query == PUBLICATION_SQL:
            width, converters = 4, (str, str, str, datetime.fromisoformat)
        elif query in (VALIDATION_SQL, COMPLETION_SQL):
            width, converters = 1, (self.integer,)
        elif query == COLUMNS_SQL:
            width, converters = 3, (str, str, str)
        elif re.fullmatch(re.escape(COUNTS_SQL).replace(
                re.escape("{schema}"), r"[A-Za-z_][A-Za-z0-9_]*").replace(
                re.escape("{table}"), r"[A-Za-z_][A-Za-z0-9_]*"), query):
            width, converters = 2, (self.integer, self.integer)
        else:
            raise DeploymentError("MCP SQL accepts only fixed internal readiness SELECTs.")
        require(query.count("?") == len(parameters)
                and all(isinstance(value, str) and value for value in parameters),
                "MCP SQL readiness parameters are invalid.")
        # Substitute only after the fixed-template check. Apostrophes are doubled;
        # replacement text is never scanned for further placeholders.
        pieces = query.split("?")
        sql = pieces[0] + "".join("'" + value.replace("'", "''") + "'" + suffix
                                 for value, suffix in zip(parameters, pieces[1:]))
        # Stay below the endpoint's observed 20 queries/minute limit.
        if self.last_call is not None:
            time.sleep(max(0, 3.1 - (time.monotonic() - self.last_call)))
        self.last_call = time.monotonic()
        result = self.rpc("tools/call", {"name": "execute_query", "arguments": {
            "workspaceId": self.workspace, "itemId": self.item, "query": sql}})
        rows, actual_width = self.csv_rows(result)
        require(actual_width == width, "MCP SQL result columns are invalid.")
        try:
            self.rows = [tuple(convert(value) for convert, value in zip(converters, row))
                         for row in rows]
        except (ValueError, TypeError, OverflowError):
            raise DeploymentError("MCP SQL result types are invalid; response suppressed.") from None
        if query in (VALIDATION_SQL, COMPLETION_SQL) or width == 2:
            require(len(self.rows) == 1, "MCP SQL aggregate result is missing or ambiguous.")
        return self

    @staticmethod
    def integer(value):
        if not re.fullmatch(r"\d+", value):
            raise ValueError()
        return int(value)

    def fetchall(self):
        return self.rows

    def fetchone(self):
        require(len(self.rows) == 1, "MCP SQL scalar result is missing or ambiguous.")
        return self.rows[0]


def mcp_gold_gate(target, generator, values):
    """Use exactly the ODBC readiness predicates, failing closed on MCP failures."""
    try:
        return check_gold_cursor(McpSqlCursor(target), target, generator, values)
    except DeploymentError:
        raise  # Sanitized technical diagnostics; never silently claim readiness.
    except (ValueError, TypeError, IndexError, AttributeError):
        raise DeploymentError("MCP SQL readiness result is invalid; details suppressed.") from None


def check_gold_cursor(cursor, target, generator, values):
    # Ties are not broken arbitrarily: ambiguous latest state is not ready.
    states = cursor.execute(PUBLICATION_SQL).fetchall()
    if len(states) != 1 or states[0][0] != "COMPLETE" or states[0][2] != values["gold_model_version"]:
        return False
    published_at = states[0][3]
    not_before = datetime.fromisoformat(target["publication_not_before"].replace("Z", "+00:00"))
    if not_before.tzinfo is None:
        not_before = not_before.replace(tzinfo=timezone.utc)
    published_at = (published_at.replace(tzinfo=timezone.utc) if published_at.tzinfo is None
                    else published_at.astimezone(timezone.utc))
    if published_at < not_before:
        return False
    run_id = states[0][1]
    if not isinstance(run_id, str) or not run_id:
        return False
    validation = cursor.execute(VALIDATION_SQL, run_id).fetchone()[0]
    if validation:
        return False
    completion = cursor.execute(COMPLETION_SQL, run_id).fetchone()[0]
    if completion != 1:
        return False
    columns = set(tuple(row) for row in cursor.execute(COLUMNS_SQL).fetchall())
    for table, (schema, expected) in generator.TABLES.items():
        if not all((schema, table, name) in columns for name, _ in expected + generator.PROVENANCE_COLUMNS):
            return False
        # Only aggregate publication metadata is read, never business rows.
        counts = cursor.execute(COUNTS_SQL.format(schema=schema, table=table), run_id).fetchone()
        if counts[0] == 0 or counts[1] != 0:
            return False
    return True


def sql_gold_gate(target, generator, values):
    """SELECT-only gate. Never print returned values or SQL exception messages."""
    try:
        import pyodbc
    except ImportError:
        raise DeploymentError("SQL gate requires pyodbc and Microsoft ODBC Driver 18; no model deployment without it.") from None
    token = azure_token("https://database.windows.net").encode("utf-16-le")
    packed = struct.pack("<I", len(token)) + token
    server, database = target["gold_sql_server"], target["gold_database"]
    require(re.fullmatch(r"[A-Za-z0-9.-]+\.datawarehouse\.fabric\.microsoft\.com", server) is not None,
            "Unexpected Gold SQL server; refusing connection.")
    require(re.fullmatch(r"[A-Za-z0-9_-]+", database) is not None, "Unexpected SQL database name.")
    try:
        with pyodbc.connect(
            f"Driver={{ODBC Driver 18 for SQL Server}};Server={server};Database={database};"
            "Encrypt=yes;TrustServerCertificate=no;ApplicationIntent=ReadOnly;",
            attrs_before={1256: packed}, timeout=20) as connection:
            cursor = connection.cursor()
            cursor.timeout = 30
            return check_gold_cursor(cursor, target, generator, values)
    except pyodbc.Error:
        return False  # Endpoint lag/auth/network failure fails closed, bounded by caller.


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("provision", "baseline", "omop", "models", "all"), default="provision")
    parser.add_argument("--value-set", default=WORKSPACE)
    parser.add_argument("--inspect", action="store_true", help="Read-only live discovery, no writes or runs.")
    parser.add_argument("--dry-run", action="store_true", help="Explicit local-only planning (also the default).")
    parser.add_argument("--apply", action="store_true", help="Future approved deployment only.")
    parser.add_argument("--reviewed-plan-sha256", help="Fingerprint from a previously reviewed identical local plan.")
    parser.add_argument("--initialize-baseline", action="store_true", help="Explicit consent to fresh 01-05 generation.")
    parser.add_argument("--retry-failed-jobs", action="store_true", help="Explicitly retry an old failed job, never a recent one.")
    parser.add_argument("--rerun-baseline", action="store_true",
                        help="Explicit consent to rerun historical baseline success lacking current revision proof.")
    parser.add_argument("--timeout-seconds", type=int, default=1800)
    parser.add_argument("--sql-transport", choices=("odbc", "mcp"), default="odbc",
                        help="Gold readiness SELECT transport (default: existing ODBC behavior).")
    args = parser.parse_args(argv)
    require(not (args.inspect and args.apply), "--inspect and --apply are mutually exclusive.")
    require(not (args.dry_run and (args.inspect or args.apply)), "--dry-run is local-only.")
    require(30 <= args.timeout_seconds <= 7200, "Timeout must be between 30 and 7200 seconds.")
    plan, variables, values, notebooks = local_plan(ROOT, args.stage, args.value_set, args.retry_failed_jobs)
    plan["retry_failed_jobs"] = args.retry_failed_jobs
    plan["initialize_baseline"] = args.initialize_baseline
    plan["rerun_baseline"] = args.rerun_baseline
    plan["sql_transport"] = args.sql_transport
    # Include the destructive-generation consent and polling bound in review identity.
    plan["fingerprint"] = hashlib.sha256(
        (plan["fingerprint"] + json.dumps([args.initialize_baseline, args.timeout_seconds,
                                         args.rerun_baseline, args.sql_transport])).encode()).hexdigest()
    print(json.dumps(plan, indent=2))
    if not (args.inspect or args.apply):
        return 0
    if args.apply:
        require(args.reviewed_plan_sha256 == plan["fingerprint"],
                "STOP: deployment review required. Supply the fingerprint of a reviewed identical plan.")
        if args.stage in ("baseline", "all"):
            require(args.initialize_baseline, "Baseline generation additionally requires --initialize-baseline.")
        require(not args.rerun_baseline or
                (args.stage in ("baseline", "all") and args.initialize_baseline),
                "--rerun-baseline additionally requires the baseline/all stage and --initialize-baseline.")
    api = Fabric(apply=args.apply, timeout=args.timeout_seconds)
    deployment = Deployment(api, plan, variables, values, notebooks)
    print(json.dumps(deployment.discover()))
    deployment.preflight_ownership()
    if args.inspect:
        if args.stage in ("omop", "models"):
            deployment.gold_ready()
            print("Gold COMPLETE and SQL synchronization gate passed (read-only).")
        return 0
    try:
        if args.stage in ("provision", "all"):
            deployment.provision()
        if args.stage in ("baseline", "all"):
            if 0 in notebooks:
                deployment.run_notebook(0)
            for number in range(1, 6):
                deployment.run_notebook(number)
        if args.stage in ("omop", "all"):
            deployment.gold_ready()
            deployment.run_notebook(6)
        if args.stage in ("models", "all"):
            deployment.deploy_models()
    finally:
        # Job instance identifiers are operational metadata, not tokens or row values.
        print(json.dumps({"captured_job_ids": deployment.job_ids}))
    print("Requested deployment stage completed. No IAM/network changes or deletions were performed.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except DeploymentError as error:
        print(f"STOP: {error}", file=sys.stderr)
        raise SystemExit(1)
    except Exception:
        print("STOP: unexpected deployment failure; details suppressed to protect data and tokens.", file=sys.stderr)
        raise SystemExit(1)
