# Fabric notebook source
# METADATA ********************
# META {"kernel_info":{"name":"synapse_pyspark"}}

# MARKDOWN ********************
# # DICOM teaching sample
# 
# Organizer-only extension. Original synthetic Coherent images live in OneLake; metadata and explicitly nonclinical demonstration associations live in Delta. No Azure Health Data Services, source mutation, header rewriting, or lab changes.

# CELL ********************
import json
from IPython import get_ipython
def imaging_progress(stage, error=None):
    result = {"stage": stage}
    if error is not None:
        result["exception_class"] = type(error).__name__
        import traceback
        result["frames"] = [{"function": frame.name, "line": frame.lineno}
                            for frame in traceback.extract_tb(error.__traceback__)]
    notebookutils.fs.put("Files/imaging/progress.json", json.dumps(result), True)
imaging_progress("installing_dependency")
try:
    get_ipython().run_line_magic("pip", "install pydicom==3.0.1")
except Exception as error:
    imaging_progress("dependency_failed", error)
    raise RuntimeError("Imaging dependency installation failed") from None


# MARKDOWN ********************
# ## Reviewed execution parameters
# 
# Why: deployment resolves the source and destination IDs and passes them explicitly. Demonstration linkage must be enabled deliberately; it is not a clinical match. Alternatively, retain images unlinked until an authentic same-population source is available.

# CELL ********************
# METADATA ********************
# META {"tags":["parameters"]}
runtime_config_json = ""
allow_demo_associations = False


# MARKDOWN ********************
# ## Sample validation and metadata allowlist
# 
# Why: retain original bytes but expose only technical imaging fields. Checksums, bounded pixel decoding, and UID-family validation reject corrupt or conflicting files. Do not display raw DICOM headers or patient rows.

# CELL ********************
imaging_progress("loading_sample_helpers")
"""Bounded public synthetic DICOM sampling and allowlisted metadata extraction."""

import hashlib
import json
from pathlib import Path
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

SOURCE = "https://synthea-open-data.s3.amazonaws.com/"
PREFIX = "coherent/unzipped/dicom/"
DATASET = "synthea-coherent"
LICENSE = "CC-BY-4.0"
ATTRIBUTION = (
    "MITRE Synthea Coherent Data Set; Walonoski et al., Electronics 2022, 11(8),1199; "
    "https://doi.org/10.3390/electronics11081199"
)


