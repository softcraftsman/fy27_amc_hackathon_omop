# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse_name": "OMOPLakehouse",
# META       "default_lakehouse_id": "",
# META       "default_lakehouse_workspace_id": ""
# META     }
# META   }
# META }

# MARKDOWN ********************

# # 06 - Build OMOP Workshop
#
# Synthetic, educational, disposable; not clinically validated.
#
# ## Contents
# - [Run parameters](#run-parameters)
# - [Configuration and safety](#configuration-and-safety)
# - [Embedded implementation](#embedded-implementation)
# - [Explicit dispatch](#explicit-dispatch)
#
# This opt-in path follows ready source-separated Silver and baseline Gold.
# It never invokes baseline generation or modifies baseline models/ontology.
# Separate `cdm`, `vocab`, `workshop`, `fixture`, and `ops` namespaces isolate
# standard tables, extensions, fictional evidence, and publication metadata.
# An `omop` schema in Silver is an alternative, deliberately not used here.

# CELL ********************

from __future__ import annotations

# MARKDOWN ********************

# ## Run parameters
#
# Default is build. Reset is never implicit or a retry action.

# CELL ********************

stage = "build"
reset_confirmation = ""

# METADATA ********************

# META {"tags": ["parameters"]}

# MARKDOWN ********************

# ## Configuration and safety
#
# The active Variable Library value set is authoritative. The deployment binder
# must attach the configured destination in this same workspace. Empty assessment
# date pins from the Silver snapshot, not from wall-clock time.
# Private Athena access uses the existing runtime identity; no signed URLs,
# credentials, public-access changes, or network changes are configured here.
# Before any build writes, an authenticated HEAD request checks access to the first
# Athena file without downloading rows. HTTP 403 stops with a reminder to enable
# Public network access on the configured storage account and allow the Fabric
# runtime. This is a point-in-time check, not a guarantee for subsequent downloads.
# Network changes remain a manual organizer action; keep anonymous blob access
# disabled. An approved private endpoint is an alternative to public networking.
#
# Vocabulary concepts are identified by `concept_id`, not by source code alone.
# Reused active vocabulary codes are retained and counted as `INFO`; duplicate
# concept IDs, missing required fields, and broken references still block builds.
# Shared Synthea organizations can appear in several market exports. Identical
# mapped care-site payloads are consolidated before publication; differing
# attributes for the same care-site ID remain a blocking uniqueness error.
#
# Source events with an end timestamp before their start are quarantined in
# `workshop.event_quarantine`, retaining original dates and source linkage without
# altering Silver. They are excluded from clinical tables and cohort evidence.
# `ops.event_quality` reports accepted and quarantined counts for every source,
# even when all its events are rejected. Published date checks remain blocking.
# Alternative: correct and explicitly refresh the source rather than quarantine.

# CELL ********************

CONFIG = notebookutils.variableLibrary.getLibrary("AMC-OMOP")
enabled = str(CONFIG.omop_enabled).strip().lower()
if enabled not in {"true", "false"}:
    raise ValueError("omop_enabled must be Boolean true or false")
if enabled != "true":
    raise ValueError("OMOP is disabled; baseline notebooks remain independent")
if str(CONFIG.omop_cdm_version) != "5.4":
    raise ValueError("Only CDM 5.4 is implemented")
if not str(CONFIG.omop_lakehouse_name).strip():
    raise ValueError("An isolated OMOP lakehouse name is required")
assessment_date = str(CONFIG.omop_assessment_date).strip()
athena_url = str(CONFIG.omop_athena_url).strip()
vocabulary_version = str(CONFIG.omop_vocabulary_version).strip()
if not athena_url or not vocabulary_version:
    raise ValueError("Pinned Athena location and vocabulary version are required")

# MARKDOWN ********************

# ## Embedded implementation
#
# Portable contracts are followed by Spark execution. These are the organizer
# Python modules prepared for review and embedded verbatim, except the local-module import is
# removed by AST and future imports are hoisted. No resource-folder packaging,
# wheel installation, `%pip`, or driver path manipulation is required.
# Alternative: publish a versioned wheel/Environment after that deployment path
# has its own validation. Regenerate these notebooks after source changes.

# MARKDOWN ********************

# ### omop_workshop: imports and definitions
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

"""Portable definitions for the synthetic OMOP workshop (no runtime or credentials)."""


import hashlib
import json
import re
from datetime import date, datetime


VERSION = "omop-workshop-v1"
CDM_VERSION = "5.4"
VOCABULARIES = (
    "SNOMED", "LOINC", "RxNorm", "RxNorm Extension", "Gender",
    "Race", "Ethnicity", "CVX", "UCUM",
)
PACKAGE_FILES = (
    "CONCEPT", "CONCEPT_ANCESTOR", "CONCEPT_CLASS", "CONCEPT_METADATA",
    "CONCEPT_RELATIONSHIP", "CONCEPT_RELATIONSHIP_METADATA", "CONCEPT_SYNONYM",
    "DOMAIN", "DRUG_STRENGTH", "PACK_CONTENT", "RELATIONSHIP", "VOCABULARY",
)
SOURCE_TABLES = (
    "patients", "encounters", "conditions", "medications", "immunizations",
    "procedures", "observations", "providers", "organizations",
)
SOURCE_COLUMNS = {
    "patients": {"id", "birthdate", "deathdate", "gender", "race", "ethnicity", "state"},
    "encounters": {"id", "patient", "start", "stop", "provider", "organization", "encounterclass"},
    "conditions": {"patient", "encounter", "start", "stop", "code"},
    "medications": {"patient", "encounter", "start", "stop", "code"},
    "immunizations": {"patient", "encounter", "date", "code"},
    "procedures": {"patient", "encounter", "start", "stop", "code"},
    "observations": {"patient", "encounter", "date", "code", "value"},
    "providers": {"id", "organization"},
    "organizations": {"id", "name"},
}

# The codes are educational seed definitions, not claims of validated phenotypes.
# IDs are resolved from the pinned vocabulary, never fabricated from source codes.
CANDIDATES = (
    (1, "hypertension", "38341003"),
    (1, "obesity", "414916001"),
    (1, "prediabetes", "15777000"),
    (1, "t2d", "44054006"),
    (1, "ckd", "709044004"),
    (1, "coronary_disease", "53741008"),
    (1, "heart_failure", "84114007"),
    (2, "heart_failure", "84114007"),
    (2, "copd", "13645005"),
    (2, "pneumonia", "233604007"),
    (2, "stroke", "230690007"),
    (3, "breast_cancer", "254837009"),
    (3, "colorectal_cancer", "363406005"),
    (3, "lung_cancer", "254637007"),
    (3, "prostate_cancer", "399068003"),
    (4, "depression", "35489007"),
    (4, "anxiety", "197480006"),
    (4, "alcohol_use_disorder", "7200002"),
    (4, "opioid_use_disorder", "75544000"),
    (5, "osteoarthritis", "396275006"),
    (5, "low_back_pain", "279039007"),
    (5, "chronic_pain", "82423001"),
    (5, "osteoporosis", "64859006"),
    (6, "asthma", "195967001"),
    (6, "copd", "13645005"),
    (0, "dementia", "52448006"),
)
EXTRA_SETS = (
    ("hba1c", "LOINC", "4548-4"),
    ("fit", "LOINC", "29771-3"),
)

# MARKDOWN ********************

# ### omop_workshop: canonical_system
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def canonical_system(value):
    value = (value or "").strip().lower()
    aliases = {
        "snomed": "SNOMED", "snomed-ct": "SNOMED",
        "http://snomed.info/sct": "SNOMED", "https://snomed.info/sct": "SNOMED",
        "loinc": "LOINC", "http://loinc.org": "LOINC",
        "rxnorm": "RxNorm", "http://www.nlm.nih.gov/research/umls/rxnorm": "RxNorm",
        "cvx": "CVX", "http://hl7.org/fhir/sid/cvx": "CVX",
        "ucum": "UCUM", "http://unitsofmeasure.org": "UCUM",
    }
    return aliases.get(value)

# MARKDOWN ********************

# ### omop_workshop: stable_id
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def stable_id(namespace, *values):
    if not namespace or not values or any(value is None for value in values):
        raise ValueError("A namespace and non-null business key are required")
    payload = json.dumps(
        [namespace, *[str(value) for value in values]],
        separators=(",", ":"), ensure_ascii=False,
    )
    return int(hashlib.sha256(payload.encode()).hexdigest()[:15], 16) + 1

# MARKDOWN ********************

# ### omop_workshop: verify_manifest
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def verify_manifest(previous, current):
    expected = {f"{name}.csv" for name in PACKAGE_FILES}
    if set(current["files"]) != expected:
        raise ValueError("Athena package file inventory is incomplete")
    for entry in current["files"].values():
        if (
            type(entry["bytes"]) is not int or entry["bytes"] <= 0
            or not re.fullmatch("[0-9a-f]{64}", entry["sha256"])
        ):
            raise ValueError("Invalid package fingerprint")
    if previous is not None and previous != current:
        raise ValueError("Pinned Athena package changed; explicit OMOP reset required")

# MARKDOWN ********************

# ### omop_workshop: ready_publication
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def ready_publication(states, output_runs, required):
    """Reject a failed/newer/incomplete run, including empty required outputs."""
    if not states:
        return False
    latest_run = max(states, key=lambda row: row["sequence"])["run_id"]
    latest = [row for row in states if row["run_id"] == latest_run]
    terminal = max(latest, key=lambda row: row["sequence"])["state"]
    return terminal == "COMPLETE" and all(
        output_runs.get(table) == latest_run for table in required
    )

# MARKDOWN ********************

