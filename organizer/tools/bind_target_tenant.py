"""Bind the shared modeling definitions to the Gold lakehouse in a target tenant.

Looks up the Gold lakehouse through the Fabric REST API, then regenerates the
semantic models and ontology under /fabric_workspace with that tenant's workspace ID,
lakehouse ID, and Gold SQL endpoint. Run it after notebooks 01-05 have created
the Gold tables, then commit and sync the AMC Modeling workspace.

Usage:
    python organizer/tools/bind_target_tenant.py --data-workspace "AMC Data Engineering"
    python organizer/tools/bind_target_tenant.py --data-workspace "AMC Data Engineering" --dry-run

Authentication: set FABRIC_TOKEN to a bearer token for
https://api.fabric.microsoft.com, or sign in with `az login` and the script
requests a token from the Azure CLI.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.fabric.microsoft.com/v1"
SCOPE = "https://api.fabric.microsoft.com"
GENERATOR = Path(__file__).resolve().parent / "generate_shared_platform.py"


def get_token() -> str:
    token = os.environ.get("FABRIC_TOKEN", "").strip()
    if token:
        return token
    az = shutil.which("az")
    if not az:
        raise SystemExit("Set FABRIC_TOKEN or install the Azure CLI and run `az login`.")
    result = subprocess.run(
        [az, "account", "get-access-token", "--resource", SCOPE,
         "--query", "accessToken", "-o", "tsv"],
        capture_output=True, text=True,
    )
    if result.returncode != 0 or not result.stdout.strip():
        raise SystemExit(f"az could not issue a Fabric token: {result.stderr.strip()}")
    return result.stdout.strip()


def api_get(path: str, token: str, params: dict | None = None) -> dict:
    url = f"{API}{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:300]
        raise SystemExit(f"Fabric API {error.code} for {path}: {detail}") from error


def list_all(path: str, token: str) -> list[dict]:
    items, params = [], {}
    while True:
        page = api_get(path, token, params)
        items.extend(page.get("value", []))
        continuation = page.get("continuationToken")
        if not continuation:
            return items
        params = {"continuationToken": continuation}


def find_workspace(token: str, name_or_id: str) -> dict:
    workspaces = list_all("/workspaces", token)
    matches = [
        w for w in workspaces
        if w["id"].lower() == name_or_id.lower() or w["displayName"] == name_or_id
    ]
    if len(matches) != 1:
        names = ", ".join(sorted(w["displayName"] for w in workspaces)[:15])
        raise SystemExit(
            f"Expected exactly one workspace matching {name_or_id!r}, found {len(matches)}. "
            f"Visible workspaces: {names}"
        )
    return matches[0]


def find_gold_lakehouse(token: str, workspace_id: str, name: str) -> dict:
    lakehouses = list_all(f"/workspaces/{workspace_id}/lakehouses", token)
    matches = [lh for lh in lakehouses if lh["displayName"] == name]
    if len(matches) != 1:
        names = ", ".join(sorted(lh["displayName"] for lh in lakehouses))
        raise SystemExit(f"Lakehouse {name!r} not found in the workspace. Found: {names or 'none'}")
    return matches[0]


def resolve_target(token: str, workspace: str, lakehouse_name: str) -> dict[str, str]:
    ws = find_workspace(token, workspace)
    lakehouse = find_gold_lakehouse(token, ws["id"], lakehouse_name)
    endpoint = (lakehouse.get("properties") or {}).get("sqlEndpointProperties") or {}
    status = endpoint.get("provisioningStatus")
    server = endpoint.get("connectionString")
    if status != "Success" or not server:
        raise SystemExit(
            f"The SQL endpoint for {lakehouse_name} is not ready (status: {status}). "
            "Open the lakehouse once, wait for the SQL analytics endpoint, and retry."
        )
    return {
        "source_workspace_id": ws["id"],
        "gold_lakehouse_id": lakehouse["id"],
        "gold_sql_server": server,
        "gold_database": lakehouse["displayName"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--data-workspace", required=True,
                        help="Name or GUID of the workspace that holds GoldLakehouse.")
    parser.add_argument("--gold-lakehouse", default="GoldLakehouse",
                        help="Gold lakehouse name (default: GoldLakehouse).")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print the resolved bindings without regenerating modeling items in /fabric_workspace.")
    args = parser.parse_args()

    target = resolve_target(get_token(), args.data_workspace, args.gold_lakehouse)
    print("Resolved target bindings:")
    for key, value in target.items():
        print(f"  {key}: {value}")
    if args.dry_run:
        print("Dry run: /fabric_workspace was not changed.")
        return

    command = [sys.executable, str(GENERATOR)]
    for key, value in target.items():
        command += [f"--{key.replace('_', '-')}", value]
    subprocess.run(command, check=True)
    print("\nNext: review `git diff --stat`, commit, and sync the AMC Modeling workspace.")


if __name__ == "__main__":
    main()
