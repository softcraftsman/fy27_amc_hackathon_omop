# Fabric notebook source

# METADATA ********************
# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   }
# META }

# MARKDOWN ********************
# # One patient, one journey, one teaching image
#
# **Question:** What care is recorded for one synthetic patient, and how can we
# access an associated teaching image?
#
# This is the finished example for **00 - Patient Journey Copilot Guide**.
# Run the cells in order in your assigned Fabric workspace. No default lakehouse
# is needed: all source reads use discovered, fully qualified OneLake paths.
# Nothing is written to shared lakehouses, and no new lakehouse is created.
#
# The output is a patient summary, a timeline capped at 100 dated OMOP rows,
# and one DICOM frame. Patient dates, event labels, and image pixels remain
# inside Fabric. Do not copy outputs, raw logs, or screenshots into GitHub
# Copilot or commit exported notebook outputs.
#
# **Evidence boundary:** OMOP is synthetic recorded care, not complete history.
# The image is from a different synthetic population. Its association is for
# teaching, not a clinical match. CMS and the fictional FIT fixture are not used.
#
# <div style="background-color:#eaf5e9;border-left:4px solid #78a970;padding:12px;">
# <strong>Microsoft Learn:</strong>
# <a href="https://learn.microsoft.com/fabric/data-engineering/how-to-use-notebook">Fabric notebooks</a>
# combine explanation, executable code, and visual output. This example uses
# direct source reads rather than copying the shared data.
# </div>

# MARKDOWN ********************
# ## 1. Install the one additional library
#
# The existing runtime supplies Spark, Delta, NumPy, Pandas, and Matplotlib.
# Only pydicom is added for this prototype. Install before defining variables:
# a Python restart must not discard a partially selected patient.
# An attached Environment is an alternative for repeated workshop delivery.
#
# <div style="background-color:#eaf5e9;border-left:4px solid #78a970;padding:12px;">
# <strong>Microsoft Learn:</strong>
# <a href="https://learn.microsoft.com/fabric/data-engineering/library-management">Library management</a>
# explains session-scoped installation versus reusable Environments.
# </div>

# CELL ********************
from IPython import get_ipython

notebookutils_log = spark._jvm.org.apache.log4j.LogManager.getLogger("PatientJourney")
notebookutils_log.warn('PATIENT_JOURNEY_SAFE {"stage":"dependency_install","status":"START"}')
try:
    get_ipython().run_line_magic("pip", "install pydicom==3.0.1")
except Exception as error:
    import json
    notebookutils_log.warn("PATIENT_JOURNEY_SAFE " + json.dumps({
        "stage": "dependency_install", "status": "FAIL", "exception_class": type(error).__name__,
    }))
    raise RuntimeError("Patient journey dependency installation failed") from None

# CELL ********************
spark._jvm.org.apache.log4j.LogManager.getLogger("PatientJourney").warn(
    'PATIENT_JOURNEY_SAFE {"stage":"python_restart","status":"START"}')
notebookutils.session.restartPython()

# MARKDOWN ********************
# ## 2. Configure and discover sources
#
# Change only the authoring workspace name when reusing this notebook in your
# assigned workspace. All inputs are read-only; the current workspace must not
# be the shared source workspace. Discovery uses your signed-in identity.
# Missing permissions stop execution instead of triggering source repair.
#
# Code errors are reported by stage and exception class only. Detailed row
# values and exception messages are intentionally not printed.

# CELL ********************
# METADATA ********************
# META {"tags":["parameters"]}
authoring_workspace = "AMC-HDAA-Instructor"
source_workspace = "AMC-HDAA-DE"
omop_lakehouse = "OMOPLakehouse"
imaging_lakehouse = "AMC_Imaging_Sample"
max_timeline_events = 100
frame_index = None

# CELL ********************
import hashlib
import json
import re
import tempfile
import warnings
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

import matplotlib.pyplot as plt
import numpy as np
import pydicom
import requests
from delta.tables import DeltaTable
from pyspark.sql import functions as F