# ### omop_workshop: classify_screening
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def classify_screening(patient, events, assessment=date(2026, 10, 1)):
    """The approved FIT-only fictional rule; never generalize to Synthea."""
    birth = patient["birthdate"]
    age = assessment.year - birth.year - (
        (assessment.month, assessment.day) < (birth.month, birth.day)
    )
    lower = date(2025, 10, 1)
    if not 45 <= age <= 75 or patient["eligibility"] == "excluded":
        return "not_eligible", "age_or_explicit_exclusion"
    if (
        patient["eligibility"] != "eligible"
        or patient["coverage_start"] is None
        or patient["coverage_end"] is None
        or patient["coverage_start"] > lower
        or patient["coverage_end"] < assessment
    ):
        return "unknown", "eligibility_or_coverage_missing"
    unique = {}
    for event in events:
        key = event["event_id"]
        if key in unique and unique[key] != event:
            raise ValueError("Conflicting duplicate fixture event")
        unique[key] = event
    window = [
        event for event in unique.values()
        if event["test"] == "FIT" and lower < event["date"] <= assessment
    ]
    if any(
        event["intent"] == "screening" and event["status"] == "completed"
        for event in window
    ):
        return "up_to_date", "completed_screening_fit_in_window"
    if any(
        event["intent"] != "diagnostic"
        and event["status"] not in {"cancelled", "not_done"}
        and (event["intent"] != "screening" or event["status"] != "completed")
        for event in window
    ):
        return "unknown", "test_intent_or_completion_unresolved"
    return "potential_gap", "no_qualifying_screening_recorded"

# MARKDOWN ********************

# ### omop_workshop: screening_fixture
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def screening_fixture():
    ages = [52, 61, 57, 45, 75, 63, 54, 68, 44, 60]
    expected = [
        "up_to_date", "potential_gap", "potential_gap", "up_to_date",
        "up_to_date", "unknown", "unknown", "unknown", "not_eligible", "not_eligible",
    ]
    patients, events = [], []
    for index, age in enumerate(ages, 1):
        key = f"DEMO-{index:03}"
        patients.append({
            "patient_id": key,
            "birthdate": date(2026 - age, 10, 1),
            "eligibility": "unknown" if index == 7 else (
                "excluded" if index == 10 else "eligible"
            ),
            "coverage_start": date(2026, 4, 1) if index == 6 else date(2025, 10, 1),
            "coverage_end": date(2026, 10, 1),
            "expected": expected[index - 1],
        })
    for index, when, intent in [
        (1, "2026-09-01", "screening"),
        (3, "2025-10-01", "screening"),
        (4, "2025-10-02", "screening"),
        (5, "2026-10-01", "screening"),
        (8, "2026-08-10", "unknown"),
    ]:
        events.append({
            "patient_id": f"DEMO-{index:03}", "event_id": f"FIT-{index:03}",
            "date": date.fromisoformat(when), "test": "FIT",
            "intent": intent, "status": "completed",
        })
    events.append(dict(events[0]))
    return patients, events

# MARKDOWN ********************