def checksum(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def catalog():
    namespace = {"s": "http://s3.amazonaws.com/doc/2006-03-01/"}
    rows, token, seen = [], None, set()
    for _ in range(100):
        query = {"list-type": "2", "prefix": PREFIX, "max-keys": "1000"}
        if token:
            query["continuation-token"] = token
        with urllib.request.urlopen(SOURCE + "?" + urllib.parse.urlencode(query), timeout=60) as response:
            root = ET.fromstring(response.read(4 * 1024 * 1024))
        for node in root.findall("s:Contents", namespace):
            key = node.find("s:Key", namespace).text
            size = int(node.find("s:Size", namespace).text)
            if key.startswith(PREFIX) and key.endswith(".dcm") and size > 0:
                rows.append({"key": key, "bytes": size,
                             "etag": node.find("s:ETag", namespace).text.strip('"')})
        if root.find("s:IsTruncated", namespace).text != "true":
            return sorted(rows, key=lambda row: row["key"])
        token = root.find("s:NextContinuationToken", namespace).text
        if token in seen:
            raise ValueError("Repeated source continuation token")
        seen.add(token)
    raise ValueError("Source listing exceeded bound")


def sample(directory, count=3, max_bytes=128 * 1024 * 1024):
    """Keep the original selection pinned locally; never emit object names or headers."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    manifest_path = directory / "package.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if len(manifest["objects"]) != count:
            raise ValueError("Sample count changed; use a different local staging directory")
        for entry in manifest["objects"]:
            path = directory / entry["file"]
            if path.stat().st_size != entry["bytes"] or checksum(path) != entry["sha256"]:
                raise ValueError("Pinned sample changed or incomplete")
        if sum(entry["bytes"] for entry in manifest["objects"]) > max_bytes:
            raise ValueError("Pinned sample exceeds byte limit")
        return manifest
    available = catalog()
    selected, total = [], 0
    for entry in available:
        if total + entry["bytes"] <= max_bytes:
            selected.append(entry)
            total += entry["bytes"]
        if len(selected) == count:
            break
    if len(selected) != count:
        raise ValueError("Not enough source objects within configured byte limit")
    objects = []
    for entry in selected:
        target = directory / (fingerprint(entry["key"]) + ".dcm")
        request = urllib.request.Request(
            SOURCE + urllib.parse.quote(entry["key"], safe="/"),
            headers={"If-Match": '"' + entry["etag"] + '"'})
        partial = target.with_suffix(".partial")
        try:
            with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as stream:
                size = 0
                while block := response.read(1024 * 1024):
                    size += len(block)
                    if size > entry["bytes"]:
                        raise ValueError("Source object exceeded advertised byte size")
                    stream.write(block)
            if size != entry["bytes"]:
                raise ValueError("Incomplete source download")
            partial.replace(target)
        finally:
            partial.unlink(missing_ok=True)
        objects.append({**entry, "file": target.name, "sha256": checksum(target)})
    manifest = {"version": 1, "dataset": DATASET, "license": LICENSE,
                "attribution": ATTRIBUTION, "objects": objects}
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def metadata(path, entry):
    """Return no names, birth dates, accession numbers, free text, or private tags."""
    import pydicom
    from pydicom.uid import UID

    ds = pydicom.dcmread(path)
    fields = {
        "study_uid": "StudyInstanceUID", "series_uid": "SeriesInstanceUID",
        "instance_uid": "SOPInstanceUID", "sop_class_uid": "SOPClassUID",
    }
    values = {name: str(getattr(ds, tag, "")) for name, tag in fields.items()}
    if not all(value and UID(value).is_valid for value in values.values()):
        raise ValueError("Invalid required DICOM UID")
    if str(ds.file_meta.MediaStorageSOPInstanceUID) != values["instance_uid"]:
        raise ValueError("File meta and dataset instance UIDs disagree")
    if str(ds.file_meta.MediaStorageSOPClassUID) != values["sop_class_uid"]:
        raise ValueError("File meta and dataset SOP classes disagree")
    rows, columns = int(ds.Rows), int(ds.Columns)
    frames = int(getattr(ds, "NumberOfFrames", 1))
    samples = int(getattr(ds, "SamplesPerPixel", 1))
    bits = int(ds.BitsAllocated)
    if min(rows, columns, frames, samples, bits) <= 0 or rows * columns * frames * samples * ((bits + 7) // 8) > 256 * 1024 * 1024:
        raise ValueError("Pixel decode memory bound exceeded")
    pixels = ds.pixel_array
    if pixels.size != rows * columns * frames * samples:
        raise ValueError("Decoded pixels do not match declared dimensions")
    modality = str(getattr(ds, "Modality", ""))
    if not re.fullmatch(r"[A-Z0-9_]{1,16}", modality):
        raise ValueError("Invalid modality")
    return {
        **values, "modality": modality, "rows": rows, "columns": columns, "frames": frames,
        "transfer_syntax_uid": str(ds.file_meta.TransferSyntaxUID),
        "sha256": entry["sha256"], "bytes": entry["bytes"], "file": entry["file"],
        "source_patient_hash": fingerprint([DATASET, str(getattr(ds, "PatientID", ""))]),
        "dataset": DATASET, "license": LICENSE, "decoded": True,
    }


def validate_instances(rows):
    """Reject every member of an inconsistent UID family, not just the later copy."""
    conflicts = set()
    for key, payload in [
        ("instance_uid", ("sha256",)),
        ("series_uid", ("study_uid", "modality", "source_patient_hash")),
        ("study_uid", ("source_patient_hash",)),
    ]:
        grouped = {}
        for row in rows:
            grouped.setdefault(row[key], set()).add(tuple(row[name] for name in payload))
        conflicts.update(row["sha256"] for row in rows if len(grouped[row[key]]) > 1)
    unique, rejected = {}, []
    for row in rows:
        if row["sha256"] in conflicts:
            rejected.append({"sha256": row["sha256"], "reason": "conflicting_uid_family"})
        else:
            unique[row["instance_uid"]] = row
    return list(unique.values()), rejected


# MARKDOWN ********************
# ## Snapshot publication and stable associations
# 
# Why: pin source Delta versions, preserve prior teaching associations, and publish the snapshot pointer last. Consumers join each table to `imaging.sync_state.snapshot_id`; historical or incomplete snapshots must not be mixed. Original image dates, modality, and headers are not asserted to match target encounters.

# CELL ********************
imaging_progress("loading_sync_helpers")
"""Embedded organizer-only Fabric notebook implementation; no clinical-row output."""

import json
from contextlib import contextmanager
from pathlib import Path
import tempfile


INSTANCE_SCHEMA = (
    "study_uid string,series_uid string,instance_uid string,sop_class_uid string,"
    "modality string,rows long,columns long,frames long,transfer_syntax_uid string,"
    "sha256 string,bytes long,file string,source_patient_hash string,dataset string,"
    "license string,decoded boolean,object_uri string,snapshot_id string"
)
LINK_SCHEMA = (
    "study_uid string,synthea_imaging_id string,synthea_patient_id string,"
    "synthea_encounter_id string,person_id long,visit_occurrence_id long,"
    "association_kind string,clinical_match boolean,snapshot_id string"
)


@contextmanager
def synchronization_lock(utils, url):
    import requests

    headers = {
        "Authorization": "Bearer " + utils.credentials.getToken("storage"),
        "x-ms-version": "2021-06-08",
    }
    response = requests.put(url + "?resource=file", headers={**headers, "If-None-Match": "*"},
                            data=b"", timeout=60, allow_redirects=False)
    if response.status_code != 201:
        response.close()
        raise ValueError("Imaging synchronization lock unavailable; inspect active runs or stale lock")
    response.close()
    try:
        yield
    finally:
        response = requests.delete(url, headers=headers, timeout=60, allow_redirects=False)
        if response.status_code != 200:
            response.close()
            raise ValueError("Imaging synchronization lock cleanup failed; review before rerun")
        response.close()


def demonstration_links(studies, candidates, previous):
    """Preserve prior associations; allocate new studies without inferring clinical equivalence."""
    by_id = {row["synthea_imaging_id"]: row for row in candidates}
    old = {row["study_uid"]: row for row in previous}
    result, used = [], set()
    for study in sorted(studies):
        if study not in old:
            continue
        prior = old[study]
        candidate = by_id.get(prior["synthea_imaging_id"])
        if candidate is None or any(prior[key] != candidate[key] for key in [
            "synthea_patient_id", "synthea_encounter_id", "person_id", "visit_occurrence_id",
        ]):
            raise ValueError("Existing demonstration association no longer resolves; explicit review required")
        used.add(candidate["synthea_imaging_id"])
        result.append({"study_uid": study, **candidate, "association_kind": "demonstration_association",
                       "clinical_match": False})
    for study in sorted(set(studies) - set(old)):
        available = [row for key, row in sorted(by_id.items()) if key not in used]
        if not available:
            raise ValueError("Insufficient existing imaging studies for demonstration associations")
        candidate = available[0]
        used.add(candidate["synthea_imaging_id"])
        result.append({"study_uid": study, **candidate, "association_kind": "demonstration_association",
                       "clinical_match": False})
    return result


def synchronize(spark, utils, config):
    from delta.tables import DeltaTable
    from pyspark.sql import functions as F

    root = config["destination_root"]
    table_root = root + "/Tables/imaging/"
    package_root = root + "/Files/imaging/packages/" + config["package_id"]
    package = json.loads(utils.fs.head(package_root + "/package.json", 1024 * 1024))
    if fingerprint(package) != config["package_id"] or package["dataset"] != "synthea-coherent":
        raise ValueError("Staged package fingerprint or source mismatch")
    if len(package["objects"]) > 10 or sum(row["bytes"] for row in package["objects"]) > 128 * 1024 * 1024:
        raise ValueError("Sample exceeds approved file/byte limits")
    if utils.runtime.context["defaultLakehouseId"] != config["destination_id"]:
        raise ValueError("Notebook must be bound to the imaging destination")
    spark.sql("CREATE SCHEMA IF NOT EXISTS imaging")

    def read_version(path):
        version = int(DeltaTable.forPath(spark, path).history(1).first()["version"])
        frame = spark.read.format("delta").option("versionAsOf", version).load(path)
        return frame, version

    paths = {
        "imaging": config["silver_root"] + "/Tables/synthea/imaging_studies",
        "person": config["omop_root"] + "/Tables/workshop/person_crosswalk",
        "visit": config["omop_root"] + "/Tables/workshop/visit_crosswalk",
        "visits": config["omop_root"] + "/Tables/cdm/visit_occurrence",
        "publication": config["omop_root"] + "/Tables/ops/publication_state",
    }
    inputs, versions = {}, {}
    for name, path in paths.items():
        inputs[name], versions[name] = read_version(path)
    if inputs["publication"].orderBy(F.desc("sequence")).first()["state"] != "COMPLETE":
        raise ValueError("OMOP source is not published COMPLETE")
    snapshot_id = fingerprint({
        "package": config["package_id"], "versions": versions, "paths": paths,
        "code": config["code_revision"],
    })
    state_path = table_root + "sync_state"
    previous, current = [], None
    if DeltaTable.isDeltaTable(spark, state_path):
        current = spark.read.format("delta").load(state_path).first()
        if current["snapshot_id"] == snapshot_id:
            summary = json.loads(current["summary"])
            summary["unchanged"] = True
            utils.fs.put(root + "/Files/imaging/summary.json", json.dumps(summary), True)
            print(json.dumps(summary))
            return summary
        previous = [
            row.asDict() for row in spark.read.format("delta").load(table_root + "linkage")
            .filter(F.col("snapshot_id") == current["snapshot_id"]).collect()
        ]

    accepted, quarantined = [], []
    with tempfile.TemporaryDirectory(prefix="dicom-") as directory:
        for entry in package["objects"]:
            if not __import__("re").fullmatch(r"[a-f0-9]{64}\.dcm", entry["file"]):
                raise ValueError("Invalid staged filename")
            source = package_root + "/" + entry["file"]
            local = Path(directory) / entry["file"]
            utils.fs.cp(source, local.as_uri())
            if local.stat().st_size != entry["bytes"] or checksum(local) != entry["sha256"]:
                raise ValueError("Staged DICOM checksum mismatch")
            try:
                row = metadata(local, entry)
                accepted.append({**row, "object_uri": source})
            except Exception:
                quarantined.append({"sha256": entry["sha256"], "reason": "invalid_or_unsupported_dicom"})
            finally:
                local.unlink(missing_ok=True)
    accepted, conflicts = validate_instances(accepted)
    quarantined.extend(conflicts)
    if not accepted:
        raise ValueError("No valid decodable sample instances; publication unchanged")

    raw = inputs["imaging"]
    if not {"id", "patient", "encounter"} <= set(raw.columns):
        raise ValueError("Existing imaging metadata does not satisfy source contract")
    image = raw.select(
        F.col("id").cast("string").alias("synthea_imaging_id"),
        F.col("patient").cast("string").alias("synthea_patient_id"),
        F.col("encounter").cast("string").alias("synthea_encounter_id"),
    ).dropDuplicates()
    if image.groupBy("synthea_imaging_id").count().filter("count > 1").limit(1).count():
        raise ValueError("Conflicting existing imaging-study patient/encounter identifiers")
    for name, key in [("person", "synthea_patient_id"), ("visit", "synthea_encounter_id"),
                      ("visits", "visit_occurrence_id")]:
        if inputs[name].groupBy(key).count().filter("count > 1").limit(1).count():
            raise ValueError("Source crosswalk is not unique")
    candidates = (
        image.join(inputs["person"], "synthea_patient_id")
        .join(inputs["visit"], "synthea_encounter_id")
        .join(inputs["visits"].select("visit_occurrence_id", F.col("person_id").alias("visit_person_id")),
              "visit_occurrence_id")
        .filter(F.col("person_id") == F.col("visit_person_id"))
        .select(
            "synthea_imaging_id", "synthea_patient_id", "synthea_encounter_id",
            "person_id", "visit_occurrence_id",
        )
    )
    studies = {row["study_uid"] for row in accepted}
    # Keep previously allocated targets plus enough stable candidates for new studies.
    selected = candidates.orderBy("synthea_imaging_id").limit(len(studies))
    if previous:
        selected = selected.unionByName(candidates.filter(F.col("synthea_imaging_id").isin(
            [row["synthea_imaging_id"] for row in previous]))).dropDuplicates()
    links = demonstration_links(studies, [row.asDict() for row in selected.collect()], previous)
    instances = spark.createDataFrame(
        [{**row, "snapshot_id": snapshot_id} for row in accepted], INSTANCE_SCHEMA)
    linkage = spark.createDataFrame(
        [{**row, "snapshot_id": snapshot_id} for row in links], LINK_SCHEMA)
    series = instances.groupBy("snapshot_id", "study_uid", "series_uid", "modality").agg(
        F.countDistinct("instance_uid").alias("sample_instances"),
        F.sum("frames").alias("sample_frames"))
    study = instances.groupBy("snapshot_id", "study_uid").agg(
        F.countDistinct("series_uid").alias("sample_series"),
        F.countDistinct("instance_uid").alias("sample_instances"),
        F.sum("frames").alias("sample_frames"))
    quarantine = spark.createDataFrame(
        [{**row, "snapshot_id": snapshot_id} for row in quarantined],
        "sha256 string,reason string,snapshot_id string")
    summary = {
        "sample_files": len(package["objects"]), "accepted_instances": len(accepted),
        "sample_studies": len(studies), "demonstration_links": len(links),
        "verified_clinical_links": 0, "quarantined_files": len(quarantined),
        "source_bytes": sum(row["bytes"] for row in package["objects"]), "unchanged": False,
    }

    def merge(name, frame, keys):
        path = table_root + name
        if DeltaTable.isDeltaTable(spark, path):
            condition = " AND ".join(f"t.{key} = s.{key}" for key in keys)
            (DeltaTable.forPath(spark, path).alias("t").merge(frame.alias("s"), condition)
             .whenNotMatchedInsertAll().execute())
        else:
            frame.write.format("delta").mode("errorifexists").save(path)

    for name, frame, keys in [
        ("instance", instances, ["snapshot_id", "instance_uid"]),
        ("series", series, ["snapshot_id", "series_uid"]),
        ("study", study, ["snapshot_id", "study_uid"]),
        ("linkage", linkage, ["snapshot_id", "study_uid"]),
        ("quarantine", quarantine, ["snapshot_id", "sha256"]),
    ]:
        merge(name, frame, keys)
        if spark.read.format("delta").load(table_root + name).filter(
            F.col("snapshot_id") == snapshot_id).count() != frame.count():
            raise ValueError("Snapshot readback count mismatch; publication unchanged")
    for name, path in paths.items():
        if int(DeltaTable.forPath(spark, path).history(1).first()["version"]) != versions[name]:
            raise ValueError("Source changed during synchronization; publication unchanged")
    state = spark.createDataFrame(
        [(snapshot_id, config["package_id"], json.dumps(versions, sort_keys=True), json.dumps(summary))],
        "snapshot_id string,package_id string,source_versions string,summary string")
    state.write.format("delta").mode("overwrite").save(state_path)
    if spark.read.format("delta").load(state_path).first()["snapshot_id"] != snapshot_id:
        raise ValueError("Publication readback failed")
    utils.fs.put(root + "/Files/imaging/summary.json", json.dumps(summary), True)
    print(json.dumps(summary))
    return summary


# MARKDOWN ********************
# ## Synchronize and verify
# 
# Only the imaging destination is writable. Existing imaging metadata and published OMOP crosswalks are read-only. Source changes during the run block publication. Run one synchronization at a time; successful reruns skip unchanged snapshots.

# CELL ********************
imaging_progress("checking_parameters")
try:
    if not allow_demo_associations or not runtime_config_json:
        raise ValueError("Reviewed configuration and explicit demonstration-link approval required")
    config = json.loads(runtime_config_json)
    imaging_progress("synchronizing")
    with synchronization_lock(notebookutils, config["lock_url"]):
        synchronize(spark, notebookutils, config)
    imaging_progress("completed")
except Exception as error:
    imaging_progress("synchronization_failed", error)
    raise RuntimeError("Imaging synchronization stopped; inspect privately in Fabric. No clinical data returned.") from None

