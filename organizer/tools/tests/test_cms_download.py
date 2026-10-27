"""Exercise notebook HTTP downloads without Fabric or live data."""

import ast
import csv
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import stage_cms  # noqa: E402


NOTEBOOK = (
    Path(__file__).resolve().parents[3]
    / "fabric_workspace"
    / "03 - Ingest CMS Data to Bronze.Notebook"
    / "notebook-content.py"
)


class CmsDownloadTests(unittest.TestCase):
    def test_metadata_and_csv_requests_negotiate_their_content_types(self):
        self.ingest()

    def test_staged_ingestion_verifies_files_without_http_requests(self):
        self.ingest(mode="staged")

    def test_staged_checksum_failure_prevents_bronze_publication(self):
        with self.assertRaisesRegex(ValueError, "SHA256/size"):
            self.ingest(mode="staged", tamper="csv")

    def test_staged_manifest_tampering_prevents_bronze_publication(self):
        with self.assertRaisesRegex(ValueError, "manifest failed SHA256"):
            self.ingest(mode="staged", tamper="manifest")

    def test_staged_ingestion_still_enforces_release_pin(self):
        with self.assertRaisesRegex(ValueError, "cms_release_pin"):
            self.ingest(mode="staged", release_pin="2026-09-01")

    def ingest(self, mode="direct", tamper=None, release_pin="2026-10-01"):
        source = NOTEBOOK.read_text(encoding="utf-8")
        tree = ast.parse(source)
        contract = {}
        exec(compile(ast.Module(body=[
            node for node in tree.body
            if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id in (
                "CMS_DATASETS", "COMMON_RESULT_COLUMNS", "REQUIRED_COLUMNS",
            ) for target in node.targets)
        ], type_ignores=[]), str(NOTEBOOK), "exec"), contract)
        requests = []

        def payload_for(dataset_id, metadata):
            if metadata:
                return json.dumps({
                    "title": "Synthetic test metadata",
                    "released": "2026-10-01",
                    "distribution": [{
                        "mediaType": "text/csv",
                        "downloadURL": f"https://data.cms.gov/csv/{dataset_id}",
                    }],
                }).encode()
            else:
                key = next(key for key, value in contract["CMS_DATASETS"].items()
                           if value == dataset_id)
                buffer = io.StringIO()
                writer = csv.writer(buffer)
                columns = sorted(contract["REQUIRED_COLUMNS"][key])
                writer.writerow(columns)
                writer.writerow(["test"] * len(columns))
                return buffer.getvalue().encode()

        def respond(request, **kwargs):
            self.assertEqual(mode, "direct", "Staged ingestion must not perform HTTP requests")
            requests.append(request)
            metadata = "/metadata/" in request.full_url
            self.assertEqual(request.get_header("Accept"), "application/json" if metadata else "text/csv")
            self.assertEqual(request.get_header("User-agent"), "Multi-AMC-Hack-Fabric/1.0")
            return io.BytesIO(payload_for(request.full_url.rsplit("/", 1)[-1], metadata))

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "downloads"
            for node in tree.body:
                if isinstance(node, ast.Assign) and any(
                    isinstance(target, ast.Name) and target.id == "LOCAL_ROOT"
                    for target in node.targets
                ):
                    node.value = ast.Call(
                        func=ast.Name(id="Path", ctx=ast.Load()),
                        args=[ast.Constant(value=str(root))],
                        keywords=[],
                    )
            ast.fix_missing_locations(tree)
            fs = Mock()
            fs.exists.return_value = False
            config = SimpleNamespace(
                bronze_lakehouse_name="BronzeLakehouse",
                bronze_cms_root="Files/cms",
                cms_metadata_api="https://example.test/metadata",
                cms_release_pin=release_pin,
                cms_source_mode=mode,
            )
            if mode == "staged":
                staged = Path(temporary) / "staged"
                staged.mkdir()
                for key, dataset_id in contract["CMS_DATASETS"].items():
                    (staged / f"{key}.metadata.json").write_bytes(payload_for(dataset_id, True))
                    (staged / f"{key}.csv").write_bytes(payload_for(dataset_id, False))
                payload, _, config.cms_staged_package = stage_cms.build_package(
                    staged, config.cms_metadata_api,
                )
                (staged / "package.json").write_bytes(payload)
                if tamper == "csv":
                    next(staged.glob("*.csv")).write_bytes(b"corrupted")
                if tamper == "manifest":
                    (staged / "package.json").write_bytes(payload + b" ")

                def copy_staged(source, destination, **kwargs):
                    if source.startswith("abfss:"):
                        shutil.copyfile(staged / source.rsplit("/", 1)[-1],
                                        Path(destination.removeprefix("file:")))

                fs.cp.side_effect = copy_staged
            utilities = SimpleNamespace(
                variableLibrary=SimpleNamespace(getLibrary=lambda name: config),
                lakehouse=SimpleNamespace(get=lambda name: SimpleNamespace(
                    workspaceId="test-workspace", id="test-lakehouse",
                )),
                fs=fs,
            )
            with patch("urllib.request.urlopen", side_effect=respond), \
                    patch("builtins.print"):
                try:
                    exec(compile(tree, str(NOTEBOOK), "exec"), {"notebookutils": utilities})
                except ValueError:
                    fs.mkdirs.assert_not_called()
                    fs.rm.assert_not_called()
                    raise
            self.assertEqual(len(requests), 2 * len(contract["CMS_DATASETS"]) if mode == "direct" else 0)
            with (root / "manifest.csv").open(encoding="utf-8", newline="") as stream:
                manifest = list(csv.DictReader(stream))
            self.assertEqual(len(manifest), len(contract["CMS_DATASETS"]))
            self.assertTrue(all(len(item["sha256"]) == 64 for item in manifest))
            self.assertTrue(all(item["ingestion_mode"] == mode for item in manifest))
            if mode == "direct":
                self.assertEqual(fs.cp.call_count, 2 * len(contract["CMS_DATASETS"]) + 1)


class OneLakePackageTests(unittest.TestCase):
    def test_upload_offsets_flush_and_readback_integrity(self):
        import hashlib
        data = b"x" * (8 * 1024 * 1024) + b"end"
        storage = stage_cms.OneLake("workspace", "lakehouse")
        calls = []

        def request(method, path, body=None):
            calls.append((method, path, len(body) if body is not None else None))
            return io.BytesIO(data if method == "GET" else b"")

        storage.request = request
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "test.csv"
            path.write_bytes(data)
            storage.upload("Files/package/test.csv", path)
            storage.verify("Files/package/test.csv", hashlib.sha256(data).hexdigest(), len(data))
        self.assertEqual(calls, [
            ("PUT", "Files/package/test.csv?resource=file", 0),
            ("PATCH", "Files/package/test.csv?action=append&position=0", 8 * 1024 * 1024),
            ("PATCH", "Files/package/test.csv?action=append&position=8388608", 3),
            ("PATCH", "Files/package/test.csv?action=flush&position=8388611", 0),
            ("GET", "Files/package/test.csv", None),
        ])

    def test_readback_rejects_checksum_mismatch(self):
        storage = stage_cms.OneLake("workspace", "lakehouse")
        storage.request = Mock(return_value=io.BytesIO(b"corrupt"))
        with self.assertRaisesRegex(stage_cms.deploy.DeploymentError, "checksum/size"):
            storage.verify("Files/package/test.csv", "0" * 64, 7)


if __name__ == "__main__":
    unittest.main()
