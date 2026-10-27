"""Portable definitions for the synthetic OMOP workshop (no runtime or credentials)."""

from __future__ import annotations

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


def stable_id(namespace, *values):
    if not namespace or not values or any(value is None for value in values):
        raise ValueError("A namespace and non-null business key are required")
    payload = json.dumps(
        [namespace, *[str(value) for value in values]],
        separators=(",", ":"), ensure_ascii=False,
    )
    return int(hashlib.sha256(payload.encode()).hexdigest()[:15], 16) + 1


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
