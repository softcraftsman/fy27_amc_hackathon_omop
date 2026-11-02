"""Offline provisioning tests; no tenant writes or directory lookups."""
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error

TOOLS = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "participant_workspaces", TOOLS / "provision_participant_workspaces.py")
provision = importlib.util.module_from_spec(spec)
spec.loader.exec_module(provision)

TENANT = "10000000-0000-0000-0000-000000000001"
CAPACITY = "20000000-0000-0000-0000-000000000001"
USER = "30000000-0000-0000-0000-000000000001"
WORKSPACE = "40000000-0000-0000-0000-000000000001"
ROLE = "50000000-0000-0000-0000-000000000001"


class FakeApi:
    def __init__(self):
        self.workspaces = []
        self.roles = []
        self.users = [{"id": USER}]
        self.writes = []
        self.capacity = CAPACITY

    def pages(self, url):
        if url.endswith("/capacities"):
            return [{"id": self.capacity, "state": "Active"}]
        if url.endswith("/workspaces"):
            return self.workspaces.copy()
        if url.startswith(provision.GRAPH):
            return self.users
        if url.endswith("/roleAssignments"):
            return self.roles.copy()
        raise AssertionError(url)

    def request(self, method, url, body=None):
        if method == "GET":
            return self.workspaces[0].copy()
        self.writes.append((method, url, body))
        if url.endswith("/workspaces"):
            workspace = {**body, "id": WORKSPACE}
            self.workspaces.append(workspace)
            return workspace
        if method == "PATCH":
            self.roles[0]["role"] = body["role"]
            return self.roles[0]
        role = {**body, "id": ROLE}
        self.roles.append(role)
        return role


