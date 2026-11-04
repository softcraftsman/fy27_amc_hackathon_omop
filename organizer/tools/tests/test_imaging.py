"""Local imaging tests using generated DICOM fixtures; never emit clinical rows."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import dicom_sample
import imaging_setup
import imaging_spark


class ImagingTests(unittest.TestCase):
    def test_recent_jobs_accept_utc_timestamps_without_timezone_suffix(self):
        for timestamp in ["2020-01-01T00:00:00", "2020-01-01T00:00:00Z"]:
            api = Mock()
            api.pages.return_value = [{"id": "old", "status": "Failed", "startTimeUtc": timestamp}]
            api.request.return_value = (202, {}, {"id": "new"})
            api.get.return_value = {"status": "Completed"}
            with tempfile.TemporaryDirectory() as directory:
                imaging_setup.run_job(api, "workspace", {"id": "notebook"},
                                      {"destination_id": "destination"}, Path(directory) / "job.json")
            api.request.assert_called_once()

    def test_managed_lakehouse_allows_only_its_generated_sql_endpoint(self):
        api = Mock()
        api.get.return_value = {"properties": {"sqlEndpointProperties": {"id": "endpoint"}}}
        lakehouse = {"id": "lakehouse", "displayName": imaging_setup.LAKEHOUSE,
                     "type": "Lakehouse", "description": imaging_setup.OWNER}
        endpoint = {"id": "endpoint", "displayName": imaging_setup.LAKEHOUSE,
                    "type": "SQLEndpoint", "description": ""}
        imaging_setup.check_ownership(api, "workspace", [lakehouse, endpoint],
                                      imaging_setup.LAKEHOUSE, "Lakehouse")
        endpoint["id"] = "unrelated"
        with self.assertRaises(imaging_setup.deploy.DeploymentError):
            imaging_setup.check_ownership(api, "workspace", [lakehouse, endpoint],
                                          imaging_setup.LAKEHOUSE, "Lakehouse")

    def candidate(self, key="target", person=1, visit=2):
        return {"synthea_imaging_id": key, "synthea_patient_id": "synthetic-person",
                "synthea_encounter_id": "synthetic-encounter", "person_id": person,
                "visit_occurrence_id": visit}

    def test_links_stable_and_never_clinical(self):
        candidates = [self.candidate("a"), self.candidate("b", 3, 4)]
        first = imaging_spark.demonstration_links(["study-b"], candidates, [])
        second = imaging_spark.demonstration_links(["study-a", "study-b"], candidates, first)
        preserved = next(row for row in second if row["study_uid"] == "study-b")
        self.assertEqual(preserved, first[0])
        self.assertTrue(all(not row["clinical_match"] for row in second))
        self.assertTrue(all(row["association_kind"] == "demonstration_association" for row in second))
        self.assertEqual(len({row["synthea_imaging_id"] for row in second}), 2)

    def test_link_drift_or_insufficient_candidates_stops(self):
        previous = imaging_spark.demonstration_links(["study"], [self.candidate()], [])
        with self.assertRaisesRegex(ValueError, "no longer resolves"):
            imaging_spark.demonstration_links(["study"], [self.candidate(person=99)], previous)
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            imaging_spark.demonstration_links(["study"], [], [])

    def test_all_conflicting_uid_family_members_are_quarantined(self):
        def row(instance, digest, patient="p"):
            return {"study_uid": "study", "series_uid": "series", "instance_uid": instance,
                    "modality": "OT", "sha256": digest, "source_patient_hash": patient}
        for rows in [
            [row("instance", "a"), row("instance", "b")],
            [row("a", "a", "p"), row("b", "b", "other")],
        ]:
            accepted, quarantined = dicom_sample.validate_instances(rows)
            self.assertEqual(accepted, [])
            self.assertEqual(len(quarantined), 2)
        accepted, quarantined = dicom_sample.validate_instances([row("a", "a"), row("a", "a")])
        self.assertEqual(len(accepted), 1)
        self.assertEqual(quarantined, [])

    def test_metadata_allowlist_and_pixel_validation(self):
        import numpy as np
        import pydicom
        from pydicom.dataset import FileDataset, FileMetaDataset
        from pydicom.uid import ExplicitVRLittleEndian, SecondaryCaptureImageStorage, generate_uid
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.dcm"
            meta = FileMetaDataset()
            meta.TransferSyntaxUID = ExplicitVRLittleEndian
            meta.MediaStorageSOPClassUID = SecondaryCaptureImageStorage
            meta.MediaStorageSOPInstanceUID = generate_uid()
            ds = FileDataset(str(path), {}, file_meta=meta, preamble=b"\0" * 128)
            ds.SOPClassUID = meta.MediaStorageSOPClassUID
            ds.SOPInstanceUID = meta.MediaStorageSOPInstanceUID
            ds.StudyInstanceUID = generate_uid()
            ds.SeriesInstanceUID = generate_uid()
            ds.Modality = "OT"
            ds.PatientID = "fixture-only"
            ds.PatientName = "Never^Expose"
            ds.Rows, ds.Columns = 2, 2
            ds.SamplesPerPixel = 1
            ds.PhotometricInterpretation = "MONOCHROME2"
            ds.BitsAllocated = ds.BitsStored = 16
            ds.HighBit, ds.PixelRepresentation = 15, 0
            ds.PixelData = np.zeros((2, 2), dtype=np.uint16).tobytes()
            ds.save_as(path, enforce_file_format=True)
            entry = {"file": "sample.dcm", "sha256": dicom_sample.checksum(path),
                     "bytes": path.stat().st_size}
            result = dicom_sample.metadata(path, entry)
            self.assertTrue(result["decoded"])
            self.assertNotIn("PatientName", result)
            self.assertNotIn("fixture-only", json.dumps(result))
            ds.file_meta.MediaStorageSOPInstanceUID = generate_uid()
            with patch.object(pydicom, "dcmread", return_value=ds):
                with self.assertRaisesRegex(ValueError, "disagree"):
                    dicom_sample.metadata(path, entry)

    def test_pinned_sample_is_verified_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            image = path / "sample.dcm"
            image.write_bytes(b"fixture")
            package = {"objects": [{"file": image.name, "bytes": image.stat().st_size,
                                    "sha256": dicom_sample.checksum(image)}]}
            (path / "package.json").write_text(json.dumps(package), encoding="utf-8")
            with patch.object(dicom_sample, "catalog", side_effect=AssertionError("network")):
                self.assertEqual(dicom_sample.sample(path, 1), package)
                image.write_bytes(b"changed")
                with self.assertRaisesRegex(ValueError, "changed"):
                    dicom_sample.sample(path, 1)

    def test_notebook_binding_parameters_and_markdown(self):
        source = imaging_setup.notebook_source()
        document = imaging_setup.deploy.notebook_document(
            source, "workspace", {imaging_setup.LAKEHOUSE: "destination"}, imaging_setup.LAKEHOUSE)
        self.assertEqual(document["metadata"]["dependencies"]["lakehouse"]["default_lakehouse"], "destination")
        self.assertGreaterEqual(sum(c["cell_type"] == "markdown" for c in document["cells"]), 5)
        for cell in document["cells"]:
            self.assertTrue(all(line.endswith("\n") for line in cell["source"]))
            if cell["cell_type"] == "code":
                self.assertEqual(cell["outputs"], [])
                self.assertIsNone(cell["execution_count"])
                text = "".join(cell["source"])
                if not text.startswith("%pip"):
                    compile(text, "<cell>", "exec")
        parameter_cells = [cell for cell in document["cells"] if "parameters" in cell["metadata"].get("tags", [])]
        self.assertEqual(len(parameter_cells), 1)
        self.assertIn("allow_demo_associations = False", "".join(parameter_cells[0]["source"]))


if __name__ == "__main__":
    unittest.main()