# ### omop_workshop: iso_json
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def iso_json(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    raise TypeError("Unsupported metadata value")


# Field types follow CDM 5.4; integer keys are widened to Spark long to support
# deterministic, collision-checked IDs. Standard tables contain no extension columns.
SCHEMAS = {
    "person": (
        "person_id long!,gender_concept_id long!,year_of_birth int!,month_of_birth int,"
        "day_of_birth int,birth_datetime timestamp,race_concept_id long!,"
        "ethnicity_concept_id long!,location_id long,provider_id long,care_site_id long,"
        "person_source_value string,gender_source_value string,gender_source_concept_id long,"
        "race_source_value string,race_source_concept_id long,ethnicity_source_value string,"
        "ethnicity_source_concept_id long"
    ),
    "observation_period": (
        "observation_period_id long!,person_id long!,observation_period_start_date date!,"
        "observation_period_end_date date!,period_type_concept_id long!"
    ),
    "visit_occurrence": (
        "visit_occurrence_id long!,person_id long!,visit_concept_id long!,"
        "visit_start_date date!,visit_start_datetime timestamp,visit_end_date date!,"
        "visit_end_datetime timestamp,visit_type_concept_id long!,provider_id long,"
        "care_site_id long,visit_source_value string,visit_source_concept_id long,"
        "admitted_from_concept_id long,admitted_from_source_value string,"
        "discharged_to_concept_id long,discharged_to_source_value string,"
        "preceding_visit_occurrence_id long"
    ),
    "condition_occurrence": (
        "condition_occurrence_id long!,person_id long!,condition_concept_id long!,"
        "condition_start_date date!,condition_start_datetime timestamp,condition_end_date date,"
        "condition_end_datetime timestamp,condition_type_concept_id long!,"
        "condition_status_concept_id long,stop_reason string,provider_id long,"
        "visit_occurrence_id long,visit_detail_id long,condition_source_value string,"
        "condition_source_concept_id long,condition_status_source_value string"
    ),
    "drug_exposure": (
        "drug_exposure_id long!,person_id long!,drug_concept_id long!,"
        "drug_exposure_start_date date!,drug_exposure_start_datetime timestamp,"
        "drug_exposure_end_date date!,drug_exposure_end_datetime timestamp,"
        "verbatim_end_date date,drug_type_concept_id long!,stop_reason string,refills int,"
        "quantity double,days_supply int,sig string,route_concept_id long,lot_number string,"
        "provider_id long,visit_occurrence_id long,visit_detail_id long,"
        "drug_source_value string,drug_source_concept_id long,route_source_value string,"
        "dose_unit_source_value string"
    ),
    "procedure_occurrence": (
        "procedure_occurrence_id long!,person_id long!,procedure_concept_id long!,"
        "procedure_date date!,procedure_datetime timestamp,procedure_end_date date,"
        "procedure_end_datetime timestamp,procedure_type_concept_id long!,modifier_concept_id long,"
        "quantity int,provider_id long,visit_occurrence_id long,visit_detail_id long,"
        "procedure_source_value string,procedure_source_concept_id long,modifier_source_value string"
    ),
    "measurement": (
        "measurement_id long!,person_id long!,measurement_concept_id long!,"
        "measurement_date date!,measurement_datetime timestamp,measurement_time string,"
        "measurement_type_concept_id long!,operator_concept_id long,value_as_number double,"
        "value_as_concept_id long,unit_concept_id long,range_low double,range_high double,"
        "provider_id long,visit_occurrence_id long,visit_detail_id long,"
        "measurement_source_value string,measurement_source_concept_id long,unit_source_value string,"
        "unit_source_concept_id long,value_source_value string,measurement_event_id long,"
        "meas_event_field_concept_id long"
    ),
    "observation": (
        "observation_id long!,person_id long!,observation_concept_id long!,"
        "observation_date date!,observation_datetime timestamp,observation_type_concept_id long!,"
        "value_as_number double,value_as_string string,value_as_concept_id long,"
        "qualifier_concept_id long,unit_concept_id long,provider_id long,"
        "visit_occurrence_id long,visit_detail_id long,observation_source_value string,"
        "observation_source_concept_id long,unit_source_value string,qualifier_source_value string,"
        "value_source_value string,observation_event_id long,obs_event_field_concept_id long"
    ),
    "death": (
        "person_id long!,death_date date!,death_datetime timestamp,death_type_concept_id long,"
        "cause_concept_id long,cause_source_value string,cause_source_concept_id long"
    ),
    "location": (
        "location_id long!,address_1 string,address_2 string,city string,state string,zip string,"
        "county string,location_source_value string,country_concept_id long,"
        "country_source_value string,latitude double,longitude double"
    ),
    "care_site": (
        "care_site_id long!,care_site_name string,place_of_service_concept_id long,"
        "location_id long,care_site_source_value string,place_of_service_source_value string"
    ),
    "provider": (
        "provider_id long!,provider_name string,npi string,dea string,specialty_concept_id long,"
        "care_site_id long,year_of_birth int,gender_concept_id long,provider_source_value string,"
        "specialty_source_value string,specialty_source_concept_id long,gender_source_value string,"
        "gender_source_concept_id long"
    ),
}
VOCAB_SCHEMAS = {
    "CONCEPT": "concept_id long,concept_name string,domain_id string,vocabulary_id string,concept_class_id string,standard_concept string,concept_code string,valid_start_date date,valid_end_date date,invalid_reason string",
    "VOCABULARY": "vocabulary_id string,vocabulary_name string,vocabulary_reference string,vocabulary_version string,vocabulary_concept_id long",
    "DOMAIN": "domain_id string,domain_name string,domain_concept_id long",
    "CONCEPT_CLASS": "concept_class_id string,concept_class_name string,concept_class_concept_id long",
    "RELATIONSHIP": "relationship_id string,relationship_name string,is_hierarchical string,defines_ancestry string,reverse_relationship_id string,relationship_concept_id long",
    "CONCEPT_RELATIONSHIP": "concept_id_1 long,concept_id_2 long,relationship_id string,valid_start_date date,valid_end_date date,invalid_reason string",
    "CONCEPT_ANCESTOR": "ancestor_concept_id long,descendant_concept_id long,min_levels_of_separation int,max_levels_of_separation int",
    "CONCEPT_SYNONYM": "concept_id long,concept_synonym_name string,language_concept_id long",
    "DRUG_STRENGTH": "drug_concept_id long,ingredient_concept_id long,amount_value double,amount_unit_concept_id long,numerator_value double,numerator_unit_concept_id long,denominator_value double,denominator_unit_concept_id long,box_size int,valid_start_date date,valid_end_date date,invalid_reason string",
    "PACK_CONTENT": "pack_concept_id long,drug_concept_id long,amount double,box_size int",
}

# MARKDOWN ********************

# ### omop_spark: imports and definitions
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

"""Fabric-only execution. All business-row processing stays inside Spark."""


import csv
import hashlib
import json
import re
import tempfile
import time
import uuid
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests
from pyspark.sql import Window
from pyspark.sql import functions as F
from pyspark.sql.types import StructType


MANAGED_TABLES = {
    "cdm": tuple(SCHEMAS),
    "vocab": tuple(name.lower() for name in PACKAGE_FILES),
    "fixture": (
        "person", "observation_period", "measurement", "observation", "procedure_occurrence",
        "screening_evidence", "screening_events", "screening_assessment",
        "screening_summary", "screening_gap_proportion",
    ),
    "workshop": (
        "terminology_map", "coverage_assertion", "person_crosswalk", "visit_crosswalk",
        "event_target_crosswalk", "event_evidence", "event_quarantine", "concept_set", "candidate_catalog",
        "cohort_membership", "cohort_evidence", "candidate_readiness",
        "candidate_evidence_inventory", "overall_cohort_totals",
        "selected_cohort", "scenario_selection", "selected_cohort_utilization",
        "selected_cohort_lab_coverage", "gold_patient_crosswalk",
    ),
    "ops": (
        "source_inventory", "publication_state", "output_inventory", "validation",
        "build_summary", "stage_timings", "event_quality", "conditions_reconciliation",
        "medications_reconciliation", "immunizations_reconciliation",
        "procedures_reconciliation", "observations_reconciliation",
    ),
}

# MARKDOWN ********************

# ### omop_spark: key
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def key(namespace, *columns):
    values = [F.lit(namespace), *[column.cast("string") for column in columns]]
    valid = F.lit(bool(namespace) and bool(columns))
    for column in columns:
        valid = valid & column.isNotNull()
    encoded = (
        F.conv(F.substring(F.sha2(F.to_json(F.array(*values)), 256), 1, 15), 16, 10)
        .cast("long") + F.lit(1)
    )
    return F.when(valid, encoded)

# MARKDOWN ********************

# ### omop_spark: canonical_system
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def canonical_system(column):
    lowered = F.lower(F.trim(column))
    return (
        F.when(lowered.isin("snomed", "snomed-ct", "http://snomed.info/sct",
                            "https://snomed.info/sct"), "SNOMED")
        .when(lowered.isin("loinc", "http://loinc.org"), "LOINC")
        .when(lowered.isin("rxnorm", "http://www.nlm.nih.gov/research/umls/rxnorm"), "RxNorm")
        .when(lowered.isin("cvx", "http://hl7.org/fhir/sid/cvx"), "CVX")
    )

# MARKDOWN ********************

# ### omop_spark: active
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def active(frame, as_of):
    return frame.filter(
        F.col("invalid_reason").isNull()
        & (F.col("valid_start_date") <= F.lit(as_of))
        & (F.col("valid_end_date") >= F.lit(as_of))
    )

# MARKDOWN ********************

# ### omop_spark: standardize
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def standardize(frame, specification):
    columns = []
    for field in specification.split(","):
        name, kind = field.strip().split()
        columns.append(
            (F.col(name) if name in frame.columns else F.lit(None))
            .cast(kind.rstrip("!")).alias(name)
        )
    return frame.select(*columns)

# MARKDOWN ********************

# ### omop_spark: terminology_map
#
# Visible source definition; evaluated locally in this notebook, not fetched from a package.

# CELL ********************

def terminology_map(concepts, relationships, as_of):
    current = active(concepts, as_of)
    standards = current.filter(F.col("standard_concept") == "S").select(
        F.col("concept_id").alias("target_concept_id"),
        F.col("domain_id").alias("target_domain"),
    )
    source = current.select("concept_id", "vocabulary_id", "concept_code")
    maps = active(relationships, as_of).filter(F.col("relationship_id") == "Maps to")
    mapped = (
        source.join(maps, source.concept_id == maps.concept_id_1)
        .join(standards, maps.concept_id_2 == standards.target_concept_id)
        .select("vocabulary_id", "concept_code", F.col("concept_id").alias("source_concept_id"),
                "target_concept_id", "target_domain")
    )
    direct = (
        source.join(standards, source.concept_id == standards.target_concept_id)
        .select("vocabulary_id", "concept_code", F.col("concept_id").alias("source_concept_id"),
                "target_concept_id", "target_domain")
    )
    return mapped.unionByName(direct).dropDuplicates()

# MARKDOWN ********************

# ### omop_spark: Workshop
#
# The runtime class stays in one code cell to preserve ordinary Python class scope. Its methods are grouped in source order: configuration and read paths; snapshot and vocabulary; context and clinical events; checks and scenarios; fixture; ready/build/reset. Use notebook code search for `def ready`, `def build`, or `def reset`. No method executes merely by defining this class.

# CELL ********************

class Workshop:
    def __init__(self, spark, utils, config):
        self.spark, self.utils, self.config = spark, utils, config
        self.run_id = str(uuid.uuid4())
        self.metrics, self.outputs = [], []
        self.source_frames = {}
        self.vocab = {}
        self.started = time.monotonic()
        self.locked = False
        if str(config.omop_cdm_version) != CDM_VERSION:
            raise ValueError("Only the pinned CDM 5.4 contract is implemented")
        self.workspace = utils.runtime.context["currentWorkspaceId"]
        token = utils.credentials.getToken("pbi")
        headers = {"Authorization": f"Bearer {token}", "x-ms-fabric-skill": "spark-cli"}
        items, url = [], f"https://api.fabric.microsoft.com/v1/workspaces/{self.workspace}/lakehouses"
        while url:
            response = requests.get(url, headers=headers, timeout=60)
            response.raise_for_status()
            page = response.json()
            items.extend(page["value"])
            url = page.get("continuationUri")
            if url and not url.startswith("https://api.fabric.microsoft.com/"):
                raise ValueError("Unexpected Fabric pagination host")
        endpoint = utils.conf.get("trident.onelake.endpoint").replace("https://", "").rstrip("/")

        def resolve(name):
            matches = [item for item in items if item["displayName"] == name]
            if len(matches) != 1:
                raise ValueError("Configured lakehouse is missing or ambiguous")
            item = matches[0]
            if not item.get("properties", {}).get("defaultSchema"):
                raise ValueError("Configured lakehouse must have schemas enabled")
            return item, f"abfss://{self.workspace}@{endpoint}/{item['id']}"

        self.destination, self.root = resolve(config.omop_lakehouse_name)
        self.source, self.source_root = resolve(config.silver_lakehouse_name)
        self.gold, self.gold_root = resolve(config.gold_lakehouse_name)
        if len({self.destination["id"], self.source["id"], self.gold["id"]}) != 3:
            raise ValueError("OMOP, Silver, and Gold must be distinct lakehouses")
        if utils.runtime.context.get("defaultLakehouseId") != self.destination["id"]:
            raise ValueError("Bind the notebook default lakehouse to the configured OMOP destination")
        self.files = f"{self.root}/Files/omop"
        self.lock = f"{self.files}/build.lock"
        self.snapshot_path = f"{self.files}/source_snapshot.json"
        self.package_path = f"{self.files}/package_manifest.json"
        self.as_of = None

    def path(self, schema, table):
        if schema not in {"cdm", "vocab", "workshop", "fixture", "ops"}:
            raise ValueError("Schema outside the OMOP allowlist")
        if not re.fullmatch("[a-z][a-z0-9_]*", table):
            raise ValueError("Invalid table identifier")
        return f"{self.root}/Tables/{schema}/{table}"

    def read(self, schema, table):
        return self.spark.read.format("delta").load(self.path(schema, table))

    def history(self, path):
        return self.spark.sql(f"DESCRIBE HISTORY delta.`{path}`").select(
            "version", "userMetadata"
        ).orderBy(F.desc("version")).first()

    def json_read(self, path):
        if not self.utils.fs.exists(path):
            return None
        return json.loads(self.utils.fs.head(path, 1048576))

    def json_write(self, path, payload):
        self.utils.fs.put(path, json.dumps(payload, sort_keys=True, default=iso_json), True)

    def check(self, name, invalid, structural=True):
        count = invalid.count() if hasattr(invalid, "count") else int(invalid)
        status = "FAIL" if count and structural else ("INFO" if count else "PASS")
        self.metrics.append((name, count, status))
        if status == "FAIL":
            raise ValueError(f"OMOP validation failed: {name}; invalid_count={count}")

    def foreign(self, name, frame, column, target, target_column, zero=False):
        candidates = frame.select(F.col(column).alias("reference")).filter(
            F.col("reference").isNotNull()
        ).distinct()
        if zero:
            candidates = candidates.filter(F.col("reference") != 0)
        self.check(name, candidates.join(
            target.select(F.col(target_column).alias("reference")).distinct(),
            "reference", "left_anti",
        ))

    def write(self, schema, table, frame, specification=None):
        if specification:
            frame = standardize(frame, specification)
            for field in specification.split(","):
                name, kind = field.strip().split()
                if kind.endswith("!"):
                    self.check(f"{schema}.{table}.{name}.required", frame.filter(F.col(name).isNull()))
        target = self.path(schema, table)
        frame.write.format("delta").mode("overwrite").option(
            "overwriteSchema", "true"
        ).option("userMetadata", self.run_id).save(target)
        history = self.history(target)
        self.outputs.append((schema, table, frame.count(), int(history["version"]), self.run_id))
        return frame

    def state(self, value):
        frame = self.spark.createDataFrame(
            [(self.run_id, time.time_ns() // 1000, value, VERSION)],
            "run_id string,sequence long,state string,etl_version string",
        )
        frame.write.format("delta").mode("append").save(self.path("ops", "publication_state"))

    def snapshot(self):
        snapshot = self.json_read(self.snapshot_path)
        if snapshot and snapshot["source_lakehouse_id"] != self.source["id"]:
            raise ValueError("Pinned source changed; explicit OMOP reset required")
        if snapshot is None:
            versions = {}
            for name in SOURCE_TABLES:
                path = f"{self.source_root}/Tables/synthea/{name}"
                versions[name] = int(self.history(path)["version"])
            raw = self.spark.read.format("delta").option(
                "versionAsOf", versions["encounters"]
            ).load(f"{self.source_root}/Tables/synthea/encounters")
            maximum = raw.agg(F.max(F.to_date("start")).alias("d")).first()["d"]
            if maximum is None:
                raise ValueError("No dated encounters available; cannot select assessment date")
            requested = str(self.config.omop_assessment_date).strip()
            chosen = date.fromisoformat(requested) if requested else maximum
            snapshot = {
                "source_lakehouse_id": self.source["id"], "versions": versions,
                "assessment_date": chosen.isoformat(), "etl_version": VERSION,
            }
            self.json_write(self.snapshot_path, snapshot)
        self.as_of = date.fromisoformat(snapshot["assessment_date"])
        requested = str(self.config.omop_assessment_date).strip()
        if requested and requested != snapshot["assessment_date"]:
            raise ValueError("Assessment date differs from pinned snapshot")
        for name, version in snapshot["versions"].items():
            self.source_frames[name] = self.spark.read.format("delta").option(
                "versionAsOf", version
            ).load(f"{self.source_root}/Tables/synthea/{name}")
            self.check(
                f"{name}.source_columns",
                len(SOURCE_COLUMNS[name] - set(self.source_frames[name].columns)),
            )
        rows = [
            (name, int(version), self.source_frames[name].count(),
             self.source_frames[name].schema.json(), self.as_of)
            for name, version in snapshot["versions"].items()
        ]
        self.write("ops", "source_inventory", self.spark.createDataFrame(
            rows, "table_name string,delta_version long,row_count long,schema_json string,assessment_date date"
        ))

    def baseline(self):
        state = self.spark.read.format("delta").load(
            f"{self.gold_root}/Tables/scorecard/publication_state"
        ).orderBy(F.desc("loaded_at")).first()
        if state is None or state["publication_state"] != "COMPLETE":
            raise ValueError("Latest baseline Gold publication is not complete")
        rows = []
        for folder in self.utils.fs.ls(f"{self.gold_root}/Tables"):
            if not folder.isDir:
                continue
            for table in self.utils.fs.ls(folder.path):
                if table.isDir and self.utils.fs.exists(f"{table.path.rstrip('/')}/_delta_log"):
                    history = self.history(table.path.rstrip("/"))
                    rows.append((table.path.rstrip("/"), int(history["version"])))
        if not rows:
            raise ValueError("Baseline Gold must be initialized before the OMOP extension")
        return rows

    def athena_root(self):
        root = str(self.config.omop_athena_url).rstrip("/")
        if not re.fullmatch(r"https://[a-z0-9]+\.blob\.core\.windows\.net/[a-z0-9-]+", root):
            raise ValueError("Athena URL must be an unsigned Azure Blob container URL")
        return root

    def athena_preflight(self):
        root = self.athena_root()
        headers = {
            "Authorization": f"Bearer {self.utils.credentials.getToken('storage')}",
            "x-ms-version": "2021-06-08",
        }
        try:
            response = requests.head(
                f"{root}/{PACKAGE_FILES[0]}.csv", headers=headers,
                allow_redirects=False, timeout=(30, 60),
            )
        except requests.RequestException:
            raise ValueError(
                "Athena access preflight could not connect. Check storage networking "
                "and connectivity from the Fabric runtime before retrying notebook 06."
            ) from None
        status = response.status_code
        response.close()
        if status == 403:
            account = root.removeprefix("https://").split(".", 1)[0]
            raise ValueError(
                f"Athena access preflight failed: HTTP 403 (Forbidden). Reminder: "
                f"enable Public network access on storage account '{account}' "
                "(Azure Portal > Networking), allow the Fabric runtime, then retry notebook 06. "
                "Keep anonymous blob access disabled. If HTTP 403 persists, verify the runtime "
                "identity has Storage Blob Data Reader access. No networking settings were changed."
            ) from None
        if status != 200:
            raise ValueError(
                f"Athena access preflight failed: HTTP {status}. Check the configured "
                "Athena location and runtime read access before retrying notebook 06."
            ) from None

    def vocabulary(self):
        root = self.athena_root()
        previous = self.json_read(self.package_path)
        manifest = {"vocabulary_version": str(self.config.omop_vocabulary_version), "files": {}}
        self.utils.fs.mkdirs(f"{self.files}/athena")
        with tempfile.TemporaryDirectory(prefix="omop-athena-") as temporary:
            for name in PACKAGE_FILES:
                filename = f"{name}.csv"
                headers = {
                    "Authorization": f"Bearer {self.utils.credentials.getToken('storage')}",
                    "x-ms-version": "2021-06-08",
                }
                response = requests.get(f"{root}/{quote(filename)}", headers=headers,
                                        stream=True, timeout=(30, 120))
                if response.status_code != 200:
                    response.close()
                    raise ValueError(f"Authenticated Athena download denied: {name}; HTTP {response.status_code}")
                digest, size = hashlib.sha256(), 0
                local = Path(temporary) / filename
                with response, local.open("wb") as stream:
                    for chunk in response.iter_content(8 * 1024 * 1024):
                        digest.update(chunk)
                        size += len(chunk)
                        stream.write(chunk)
                manifest["files"][filename] = {"sha256": digest.hexdigest(), "bytes": size}
                if previous and manifest["files"][filename] != previous["files"].get(filename):
                    raise ValueError("Athena content changed; explicit OMOP reset required")
                with local.open(encoding="utf-8-sig", newline="") as stream:
                    header = next(csv.reader(stream, delimiter="\t"))
                if len(header) < 2 or len(header) != len(set(header)):
                    raise ValueError(f"Invalid tab-delimited Athena header: {name}")
                known = VOCAB_SCHEMAS.get(name)
                if known and [field.split()[0] for field in known.split(",")] != header:
                    raise ValueError(f"Athena header does not match pinned schema: {name}")
                schema = known or ",".join(
                    f"{column} {'long' if column in {'concept_id', 'concept_id_1', 'concept_id_2'} else 'string'}"
                    for column in header
                )
                target = f"{self.files}/athena/{filename}"
                self.utils.fs.cp(local.as_uri(), target, True)
                frame = self.spark.read.schema(schema).option(
                    "header", True
                ).option("sep", "\t").option("dateFormat", "yyyyMMdd").option(
                    "mode", "FAILFAST"
                ).option("enforceSchema", False).csv(target)
                self.write("vocab", name.lower(), frame)
                self.vocab[name] = self.read("vocab", name.lower())
                local.unlink()
        verify_manifest(previous, manifest)
        concepts = self.vocab["CONCEPT"]
        self.concept_checks(concepts)
        for name, column in (
            ("VOCABULARY", "vocabulary_id"), ("DOMAIN", "domain_id"),
            ("CONCEPT_CLASS", "concept_class_id"), ("RELATIONSHIP", "relationship_id"),
        ):
            self.check(f"{name}.primary_key", self.vocab[name].groupBy(column).count().filter(
                (F.col(column).isNull()) | (F.col("count") > 1)
            ))
        actual = {row["vocabulary_id"] for row in concepts.select("vocabulary_id").distinct().collect()}
        self.check("required_vocabularies", len(set(VOCABULARIES) - actual))
        version = self.vocab["VOCABULARY"].filter(
            F.col("vocabulary_id") == "None"
        ).select("vocabulary_version").first()
        self.check("vocabulary_version", version is None or version[0] != manifest["vocabulary_version"])
        self.foreign("concept_domain", concepts, "domain_id", self.vocab["DOMAIN"], "domain_id")
        self.foreign("concept_vocabulary", concepts, "vocabulary_id", self.vocab["VOCABULARY"], "vocabulary_id")
        self.foreign("concept_class", concepts, "concept_class_id", self.vocab["CONCEPT_CLASS"], "concept_class_id")
        for name, columns in {
            "VOCABULARY": ["vocabulary_concept_id"], "DOMAIN": ["domain_concept_id"],
            "CONCEPT_CLASS": ["concept_class_concept_id"], "RELATIONSHIP": ["relationship_concept_id"],
            "CONCEPT_RELATIONSHIP": ["concept_id_1", "concept_id_2"],
            "CONCEPT_ANCESTOR": ["ancestor_concept_id", "descendant_concept_id"],
            "CONCEPT_SYNONYM": ["concept_id", "language_concept_id"],
            "DRUG_STRENGTH": ["drug_concept_id", "ingredient_concept_id", "amount_unit_concept_id",
                              "numerator_unit_concept_id", "denominator_unit_concept_id"],
            "PACK_CONTENT": ["pack_concept_id", "drug_concept_id"],
            "CONCEPT_METADATA": ["concept_id"],
            "CONCEPT_RELATIONSHIP_METADATA": ["concept_id_1", "concept_id_2"],
        }.items():
            for column in columns:
                if column in self.vocab[name].columns:
                    self.foreign(f"{name}.{column}", self.vocab[name], column, concepts, "concept_id", True)
        self.foreign("relationship_id", self.vocab["CONCEPT_RELATIONSHIP"], "relationship_id",
                     self.vocab["RELATIONSHIP"], "relationship_id")
        self.foreign("reverse_relationship_id", self.vocab["RELATIONSHIP"], "reverse_relationship_id",
                     self.vocab["RELATIONSHIP"], "relationship_id")
        self.check("ancestor_bounds", self.vocab["CONCEPT_ANCESTOR"].filter(
            "min_levels_of_separation IS NULL OR max_levels_of_separation IS NULL "
            "OR min_levels_of_separation < 0 OR max_levels_of_separation < min_levels_of_separation"
        ))
        for name, frame in self.vocab.items():
            if {"valid_start_date", "valid_end_date"} <= set(frame.columns):
                self.check(f"{name}.validity_dates", frame.filter(
                    "valid_start_date IS NULL OR valid_end_date IS NULL OR valid_end_date < valid_start_date"
                ))
        self.json_write(self.package_path, manifest)
        self.mapping = terminology_map(concepts, self.vocab["CONCEPT_RELATIONSHIP"], self.as_of)
        self.write("workshop", "terminology_map", self.mapping)
        self.mapping = self.read("workshop", "terminology_map")

    def concept_checks(self, concepts):
        self.check("concept_id_unique", concepts.groupBy("concept_id").count().filter("count > 1"))
        self.check("concept_required", concepts.filter(
            "concept_id IS NULL OR concept_code IS NULL OR domain_id IS NULL OR vocabulary_id IS NULL "
            "OR concept_name IS NULL OR concept_class_id IS NULL"
        ))
        # OMOP identifies concepts by concept_id; vocabulary source codes can be reused.
        self.check("concept_code_reuse", active(concepts, self.as_of).groupBy(
            "vocabulary_id", "concept_code"
        ).count().filter("count > 1"), structural=False)

    def col(self, frame, name, kind="string"):
        return F.col(name).cast(kind) if name in frame.columns else F.lit(None).cast(kind)

    def cdm(self, name, frame):
        self.write("cdm", name, frame, SCHEMAS[name])
        result = self.read("cdm", name)
        primary = "person_id" if name == "death" else f"{name}_id"
        self.check(f"{name}.unique", result.groupBy(primary).count().filter("count > 1"))
        self.check(f"{name}.positive_id", result.filter(F.col(primary) <= 0))
        return result

    def demographic(self, frame, source_column, vocabulary):
        codes = self.vocab["CONCEPT"].filter(
            (F.col("vocabulary_id") == vocabulary) & (F.col("standard_concept") == "S")
        )
        current = active(codes, self.as_of)
        codes = current.select(
            F.lower("concept_code").alias("_demo_code"),
            F.col("concept_id").alias("_demo_concept"),
        )
        controlled_names = {
            "Race": {
                "white": "White", "black": "Black or African American", "asian": "Asian",
                "native": "American Indian or Alaska Native",
                "hawaiian": "Native Hawaiian or Other Pacific Islander",
            },
            "Ethnicity": {
                "hispanic": "Hispanic or Latino", "nonhispanic": "Not Hispanic or Latino",
            },
            "Gender": {},
        }[vocabulary]
        for source_value, target_name in controlled_names.items():
            codes = codes.unionByName(current.filter(F.col("concept_name") == target_name).select(
                F.lit(source_value).alias("_demo_code"),
                F.col("concept_id").alias("_demo_concept"),
            ))
        codes = codes.distinct()
        self.check(f"{vocabulary}.ambiguous_demographic", codes.groupBy("_demo_code").count().filter("count > 1"))
        return frame.join(
            codes, F.lower(F.col(source_column)) == codes._demo_code, "left"
        ).withColumn(f"{source_column}_concept", F.coalesce("_demo_concept", F.lit(0))).drop(
            "_demo_code", "_demo_concept"
        )

    def context(self):
        patients = self.source_frames["patients"]
        self.check("patient_business_key", patients.filter("id IS NULL OR birthdate IS NULL"))
        self.check("patient_unique_source", patients.groupBy("id").count().filter("count > 1"))
        patients = patients.withColumn("person_id", key("synthea.person", F.col("id")))
        patients = self.demographic(patients, "gender", "Gender")
        patients = self.demographic(patients, "race", "Race")
        patients = self.demographic(patients, "ethnicity", "Ethnicity")
        locations = patients.select(
            key("synthea.location", F.col("id")).alias("location_id"),
            F.col("id").alias("location_source_value"),
            *[self.col(patients, name).alias(name) for name in ("city", "zip")],
            F.when(F.col("state") == self.config.synthea_state,
                   F.lit(self.config.synthea_state_abbreviation)).otherwise(
                self.col(patients, "state")
            ).alias("state"),
            self.col(patients, "address").alias("address_1"),
            self.col(patients, "lat", "double").alias("latitude"),
            self.col(patients, "lon", "double").alias("longitude"),
        )
        self.cdm("location", locations)
        self.person = self.cdm("person", patients.select(
            "person_id", F.col("gender_concept").alias("gender_concept_id"),
            F.year("birthdate").alias("year_of_birth"), F.month("birthdate").alias("month_of_birth"),
            F.dayofmonth("birthdate").alias("day_of_birth"),
            F.col("race_concept").alias("race_concept_id"), F.col("ethnicity_concept").alias("ethnicity_concept_id"),
            key("synthea.location", F.col("id")).alias("location_id"),
            F.col("id").alias("person_source_value"),
            *[F.col(name).alias(f"{name}_source_value") for name in ("gender", "race", "ethnicity")],
        ))
        self.cdm("death", patients.filter(F.col("deathdate").isNotNull()).select(
            "person_id", F.col("deathdate").alias("death_date"),
        ))
        organizations = self.source_frames["organizations"]
        # Shared organizations recur across market exports; collapse identical mapped payloads only.
        self.cdm("care_site", organizations.select(
            key("synthea.care_site", F.col("id")).alias("care_site_id"),
            F.col("name").alias("care_site_name"), F.col("id").alias("care_site_source_value"),
            F.lit(0).alias("place_of_service_concept_id"),
        ).dropDuplicates())
        providers = self.source_frames["providers"]
        self.cdm("provider", providers.select(
            key("synthea.provider", F.col("id")).alias("provider_id"),
            self.col(providers, "name").alias("provider_name"),
            self.col(providers, "npi").alias("npi"),
            F.col("id").alias("provider_source_value"),
            self.col(providers, "speciality").alias("specialty_source_value"),
            F.when(F.col("organization").isNotNull(), key("synthea.care_site", F.col("organization"))).alias("care_site_id"),
        ))
        encounters = self.source_frames["encounters"]
        self.check("encounter_unique_source", encounters.groupBy("id").count().filter("count > 1"))
        visit_codes = F.create_map(*[F.lit(value) for pair in (
            ("inpatient", "IP"), ("outpatient", "OP"), ("ambulatory", "OP"),
            ("wellness", "OP"), ("urgentcare", "OP"), ("emergency", "ER"),
        ) for value in pair])
        encounters = encounters.withColumn(
            "_visit_code", visit_codes[F.lower("encounterclass")]
        )
        visit_lookup = active(self.vocab["CONCEPT"], self.as_of).filter(
            (F.col("vocabulary_id") == "Visit") & (F.col("domain_id") == "Visit")
            & (F.col("standard_concept") == "S")
        ).select(F.col("concept_code").alias("_visit_code"),
                 F.col("concept_id").alias("_visit_concept"))
        encounters = encounters.join(visit_lookup, "_visit_code", "left")
        visits = encounters.select(
            key("synthea.visit", F.col("id")).alias("visit_occurrence_id"),
            key("synthea.person", F.col("patient")).alias("person_id"),
            F.col("start").cast("timestamp").alias("visit_start_datetime"),
            F.to_date("start").alias("visit_start_date"),
            F.to_date(F.coalesce("stop", "start")).alias("visit_end_date"),
            F.col("stop").cast("timestamp").alias("visit_end_datetime"),
            F.col("encounterclass").alias("visit_source_value"),
            F.coalesce("_visit_concept", F.lit(0)).alias("visit_concept_id"),
            F.lit(0).alias("visit_type_concept_id"),
            F.when(F.col("provider").isNotNull(), key("synthea.provider", F.col("provider"))).alias("provider_id"),
            F.when(F.col("organization").isNotNull(), key("synthea.care_site", F.col("organization"))).alias("care_site_id"),
        )
        self.visits = self.cdm("visit_occurrence", visits)
        self.check("unknown_visit_class_concepts", self.visits.filter("visit_concept_id = 0"), False)
        self.write("workshop", "visit_crosswalk", encounters.select(
            F.col("id").alias("synthea_encounter_id"),
            key("synthea.visit", F.col("id")).alias("visit_occurrence_id"),
        ))
        self.check("visit_date_order", self.visits.filter("visit_end_date < visit_start_date"))
        coverage = self.visits.groupBy("person_id").agg(
            F.min("visit_start_date").alias("observation_period_start_date"),
            F.max("visit_end_date").alias("observation_period_end_date"),
        ).withColumn("observation_period_id", key("synthea.period", F.col("person_id"))).withColumn(
            "period_type_concept_id", F.lit(0)
        )
        self.cdm("observation_period", coverage)
        self.write("workshop", "coverage_assertion", coverage.select("person_id").withColumn(
            "coverage_basis", F.lit("event_derived_not_complete_history")
        ).withColumn("screening_coverage_proven", F.lit(False)))
        self.write("workshop", "person_crosswalk", patients.select(
            "person_id", F.col("id").alias("synthea_patient_id")
        ))

    def clinical_events(self):
        all_frames = []
        quarantine_frames, quality_rows = [], []
        fallback = {
            "conditions": ("SNOMED", "Condition"), "medications": ("RxNorm", "Drug"),
            "immunizations": ("CVX", "Drug"), "procedures": ("SNOMED", "Procedure"),
            "observations": ("LOINC", "Measurement"),
        }
        for name, (default_system, default_domain) in fallback.items():
            source = self.source_frames[name]
            date_column = "date" if name in {"immunizations", "observations"} else "start"
            content = [column for column in sorted(source.columns) if not column.startswith("_")
                       and column not in {"loaded_at", "source_release", "generation_version"}]
            source = source.withColumn("_business", F.to_json(F.struct(*content)))
            self.check(f"{name}.source_id_collision", source.withColumn(
                "_event_key", key(f"synthea.event.{name}", F.col("_business"))
            ).groupBy("_event_key").agg(
                F.countDistinct("_business").alias("business_keys")
            ).filter("business_keys > 1"))
            raw = source.count()
            source = source.dropDuplicates(["_business"])
            normalized = source.select(
                key(f"synthea.event.{name}", F.col("_business")).alias("source_event_id"),
                F.lit(name).alias("source_table"),
                key("synthea.person", F.col("patient")).alias("person_id"),
                F.when(F.col("encounter").isNotNull(), key("synthea.visit", F.col("encounter"))).alias("visit_occurrence_id"),
                self.col(source, date_column, "timestamp").alias("event_datetime"),
                self.col(source, "stop", "timestamp").alias("end_datetime"),
                F.col("code").cast("string").alias("source_code"),
                (canonical_system(F.col("system")) if "system" in source.columns
                 else F.lit(default_system)).alias("vocabulary_id"),
                self.col(source, "value").alias("source_value"),
                self.col(source, "units").alias("unit_source_value"),
                F.lit(default_domain).alias("fallback_domain"),
            ).withColumn("event_date", F.to_date("event_datetime"))
            self.check(f"{name}.person_required", normalized.filter(F.col("person_id").isNull()))
            invalid_interval = F.coalesce(
                F.col("end_datetime") < F.col("event_datetime"), F.lit(False)
            )
            quarantined = normalized.filter(invalid_interval)
            quarantined_count = quarantined.count()
            self.check(f"{name}.quarantined_date_ranges", quarantined_count, False)
            quarantine_frames.append(quarantined.select(
                "source_table", "source_event_id", "person_id", "visit_occurrence_id",
                "source_code", "vocabulary_id", "event_datetime", "end_datetime",
            ).withColumn("reason_code", F.lit("end_before_start")).withColumn(
                "run_id", F.lit(self.run_id)
            ))
            normalized = normalized.filter(~invalid_interval)
            accepted_count = normalized.count()
            deduplicated_count = accepted_count + quarantined_count
            quality_rows.append((name, raw, deduplicated_count, accepted_count, quarantined_count))
            mapped = normalized.join(
                self.mapping, (normalized.vocabulary_id == self.mapping.vocabulary_id)
                & (normalized.source_code == self.mapping.concept_code), "left"
            ).select(
                *[normalized[column] for column in normalized.columns],
                F.coalesce(self.mapping.source_concept_id, F.lit(0)).alias("source_concept_id"),
                F.coalesce(self.mapping.target_concept_id, F.lit(0)).alias("concept_id"),
                F.coalesce(self.mapping.target_domain, normalized.fallback_domain).alias("domain_id"),
            )
            self.check(f"{name}.event_dates", mapped.filter(F.col("event_date").isNull()))
            self.write("ops", f"{name}_reconciliation", mapped.groupBy(
                "source_table", "vocabulary_id", "domain_id"
            ).agg(
                F.countDistinct("source_event_id").alias("source_events"),
                F.count("*").alias("mapped_rows"),
                F.sum(F.when(F.col("concept_id") == 0, 1).otherwise(0)).alias("unmapped_rows"),
            ).withColumn("raw_rows", F.lit(raw)).withColumn(
                "deduplicated_rows", F.lit(deduplicated_count)
            ).withColumn("accepted_source_events", F.lit(accepted_count)).withColumn(
                "quarantined_source_events", F.lit(quarantined_count)
            ))
            all_frames.append(mapped)
        quarantine = quarantine_frames[0]
        for frame in quarantine_frames[1:]:
            quarantine = quarantine.unionByName(frame)
        self.write("workshop", "event_quarantine", quarantine)
        self.write("ops", "event_quality", self.spark.createDataFrame(
            quality_rows,
            "source_table string,source_rows long,deduplicated_source_events long,"
            "accepted_source_events long,quarantined_source_events long",
        ))
        events = all_frames[0]
        for frame in all_frames[1:]:
            events = events.unionByName(frame)
        units = active(self.vocab["CONCEPT"], self.as_of).filter(
            (F.col("vocabulary_id") == "UCUM") & (F.col("standard_concept") == "S")
        ).groupBy("concept_code").agg(F.min("concept_id").alias("unit_concept_id"))
        events = events.join(units, events.unit_source_value == units.concept_code, "left").drop(
            "concept_code"
        ).withColumn("unit_concept_id", F.coalesce("unit_concept_id", F.lit(0)))
        self.write("workshop", "event_evidence", events)
        self.events = self.read("workshop", "event_evidence")
        events = self.events
        self.check("unsupported_target_domains", events.filter(
            ~F.col("domain_id").isin("Condition", "Drug", "Procedure", "Measurement", "Observation")
        ), False)
        crosswalks = []
        for domain, table, prefix, start, end in [
            ("Condition", "condition_occurrence", "condition", "condition_start", "condition_end"),
            ("Drug", "drug_exposure", "drug", "drug_exposure_start", "drug_exposure_end"),
            ("Procedure", "procedure_occurrence", "procedure", "procedure", "procedure_end"),
            ("Measurement", "measurement", "measurement", "measurement", None),
            ("Observation", "observation", "observation", "observation", None),
        ]:
            frame = events.filter(F.col("domain_id") == domain)
            values = [
                key(f"synthea.target.{table}", F.col("source_event_id"), F.col("concept_id")).alias(f"{table}_id"),
                "person_id", "visit_occurrence_id",
                F.col("concept_id").alias(f"{prefix}_concept_id"),
                F.to_date("event_datetime").alias(f"{start}_date"),
                F.col("event_datetime").alias(f"{start}_datetime"),
                F.lit(0).alias(f"{prefix}_type_concept_id"),
                F.col("source_code").alias(f"{prefix}_source_value"),
                F.col("source_concept_id").alias(f"{prefix}_source_concept_id"),
            ]
            if end:
                end_value = F.coalesce("end_datetime", "event_datetime") if domain == "Drug" else F.col("end_datetime")
                values += [F.to_date(end_value).alias(f"{end}_date"), end_value.alias(f"{end}_datetime")]
            if domain in {"Measurement", "Observation"}:
                values += [
                    F.expr("try_cast(source_value as double)").alias("value_as_number"),
                    F.col("source_value").alias("value_source_value"),
                    "unit_source_value", "unit_concept_id",
                ]
                if domain == "Observation":
                    values.append(F.col("source_value").alias("value_as_string"))
            self.cdm(table, frame.select(*values))
            crosswalks.append(frame.select(
                "source_event_id", "source_table", "person_id",
                F.lit(table).alias("target_table"),
                key(f"synthea.target.{table}", F.col("source_event_id"),
                    F.col("concept_id")).alias("target_event_id"),
                "concept_id",
            ))
        crosswalk = crosswalks[0]
        for frame in crosswalks[1:]:
            crosswalk = crosswalk.unionByName(frame)
        self.write("workshop", "event_target_crosswalk", crosswalk)

    def core_checks(self):
        person = self.read("cdm", "person").withColumn(
            "_birth_date", F.make_date("year_of_birth", "month_of_birth", "day_of_birth")
        )
        visits = self.read("cdm", "visit_occurrence")
        for table in SCHEMAS:
            frame = self.read("cdm", table)
            if "person_id" in frame.columns and table != "person":
                self.foreign(f"{table}.person", frame, "person_id", person, "person_id")
            if "visit_occurrence_id" in frame.columns and table != "visit_occurrence":
                self.foreign(f"{table}.visit", frame, "visit_occurrence_id", visits, "visit_occurrence_id")
                links = frame.filter(F.col("visit_occurrence_id").isNotNull()).select(
                    "visit_occurrence_id", "person_id"
                )
                self.check(f"{table}.visit_person", links.join(
                    visits.select("visit_occurrence_id", "person_id"),
                    ["visit_occurrence_id", "person_id"], "left_anti",
                ))
            for column, target in (("provider_id", "provider"), ("care_site_id", "care_site"),
                                   ("location_id", "location")):
                if column in frame.columns and target != table:
                    self.foreign(f"{table}.{column}", frame, column, self.read("cdm", target), column)
            for column in frame.columns:
                if column.endswith("_concept_id"):
                    self.foreign(f"{table}.{column}", frame, column,
                                 self.vocab["CONCEPT"], "concept_id", True)
            for start, end in [
                ("condition_start_date", "condition_end_date"),
                ("drug_exposure_start_date", "drug_exposure_end_date"),
                ("procedure_date", "procedure_end_date"),
            ]:
                if start in frame.columns and end in frame.columns:
                    self.check(f"{table}.date_order", frame.filter(F.col(end) < F.col(start)))
        deaths = self.read("cdm", "death").join(person, "person_id")
        self.check("death_before_birth", deaths.filter(F.col("death_date") < F.col("_birth_date")))
        self.check("event_before_birth", self.events.join(
            person.select("person_id", "_birth_date"), "person_id"
        ).filter(F.col("event_date") < F.col("_birth_date")))

    def scenarios(self):
        seeds = [(track, name, "SNOMED", code) for track, name, code in CANDIDATES]
        seeds += [(-1, name, vocabulary, code) for name, vocabulary, code in EXTRA_SETS]
        catalog = self.spark.createDataFrame(
            seeds, "track int,candidate string,vocabulary_id string,seed_code string"
        )
        roots = catalog.join(
            self.mapping,
            (catalog.vocabulary_id == self.mapping.vocabulary_id)
            & (catalog.seed_code == self.mapping.concept_code),
        ).select(
            catalog.track, catalog.candidate, catalog.vocabulary_id, catalog.seed_code,
            self.mapping.target_concept_id.alias("root_concept_id"),
            self.mapping.target_domain.alias("domain_id"),
        )
        ancestors = self.vocab["CONCEPT_ANCESTOR"]
        expanded = roots.join(
            ancestors, roots.root_concept_id == ancestors.ancestor_concept_id
        ).select(
            roots.track, roots.candidate, roots.domain_id,
            ancestors.descendant_concept_id.alias("concept_id"),
        ).unionByName(roots.select(
            "track", "candidate", "domain_id", F.col("root_concept_id").alias("concept_id")
        )).distinct()
        standards = active(self.vocab["CONCEPT"], self.as_of).filter(
            F.col("standard_concept") == "S"
        ).select("concept_id", "domain_id")
        sets = expanded.join(standards, ["concept_id", "domain_id"]).distinct()
        self.write("workshop", "concept_set", sets.withColumn(
            "definition_version", F.lit(VERSION)
        ).withColumn("vocabulary_version", F.lit(str(self.config.omop_vocabulary_version))))
        self.write("workshop", "candidate_catalog", catalog)
        evidence = self.events.filter(F.col("event_date") <= F.lit(self.as_of)).join(
            sets.filter(F.col("track") >= 0), ["concept_id", "domain_id"]
        )
        members = evidence.filter(F.col("domain_id") == "Condition").groupBy(
            "track", "candidate", "person_id"
        ).agg(
            F.min("event_date").alias("index_date"),
            F.countDistinct("source_event_id").alias("recorded_condition_events"),
        ).withColumn("assessment_date", F.lit(self.as_of)).withColumn(
            "definition_version", F.lit(VERSION)
        )
        self.write("workshop", "cohort_membership", members)
        self.write("workshop", "cohort_evidence", evidence.select(
            "track", "candidate", "person_id", "source_event_id", "source_table",
            "event_date", "concept_id", "domain_id", "visit_occurrence_id",
        ).distinct())
        population = self.person.count()
        profiles = []
        for track, candidate, _ in CANDIDATES:
            group = members.filter((F.col("track") == track) & (F.col("candidate") == candidate))
            matched = evidence.filter(
                (F.col("track") == track) & (F.col("candidate") == candidate)
                & (F.col("domain_id") == "Condition")
            )
            people = group.select("person_id").distinct()
            person_count = people.count()
            concept_count = sets.filter(
                (F.col("track") == track) & (F.col("candidate") == candidate)
                & (F.col("domain_id") == "Condition")
            ).count()
            linked_visits = self.visits.join(people, "person_id")
            inpatient_count = linked_visits.filter(
                F.lower("visit_source_value") == "inpatient"
            ).select("visit_occurrence_id").distinct().count()
            event_count = matched.select("source_event_id").distinct().count()
            bounds = matched.agg(F.min("event_date"), F.max("event_date")).first()
            status = "unavailable" if not person_count or not concept_count else (
                "limited" if track in {2, 3} else "supported"
            )
            reason = "no_resolved_condition_set_or_recorded_cases" if status == "unavailable" else (
                "diagnosis_and_inpatient_exploration_only_no_complete_followup" if track == 2 else
                "recorded_cancer_only_no_proven_screening_eligibility_or_intent" if track == 3 else
                "recorded_diagnosis_cohort_only"
            )
            profiles.append((
                track, candidate, population, concept_count, person_count, event_count,
                inpatient_count, bounds[0], bounds[1], status, reason, self.as_of,
            ))
        register = self.spark.createDataFrame(
            profiles,
            "track int,candidate string,population long,concept_count long,person_count long,"
            "event_count long,inpatient_visit_count long,first_evidence date,last_evidence date,"
            "readiness string,reason string,assessment_date date",
        ).withColumn("eligibility_count", F.lit(None).cast("long")).withColumn(
            "exclusion_count", F.lit(None).cast("long")
        ).withColumn("unknown_eligibility_count", F.lit(None).cast("long")).withColumn(
            "count_basis", F.lit("recorded_diagnosis; clinical eligibility/exclusions not assessed")
        ).withColumn(
            "prohibited_claims", F.lit(
                "No clinical severity/staging/effectiveness, validated CMS measures, "
                "screening eligibility, caregiver burden, or cross-AMC performance inference"
            )
        ).withColumn("definition_version", F.lit(VERSION)).withColumn(
            "reference_check_version", F.lit(VERSION)
        ).withColumn(
            "permissible_demo",
            F.when(F.col("readiness") == "unavailable", F.lit("none_without_additional_evidence"))
            .otherwise(F.lit("recorded_diagnosis_and_recorded_utilization_exploration")),
        ).withColumn(
            "missing_evidence",
            F.when(F.col("readiness") == "unavailable", F.col("reason"))
            .when(F.col("track") == 2, F.lit("transfer_index_censoring_and_complete_followup_not_assessed"))
            .when(F.col("track") == 3, F.lit("screening_eligibility_intent_exclusions_and_coverage_unproven"))
            .otherwise(F.lit("clinical_severity_outcomes_and_complete_followup_not_assessed")),
        ).withColumn("dependency", F.lit("organizer_review_of_recorded_evidence_and_selected_rules"))
        self.write("workshop", "candidate_readiness", register)
        available = self.events.filter(F.col("event_date") <= F.lit(self.as_of)).join(
            members.select("track", "candidate", "person_id"), "person_id"
        )
        self.write("workshop", "candidate_evidence_inventory", available.groupBy(
            "track", "candidate", "source_table", "domain_id", "concept_id", "unit_source_value",
        ).agg(
            F.countDistinct("person_id").alias("people_with_recorded_evidence"),
            F.countDistinct("source_event_id").alias("recorded_source_events"),
            F.min("event_date").alias("first_evidence"),
            F.max("event_date").alias("last_evidence"),
        ).withColumn(
            "evidence_scope", F.lit("person_linked_availability_only_not_disease_specific_or_complete_history")
        ).withColumn("definition_version", F.lit(VERSION)))
        totals = members.agg(
            F.countDistinct("person_id").alias("unique_people"),
        ).crossJoin(evidence.agg(F.countDistinct("source_event_id").alias("unique_source_events")))
        self.write("workshop", "overall_cohort_totals", totals)
        choices = [name for track, name, _ in CANDIDATES if track == 1]
        choices = ["t2d", *[name for name in choices if name != "t2d"]]
        supported = {row["candidate"] for row in register.filter(
            (F.col("track") == 1) & (F.col("readiness") == "supported")
        ).select("candidate").collect()}
        selected = next((name for name in choices if name in supported), None)
        if selected is None:
            raise ValueError("No supported shared-data cohort; organizer input required before readiness")
        selected_members = members.filter(
            (F.col("track") == 1) & (F.col("candidate") == selected)
        )
        self.write("workshop", "selected_cohort", selected_members)
        self.write("workshop", "scenario_selection", self.spark.createDataFrame(
            [(selected, json.dumps([name for name in choices if name in supported and name != selected]),
              "proposed_pending_organizer_review", self.as_of)],
            "candidate string,fallbacks_json string,selection_status string,assessment_date date",
        ))
        # A second analysis reuses membership, without calling event absence a
        # clinical outcome or inferring complete follow-up.
        utilization = self.visits.filter(F.col("visit_start_date") <= F.lit(self.as_of)).join(
            selected_members.select("person_id"), "person_id"
        ).groupBy(F.year("visit_start_date").alias("calendar_year"), "visit_source_value").agg(
            F.countDistinct("person_id").alias("people_with_recorded_visit"),
            F.countDistinct("visit_occurrence_id").alias("recorded_visits"),
        )
        self.write("workshop", "selected_cohort_utilization", utilization)
        labs = self.events.filter(
            (F.col("domain_id") == "Measurement")
            & (F.col("event_date") <= F.lit(self.as_of))
        ).join(
            sets.filter(F.col("candidate") == "hba1c").select("concept_id").distinct(),
            "concept_id",
        ).join(selected_members.select("person_id"), "person_id")
        self.write("workshop", "selected_cohort_lab_coverage", labs.groupBy("unit_source_value").agg(
            F.countDistinct("person_id").alias("people_with_recorded_hba1c"),
            F.countDistinct("source_event_id").alias("recorded_hba1c_events"),
            F.sum(F.when(F.expr("try_cast(source_value as double)").isNotNull(), 1)
                  .otherwise(0)).alias("numeric_result_rows"),
        ))
        self.gold_crosswalk()
        return sets

    def gold_crosswalk(self):
        gold = self.spark.read.format("delta").load(
            f"{self.gold_root}/Tables/conformed/dim_patient"
        ).select(F.col("patient_id").alias("synthea_patient_id"), "patient_key")
        self.check("gold_patient_unique_source", gold.groupBy("synthea_patient_id").count().filter("count > 1"))
        source = self.read("workshop", "person_crosswalk")
        crosswalk = source.join(gold, "synthea_patient_id", "left")
        self.check("unresolved_gold_patient", crosswalk.filter(F.col("patient_key").isNull()), False)
        self.write("workshop", "gold_patient_crosswalk", crosswalk.withColumn(
            "crosswalk_status",
            F.when(F.col("patient_key").isNotNull(), "verified_source_identifier").otherwise("unresolved"),
        ))

    def fixture(self, sets):
        patients, events = screening_fixture()
        fits = sets.filter(F.col("candidate") == "fit").select(
            "concept_id", "domain_id"
        ).distinct().collect()
        if len(fits) != 1 or fits[0]["domain_id"] not in {"Measurement", "Observation", "Procedure"}:
            raise ValueError("FIT must resolve to exactly one supported standard concept")
        concept, domain = fits[0]["concept_id"], fits[0]["domain_id"]
        person_rows, periods, results = [], [], []
        for patient in patients:
            person_id = stable_id("fixture.person", patient["patient_id"])
            person_rows.append((
                person_id, patient["birthdate"].year, patient["birthdate"].month,
                patient["birthdate"].day, patient["patient_id"],
            ))
            periods.append((stable_id("fixture.period", patient["patient_id"]), person_id,
                            patient["coverage_start"], patient["coverage_end"], 0))
            classification, reason = classify_screening(
                patient, [event for event in events if event["patient_id"] == patient["patient_id"]]
            )
            if classification != patient["expected"]:
                raise ValueError("Fictional FIT reference result mismatch")
            results.append((person_id, date(2026, 10, 1), classification, reason, "fictional_fit_v1"))
        person = self.spark.createDataFrame(
            person_rows, "person_id long,year_of_birth int,month_of_birth int,day_of_birth int,person_source_value string"
        )
        for name in ("gender_concept_id", "race_concept_id", "ethnicity_concept_id"):
            person = person.withColumn(name, F.lit(0))
        self.check("fixture_person_namespace_collision", person.select("person_id").join(
            self.person.select("person_id"), "person_id",
        ))
        self.write("fixture", "person", person, SCHEMAS["person"])
        self.write("fixture", "observation_period", self.spark.createDataFrame(
            periods, "observation_period_id long,person_id long,observation_period_start_date date,"
            "observation_period_end_date date,period_type_concept_id long",
        ), SCHEMAS["observation_period"])
        self.write("fixture", "screening_evidence", self.spark.createDataFrame(
            [(stable_id("fixture.person", row["patient_id"]), row["eligibility"],
              row["coverage_start"], row["coverage_end"], row["expected"], "fictional_fit_v1")
             for row in patients],
            "person_id long,eligibility string,coverage_start date,coverage_end date,"
            "expected_classification string,provenance string",
        ))
        event_rows = [
            (stable_id("fixture.person", row["patient_id"]), row["event_id"], row["date"],
             row["intent"], row["status"], int(concept), domain, "fictional_fit_v1")
            for row in events
        ]
        event_frame = self.spark.createDataFrame(
            event_rows, "person_id long,source_event_id string,event_date date,"
            "intent string,status string,concept_id long,domain_id string,provenance string",
        )
        self.write("fixture", "screening_events", event_frame)
        table, prefix = {
            "Measurement": ("measurement", "measurement"),
            "Observation": ("observation", "observation"),
            "Procedure": ("procedure_occurrence", "procedure"),
        }[domain]
        clinical = event_frame.dropDuplicates(["source_event_id"]).select(
            "person_id", key(f"fixture.{table}", F.col("source_event_id")).alias(f"{table}_id"),
            F.col("concept_id").alias(f"{prefix}_concept_id"),
            F.col("event_date").alias(f"{prefix}_date"),
            F.lit(0).alias(f"{prefix}_type_concept_id"),
            F.lit("29771-3").alias(f"{prefix}_source_value"),
        )
        for destination in ("measurement", "observation", "procedure_occurrence"):
            output = clinical if destination == table else self.spark.createDataFrame(
                [], SCHEMAS[destination].replace("!", "")
            )
            self.write("fixture", destination, output, SCHEMAS[destination])
        assessment = self.spark.createDataFrame(
            results, "person_id long,assessment_date date,classification string,reason string,provenance string"
        )
        self.write("fixture", "screening_assessment", assessment)
        summary = assessment.groupBy("classification").count()
        expected = {"up_to_date": 3, "potential_gap": 2, "unknown": 3, "not_eligible": 2}
        actual = {row["classification"]: row["count"] for row in summary.collect()}
        self.check("fixture_expected_totals", actual != expected)
        self.write("fixture", "screening_summary", summary)
        numerator = actual["potential_gap"]
        denominator = numerator + actual["up_to_date"]
        self.write("fixture", "screening_gap_proportion", self.spark.createDataFrame(
            [(numerator, denominator, numerator / denominator,
              "assessable_eligible_only", "fictional_fit_v1")],
            "numerator long,denominator long,proportion double,denominator_basis string,provenance string",
        ))

    def ready(self):
        state = self.read("ops", "publication_state").orderBy(F.desc("sequence")).first()
        if state is None or state["state"] != "COMPLETE":
            raise ValueError("Latest OMOP publication is not complete")
        inventory = self.read("ops", "output_inventory")
        inventory_history = self.history(self.path("ops", "output_inventory"))
        if inventory_history["userMetadata"] != state["run_id"] or inventory.limit(1).count() != 1:
            raise ValueError("Current output inventory is missing or stale")
        rows = inventory.collect()
        expected = {
            (schema, table) for schema, tables in MANAGED_TABLES.items() for table in tables
            if (schema, table) not in {("ops", "publication_state"), ("ops", "output_inventory")}
        }
        if {(row["schema_name"], row["table_name"]) for row in rows} != expected or len(rows) != len(expected):
            raise ValueError("Required OMOP output inventory is incomplete or duplicated")
        for row in rows:
            if row["run_id"] != state["run_id"]:
                raise ValueError("Output inventory belongs to a different run")
            history = self.history(self.path(row["schema_name"], row["table_name"]))
            if history["version"] != row["delta_version"] or history["userMetadata"] != state["run_id"]:
                raise ValueError("An OMOP output changed after publication")
        return state["run_id"]

    def build(self):
        self.athena_preflight()
        self.spark.conf.set("spark.sql.session.timeZone", "UTC")
        for schema in ("cdm", "vocab", "workshop", "fixture", "ops"):
            self.spark.sql(f"CREATE SCHEMA IF NOT EXISTS `{schema}`")
        self.utils.fs.mkdirs(self.files)
        if self.utils.fs.exists(self.lock):
            raise ValueError("OMOP build lock exists; investigate before explicit reset")
        if not self.utils.fs.put(self.lock, self.run_id, False):
            raise ValueError("Unable to acquire OMOP build lock")
        self.locked = True
        timings = []
        try:
            self.state("IN_PROGRESS")
            before = self.baseline()
            for name, operation in (
                ("source_snapshot", self.snapshot), ("vocabulary", self.vocabulary),
                ("context", self.context), ("clinical_events", self.clinical_events),
                ("core_validation", self.core_checks),
            ):
                started = time.monotonic()
                operation()
                timings.append((name, float(time.monotonic() - started)))
            started = time.monotonic()
            sets = self.scenarios()
            timings.append(("scenario_assessment", float(time.monotonic() - started)))
            started = time.monotonic()
            self.fixture(sets)
            timings.append(("screening_fixture", float(time.monotonic() - started)))
            self.check("baseline_gold_unchanged", sorted(before) != sorted(self.baseline()))
            self.write("ops", "stage_timings", self.spark.createDataFrame(
                timings, "stage_name string,elapsed_seconds double"
            ))
            self.write("ops", "validation", self.spark.createDataFrame(
                self.metrics, "check_name string,invalid_count long,status string"
            ))
            self.write("ops", "build_summary", self.spark.createDataFrame(
                [(self.run_id, VERSION, CDM_VERSION, self.as_of,
                  float(time.monotonic() - self.started), len(self.metrics))],
                "run_id string,etl_version string,cdm_version string,assessment_date date,"
                "elapsed_seconds double,validation_checks long",
            ))
            inventory = self.spark.createDataFrame(
                self.outputs, "schema_name string,table_name string,row_count long,delta_version long,run_id string"
            )
            self.write("ops", "output_inventory", inventory)
            self.state("COMPLETE")
            return self.ready()
        except Exception:
            # Diagnostic writes may also fail; never expose row-bearing exceptions.
            try:
                self.state("FAILED")
                if self.metrics:
                    self.write("ops", "validation", self.spark.createDataFrame(
                        self.metrics, "check_name string,invalid_count long,status string"
                    ))
            except Exception:
                pass
            failed_checks = [
                f"{name} (invalid_count={count})"
                for name, count, status in self.metrics
                if status == "FAIL" and re.fullmatch(r"[A-Za-z0-9_.-]+", name)
                and isinstance(count, int) and count >= 0
            ]
            detail = f" Failed checks: {', '.join(failed_checks)}." if failed_checks else ""
            raise RuntimeError(
                f"OMOP publication failed; run_id={self.run_id}.{detail} "
                "Inspect approved Fabric diagnostics."
            ) from None
        finally:
            if self.locked:
                self.utils.fs.rm(self.lock, False)

    def reset(self, confirmation):
        if confirmation != f"RESET {self.config.omop_lakehouse_name}":
            raise ValueError("Exact OMOP destination reset confirmation is required")
        # Reset never enumerates/deletes a lakehouse root or an input workspace.
        for schema, names in MANAGED_TABLES.items():
            for name in names:
                path = self.path(schema, name)
                self.spark.sql(f"DROP TABLE IF EXISTS `{schema}`.`{name}`")
                if self.utils.fs.exists(path):
                    self.utils.fs.rm(path, True)
        for path in [self.snapshot_path, self.package_path, self.lock,
                     *[f"{self.files}/athena/{name}.csv" for name in PACKAGE_FILES]]:
            if self.utils.fs.exists(path):
                self.utils.fs.rm(path, False)

# MARKDOWN ********************

# ## Explicit dispatch
#
# Build validates independent publication state; `ready` verifies matching output
# versions before returning a run ID. Reset requires exactly
# `RESET OMOPLakehouse` (or the configured destination name), deletes only the
# runtime's explicit OMOP allowlist, and does not build automatically afterwards.
# Investigate an interrupted build/lock before reset. Do not bypass a failed gate.

# CELL ********************

if stage not in {"build", "ready", "reset"}:
    raise ValueError("stage must be build, ready, or reset")
if stage == "reset" and reset_confirmation != f"RESET {CONFIG.omop_lakehouse_name}":
    raise ValueError("Exact configured-destination reset confirmation is required")
workshop = Workshop(spark, notebookutils, CONFIG)
if stage == "build":
    run_id = workshop.build()
    print(f"OMOP publication complete; run_id={run_id}")
elif stage == "ready":
    run_id = workshop.ready()
    print(f"OMOP publication gate passed; run_id={run_id}")
else:
    workshop.reset(reset_confirmation)
    print("Allowlisted OMOP reset complete; no baseline artifacts changed")
