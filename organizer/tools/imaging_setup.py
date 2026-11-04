"""Deploy and synchronize a bounded DICOM teaching sample, using OneLake only."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import time
import uuid

import deploy_workshop as deploy
import dicom_sample
import stage_cms

TOOLS = Path(__file__).resolve().parent
NAME = "09 - Sync DICOM Teaching Sample"
LAKEHOUSE = "AMC_Imaging_Sample"
OWNER = "Managed by imaging_setup.py; synthetic demonstration associations only."
TERMINAL = {"Completed", "Failed", "Cancelled", "Canceled", "Deduped"}


def notebook_source():
    core = (TOOLS / "dicom_sample.py").read_text(encoding="utf-8").replace(
        "from __future__ import annotations\n", "")
    spark = (TOOLS / "imaging_spark.py").read_text(encoding="utf-8").replace(
        "from __future__ import annotations\n", "").replace(
        "    from dicom_sample import checksum, fingerprint, metadata, validate_instances\n", "")
    sections = [
        ("markdown", "# DICOM teaching sample\n\n"
         "Organizer-only extension. Original synthetic Coherent images live in OneLake; "
         "metadata and explicitly nonclinical demonstration associations live in Delta. "
         "No Azure Health Data Services, source mutation, header rewriting, or lab changes."),
        ("code", 'import json\n'
         'from IPython import get_ipython\n'
         'def imaging_progress(stage, error=None):\n'
         '    result = {"stage": stage}\n'
         '    if error is not None:\n'
         '        result["exception_class"] = type(error).__name__\n'
         '        import traceback\n'
         '        result["frames"] = [{"function": frame.name, "line": frame.lineno}\n'
         '                            for frame in traceback.extract_tb(error.__traceback__)]\n'
         '    notebookutils.fs.put("Files/imaging/progress.json", json.dumps(result), True)\n'
         'imaging_progress("installing_dependency")\n'
         'try:\n'
         '    get_ipython().run_line_magic("pip", "install pydicom==3.0.1")\n'
         'except Exception as error:\n'
         '    imaging_progress("dependency_failed", error)\n'
         '    raise RuntimeError("Imaging dependency installation failed") from None\n'),
        ("markdown", "## Reviewed execution parameters\n\n"
         "Why: deployment resolves the source and destination IDs and passes them explicitly. "
         "Demonstration linkage must be enabled deliberately; it is not a clinical match. "
         "Alternatively, retain images unlinked until an authentic same-population source is available."),
        ("parameters", 'runtime_config_json = ""\nallow_demo_associations = False\n'),
        ("markdown", "## Sample validation and metadata allowlist\n\n"
         "Why: retain original bytes but expose only technical imaging fields. "
         "Checksums, bounded pixel decoding, and UID-family validation reject corrupt or conflicting files. "
         "Do not display raw DICOM headers or patient rows."),
        ("code", 'imaging_progress("loading_sample_helpers")\n' + core),
        ("markdown", "## Snapshot publication and stable associations\n\n"
         "Why: pin source Delta versions, preserve prior teaching associations, and publish the "
         "snapshot pointer last. Consumers join each table to `imaging.sync_state.snapshot_id`; "
         "historical or incomplete snapshots must not be mixed. "
         "Original image dates, modality, and headers are not asserted to match target encounters."),
        ("code", 'imaging_progress("loading_sync_helpers")\n' + spark),
        ("markdown", "## Synchronize and verify\n\n"
         "Only the imaging destination is writable. Existing imaging metadata and published OMOP "
         "crosswalks are read-only. Source changes during the run block publication. "
         "Run one synchronization at a time; successful reruns skip unchanged snapshots."),
        ("code", 'imaging_progress("checking_parameters")\n'
         'try:\n'
         '    if not allow_demo_associations or not runtime_config_json:\n'
         '        raise ValueError("Reviewed configuration and explicit demonstration-link approval required")\n'
         '    config = json.loads(runtime_config_json)\n'
         '    imaging_progress("synchronizing")\n'
         '    with synchronization_lock(notebookutils, config["lock_url"]):\n'
         '        synchronize(spark, notebookutils, config)\n'
         '    imaging_progress("completed")\n'
         'except Exception as error:\n'
         '    imaging_progress("synchronization_failed", error)\n'
         '    raise RuntimeError("Imaging synchronization stopped; inspect privately in Fabric. '
         'No clinical data returned.") from None\n'),
    ]
    source = "# Fabric notebook source\n# METADATA ********************\n"
    source += '# META {"kernel_info":{"name":"synapse_pyspark"}}\n'
    for kind, body in sections:
        source += "\n# " + ("MARKDOWN" if kind == "markdown" else "CELL") + " ********************\n"
        if kind == "parameters":
            source += '# METADATA ********************\n# META {"tags":["parameters"]}\n'
        if kind == "markdown":
            source += "\n".join("# " + line for line in body.splitlines()) + "\n"
        else:
            source += body + "\n"
    return source


def generate():
    folder = deploy.ROOT / "fabric_workspace" / (NAME + ".Notebook")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "notebook-content.py").write_text(notebook_source(), encoding="utf-8")
    (folder / ".platform").write_text(json.dumps({
        "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Notebook", "displayName": NAME, "description": OWNER},
        "config": {"version": "2.0", "logicalId": str(uuid.uuid5(uuid.NAMESPACE_URL, NAME))},
    }, indent=2) + "\n", encoding="utf-8")
    return folder


def stage(storage, directory, package):
    package_id = dicom_sample.fingerprint(package)
    destination = "Files/imaging/packages/" + package_id
    for name in ["Files/imaging", "Files/imaging/packages", destination]:
        existing = storage.request("HEAD", name, optional=True)
        if existing is None:
            with storage.request("PUT", name + "?resource=directory", b""):
                pass
        else:
            existing.close()
    uploads = [(directory / row["file"], row["sha256"], row["bytes"]) for row in package["objects"]]
    manifest = directory / "package.json"
    uploads.append((manifest, dicom_sample.checksum(manifest), manifest.stat().st_size))
    for path, digest, size in uploads:
        target = destination + "/" + path.name
        existing = storage.request("HEAD", target, optional=True)
        if existing is None:
            deploy.require(path.stat().st_size == size and dicom_sample.checksum(path) == digest,
                           "Local sample changed before upload.")
            storage.upload(target, path)
        else:
            existing.close()
        storage.verify(target, digest, size)
    return package_id


def check_ownership(api, ws, items, name, kind):
    collisions = [row for row in items if row["displayName"] == name]
    managed = [row for row in collisions if row["type"] == kind]
    deploy.require(not collisions or len(managed) == 1 and managed[0].get("description") == OWNER,
                   "Unmanaged imaging item collision.")
    endpoint_id = None
    if managed and kind == "Lakehouse":
        detail = api.get(f"workspaces/{ws}/lakehouses/{managed[0]['id']}")
        endpoint_id = detail["properties"].get("sqlEndpointProperties", {}).get("id")
    deploy.require(all(row["type"] == kind or (
        row["type"] == "SQLEndpoint" and row["id"] == endpoint_id) for row in collisions),
        "Unmanaged imaging item collision.")


def run_job(api, ws, item, config, receipt):
    base = f"workspaces/{ws}/items/{item['id']}/jobs/instances"
    recent = []
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=5)
    for job in api.pages(base):
        started = job.get("startTimeUtc")
        started_at = datetime.fromisoformat(started.replace("Z", "+00:00")) if started else None
        if started_at is not None and started_at.tzinfo is None:
            started_at = started_at.replace(tzinfo=timezone.utc)
        if job["status"] not in TERMINAL or (
            started_at and started_at >= cutoff
        ):
            recent.append(job)
    deploy.require(len(recent) <= 1, "Multiple recent jobs; inspect before running.")
    if recent:
        job_id = recent[0]["id"]
    else:
        receipt.parent.mkdir(parents=True, exist_ok=True)
        if receipt.exists():
            saved = json.loads(receipt.read_text(encoding="utf-8"))
            deploy.require(saved.get("job_id"), "Previous submission ambiguous; inspect job history.")
            existing = api.get(base + "/" + saved["job_id"])
            deploy.require(existing["status"] == "Completed",
                           "Previous run did not complete; inspect and remove receipt only after review.")
        receipt.write_text(json.dumps({"submission_started": True}), encoding="utf-8")
        _, headers, result = api.request("POST", base + "?jobType=RunNotebook", {
            "executionData": {
                "parameters": {
                    "runtime_config_json": {"value": json.dumps(config), "type": "string"},
                    "allow_demo_associations": {"value": True, "type": "bool"},
                },
                "configuration": {"defaultLakehouse": {"id": config["destination_id"], "name": LAKEHOUSE}},
            },
        })
        location = headers.get("location", "")
        job_id = result.get("id")
        if not job_id and location:
            location = api.url(location)
            deploy.require(location.startswith(api.url(base) + "/"), "Unexpected notebook job location.")
            job_id = location.rstrip("/").rsplit("/", 1)[-1]
        deploy.require(job_id, "Job submission ambiguous; inspect history, do not resubmit.")
    receipt.write_text(json.dumps({"job_id": job_id}), encoding="utf-8")
    print(json.dumps({"job_id": job_id, "status": "Monitoring"}), flush=True)
    deadline = time.monotonic() + 1800
    last = None
    while time.monotonic() < deadline:
        state = api.get(base + "/" + job_id)
        if state["status"] != last:
            last = state["status"]
            print(json.dumps({"job_id": job_id, "status": last}), flush=True)
        if last == "Completed":
            return
        deploy.require(last not in TERMINAL, "Imaging notebook failed; inspect privately in Fabric.")
        time.sleep(20)
    raise deploy.DeploymentError("Notebook still active; monitor existing job, never blindly resubmit.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default="AMC-HDAA-DE")
    parser.add_argument("--source-directory", type=Path, default=deploy.ROOT / ".workspace" / "dicom-sample")
    parser.add_argument("--sample-count", type=int, default=3)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--run", action="store_true")
    args = parser.parse_args(argv)
    deploy.require(1 <= args.sample_count <= 10, "Sample count must be between 1 and 10.")
    folder = generate()
    if not args.apply:
        print(json.dumps({"workspace": args.workspace, "destination": LAKEHOUSE, "sample_files": args.sample_count,
                          "max_bytes": 128 * 1024 * 1024, "generated_notebook": str(folder),
                          "writes": False, "association_kind": "demonstration_association"}))
        return 0
    package = dicom_sample.sample(args.source_directory, args.sample_count)
    # Validate all selected public samples locally before any tenant writes.
    accepted, rejected = dicom_sample.validate_instances([
        dicom_sample.metadata(args.source_directory / row["file"], row) for row in package["objects"]
    ])
    deploy.require(accepted and not rejected, "Sample DICOM validation failed.")
    api = deploy.Fabric(apply=True, skill="spark-cli")
    ws = deploy.unique(api.pages("workspaces"), args.workspace)["id"]
    workspace = api.get("workspaces/" + ws)
    capacities = [row for row in api.pages("capacities") if row["id"] == workspace.get("capacityId")]
    deploy.require(len(capacities) == 1 and capacities[0]["state"] == "Active", "Active capacity required.")
    items = api.pages(f"workspaces/{ws}/items")
    sources = {}
    for name in ["SilverLakehouse", "OMOPLakehouse"]:
        item = deploy.unique(items, name, "Lakehouse")
        detail = api.get(f"workspaces/{ws}/lakehouses/{item['id']}")
        deploy.require(detail["properties"].get("defaultSchema"), "Schema-enabled sources required.")
        sources[name] = item["id"]
    for name, kind in [(LAKEHOUSE, "Lakehouse"), (NAME, "Notebook")]:
        check_ownership(api, ws, items, name, kind)
    notebook = deploy.unique(items, NAME, "Notebook", optional=True)
    if notebook:
        jobs = api.pages(f"workspaces/{ws}/items/{notebook['id']}/jobs/instances")
        deploy.require(all(job["status"] in TERMINAL for job in jobs),
                       "Imaging notebook is active; monitor that job before updating.")
    destination = deploy.unique(items, LAKEHOUSE, "Lakehouse", optional=True)
    if not destination:
        destination = api.mutate("POST", f"workspaces/{ws}/items", {
            "displayName": LAKEHOUSE, "type": "Lakehouse", "description": OWNER,
            "creationPayload": {"enableSchemas": True},
        }, result=True)
    detail = api.get(f"workspaces/{ws}/lakehouses/{destination['id']}")
    deploy.require(detail["properties"].get("defaultSchema"), "Schema-enabled imaging destination required.")
    deploy.require(destination["id"] not in sources.values(), "Imaging destination must be separate.")
    storage = stage_cms.OneLake(ws, destination["id"])
    endpoint = workspace["oneLakeEndpoints"]["dfsEndpoint"].rstrip("/")
    storage.base = f"{endpoint}/{ws}/{destination['id']}/"
    package_id = stage(storage, args.source_directory, package)
    config = {
        "destination_id": destination["id"], "package_id": package_id,
        "code_revision": dicom_sample.fingerprint(notebook_source()),
        "lock_url": storage.base + "Files/imaging/sync.lock",
    }
    host = urllib_host(endpoint)
    for key, lakehouse in [
        ("destination_root", destination["id"]), ("silver_root", sources["SilverLakehouse"]),
        ("omop_root", sources["OMOPLakehouse"]),
    ]:
        config[key] = f"abfss://{ws}@{host}/{lakehouse}"
    document = deploy.notebook_document(notebook_source(), ws, {LAKEHOUSE: destination["id"]}, LAKEHOUSE)
    definition = {"format": "ipynb", "parts": [deploy.part("notebook-content.ipynb", json.dumps(document))]}
    if notebook:
        api.mutate("POST", f"workspaces/{ws}/notebooks/{notebook['id']}/updateDefinition",
                   {"definition": definition})
    else:
        notebook = api.mutate("POST", f"workspaces/{ws}/items", {
            "displayName": NAME, "type": "Notebook", "description": OWNER, "definition": definition,
        }, result=True)
    print(json.dumps({"deployed": True, "sample_files": len(accepted),
                      "sample_bytes": sum(row["bytes"] for row in accepted)}), flush=True)
    if args.run:
        run_job(api, ws, notebook, config, args.source_directory / "job-receipt.json")
        with storage.request("GET", "Files/imaging/summary.json") as response:
            summary = json.loads(response.read())
        print(json.dumps({"verified_summary": summary}))
    return 0


def urllib_host(endpoint):
    from urllib.parse import urlsplit
    host = urlsplit(endpoint).netloc
    deploy.require(host.endswith(".fabric.microsoft.com"), "Unexpected OneLake endpoint.")
    return host


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except deploy.DeploymentError as error:
        print("STOP: " + str(error))
        raise SystemExit(1)
    except Exception:
        print("STOP: Imaging setup failed; details suppressed to protect rows and credentials.")
        raise SystemExit(1)
