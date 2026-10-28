"""Review-first upload of verified official CMS files to an immutable OneLake package."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.parse
import urllib.request

import deploy_workshop as deploy


NOTEBOOK = deploy.ROOT / "fabric_workspace" / "03 - Ingest CMS Data to Bronze.Notebook" / "notebook-content.py"


def load_contract():
    tree = ast.parse(NOTEBOOK.read_text(encoding="utf-8"))
    names = {"CMS_DATASETS", "COMMON_RESULT_COLUMNS", "REQUIRED_COLUMNS"}
    nodes = [
        node for node in tree.body if isinstance(node, ast.Assign)
        and any(isinstance(target, ast.Name) and target.id in names for target in node.targets)
    ]
    namespace = {}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(NOTEBOOK), "exec"), namespace)
    return namespace["CMS_DATASETS"], namespace["REQUIRED_COLUMNS"]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def build_package(source, metadata_api, release_pin=""):
    datasets, required = load_contract()
    entries, files = [], []
    for key, dataset_id in datasets.items():
        metadata_path = source / f"{key}.metadata.json"
        csv_path = source / f"{key}.csv"
        deploy.require(metadata_path.is_file() and csv_path.is_file(), "CMS package files are missing.")
        metadata = deploy.read_json(metadata_path)
        released = metadata.get("released") or metadata.get("modified")
        deploy.require(bool(released), "CMS metadata has no release date.")
        deploy.require(not release_pin or str(released).startswith(release_pin), "CMS release pin mismatch.")
        distributions = sorted(
            [entry for entry in metadata.get("distribution", [])
             if entry.get("mediaType") == "text/csv" and entry.get("downloadURL")],
            key=lambda entry: (entry.get("title") or "", entry.get("downloadURL") or ""),
        )
        deploy.require(bool(distributions), "CMS metadata has no CSV distribution.")
        url = distributions[0]["downloadURL"]
        parsed = urllib.parse.urlsplit(url)
        deploy.require(parsed.scheme == "https" and parsed.hostname == "data.cms.gov"
                       and not parsed.username and not parsed.password, "Unexpected CMS distribution host.")
        with csv_path.open(encoding="utf-8-sig", newline="") as stream:
            header = next(deploy.csv.reader(stream), [])
            has_rows = next(deploy.csv.reader(stream), None) is not None
        deploy.require(has_rows and required[key] <= set(header), "CMS CSV is empty or fails its schema contract.")
        entries.append({
            "dataset_key": key, "dataset_id": dataset_id,
            "metadata_url": f"{metadata_api.rstrip('/')}/{dataset_id}",
            "released": released, "download_url": url,
            "metadata_sha256": digest(metadata_path), "csv_sha256": digest(csv_path),
            "metadata_bytes": metadata_path.stat().st_size, "csv_bytes": csv_path.stat().st_size,
        })
        files.extend((metadata_path, csv_path))
    payload = json.dumps({"version": 1, "datasets": entries}, sort_keys=True, separators=(",", ":")).encode()
    package_hash = hashlib.sha256(payload).hexdigest()
    return payload, files, f"Files/cms_staged/{package_hash}"


class OneLake:
    def __init__(self, workspace, lakehouse):
        self.base = f"https://onelake.dfs.fabric.microsoft.com/{workspace}/{lakehouse}/"
        self.opener = urllib.request.build_opener(deploy.NoRedirect()).open
        self.token, self.token_time = None, 0

    def request(self, method, path, body=None, optional=False):
        if self.token is None or time.monotonic() - self.token_time > 2400:
            self.token = deploy.azure_token("https://storage.azure.com")
            self.token_time = time.monotonic()
        request = urllib.request.Request(
            self.base + urllib.parse.quote(path, safe="/?=&"),
            data=body, method=method,
            headers={"Authorization": f"Bearer {self.token}", "x-ms-version": "2021-06-08",
                     "Content-Type": "application/octet-stream"},
        )
        try:
            return self.opener(request, timeout=120)
        except urllib.error.HTTPError as error:
            code = error.code
            error.close()
            if optional and code == 404:
                return None
            raise deploy.DeploymentError(f"OneLake {method} failed (HTTP {code}); response suppressed; no write retried.") from None

    def upload(self, path, source):
        with self.request("PUT", path + "?resource=file", b""):
            pass
        position = 0
        with source.open("rb") as stream:
            for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
                with self.request("PATCH", f"{path}?action=append&position={position}", block):
                    pass
                position += len(block)
        with self.request("PATCH", f"{path}?action=flush&position={position}", b""):
            pass

    def verify(self, path, expected_hash, expected_size):
        checksum, size = hashlib.sha256(), 0
        with self.request("GET", path) as response:
            for block in iter(lambda: response.read(8 * 1024 * 1024), b""):
                checksum.update(block)
                size += len(block)
        deploy.require(size == expected_size and checksum.hexdigest() == expected_hash,
                       "OneLake package readback checksum/size mismatch; package was not committed.")


def stage_package(storage, payload, files, destination):
    existing = storage.request("GET", destination + "/package.json", optional=True)
    if existing is not None:
        with existing:
            deploy.require(existing.read() == payload, "Existing package manifest differs; refusing overwrite.")
    else:
        for directory in ("Files/cms_staged", destination):
            properties = storage.request("HEAD", directory, optional=True)
            if properties is None:
                with storage.request("PUT", directory + "?resource=directory", b""):
                    pass
            else:
                with properties:
                    deploy.require(properties.headers.get("x-ms-resource-type") == "directory",
                                   "Staging directory collides with an existing file.")
    expected = {}
    for entry in json.loads(payload)["datasets"]:
        for kind, suffix in (("metadata", ".metadata.json"), ("csv", ".csv")):
            expected[entry["dataset_key"] + suffix] = (entry[kind + "_sha256"], entry[kind + "_bytes"])
    for path in files:
        target = destination + "/" + path.name
        expected_hash, expected_size = expected[path.name]
        if existing is None:
            deploy.require(path.stat().st_size == expected_size and digest(path) == expected_hash,
                           "Local CMS file changed after planning; package was not committed.")
            storage.upload(target, path)
        storage.verify(target, expected_hash, expected_size)
    if existing is None:
        import tempfile
        with tempfile.TemporaryDirectory() as temporary:
            manifest = Path(temporary) / "package.json"
            manifest.write_bytes(payload)
            storage.upload(destination + "/package.json", manifest)
    storage.verify(destination + "/package.json", hashlib.sha256(payload).hexdigest(), len(payload))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-directory", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewed-plan-sha256")
    args = parser.parse_args(argv)
    _, _, values, _ = deploy.local_plan(deploy.ROOT, "provision", deploy.WORKSPACE)
    payload, files, destination = build_package(
        args.source_directory.resolve(), values["cms_metadata_api"], values.get("cms_release_pin", ""),
    )
    plan = {
        "workspace": deploy.WORKSPACE, "lakehouse": values["bronze_lakehouse_name"],
        "destination": destination, "datasets": len(files) // 2,
        "bytes": sum(path.stat().st_size for path in files),
        "manifest_sha256": hashlib.sha256(payload).hexdigest(),
        "tool_sha256": digest(Path(__file__)),
        "writes": "staging files only; manifest committed last after full SHA256 readback",
    }
    fingerprint = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()
    print(json.dumps({**plan, "fingerprint": fingerprint}, indent=2))
    if not args.apply:
        return 0
    deploy.require(args.reviewed_plan_sha256 == fingerprint, "CMS staging plan review required.")
    api = deploy.Fabric()
    workspace = deploy.unique(api.pages("workspaces"), deploy.WORKSPACE)
    ws = workspace["id"]
    detail = api.get(f"workspaces/{ws}")
    capacity = [entry for entry in api.pages("capacities") if entry["id"] == detail.get("capacityId")]
    deploy.require(len(capacity) == 1 and capacity[0].get("state") == "Active", "Active capacity required.")
    items = api.pages(f"workspaces/{ws}/items")
    lakehouse = deploy.unique(items, values["bronze_lakehouse_name"], "Lakehouse")
    deploy.require(lakehouse.get("description", "").startswith(deploy.OWNER), "Bronze lakehouse is not managed.")
    for item in items:
        if item.get("type") == "Notebook" and item.get("description", "").startswith(deploy.OWNER):
            jobs = api.pages(f"workspaces/{ws}/items/{item['id']}/jobs/instances")
            deploy.require(all(job.get("status") in ("Completed", "Failed", "Cancelled", "Canceled", "Deduped")
                               for job in jobs), "Managed notebook active; do not stage during a run.")
    storage = OneLake(ws, lakehouse["id"])
    stage_package(storage, payload, files, destination)
    print(json.dumps({"staged_package": destination, "verified_files": len(files) + 1,
                      "workspace_id": ws, "lakehouse_id": lakehouse["id"]}))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except deploy.DeploymentError as error:
        print(f"STOP: {error}")
        raise SystemExit(1)
    except Exception:
        print("STOP: CMS staging failed; details suppressed to protect rows and credentials.")
        raise SystemExit(1)
