"""Embedded organizer-only Fabric notebook implementation; no clinical-row output."""
from __future__ import annotations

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
    from dicom_sample import checksum, fingerprint, metadata, validate_instances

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