class JourneyCheckError(ValueError):
    pass


def require(condition, check):
    if not condition:
        raise JourneyCheckError(check)


def technical_result(result):
    payload = json.dumps(result, sort_keys=True)
    print(payload)
    spark._jvm.org.apache.log4j.LogManager.getLogger("PatientJourney").warn(
        "PATIENT_JOURNEY_SAFE " + payload)


@contextmanager
def checked_stage(stage):
    try:
        yield
    except Exception as error:
        # Deliberately omit the exception message and row-bearing traceback.
        result = {"stage": stage, "status": "FAIL", "exception_class": type(error).__name__}
        if isinstance(error, JourneyCheckError):
            result["check"] = str(error)
        technical_result(result)
        raise RuntimeError("Patient journey stopped at " + stage) from None


def fabric_get(path):
    url = path if path.startswith("https://") else "https://api.fabric.microsoft.com/v1/" + path
    parsed = urlsplit(url)
    require(parsed.scheme == "https" and parsed.netloc == "api.fabric.microsoft.com"
            and parsed.path.startswith("/v1/") and not parsed.fragment, "Fabric URL")
    response = requests.get(
        url, headers={"Authorization": "Bearer " + notebookutils.credentials.getToken("pbi"),
                      "x-ms-fabric-skill": "spark-cli"},
        timeout=60, allow_redirects=False)
    try:
        response.raise_for_status()
        return response.json()
    finally:
        response.close()


def fabric_list(path):
    url, seen, rows = path, set(), []
    for _ in range(100):
        require(url not in seen, "Repeated continuation")
        seen.add(url)
        page = fabric_get(url)
        rows.extend(page["value"])
        url = page.get("continuationUri")
        if not url and page.get("continuationToken"):
            from urllib.parse import urlencode
            url = path + "?" + urlencode({"continuationToken": page["continuationToken"]})
        if not url:
            return rows
    raise ValueError("Discovery exceeded pagination bound")


def unique_name(rows, name):
    matches = [row for row in rows if row["displayName"] == name]
    require(len(matches) == 1, "Named item missing or ambiguous")
    return matches[0]


with checked_stage("source_discovery"):
    require(1 <= max_timeline_events <= 100, "Pilot limits")
    require(frame_index is None or type(frame_index) is int and frame_index >= 0,
            "Frame index must be None (middle slice) or a nonnegative integer")
    workspaces = fabric_list("workspaces")
    destination = unique_name(workspaces, authoring_workspace)
    source = unique_name(workspaces, source_workspace)
    require(destination["id"] != source["id"], "Authoring must be isolated")
    require(notebookutils.runtime.context["currentWorkspaceId"] == destination["id"],
            "Run in assigned workspace")
    source_detail = fabric_get("workspaces/" + source["id"])
    endpoint = urlsplit(source_detail["oneLakeEndpoints"]["dfsEndpoint"])
    require(endpoint.scheme == "https" and endpoint.netloc.endswith(".fabric.microsoft.com"),
            "OneLake endpoint")
    lakehouses = fabric_list(f"workspaces/{source['id']}/lakehouses")
    roots = {}
    for key, name in [("omop", omop_lakehouse), ("imaging", imaging_lakehouse)]:
        lakehouse = unique_name(lakehouses, name)
        detail = fabric_get(f"workspaces/{source['id']}/lakehouses/{lakehouse['id']}")
        require(bool(detail["properties"].get("defaultSchema")), "Schema-enabled source")
        roots[key] = f"abfss://{source['id']}@{endpoint.netloc}/{lakehouse['id']}"
    technical_result({"stage": "source_discovery", "status": "PASS", "source_lakehouses": 2})

