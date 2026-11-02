"""Dry-run-first participant workspace provisioning using Azure CLI credentials."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid

FABRIC = "https://api.fabric.microsoft.com/v1/"
GRAPH = "https://graph.microsoft.com/v1.0/"
SKILL = "onelake-catalog-govern-cli"


class ProvisionError(RuntimeError):
    """Safe-to-display provisioning failure."""


def require(condition, message):
    if not condition:
        raise ProvisionError(message)


def guid(value):
    try:
        return str(uuid.UUID(value))
    except (ValueError, TypeError, AttributeError):
        raise ProvisionError("Expected a valid tenant, capacity, or object UUID.") from None


def load_participants(path, prefix):
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    require(isinstance(rows, list) and rows, "Participant JSON must be a nonempty array.")
    participants, names, emails = [], set(), set()
    for index, row in enumerate(rows, 1):
        require(isinstance(row, dict), f"Invalid participant at row {index}.")
        name, email = row.get("displayName", ""), row.get("email", "")
        require(isinstance(name, str) and name.strip(), f"Missing displayName at row {index}.")
        require(isinstance(email, str) and "@" in email and not any(c.isspace() for c in email),
                f"Invalid email at row {index}.")
        workspace = row.get("workspaceName", f"{prefix} - {name.strip()}")
        require(isinstance(workspace, str) and 0 < len(workspace.strip()) <= 256
                and not any(ord(c) < 32 for c in workspace),
                f"Invalid workspaceName at row {index}.")
        workspace = workspace.strip()
        require(workspace.casefold() not in names and email.casefold() not in emails,
                "Duplicate participant email or workspace name.")
        names.add(workspace.casefold())
        emails.add(email.casefold())
        participants.append({"email": email, "workspaceName": workspace,
                             "objectId": guid(row["objectId"]) if row.get("objectId") else None})
    return participants


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Api:
    def __init__(self, tenant, apply=False):
        self.tenant, self.apply = tenant, apply
        self.tokens = {}
        self.open = urllib.request.build_opener(NoRedirect()).open

    @staticmethod
    def validate_url(url):
        parsed = urllib.parse.urlsplit(url)
        require(parsed.scheme == "https" and not parsed.fragment and (
            parsed.netloc == "api.fabric.microsoft.com" and parsed.path.startswith("/v1/")
            or parsed.netloc == "graph.microsoft.com" and parsed.path.startswith("/v1.0/")),
            "Refusing an unexpected API or continuation URL.")
        return parsed.netloc

    def request(self, method, url, body=None):
        host = self.validate_url(url)
        require(method == "GET" or self.apply, "Writes require --apply.")
        resource = f"https://{host}"
        cached = self.tokens.get(host)
        if not cached or time.monotonic() - cached[1] > 2400:
            az = shutil.which("az")
            require(az, "Azure CLI is required; run az login --tenant <tenant-id> first.")
            result = subprocess.run(
                [az, "account", "get-access-token", "--tenant", self.tenant,
                 "--resource", resource, "--query", "accessToken", "-o", "tsv"],
                capture_output=True, text=True, check=False)
            require(result.returncode == 0 and result.stdout.strip(),
                    f"Token acquisition failed for {host}; sign in to the specified tenant.")
            self.tokens[host] = (result.stdout.strip(), time.monotonic())
        headers = {"Authorization": f"Bearer {self.tokens[host][0]}",
                   "Content-Type": "application/json"}
        if host == "api.fabric.microsoft.com":
            headers["x-ms-fabric-skill"] = SKILL
        for attempt in range(4):
            request = urllib.request.Request(
                url, method=method, headers=headers,
                data=None if body is None else json.dumps(body).encode())
            try:
                with self.open(request, timeout=60) as response:
                    require(response.status != 202, "Unexpected asynchronous response; inspect before rerunning.")
                    raw = response.read()
                    return json.loads(raw) if raw else {}
            except urllib.error.HTTPError as error:
                code = error.code
                delay = error.headers.get("Retry-After", "") if error.headers else ""
                error.close()
                if method == "GET" and code in (429, 500, 502, 503, 504) and attempt < 3:
                    time.sleep(min(int(delay) if delay.isdigit() else 2 ** attempt, 60))
                    continue
                raise ProvisionError(f"{host} {method} failed (HTTP {code}). "
                                     "No write was retried; inspect state before rerunning.") from None
            except (OSError, ValueError):
                raise ProvisionError("API transport/JSON failure. Inspect state before rerunning.") from None
        raise ProvisionError("Read retry limit reached.")

    def pages(self, url):
        first, seen, values = url, set(), []
        for _ in range(1000):
            require(url not in seen, "Repeated pagination URL.")
            seen.add(url)
            page = self.request("GET", url)
            require(isinstance(page.get("value"), list), "Invalid list response.")
            values.extend(page["value"])
            next_url = page.get("@odata.nextLink") or page.get("continuationUri")
            if next_url:
                require(urllib.parse.urlsplit(next_url).netloc == urllib.parse.urlsplit(first).netloc,
                        "Cross-service pagination refused.")
                url = next_url
            elif page.get("continuationToken"):
                parsed = urllib.parse.urlsplit(first)
                query = urllib.parse.parse_qs(parsed.query)
                query["continuationToken"] = [page["continuationToken"]]
                url = urllib.parse.urlunsplit(parsed._replace(query=urllib.parse.urlencode(query, doseq=True)))
            else:
                return values
        raise ProvisionError("Pagination limit reached.")


def marker(tenant, principal):
    return f"Managed by provision_participant_workspaces.py; tenant={tenant}; participant={principal}."


def assignments(api, workspace_id, principal):
    rows = api.pages(FABRIC + f"workspaces/{workspace_id}/roleAssignments")
    matches = [row for row in rows if row["principal"]["id"].casefold() == principal
               and row["principal"]["type"] == "User"]
    require(len(matches) <= 1, "Multiple matching role assignments; inspect workspace access.")
    return matches[0] if matches else None


def preflight(api, participants, tenant, capacity):
    capacities = api.pages(FABRIC + "capacities")
    matches = [row for row in capacities if row["id"].casefold() == capacity]
    require(len(matches) == 1 and matches[0].get("state") == "Active",
            "Target capacity is not accessible and Active.")
    workspaces = api.pages(FABRIC + "workspaces")
    plan, principals = [], set()
    for index, participant in enumerate(participants, 1):
        principal = participant["objectId"]
        if not principal:
            email = participant["email"].replace("'", "''")
            query = urllib.parse.urlencode({
                "$filter": f"mail eq '{email}' or userPrincipalName eq '{email}'", "$select": "id"})
            users = api.pages(GRAPH + "users?" + query)
            require(len(users) == 1,
                    f"Row {index}: email did not resolve uniquely. Supply the resource-tenant objectId; "
                    "invite missing guests separately.")
            principal = guid(users[0]["id"])
        require(principal not in principals, "Multiple participant rows resolve to the same user.")
        principals.add(principal)
        matches = [row for row in workspaces
                   if row["displayName"].casefold() == participant["workspaceName"].casefold()]
        require(len(matches) <= 1, f"Row {index}: ambiguous workspace name.")
        workspace, role = None, None
        if matches:
            workspace = api.request("GET", FABRIC + f"workspaces/{guid(matches[0]['id'])}")
            require(workspace.get("description") == marker(tenant, principal),
                    f"Row {index}: refusing to change an unrelated workspace with this name.")
            require(str(workspace.get("capacityId", "")).casefold() == capacity,
                    f"Row {index}: existing workspace has a different capacity; no reassignment performed.")
            role = assignments(api, workspace["id"], principal)
        plan.append({"workspaceName": participant["workspaceName"], "principalId": principal,
                     "workspaceId": workspace["id"] if workspace else None,
                     "roleAssignmentId": role["id"] if role else None,
                     "currentRole": role["role"] if role else None})
    return plan


def apply_plan(api, plan, tenant, capacity):
    results = []
    for index, row in enumerate(plan, 1):
        workspace_id = row["workspaceId"]
        if not workspace_id:
            created = api.request("POST", FABRIC + "workspaces", {
                "displayName": row["workspaceName"], "capacityId": capacity,
                "description": marker(tenant, row["principalId"])})
            workspace_id = guid(created["id"])
        # Re-read even on retries: a previous run may have created only the workspace.
        current = api.request("GET", FABRIC + f"workspaces/{workspace_id}")
        require(current.get("description") == marker(tenant, row["principalId"])
                and str(current.get("capacityId", "")).casefold() == capacity,
                f"Row {index}: workspace ownership/capacity verification failed; stopped.")
        role = assignments(api, workspace_id, row["principalId"])
        url = FABRIC + f"workspaces/{workspace_id}/roleAssignments"
        if role and role["role"] != "Admin":
            api.request("PATCH", url + "/" + guid(role["id"]), {"role": "Admin"})
        elif not role:
            api.request("POST", url, {"principal": {"id": row["principalId"], "type": "User"},
                                      "role": "Admin"})
        verified = assignments(api, workspace_id, row["principalId"])
        require(verified and verified["role"] == "Admin",
                f"Row {index}: Admin assignment not verified; inspect workspace access.")
        results.append({**row, "workspaceId": workspace_id, "currentRole": "Admin",
                        "workspaceUrl": f"https://app.fabric.microsoft.com/groups/{workspace_id}"})
        print(f"Verified workspace {index}/{len(plan)}: capacity and participant Admin role.")
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--participants", type=Path, required=True)
    parser.add_argument("--tenant-id", required=True)
    parser.add_argument("--capacity-id", required=True)
    parser.add_argument("--prefix", default="AMC-OMOP")
    parser.add_argument("--check", action="store_true", help="Read-only online preflight.")
    parser.add_argument("--apply", action="store_true", help="Preflight, create, assign, and verify.")
    parser.add_argument("--output", type=Path, help="Local JSON plan/results; may contain personal information.")
    args = parser.parse_args(argv)
    try:
        tenant, capacity = guid(args.tenant_id), guid(args.capacity_id)
        participants = load_participants(args.participants, args.prefix)
        if not args.check and not args.apply:
            result = participants
            print(f"Local plan: {len(result)} participant workspaces, each with participant Admin access. "
                  "No network calls or tenant changes. Use --check or --apply.")
        else:
            api = Api(tenant, apply=args.apply)
            result = preflight(api, participants, tenant, capacity)
            print(f"Preflight passed for {len(result)} participants; "
                  f"{sum(row['workspaceId'] is None for row in result)} new workspaces.")
            if args.apply:
                result = apply_plan(api, result, tenant, capacity)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        return 0
    except (ProvisionError, OSError, ValueError, KeyError) as error:
        message = str(error) if isinstance(error, ProvisionError) else "Invalid input or API response; details suppressed."
        print(f"Stopped: {message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