class ProvisionTests(unittest.TestCase):
    def participants(self, **overrides):
        return [{"workspaceName": "AMC-OMOP - Learner", "email": "learner@example.org",
                 "objectId": None, **overrides}]

    def test_create_verify_and_rerun_without_writes(self):
        api = FakeApi()
        plan = provision.preflight(api, self.participants(), TENANT, CAPACITY)
        self.assertEqual(api.writes, [])
        with patch("sys.stdout", new=io.StringIO()):
            results = provision.apply_plan(api, plan, TENANT, CAPACITY)
        self.assertEqual(results[0]["currentRole"], "Admin")
        self.assertEqual(results[0]["workspaceUrl"], f"https://app.fabric.microsoft.com/groups/{WORKSPACE}")
        self.assertEqual(api.writes[0][2]["capacityId"], CAPACITY)
        self.assertEqual(api.writes[1][2], {"principal": {"id": USER, "type": "User"}, "role": "Admin"})
        api.writes.clear()
        plan = provision.preflight(api, self.participants(), TENANT, CAPACITY)
        with patch("sys.stdout", new=io.StringIO()):
            provision.apply_plan(api, plan, TENANT, CAPACITY)
        self.assertEqual(api.writes, [])

    def managed_workspace(self, api):
        api.workspaces = [{"id": WORKSPACE, "displayName": "AMC-OMOP - Learner",
                           "capacityId": CAPACITY, "description": provision.marker(TENANT, USER)}]

    def test_partial_run_recovers_and_lower_role_is_promoted(self):
        for existing_role in (None, "Viewer"):
            with self.subTest(role=existing_role):
                api = FakeApi()
                self.managed_workspace(api)
                if existing_role:
                    api.roles = [{"id": ROLE, "principal": {"id": USER, "type": "User"},
                                  "role": existing_role}]
                plan = provision.preflight(api, self.participants(), TENANT, CAPACITY)
                with patch("sys.stdout", new=io.StringIO()):
                    provision.apply_plan(api, plan, TENANT, CAPACITY)
                self.assertEqual(len(api.writes), 1)
                self.assertEqual(api.writes[0][0], "PATCH" if existing_role else "POST")

    def test_missing_ambiguous_or_duplicate_identity_blocks_before_writes(self):
        for users in ([], [{"id": USER}, {"id": USER}]):
            api = FakeApi()
            api.users = users
            with self.assertRaisesRegex(provision.ProvisionError, "resolve uniquely"):
                provision.preflight(api, self.participants(), TENANT, CAPACITY)
            self.assertEqual(api.writes, [])
        api = FakeApi()
        with self.assertRaisesRegex(provision.ProvisionError, "same user"):
            provision.preflight(api, self.participants() * 2, TENANT, CAPACITY)
        self.assertEqual(api.writes, [])

    def test_explicit_object_id_skips_graph(self):
        api = FakeApi()
        api.users = []
        plan = provision.preflight(api, self.participants(objectId=USER), TENANT, CAPACITY)
        self.assertEqual(plan[0]["principalId"], USER)

    def test_unrelated_duplicate_or_wrong_capacity_workspace_is_never_modified(self):
        for problem in ("description", "duplicate", "capacity"):
            api = FakeApi()
            self.managed_workspace(api)
            if problem == "description":
                api.workspaces[0]["description"] = "Not managed by this script"
            elif problem == "duplicate":
                api.workspaces *= 2
            else:
                api.workspaces[0]["capacityId"] = TENANT
            with self.assertRaises(provision.ProvisionError):
                provision.preflight(api, self.participants(), TENANT, CAPACITY)
            self.assertEqual(api.writes, [])

    def test_admin_readback_required(self):
        api = FakeApi()
        plan = provision.preflight(api, self.participants(), TENANT, CAPACITY)
        original = api.request

        def drop_assignment(method, url, body=None):
            if method == "POST" and url.endswith("/roleAssignments"):
                return {}
            return original(method, url, body)

        api.request = drop_assignment
        with self.assertRaisesRegex(provision.ProvisionError, "not verified"):
            provision.apply_plan(api, plan, TENANT, CAPACITY)

    def test_local_default_never_constructs_network_client(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "participants.json"
            path.write_text(json.dumps([{"displayName": "Learner", "email": "learner@example.org"}]))
            with patch.object(provision, "Api", side_effect=AssertionError("network")), \
                    patch("sys.stdout", new=io.StringIO()):
                self.assertEqual(provision.main([
                    "--participants", str(path), "--tenant-id", TENANT, "--capacity-id", CAPACITY]), 0)
            path.write_text(json.dumps([
                {"displayName": "Learner", "email": "learner@example.org"},
                {"displayName": "learner", "email": "other@example.org"}]))
            with self.assertRaisesRegex(provision.ProvisionError, "Duplicate"):
                provision.load_participants(path, "AMC-OMOP")


class Response:
    status = 200

    def __init__(self, value):
        self.value = value

    def read(self):
        return json.dumps(self.value).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass


class TransportTests(unittest.TestCase):
    def client(self):
        api = provision.Api(TENANT, apply=True)
        api.tokens = {"api.fabric.microsoft.com": ("fake", provision.time.monotonic())}
        return api

    def test_pagination_and_telemetry(self):
        api = self.client()
        calls = []
        replies = [Response({"value": [1], "continuationToken": "a+b"}),
                   Response({"value": [2]})]

        def open_request(request, **kwargs):
            calls.append(request)
            return replies.pop(0)

        api.open = open_request
        self.assertEqual(api.pages(provision.FABRIC + "workspaces"), [1, 2])
        self.assertIn("continuationToken=a%2Bb", calls[1].full_url)
        self.assertTrue(all(call.get_header("X-ms-fabric-skill") == provision.SKILL for call in calls))
        with self.assertRaises(provision.ProvisionError):
            api.request("GET", "https://example.org/v1/workspaces")

    def test_write_failures_not_retried_and_no_writes_without_apply(self):
        api = self.client()
        calls = []

        def failing(request, **kwargs):
            calls.append(request)
            raise urllib.error.HTTPError(request.full_url, 503, "failed", {}, None)

        api.open = failing
        with self.assertRaisesRegex(provision.ProvisionError, "No write was retried"):
            api.request("POST", provision.FABRIC + "workspaces", {})
        self.assertEqual(len(calls), 1)
        api.apply = False
        with self.assertRaisesRegex(provision.ProvisionError, "Writes require"):
            api.request("POST", provision.FABRIC + "workspaces", {})
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