# MARKDOWN ********************
# ## 3. Pin published data and inspect schemas
#
# A COMPLETE publication is the prerequisite, not clinical approval.
# Delta time travel fixes the input versions for this execution. Each imaging
# table is filtered to the single published snapshot; historical and unfinished
# snapshots must never be mixed. Final checks detect sources changing mid-run.
#
# Terminology labels come from `vocab.concept` inside Fabric, not from invented
# descriptions. This adds one read-only label lookup to the guide's core tables.
#
# <div style="background-color:#eaf5e9;border-left:4px solid #78a970;padding:12px;">
# <strong>Microsoft Learn:</strong>
# <a href="https://learn.microsoft.com/fabric/data-engineering/lakehouse-and-delta-tables">Delta Lake tables</a>
# provide versioned reads. <a href="https://learn.microsoft.com/fabric/onelake/onelake-access-api">OneLake access</a>
# still requires permission on the source; a path is not a permission grant.
# </div>

# CELL ********************
paths = {
    "publication": roots["omop"] + "/Tables/ops/publication_state",
    "person": roots["omop"] + "/Tables/cdm/person",
    "visit": roots["omop"] + "/Tables/cdm/visit_occurrence",
    "condition": roots["omop"] + "/Tables/cdm/condition_occurrence",
    "procedure": roots["omop"] + "/Tables/cdm/procedure_occurrence",
    "concept": roots["omop"] + "/Tables/vocab/concept",
    "state": roots["imaging"] + "/Tables/imaging/sync_state",
    "linkage": roots["imaging"] + "/Tables/imaging/linkage",
    "study": roots["imaging"] + "/Tables/imaging/study",
    "series": roots["imaging"] + "/Tables/imaging/series",
    "instance": roots["imaging"] + "/Tables/imaging/instance",
}
required_columns = {
    "publication": ["sequence", "state"],
    "person": ["person_id"],
    "visit": ["person_id", "visit_occurrence_id", "visit_start_date",
              "visit_concept_id", "visit_source_value"],
    "condition": ["person_id", "condition_occurrence_id", "condition_start_date",
                  "condition_concept_id", "condition_source_value", "visit_occurrence_id"],
    "procedure": ["person_id", "procedure_occurrence_id", "procedure_date",
                  "procedure_concept_id", "procedure_source_value", "visit_occurrence_id"],
    "concept": ["concept_id", "concept_name"],
    "state": ["snapshot_id", "package_id"],
    "linkage": ["snapshot_id", "study_uid", "person_id", "visit_occurrence_id",
                "association_kind", "clinical_match"],
    "study": ["snapshot_id", "study_uid", "sample_frames"],
    "series": ["snapshot_id", "study_uid", "series_uid", "modality"],
    "instance": ["snapshot_id", "study_uid", "series_uid", "instance_uid", "object_uri",
                 "file", "sha256", "bytes", "frames", "rows", "columns", "decoded"],
}
inputs, versions = {}, {}
with checked_stage("published_sources"):
    for name, path in paths.items():
        versions[name] = int(DeltaTable.forPath(spark, path).history(1).first()["version"])
        inputs[name] = spark.read.format("delta").option("versionAsOf", versions[name]).load(path)
        require(set(required_columns[name]) <= set(inputs[name].columns), "Source schema contract")
    last_sequence = inputs["publication"].agg(F.max("sequence")).first()[0]
    latest = inputs["publication"].filter(F.col("sequence") == last_sequence).limit(2).collect()
    require(len(latest) == 1 and latest[0]["state"] == "COMPLETE", "OMOP publication")
    states = inputs["state"].limit(2).collect()
    require(len(states) == 1 and states[0]["snapshot_id"] and states[0]["package_id"],
            "One imaging publication")
    imaging_state = states[0]
    snapshot_id = imaging_state["snapshot_id"]
    for name in ["linkage", "study", "series", "instance"]:
        inputs[name] = inputs[name].filter(F.col("snapshot_id") == snapshot_id)
    technical_result({"stage": "published_sources", "status": "PASS",
                      "version_pinned_tables": len(versions), "published_imaging_snapshots": 1})
    for name in paths:
        print(json.dumps({"table": name, "columns": inputs[name].columns}))

# MARKDOWN ********************
# ## 4. Select one linked case, without clinical matching
#
# Selection is deterministic among published links that resolve to an OMOP
# person and a visit belonging to that person. IDs stay in runtime variables.
# A failed relationship check stops the demonstration instead of silently
# substituting a fictional patient or inventing a match.

