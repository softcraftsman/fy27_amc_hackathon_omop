"""Prepare and review destination-specific instructor notebooks without editing canonical sources."""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path
import uuid

import deploy_workshop as deploy

ROOT = deploy.ROOT
SOURCE = ROOT / "fabric_instructor"
OUTPUT = ROOT / ".workspace" / "establishedcorp-instructor"
SOURCE_WORKSPACE = "HDAA-DataEngineering"
DESTINATION_WORKSPACE = "HDAA-Instructor"
OWNER = "Managed by prepare_instructor.py (HDAA-Instructor)."
NOTEBOOKS = (
    "00 - Patient Journey Copilot Guide",
    "01 - Patient Journey",
)


def digest(value):
    if isinstance(value, str):
        value = value.encode("utf-8")
    return hashlib.sha256(value).hexdigest()


def render_source(name):
    folder = SOURCE / (name + ".Notebook")
    source = (folder / "notebook-content.py").read_text(encoding="utf-8-sig")
    source = source.replace("AMC-HDAA-Instructor", DESTINATION_WORKSPACE)
    source = source.replace("AMC-HDAA-DE", SOURCE_WORKSPACE)
    source = source.replace("fabric_instructor", "establishedcorp-instructor")
    if name == "01 - Patient Journey":
        deploy.require(f'authoring_workspace = "{DESTINATION_WORKSPACE}"' in source,
                       "Patient journey destination binding was not updated.")
        deploy.require(f'source_workspace = "{SOURCE_WORKSPACE}"' in source,
                       "Patient journey source binding was not updated.")
    deploy.require("AMC-HDAA-Instructor" not in source and "AMC-HDAA-DE" not in source,
                   "Original-tenant workspace reference remains in destination source.")
    return source


def notebook_document(source):
    document = deploy.notebook_document(
        source, "destination-workspace-resolved-at-apply",
        {"not-used": "not-used"}, "not-used")
    document["metadata"].pop("dependencies", None)
    deploy.require("dependencies" not in document["metadata"],
                   "Instructor notebooks must remain unbound to a default lakehouse.")
    return document


def prepared_items():
    rows = []
    for name in NOTEBOOKS:
        source = render_source(name)
        document = notebook_document(source)
        folder = SOURCE / (name + ".Notebook")
        platform = json.loads((folder / ".platform").read_text(encoding="utf-8"))
        platform["metadata"]["description"] = (
            "Destination-specific instructor example; read-only sources in HDAA-DataEngineering."
        )
        platform["config"]["logicalId"] = str(
            uuid.uuid5(uuid.NAMESPACE_URL, DESTINATION_WORKSPACE + "/" + name))
        definition = {
            "format": "ipynb",
            "parts": [deploy.part("notebook-content.ipynb",
                                  json.dumps(document, separators=(",", ":"), ensure_ascii=False))],
        }
        source_hash = digest(source)
        document_hash = digest(json.dumps(document, sort_keys=True, separators=(",", ":")))
        rows.append({
            "name": name,
            "source": source,
            "platform": platform,
            "document": document,
            "definition": definition,
            "revision": digest(json.dumps(definition, sort_keys=True, separators=(",", ":"))),
            "source_hash": source_hash,
            "document_hash": document_hash,
        })
    return rows