# CELL ********************
with checked_stage("case_selection"):
    people = inputs["person"].select("person_id")
    visits = inputs["visit"]
    candidates = (
        inputs["linkage"]
        .filter((F.col("association_kind") == "demonstration_association")
                & (F.col("clinical_match") == F.lit(False)))
        .join(people, "person_id", "left_semi")
        .join(visits.select("person_id", "visit_occurrence_id"),
              ["person_id", "visit_occurrence_id"], "left_semi")
        .join(inputs["instance"].select("study_uid"), "study_uid", "left_semi")
    )
    selected_rows = candidates.orderBy("person_id", "visit_occurrence_id", "study_uid").limit(1).collect()
    require(len(selected_rows) == 1, "At least one valid published teaching linkage")
    selected = selected_rows[0]
    person_id = selected["person_id"]
    study_uid = selected["study_uid"]
    linked_visit_id = selected["visit_occurrence_id"]
    require(people.filter(F.col("person_id") == person_id).count() == 1, "Unique selected person")
    patient_visits = visits.filter(F.col("person_id") == person_id)
    require(patient_visits.filter(F.col("visit_occurrence_id") == linked_visit_id).count() == 1,
            "Selected visit ownership")
    require(inputs["linkage"].filter(F.col("study_uid") == study_uid).count() == 1,
            "Unique selected study linkage")
    technical_result({"stage": "case_selection", "status": "PASS",
                      "selected_people": 1, "verified_clinical_links": 0})

# MARKDOWN ********************
# ## 5. Build a timeline without multiplying event rows
#
# Visits, conditions, and procedures have different grains. Normalize their
# columns and **union** them; do not directly join independent event facts.
# OMOP mapped rows are not necessarily independent original source events.
# Missing dates are counted separately, not assigned an invented date.
#
# The chart uses the earliest 100 dated rows, ordered by date, type, and event
# key. The detail table shows up to 20 of those rows. Counts describe the full
# recorded subset before those display limits, not complete clinical history.
#
# <div style="background-color:#eaf5e9;border-left:4px solid #78a970;padding:12px;">
# <strong>Microsoft Learn:</strong>
# <a href="https://learn.microsoft.com/fabric/data-engineering/notebook-visualization">Notebook visualization</a>
# supports tables and Matplotlib charts directly in Fabric.
# </div>

# CELL ********************
def event_frame(frame, kind, event_key, date_key, concept_key, source_key):
    return frame.select(
        F.lit(kind).alias("event_type"),
        F.col(event_key).cast("string").alias("event_key"),
        F.col(date_key).cast("date").alias("event_date"),
        F.col(concept_key).alias("concept_id"),
        F.col(source_key).cast("string").alias("source_label"),
        "visit_occurrence_id",
    )


with checked_stage("timeline"):
    conditions = inputs["condition"].filter(F.col("person_id") == person_id)
    procedures = inputs["procedure"].filter(F.col("person_id") == person_id)
    domains = [
        ("Visit", patient_visits, "visit_occurrence_id", "visit_start_date",
         "visit_concept_id", "visit_source_value"),
        ("Condition", conditions, "condition_occurrence_id", "condition_start_date",
         "condition_concept_id", "condition_source_value"),
        ("Procedure", procedures, "procedure_occurrence_id", "procedure_date",
         "procedure_concept_id", "procedure_source_value"),
    ]
    frames, domain_counts = [], {}
    for kind, frame, key, date, concept, label in domains:
        count = frame.count()
        require(frame.filter(F.col(key).isNull()).limit(1).count() == 0, "Non-null event keys")
        require(frame.select(key).distinct().count() == count, "Unique domain event keys")
        if kind != "Visit":
            foreign_visits = (
                frame.filter(F.col("visit_occurrence_id").isNotNull())
                .join(patient_visits.select("visit_occurrence_id"),
                      "visit_occurrence_id", "left_anti").limit(1).count()
            )
            require(foreign_visits == 0, "Event visit belongs to selected patient")
        domain_counts[kind] = count
        frames.append(event_frame(frame, kind, key, date, concept, label))
    events = frames[0].unionByName(frames[1]).unionByName(frames[2])
    total_events = sum(domain_counts.values())
    require(events.count() == total_events, "Union row count")
    require(events.select("event_type", "event_key").distinct().count() == total_events,
            "No multiplied event keys")
    missing_dates = events.filter(F.col("event_date").isNull()).count()
    dated = events.filter(F.col("event_date").isNotNull())
    dated_count = total_events - missing_dates
    require(dated_count > 0, "At least one dated event")
    limited = dated.orderBy("event_date", "event_type", "event_key").limit(max_timeline_events)
    labels = (
        inputs["concept"].select("concept_id", "concept_name")
        .join(limited.select("concept_id").distinct(), "concept_id", "left_semi")
    )
    require(labels.groupBy("concept_id").count().filter("count > 1").limit(1).count() == 0,
            "Unique terminology labels")
    labeled = limited.join(labels, "concept_id", "left").withColumn(
        "label",
        F.when(F.col("concept_id") == 0, F.lit("Unknown / unmapped concept"))
        .otherwise(F.coalesce("concept_name", "source_label", F.lit("Recorded event"))),
    )
    displayed_count = min(dated_count, max_timeline_events)
    require(labeled.count() == displayed_count, "Label join did not multiply events")
    timeline = (
        labeled.orderBy("event_date", "event_type", "event_key")
        .select("event_date", "event_type", "label",
                (F.col("visit_occurrence_id") == linked_visit_id).alias("linked_teaching_visit"))
        .toPandas()
    )
    require(len(timeline) == displayed_count, "Display count")
    omitted_events = dated_count - displayed_count
    displayHTML(
        "<h3>Selected synthetic patient</h3>"
        f"<p>Recorded visits: {domain_counts['Visit']}; condition rows: {domain_counts['Condition']}; "
        f"procedure rows: {domain_counts['Procedure']}.</p>"
        f"<p>Showing earliest {displayed_count} of {dated_count} dated rows; "
        f"{omitted_events} later rows omitted; {missing_dates} undated rows excluded.</p>"
        "<p>Recorded evidence only. Missing evidence is not evidence of absence.</p>"
    )
    fig, axis = plt.subplots(figsize=(12, 4))
    for lane, (kind, color) in enumerate([
        ("Visit", "#0078d4"), ("Condition", "#498205"), ("Procedure", "#8764b8"),
    ]):
        subset = timeline[timeline["event_type"] == kind]
        axis.scatter(subset["event_date"], [lane] * len(subset), label=kind,
                     color=color, alpha=0.7, s=35)
    axis.set_yticks([0, 1, 2], ["Visit", "Condition", "Procedure"])
    axis.set_title(f"Recorded synthetic care - earliest {displayed_count} dated OMOP rows")
    axis.set_xlabel("Recorded event date")
    axis.grid(axis="x", alpha=0.2)
    fig.autofmt_xdate()
    plt.tight_layout()
    plt.show()
    plt.close(fig)
    displayHTML(f"<p>Detail: first {min(20, displayed_count)} of {displayed_count} plotted rows.</p>")
    display(timeline.head(20))

# MARKDOWN ********************
# ## 6. Display one DICOM frame from OneLake
#
# <div style="background-color:#fff4ce;border-left:4px solid #c19c00;padding:12px;">
# <strong>Teaching image - demonstration association, not this patient's clinical image.</strong>
# The file comes from a different synthetic population. The association is
# nonclinical and must not explain a condition in the timeline. This is not a
# diagnostic viewer or image interpretation.
# </div>
#
# Read only the chosen published file into a temporary directory on the Fabric
# driver, verify its bytes, decode within a memory bound, then clean up.
# The original stays unchanged in OneLake. No public sample is downloaded again,
# and no images are sent to GitHub Copilot.
#
# Grayscale is displayed with automatic contrast (inverted for MONOCHROME1).
# RGB/YBR color uses pydicom's decoded RGB output. Unsupported representations
# stop rather than inventing pixels. The initial OT sample has 256 frames per
# file. The default is its middle slice: peripheral slices can contain mostly
# background/noise. This is a geometric choice, not a clinical finding detector.
# Set `frame_index` to an explicit zero-based integer to inspect another slice.