def write_artifacts(rows, output=OUTPUT):
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    for row in rows:
        folder = output / (row["name"] + ".Notebook")
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "notebook-content.py").write_text(row["source"], encoding="utf-8")
        (folder / ".platform").write_text(
            json.dumps(row["platform"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        (folder / "definition.json").write_text(
            json.dumps(row["definition"], indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return output


def make_plan(rows, workspace=DESTINATION_WORKSPACE):
    plan = {
        "workspace": workspace,
        "source_workspace": SOURCE_WORKSPACE,
        "preparation_tool_sha256": digest(Path(__file__).read_bytes()),
        "shared_deployer_sha256": digest(Path(deploy.__file__).read_bytes()),
        "notebooks": [
            {"name": row["name"], "source_sha256": row["source_hash"],
             "definition_sha256": row["revision"], "default_lakehouse": None}
            for row in rows
        ],
        "writes": ["create or update only these two managed notebook definitions"],
        "readback": "compare persisted ipynb document with the reviewed definition",
    }
    plan["fingerprint"] = digest(json.dumps(plan, sort_keys=True, separators=(",", ":")))
    return plan


def document_from_definition(definition):
    parts = definition.get("definition", {}).get("parts", [])
    matches = [part for part in parts if part.get("path") == "notebook-content.ipynb"]
    deploy.require(len(matches) == 1, "Notebook readback omitted the expected ipynb part.")
    try:
        document = json.loads(base64.b64decode(matches[0]["payload"], validate=True))
    except (ValueError, KeyError, TypeError):
        raise deploy.DeploymentError("Notebook readback payload is invalid.") from None
    return document


def readback(api, workspace_id, item_id, expected):
    response = api.mutate(
        "POST", f"workspaces/{workspace_id}/items/{item_id}/getDefinition?format=ipynb", {}, result=True)
    actual = document_from_definition(response)
    deploy.require(actual == expected, "Persisted instructor notebook differs from reviewed definition.")


def deploy_items(api, workspace_id, rows):
    items = api.pages(f"workspaces/{workspace_id}/items")
    existing = {}
    for row in rows:
        collisions = [item for item in items if item.get("displayName") == row["name"]]
        deploy.require(len(collisions) <= 1, "Ambiguous instructor notebook name collision.")
        if collisions:
            item = collisions[0]
            deploy.require(item.get("type") == "Notebook" and item.get("description") == OWNER,
                           "Instructor notebook name is occupied by an unmanaged item.")
            jobs = api.pages(f"workspaces/{workspace_id}/items/{item['id']}/jobs/instances")
            deploy.require(all(job.get("status") in (
                "Completed", "Failed", "Cancelled", "Canceled", "Deduped") for job in jobs),
                "Instructor notebook is active; wait before updating its definition.")
            existing[row["name"]] = item

    results = []
    for row in rows:
        item = existing.get(row["name"])
        if item is None:
            api.mutate("POST", f"workspaces/{workspace_id}/items", {
                "displayName": row["name"], "type": "Notebook",
                "description": OWNER, "definition": row["definition"],
            })
            items = api.pages(f"workspaces/{workspace_id}/items")
            matches = [candidate for candidate in items
                       if candidate.get("displayName") == row["name"]
                       and candidate.get("type") == "Notebook"
                       and candidate.get("description") == OWNER]
            deploy.require(len(matches) == 1,
                           "Created notebook is not uniquely discoverable; inspect before retrying.")
            item = matches[0]
        else:
            current = api.mutate(
                "POST", f"workspaces/{workspace_id}/items/{item['id']}/getDefinition?format=ipynb", {},
                result=True)
            try:
                matches = [part for part in current.get("definition", {}).get("parts", [])
                           if part.get("path") == "notebook-content.ipynb"]
                same = (len(matches) == 1 and
                        json.loads(base64.b64decode(
                            matches[0]["payload"], validate=True)) == row["document"])
            except (ValueError, KeyError, TypeError):
                same = False
            if not same:
                api.mutate("POST", f"workspaces/{workspace_id}/items/{item['id']}/updateDefinition",
                           {"definition": row["definition"]})
        readback(api, workspace_id, item["id"], row["document"])
        results.append({"name": row["name"], "id": item["id"],
                        "definition_sha256": row["revision"], "readback": "verified"})
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=DESTINATION_WORKSPACE)
    parser.add_argument("--output-directory", type=Path, default=OUTPUT)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewed-plan-sha256")
    args = parser.parse_args(argv)
    deploy.require(args.workspace == DESTINATION_WORKSPACE,
                   "This prepared package is specific to HDAA-Instructor.")
    rows = prepared_items()
    output = write_artifacts(rows, args.output_directory)
    plan = make_plan(rows, args.workspace)
    print(json.dumps({**plan, "prepared_artifacts": str(output)}, indent=2))
    if not args.apply:
        return 0
    deploy.require(args.reviewed_plan_sha256 == plan["fingerprint"],
                   "Review the identical offline plan before applying.")
    api = deploy.Fabric(apply=True, skill="spark-cli")
    workspace = deploy.unique(api.pages("workspaces"), args.workspace)
    results = deploy_items(api, workspace["id"], rows)
    print(json.dumps({"workspace_id": workspace["id"], "readback": results}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except deploy.DeploymentError as error:
        print("STOP: " + str(error))
        raise SystemExit(1)
    except Exception:
        print("STOP: unexpected instructor deployment failure; details suppressed. Inspect before retrying.")
        raise SystemExit(1)