# CELL ********************
def approved_image_uri(instance, root, package_id):
    require(bool(re.fullmatch(r"[a-f0-9]{64}", package_id)), "Package identifier")
    require(bool(re.fullmatch(r"[a-f0-9]{64}\.dcm", instance["file"])), "Hashed DICOM filename")
    expected = root + "/Files/imaging/packages/" + package_id + "/" + instance["file"]
    require(instance["object_uri"] == expected, "Published image URI confined to approved package")
    require(0 < instance["bytes"] <= 128 * 1024 * 1024, "Image file bound")
    require(bool(re.fullmatch(r"[a-f0-9]{64}", instance["sha256"])), "Published checksum")
    return expected


def select_frame_index(frames, requested):
    require(frames > 0, "Positive frame count")
    index = frames // 2 if requested is None else requested
    require(type(index) is int and 0 <= index < frames, "Frame index")
    return index


def decode_frame(dataset, index):
    rows, columns = int(dataset.Rows), int(dataset.Columns)
    frames = int(getattr(dataset, "NumberOfFrames", 1))
    samples, bits = int(dataset.SamplesPerPixel), int(dataset.BitsAllocated)
    require(min(rows, columns, frames, samples, bits) > 0, "Positive pixel dimensions")
    require(rows * columns * frames * samples * ((bits + 7) // 8) <= 256 * 1024 * 1024,
            "Decoded pixel memory bound")
    require(0 <= index < frames, "Frame index")
    photo = str(dataset.PhotometricInterpretation)
    grayscale = photo in {"MONOCHROME1", "MONOCHROME2"} and samples == 1
    color = photo in {"RGB", "YBR_FULL", "YBR_FULL_422"} and samples == 3
    require(grayscale or color, "Supported photometric interpretation")
    pixels = dataset.pixel_array
    shape = (rows, columns) if grayscale else (rows, columns, samples)
    require(pixels.shape == ((frames,) + shape if frames > 1 else shape), "Decoded pixel shape")
    frame = pixels[index] if frames > 1 else pixels
    if color:
        require(frame.dtype == np.uint8, "Eight-bit color display")
    return frame.copy(), "gray_r" if photo == "MONOCHROME1" else "gray" if grayscale else None, frames


with checked_stage("teaching_image"):
    instances = inputs["instance"].filter(F.col("study_uid") == study_uid)
    chosen = instances.orderBy("series_uid", "instance_uid").limit(1).collect()
    require(len(chosen) == 1, "Selected study has a sample instance")
    image = chosen[0].asDict()
    require(image["decoded"] is True, "Published decode verification")
    require(inputs["study"].filter(F.col("study_uid") == study_uid).count() == 1,
            "Published study resolves")
    series = inputs["series"].filter(
        (F.col("study_uid") == study_uid) & (F.col("series_uid") == image["series_uid"]))
    require(series.count() == 1, "Published series resolves")
    uri = approved_image_uri(image, roots["imaging"], imaging_state["package_id"])
    require(notebookutils.fs.exists(uri), "Selected OneLake file access")
    with tempfile.TemporaryDirectory(prefix="teaching-frame-") as directory:
        local = Path(directory) / "sample.dcm"
        notebookutils.fs.cp(uri, local.as_uri())
        require(local.stat().st_size == image["bytes"], "File size verification")
        digest = hashlib.sha256()
        with local.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        require(digest.hexdigest() == image["sha256"], "File checksum verification")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            dataset = pydicom.dcmread(local)
            require(str(dataset.StudyInstanceUID) == study_uid
                    and str(dataset.SeriesInstanceUID) == image["series_uid"]
                    and str(dataset.SOPInstanceUID) == image["instance_uid"],
                    "DICOM identifiers agree with published metadata")
            selected_frame_index = select_frame_index(
                int(getattr(dataset, "NumberOfFrames", 1)), frame_index)
            frame, cmap, actual_frames = decode_frame(dataset, selected_frame_index)
        require(actual_frames == image["frames"] and frame.shape[:2] == (image["rows"], image["columns"]),
                "Published dimensions agree")
        del dataset
    displayHTML(
        "<div style='background:#fff4ce;padding:12px'><strong>"
        "Teaching image - demonstration association, not this patient's clinical image."
        "</strong><br>Different synthetic population; nonclinical association. "
        "Not a diagnostic viewer or interpretation.</div>"
    )
    fig, axis = plt.subplots(figsize=(8, 6))
    axis.imshow(frame, cmap=cmap)
    axis.set_title(f"Teaching frame {selected_frame_index + 1} of {actual_frames} - automatic display contrast")
    axis.axis("off")
    plt.tight_layout()
    plt.show()
    plt.close(fig)
    del frame

# MARKDOWN ********************
# ## 7. Validate the run
#
# These results are safe technical checks and counts, not patient rows.
# They verify a coherent read; source version checks alone cannot prove that
# code is read-only. This notebook contains no storage writes, SQL DDL/DML,
# permission changes, or calls to shared build notebooks.
# If an input changed mid-run, restart from the source-pinning cell.

# CELL ********************
with checked_stage("final_validation"):
    for name, path in paths.items():
        current_version = int(DeltaTable.forPath(spark, path).history(1).first()["version"])
        require(current_version == versions[name], "Source versions unchanged during run")
    current_state = spark.read.format("delta").load(paths["state"]).limit(2).collect()
    require(len(current_state) == 1 and current_state[0]["snapshot_id"] == snapshot_id,
            "Imaging publication pointer unchanged")
    validation = {
        "status": "PASS",
        "omop_publication_complete": True,
        "imaging_snapshot_consistent": True,
        "person_and_visit_resolve": True,
        "demonstration_association_only": True,
        "timeline_keys_unique": True,
        "timeline_counts_reconcile": displayed_count + omitted_events + missing_dates == total_events,
        "image_checksum_verified": True,
        "image_decode_verified": True,
        "frame_index_valid": 0 <= selected_frame_index < actual_frames,
        "displayed_frame_number": selected_frame_index + 1,
        "available_frames": actual_frames,
        "source_versions_unchanged": True,
        "selected_people": 1,
        "dated_event_rows": dated_count,
        "displayed_event_rows": displayed_count,
        "omitted_dated_rows": omitted_events,
        "undated_event_rows": missing_dates,
        "displayed_images": 1,
        "verified_clinical_links": 0,
    }
    require(validation["timeline_counts_reconcile"] and validation["frame_index_valid"],
            "Final reconciliation")
    technical_result(validation)

# MARKDOWN ********************
# ## Three-minute walkthrough
#
# **Question (30 seconds):** Follow one synthetic patient's recorded care, then
# show how OneLake metadata leads to an associated teaching image.
#
# **Journey (60 seconds):** Explain the summary counts and visits, conditions,
# and procedures on the timeline. Point out the cap, undated-event count, and
# the difference between OMOP mapped rows and original source events.
# Missing records do not establish clinical absence or complete history.
#
# **Image access (45 seconds):** Follow the existing published association to
# one study, series, and instance. The checksum verifies the file; it does not
# verify a clinical match. The image is deliberately labeled nonclinical.
#
# **Trust and limitations (45 seconds):** Show the passing validation summary.
# Inputs were version-pinned and shared data was not modified. No clinical
# interpretation, patient-to-CMS comparison, or authentic image matching is
# claimed. A real clinical application would require validated linkage and an
# appropriately governed viewer.
#
# This notebook is maintained directly in `fabric_instructor`. Edit the source
# or Fabric cells, reconcile before publishing, and keep source files output-free.
