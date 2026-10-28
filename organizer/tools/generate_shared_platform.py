from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import uuid
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[2]
MODELING_ROOT = REPO_ROOT / "fabric_workspace"
# Display-name changes must not replace Git item or connection lineage identities.
ITEM_IDENTITIES = {
    "AMC Shared Foundation": "Multi-AMC Shared Foundation",
    "AMC CMS Stars Reference": "Multi-AMC CMS Stars Reference",
    "AMC_Shared_Ontology": "MultiAMC_Shared_Ontology",
}

# Default bindings describe the FauxUni reference tenant. Every value can be
# overridden by environment variable, by --target-config JSON, or by an explicit
# command-line flag so that the same generator can emit artifacts for any tenant.
DEFAULT_TARGET = {
    "source_workspace_id": "6e9e526b-57c7-466e-819d-840ff2a02198",
    "gold_lakehouse_id": "f883eac5-f5b3-4426-9a27-f005ac3935da",
    "gold_sql_server": (
        "fpxstx2ewyte3couqo6qehyqka-nnjj43whk5xenam5qqh7fibbta."
        "datawarehouse.fabric.microsoft.com"
    ),
    "gold_database": "GoldLakehouse",
}
ENV_PREFIX = "MULTIAMC_"

SOURCE_WORKSPACE_ID = DEFAULT_TARGET["source_workspace_id"]
GOLD_LAKEHOUSE_ID = DEFAULT_TARGET["gold_lakehouse_id"]
GOLD_SQL_SERVER = DEFAULT_TARGET["gold_sql_server"]
GOLD_DATABASE = DEFAULT_TARGET["gold_database"]
NAMESPACE = uuid.UUID("f1240bc4-e5a2-4b71-a12f-6dc267025e0c")


def _validate_guid(name: str, value: str) -> str:
    try:
        uuid.UUID(value)
    except (ValueError, AttributeError, TypeError) as error:
        raise SystemExit(f"{name} must be a GUID, got {value!r}") from error
    return value


def resolve_target(argv: list[str] | None = None) -> dict[str, str]:
    """Resolve target bindings from defaults, config file, env vars, then flags."""
    parser = argparse.ArgumentParser(
        description=(
            "Generate the shared AMC semantic models and Fabric IQ "
            "ontology. Target bindings default to the FauxUni reference tenant."
        )
    )
    parser.add_argument(
        "--target-config",
        type=Path,
        default=os.environ.get(f"{ENV_PREFIX}TARGET_CONFIG"),
        help="JSON file supplying any of the target binding keys.",
    )
    for key in DEFAULT_TARGET:
        parser.add_argument(
            f"--{key.replace('_', '-')}",
            dest=key,
            default=None,
            help=f"Override {key} (env: {ENV_PREFIX}{key.upper()}).",
        )
    args = parser.parse_args(argv)

    target = dict(DEFAULT_TARGET)

    if args.target_config:
        config_path = Path(args.target_config)
        if not config_path.is_file():
            raise SystemExit(f"--target-config file not found: {config_path}")
        file_values = json.loads(config_path.read_text(encoding="utf-8"))
        unknown = sorted(set(file_values) - set(DEFAULT_TARGET))
        if unknown:
            raise SystemExit(
                f"Unknown key(s) in {config_path}: {', '.join(unknown)}. "
                f"Expected any of: {', '.join(sorted(DEFAULT_TARGET))}"
            )
        target.update({key: str(value) for key, value in file_values.items()})

    # An explicitly supplied empty value must fail validation, not silently fall
    # back to the reference tenant, so test for presence rather than truthiness.
    for key in DEFAULT_TARGET:
        env_name = f"{ENV_PREFIX}{key.upper()}"
        if env_name in os.environ:
            target[key] = os.environ[env_name]
        flag_value = getattr(args, key, None)
        if flag_value is not None:
            target[key] = flag_value

    for key in ("source_workspace_id", "gold_lakehouse_id"):
        _validate_guid(key, target[key])
    for key in ("gold_sql_server", "gold_database"):
        if not str(target[key]).strip():
            raise SystemExit(f"{key} must not be empty")

    # A half-rebound model points some artifacts at the new tenant and the rest
    # at the reference tenant, which fails at query time rather than build time.
    # gold_database is excluded: "GoldLakehouse" is a legitimate name anywhere.
    tenant_keys = ("source_workspace_id", "gold_lakehouse_id", "gold_sql_server")
    changed = [key for key in tenant_keys if target[key] != DEFAULT_TARGET[key]]
    if changed and len(changed) != len(tenant_keys):
        stale = [key for key in tenant_keys if key not in changed]
        raise SystemExit(
            f"Partial target override: {', '.join(changed)} changed but "
            f"{', '.join(stale)} still point at the reference tenant. "
            f"Supply all of {', '.join(tenant_keys)} together, or none of them."
        )

    return target


def apply_target(target: dict[str, str]) -> None:
    global SOURCE_WORKSPACE_ID, GOLD_LAKEHOUSE_ID, GOLD_SQL_SERVER, GOLD_DATABASE
    SOURCE_WORKSPACE_ID = target["source_workspace_id"]
    GOLD_LAKEHOUSE_ID = target["gold_lakehouse_id"]
    GOLD_SQL_SERVER = target["gold_sql_server"]
    GOLD_DATABASE = target["gold_database"]


TABLES = {
    "dim_date": (
        "conformed",
        [
            ("date_key", "integer"),
            ("full_date", "date"),
            ("day_of_week_number", "integer"),
            ("day_name", "string"),
            ("week_of_year", "integer"),
            ("month_number", "integer"),
            ("month_name", "string"),
            ("quarter_number", "integer"),
            ("calendar_year", "integer"),
            ("fiscal_period", "string"),
            ("cms_reporting_period", "string"),
        ],
    ),
    "dim_patient": (
        "conformed",
        [
            ("patient_key", "long"),
            ("patient_id", "string"),
            ("birthdate", "date"),
            ("deathdate", "date"),
            ("age", "long"),
            ("age_group", "string"),
            ("gender", "string"),
            ("race", "string"),
            ("ethnicity", "string"),
            ("city", "string"),
            ("state", "string"),
            ("zip", "string"),
            ("medicare_indicator", "boolean"),
            ("dual_eligibility_indicator", "boolean"),
            ("chronic_condition_count", "long"),
            ("risk_score", "double"),
        ],
    ),
    "dim_organization": (
        "conformed",
        [
            ("organization_key", "long"),
            ("organization_id", "string"),
            ("health_system", "string"),
            ("market_name", "string"),
            ("region", "string"),
            ("state", "string"),
        ],
    ),
    "dim_facility": (
        "conformed",
        [
            ("facility_key", "long"),
            ("organization_key", "long"),
            ("facility_id", "string"),
            ("cms_provider_id", "string"),
            ("npi", "string"),
            ("facility_name", "string"),
            ("facility_type", "string"),
            ("address", "string"),
            ("city", "string"),
            ("state", "string"),
            ("zip", "string"),
            ("bed_count", "integer"),
            ("bed_size", "string"),
            ("teaching_status", "string"),
            ("ownership_type", "string"),
            ("market_name", "string"),
            ("rural_urban_classification", "string"),
            ("supplemental_is_synthetic", "boolean"),
            ("matched_provider_reference", "boolean"),
            ("has_fhir_organization", "boolean"),
            ("fhir_location_count", "long"),
        ],
    ),
    "dim_provider": (
        "conformed",
        [
            ("provider_key", "long"),
            ("provider_id", "string"),
            ("facility_id", "string"),
            ("provider_name", "string"),
            ("provider_type", "string"),
            ("specialty", "string"),
            ("department", "string"),
            ("service_line_key", "long"),
            ("service_line", "string"),
        ],
    ),
    "dim_service_line": (
        "conformed",
        [
            ("service_line_key", "long"),
            ("service_line", "string"),
            ("clinical_program", "string"),
        ],
    ),
    "dim_diagnosis": (
        "conformed",
        [
            ("diagnosis_key", "long"),
            ("system", "string"),
            ("code", "string"),
            ("description", "string"),
            ("icd10_code", "string"),
            ("condition_category", "string"),
            ("cms_inclusion_category", "string"),
        ],
    ),
    "dim_payer": (
        "conformed",
        [
            ("payer_key", "long"),
            ("payer_id", "string"),
            ("payer_name", "string"),
            ("payer_type", "string"),
            ("medicare_program", "string"),
            ("ownership", "string"),
            ("state_headquartered", "string"),
        ],
    ),
    "dim_cms_measure": (
        "conformed",
        [
            ("measure_key", "long"),
            ("measure_id", "string"),
            ("measure_name", "string"),
            ("cms_domain", "string"),
            ("directionality", "string"),
            ("measure_weight", "double"),
            ("benchmark_method", "string"),
            ("source_dataset", "string"),
        ],
    ),
    "fact_readmission": (
        "quality",
        [
            ("readmission_fact_key", "long"),
            ("discharge_encounter_id", "string"),
            ("patient_key", "long"),
            ("facility_key", "long"),
            ("provider_key", "long"),
            ("diagnosis_key", "long"),
            ("payer_key", "long"),
            ("date_key", "integer"),
            ("length_of_stay", "double"),
            ("readmitted_30_days_flag", "boolean"),
            ("readmission_days", "integer"),
            ("ed_visit_after_discharge_flag", "boolean"),
            ("risk_score", "double"),
            ("preventable_risk_flag", "boolean"),
        ],
    ),
    "fact_mortality": (
        "quality",
        [
            ("mortality_fact_key", "long"),
            ("encounter_id", "string"),
            ("patient_key", "long"),
            ("facility_key", "long"),
            ("provider_key", "long"),
            ("diagnosis_key", "long"),
            ("payer_key", "long"),
            ("date_key", "integer"),
            ("mortality_flag", "boolean"),
            ("expected_mortality", "double"),
            ("risk_adjusted_mortality", "double"),
            ("icu_flag", "boolean"),
            ("sepsis_flag", "boolean"),
        ],
    ),
    "fact_hcahps": (
        "quality",
        [
            ("survey_key", "long"),
            ("patient_key", "long"),
            ("facility_key", "long"),
            ("provider_key", "long"),
            ("service_line_key", "long"),
            ("date_key", "integer"),
            ("overall_score", "long"),
            ("nurse_communication_score", "long"),
            ("physician_communication_score", "long"),
            ("responsiveness_score", "long"),
            ("care_transition_score", "long"),
            ("recommend_hospital_flag", "boolean"),
            ("comment_text", "string"),
        ],
    ),
    "fact_patient_safety": (
        "quality",
        [
            ("event_key", "long"),
            ("patient_key", "long"),
            ("facility_key", "long"),
            ("provider_key", "long"),
            ("date_key", "integer"),
            ("event_type", "string"),
            ("harm_level", "string"),
            ("hai_flag", "boolean"),
            ("fall_flag", "boolean"),
            ("pressure_injury_flag", "boolean"),
            ("medication_event_flag", "boolean"),
        ],
    ),
    "fact_preventive_care": (
        "quality",
        [
            ("opportunity_key", "long"),
            ("patient_key", "long"),
            ("facility_key", "long"),
            ("provider_key", "long"),
            ("date_key", "integer"),
            ("measure_key", "long"),
            ("eligible_flag", "boolean"),
            ("completed_flag", "boolean"),
            ("compliance_percent", "double"),
            ("outreach_needed_flag", "boolean"),
        ],
    ),
    "fact_access_effectiveness": (
        "quality",
        [
            ("access_fact_key", "long"),
            ("encounter_id", "string"),
            ("patient_key", "long"),
            ("facility_key", "long"),
            ("provider_key", "long"),
            ("date_key", "integer"),
            ("appointment_created_date", "date"),
            ("appointment_date", "date"),
            ("days_to_appointment", "long"),
            ("referral_conversion_flag", "boolean"),
            ("time_to_treatment_minutes", "long"),
            ("no_show_flag", "boolean"),
        ],
    ),
    "fact_cms_measure_result": (
        "benchmark",
        [
            ("measure_result_key", "long"),
            ("measure_key", "long"),
            ("facility_key", "long"),
            ("cms_provider_id", "string"),
            ("measure_id", "string"),
            ("cms_domain", "string"),
            ("score_numeric", "double"),
            ("score_raw", "string"),
            ("denominator", "double"),
            ("compared_to_national", "string"),
            ("lower_estimate", "double"),
            ("higher_estimate", "double"),
            ("start_date", "date"),
            ("end_date", "date"),
            ("date_key", "integer"),
            ("source_release", "string"),
            ("source_dataset_detail", "string"),
        ],
    ),
    "fact_cms_benchmark": (
        "benchmark",
        [
            ("benchmark_key", "long"),
            ("measure_key", "long"),
            ("measure_id", "string"),
            ("cms_domain", "string"),
            ("benchmark_scope", "string"),
            ("benchmark_geography", "string"),
            ("start_date", "date"),
            ("end_date", "date"),
            ("date_key", "integer"),
            ("facility_count", "long"),
            ("average_value", "double"),
            ("p25_value", "double"),
            ("median_value", "double"),
            ("p75_value", "double"),
            ("benchmark_target", "double"),
            ("source_release", "string"),
        ],
    ),
    "fact_star_rating_scorecard": (
        "scorecard",
        [
            ("scorecard_key", "long"),
            ("facility_key", "long"),
            ("date_key", "integer"),
            ("source_release", "string"),
            ("source_release_set", "string"),
            ("contributing_release_count", "integer"),
            ("available_group_count", "integer"),
            ("readmission_score", "double"),
            ("mortality_score", "double"),
            ("hcahps_score", "double"),
            ("safety_score", "double"),
            ("preventive_care_score", "double"),
            ("timeliness_score", "double"),
            ("published_overall_star_score", "double"),
            ("calculated_overall_star_score", "double"),
            ("overall_star_score", "double"),
            ("overall_star_score_source", "string"),
            ("benchmark_target", "double"),
            ("scenario_score", "double"),
        ],
    ),
}

PROVENANCE_COLUMNS = [
    ("source_system", "string"),
    ("source_dataset", "string"),
    ("is_synthetic", "boolean"),
    ("model_version", "string"),
    # Identifies the publication run that produced the row, so a consumer can
    # prove every table came from the same successful build.
    ("publication_run_id", "string"),
    ("loaded_at", "timestamp"),
]

# Marks the conformed date table so DAX time intelligence works while the
# auto date/time hierarchy stays disabled.
DATE_TABLE_MARKING = {"dim_date": "full_date"}

# String columns that must sort by their numeric counterpart instead of
# alphabetically.
SORT_BY_COLUMNS = {
    "dim_date": {
        "month_name": "month_number",
        "day_name": "day_of_week_number",
    },
}

KEY_COLUMNS = {
    "dim_date": "date_key",
    "dim_patient": "patient_key",
    "dim_organization": "organization_key",
    "dim_facility": "facility_key",
    "dim_provider": "provider_key",
    "dim_service_line": "service_line_key",
    "dim_diagnosis": "diagnosis_key",
    "dim_payer": "payer_key",
    "dim_cms_measure": "measure_key",
    "fact_readmission": "readmission_fact_key",
    "fact_mortality": "mortality_fact_key",
    "fact_hcahps": "survey_key",
    "fact_patient_safety": "event_key",
    "fact_preventive_care": "opportunity_key",
    "fact_access_effectiveness": "access_fact_key",
    "fact_cms_measure_result": "measure_result_key",
    "fact_cms_benchmark": "benchmark_key",
    "fact_star_rating_scorecard": "scorecard_key",
}

RELATIONSHIPS = [
    ("Facility Organization", "dim_facility", "organization_key", "dim_organization", "organization_key"),
    ("Readmission Patient", "fact_readmission", "patient_key", "dim_patient", "patient_key"),
    ("Readmission Facility", "fact_readmission", "facility_key", "dim_facility", "facility_key"),
    ("Readmission Provider", "fact_readmission", "provider_key", "dim_provider", "provider_key"),
    ("Readmission Diagnosis", "fact_readmission", "diagnosis_key", "dim_diagnosis", "diagnosis_key"),
    ("Readmission Payer", "fact_readmission", "payer_key", "dim_payer", "payer_key"),
    ("Readmission Date", "fact_readmission", "date_key", "dim_date", "date_key"),
    ("Mortality Patient", "fact_mortality", "patient_key", "dim_patient", "patient_key"),
    ("Mortality Facility", "fact_mortality", "facility_key", "dim_facility", "facility_key"),
    ("Mortality Provider", "fact_mortality", "provider_key", "dim_provider", "provider_key"),
    ("Mortality Diagnosis", "fact_mortality", "diagnosis_key", "dim_diagnosis", "diagnosis_key"),
    ("Mortality Payer", "fact_mortality", "payer_key", "dim_payer", "payer_key"),
    ("Mortality Date", "fact_mortality", "date_key", "dim_date", "date_key"),
    ("HCAHPS Patient", "fact_hcahps", "patient_key", "dim_patient", "patient_key"),
    ("HCAHPS Facility", "fact_hcahps", "facility_key", "dim_facility", "facility_key"),
    ("HCAHPS Provider", "fact_hcahps", "provider_key", "dim_provider", "provider_key"),
    ("HCAHPS Service Line", "fact_hcahps", "service_line_key", "dim_service_line", "service_line_key"),
    ("HCAHPS Date", "fact_hcahps", "date_key", "dim_date", "date_key"),
    ("Safety Patient", "fact_patient_safety", "patient_key", "dim_patient", "patient_key"),
    ("Safety Facility", "fact_patient_safety", "facility_key", "dim_facility", "facility_key"),
    ("Safety Provider", "fact_patient_safety", "provider_key", "dim_provider", "provider_key"),
    ("Safety Date", "fact_patient_safety", "date_key", "dim_date", "date_key"),
    ("Preventive Patient", "fact_preventive_care", "patient_key", "dim_patient", "patient_key"),
    ("Preventive Facility", "fact_preventive_care", "facility_key", "dim_facility", "facility_key"),
    ("Preventive Provider", "fact_preventive_care", "provider_key", "dim_provider", "provider_key"),
    ("Preventive Measure", "fact_preventive_care", "measure_key", "dim_cms_measure", "measure_key"),
    ("Preventive Date", "fact_preventive_care", "date_key", "dim_date", "date_key"),
    ("Access Patient", "fact_access_effectiveness", "patient_key", "dim_patient", "patient_key"),
    ("Access Facility", "fact_access_effectiveness", "facility_key", "dim_facility", "facility_key"),
    ("Access Provider", "fact_access_effectiveness", "provider_key", "dim_provider", "provider_key"),
    ("Access Date", "fact_access_effectiveness", "date_key", "dim_date", "date_key"),
    ("CMS Result Measure", "fact_cms_measure_result", "measure_key", "dim_cms_measure", "measure_key"),
    ("CMS Result Facility", "fact_cms_measure_result", "facility_key", "dim_facility", "facility_key"),
    ("CMS Result Date", "fact_cms_measure_result", "date_key", "dim_date", "date_key"),
    ("CMS Benchmark Measure", "fact_cms_benchmark", "measure_key", "dim_cms_measure", "measure_key"),
    ("CMS Benchmark Date", "fact_cms_benchmark", "date_key", "dim_date", "date_key"),
    ("Scorecard Facility", "fact_star_rating_scorecard", "facility_key", "dim_facility", "facility_key"),
    ("Scorecard Date", "fact_star_rating_scorecard", "date_key", "dim_date", "date_key"),
]

MEASURES = {
    "dim_patient": [
        ("Patient Count", "DISTINCTCOUNT(dim_patient[patient_key])", "#,0", "Distinct patients in the current filter context."),
    ],
    "dim_facility": [
        ("Facility Count", "DISTINCTCOUNT(dim_facility[facility_key])", "#,0", "Distinct facilities in the current filter context."),
    ],
    "fact_readmission": [
        ("Eligible Discharges", "COUNTROWS(fact_readmission)", "#,0", "Index inpatient discharges eligible for the demo readmission analysis."),
        ("30-Day Readmissions", "COALESCE(CALCULATE(COUNTROWS(fact_readmission), fact_readmission[readmitted_30_days_flag] = TRUE()), 0)", "#,0", "Discharges followed by an inpatient readmission within 30 days. COALESCE to 0 because COUNTROWS returns BLANK when no rows match, and DIVIDE propagates that BLANK -- which made facilities with a perfect zero readmission rate disappear from ranked reports while poor performers stayed visible. Facilities with no eligible discharges still blank out, because the denominator is BLANK."),
        ("30-Day Readmission Rate", "DIVIDE([30-Day Readmissions], [Eligible Discharges])", "0.0%", "Share of eligible discharges readmitted within 30 days."),
        ("Post-Discharge ED Rate", "DIVIDE(COALESCE(CALCULATE(COUNTROWS(fact_readmission), fact_readmission[ed_visit_after_discharge_flag] = TRUE()), 0), [Eligible Discharges])", "0.0%", "Share of eligible discharges followed by an emergency visit within 30 days."),
        ("Average Length of Stay", "AVERAGE(fact_readmission[length_of_stay])", "0.0", "Average length of stay in days."),
    ],
    "fact_mortality": [
        ("Inpatient Encounters", "COUNTROWS(fact_mortality)", "#,0", "Inpatient encounters in the mortality fact."),
        ("Observed Deaths", "COALESCE(CALCULATE(COUNTROWS(fact_mortality), fact_mortality[mortality_flag] = TRUE()), 0)", "#,0", "Observed deaths in the demo mortality window. COALESCE to 0 so facilities with no observed deaths report 0.0% rather than blanking out of ranked reports."),
        ("Observed Mortality Rate", "DIVIDE([Observed Deaths], [Inpatient Encounters])", "0.0%", "Observed deaths divided by inpatient encounters."),
        ("Expected Deaths", "SUM(fact_mortality[expected_mortality])", "0.0", "Sum of expected mortality probabilities from the demo risk model."),
        ("Observed to Expected Mortality", "DIVIDE([Observed Deaths], [Expected Deaths])", "0.00", "Observed deaths divided by expected deaths."),
    ],
    "fact_hcahps": [
        ("Survey Responses", "COUNTROWS(fact_hcahps)", "#,0", "Synthetic patient-experience survey responses."),
        ("Average HCAHPS Overall Score", "AVERAGE(fact_hcahps[overall_score])", "0.0", "Average synthetic overall experience score."),
        ("Recommend Hospital Rate", "DIVIDE(CALCULATE(COUNTROWS(fact_hcahps), fact_hcahps[recommend_hospital_flag] = TRUE()), [Survey Responses])", "0.0%", "Share of synthetic respondents who recommend the hospital."),
    ],
    "fact_patient_safety": [
        ("Safety Events", "COUNTROWS(fact_patient_safety)", "#,0", "Synthetic patient-safety events."),
        ("HAI Events", "CALCULATE(COUNTROWS(fact_patient_safety), fact_patient_safety[hai_flag] = TRUE())", "#,0", "Synthetic healthcare-associated infection events."),
    ],
    "fact_preventive_care": [
        ("Preventive Opportunities", "COUNTROWS(fact_preventive_care)", "#,0", "Synthetic preventive-care opportunities."),
        ("Completed Preventive Opportunities", "CALCULATE(COUNTROWS(fact_preventive_care), fact_preventive_care[completed_flag] = TRUE())", "#,0", "Completed synthetic preventive-care opportunities."),
        ("Preventive Compliance Rate", "DIVIDE([Completed Preventive Opportunities], [Preventive Opportunities])", "0.0%", "Completed preventive opportunities divided by all opportunities."),
    ],
    "fact_access_effectiveness": [
        ("Scheduled Services", "COUNTROWS(fact_access_effectiveness)", "#,0", "Synthetic scheduled service and referral events."),
        ("Average Days to Appointment", "AVERAGE(fact_access_effectiveness[days_to_appointment])", "0.0", "Average days from appointment creation to appointment date."),
        ("Referral Conversion Rate", "DIVIDE(CALCULATE(COUNTROWS(fact_access_effectiveness), fact_access_effectiveness[referral_conversion_flag] = TRUE()), [Scheduled Services])", "0.0%", "Share of synthetic referrals converted to completed care."),
        ("No-Show Rate", "DIVIDE(CALCULATE(COUNTROWS(fact_access_effectiveness), fact_access_effectiveness[no_show_flag] = TRUE()), [Scheduled Services])", "0.0%", "Share of synthetic scheduled services marked as no-shows."),
    ],
    "fact_cms_measure_result": [
        ("CMS Measure Results", "COUNTROWS(fact_cms_measure_result)", "#,0", "Authoritative CMS facility-measure result rows."),
        ("Average CMS Result", "IF(HASONEVALUE(dim_cms_measure[measure_id]), AVERAGE(fact_cms_measure_result[score_numeric]))", "0.00", "Average numeric CMS result. Blank unless a single measure is selected, because CMS measures do not share units."),
    ],
    "fact_cms_benchmark": [
        ("CMS Benchmark Target", "IF(HASONEVALUE(dim_cms_measure[measure_id]) && HASONEVALUE(fact_cms_benchmark[benchmark_scope]), AVERAGE(fact_cms_benchmark[benchmark_target]))", "0.00", "Direction-aware benchmark target. Blank unless a single measure and benchmark scope are selected, because targets differ by unit and by national or state scope."),
    ],
    "fact_star_rating_scorecard": [
        ("Published Overall Star Rating", "AVERAGE(fact_star_rating_scorecard[published_overall_star_score])", "0.0", "CMS-published overall hospital star rating, averaged across facilities in context."),
        ("Demo Calculated Star Score", "AVERAGE(fact_star_rating_scorecard[calculated_overall_star_score])", "0.00", "AMC demonstration score; not a CMS methodology reproduction."),
        ("Demo Scenario Score", "AVERAGE(fact_star_rating_scorecard[scenario_score])", "0.00", "Illustrative improvement scenario; not an official CMS projection."),
        ("Rated Facilities", "CALCULATE(DISTINCTCOUNT(fact_star_rating_scorecard[facility_key]), NOT ISBLANK(fact_star_rating_scorecard[published_overall_star_score]))", "#,0", "Facilities carrying a CMS-published overall star rating."),
        ("Gap to Four Stars", "IF(ISBLANK([Published Overall Star Rating]), BLANK(), MAX(0, 4 - [Published Overall Star Rating]))", "0.0", "Distance from the CMS-published rating to four stars. Blank when the facility is unrated."),
    ],
}

FOUNDATION_TABLES = list(TABLES)
CMS_TABLES = [
    "dim_date",
    "dim_organization",
    "dim_facility",
    "dim_cms_measure",
    "fact_cms_measure_result",
    "fact_cms_benchmark",
    "fact_star_rating_scorecard",
]


def stable_uuid(value: str) -> str:
    return str(uuid.uuid5(NAMESPACE, value))


def stable_int(value: str) -> str:
    raw = hashlib.sha256(value.encode("utf-8")).digest()[:8]
    return str(int.from_bytes(raw, "big") & 0x7FFF_FFFF_FFFF_FFFF or 1)


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n" keeps the output byte-identical on Windows and Linux. Without
    # it Python translates to CRLF locally, which conflicts with the repository's
    # eol=lf normalization and makes every Windows regeneration look like drift.
    path.write_text(content.rstrip() + "\n", encoding="utf-8", newline="\n")


def write_ontology_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip(), encoding="utf-8", newline="\n")


def platform(display_name: str, item_type: str, description: str) -> str:
    return json.dumps(
        {
            "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",
            "metadata": {
                "type": item_type,
                "displayName": display_name,
                "description": description,
            },
            "config": {
                "version": "2.0",
                "logicalId": stable_uuid(f"{item_type}:{ITEM_IDENTITIES.get(display_name, display_name)}"),
            },
        },
        indent=2,
    )


def tmdl_type(source_type: str) -> str:
    return {
        "integer": "int64",
        "long": "int64",
        "double": "double",
        "string": "string",
        "boolean": "boolean",
        "date": "dateTime",
        "timestamp": "dateTime",
    }[source_type]


def table_tmdl(
    table_name: str, *, include_measures: bool = True, mark_date_table: bool = True
) -> str:
    schema, base_columns = TABLES[table_name]
    base_names = {name for name, _ in base_columns}
    columns = base_columns + [
        column for column in PROVENANCE_COLUMNS if column[0] not in base_names
    ]
    lines = [
        f"table {table_name}",
        f"\tlineageTag: {stable_uuid('table:' + table_name)}",
    ]
    date_key_column = DATE_TABLE_MARKING.get(table_name) if mark_date_table else None
    if date_key_column is not None:
        # Marking the date table is what enables DAX time intelligence while
        # auto date/time tables stay disabled.
        lines.append("\tdataCategory: Time")
    lines.append("")
    measures = MEASURES.get(table_name, []) if include_measures else []
    for name, expression, format_string, description in measures:
        lines.extend(
            [
                f"\t/// {description}",
                f"\tmeasure '{name}' = {expression}",
                f"\t\tformatString: {format_string}",
                f"\t\tlineageTag: {stable_uuid('measure:' + table_name + ':' + name)}",
                "",
            ]
        )
    key = KEY_COLUMNS[table_name]
    sort_by = SORT_BY_COLUMNS.get(table_name, {})
    for column_name, source_type in columns:
        lines.extend(
            [
                f"\tcolumn {column_name}",
                f"\t\tdataType: {tmdl_type(source_type)}",
                f"\t\tlineageTag: {stable_uuid('column:' + table_name + ':' + column_name)}",
            ]
        )
        if column_name == date_key_column:
            lines.append("\t\tisKey")
        elif column_name == key:
            # A marked date table must declare exactly one key column, which is
            # the date column, so the surrogate key is only hidden here.
            lines.append("\t\tisHidden")
            if date_key_column is None:
                lines.append("\t\tisKey")
        elif column_name.endswith("_key") or column_name in {
            "source_system",
            "source_dataset",
            "model_version",
            "loaded_at",
        }:
            lines.append("\t\tisHidden")
        if column_name in sort_by:
            # Without this, month and day names sort alphabetically.
            lines.append(f"\t\tsortByColumn: {sort_by[column_name]}")
        lines.extend(
            [
                "\t\tsummarizeBy: none",
                f"\t\tsourceColumn: {column_name}",
                "",
            ]
        )
    lines.extend(
        [
            f"\tpartition {table_name} = entity",
            "\t\tmode: directLake",
            "\t\tsource",
            f"\t\t\tentityName: {table_name}",
            f"\t\t\tschemaName: {schema}",
            "\t\t\texpressionSource: GoldLakehouseQuery",
        ]
    )
    return "\n".join(lines)


def gold_expression(display_name: str, *, use_sql_endpoint: bool = False) -> str:
    source = (
        f'Sql.Database("{GOLD_SQL_SERVER}", "{GOLD_DATABASE}")'
        if use_sql_endpoint
        else (
            "AzureStorage.DataLake("
            f'"https://onelake.dfs.fabric.microsoft.com/{SOURCE_WORKSPACE_ID}/{GOLD_LAKEHOUSE_ID}", '
            "[HierarchicalNavigation=true])"
        )
    )
    return (
        "expression GoldLakehouseQuery =\n"
        "\t\tlet\n"
        f"\t\t    lakehouse = {source}\n"
        "\t\tin\n"
        "\t\t    lakehouse\n"
        f"\tlineageTag: {stable_uuid('expression:' + ITEM_IDENTITIES.get(display_name, display_name))}"
    )


def create_semantic_model(
    folder_name: str,
    display_name: str,
    description: str,
    table_names: list[str],
) -> None:
    root = MODELING_ROOT / folder_name
    if root.exists():
        shutil.rmtree(root)
    write_text(root / ".platform", platform(display_name, "SemanticModel", description))
    write_text(
        root / "definition.pbism",
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                "version": "5.0",
                "settings": {"qnaEnabled": True},
            },
            indent=2,
        ),
    )
    write_text(root / "definition" / "database.tmdl", "database\n\tcompatibilityLevel: 1604")
    write_text(root / "definition" / "expressions.tmdl", gold_expression(display_name))
    refs = "\n".join(f"ref table {name}" for name in table_names)
    model = (
        "model Model\n"
        "\tculture: en-US\n"
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
        "\tdiscourageImplicitMeasures\n"
        "\tdataAccessOptions\n"
        "\t\tlegacyRedirects\n"
        "\t\treturnErrorValuesAsNull\n\n"
        'annotation PBI_ProTooling = ["Git","WebModelingEdit"]\n\n'
        "annotation __PBI_TimeIntelligenceEnabled = 0\n\n"
        f"{refs}"
    )
    write_text(root / "definition" / "model.tmdl", model)
    selected = set(table_names)
    relationships = []
    for name, from_table, from_column, to_table, to_column in RELATIONSHIPS:
        if from_table in selected and to_table in selected:
            relationships.extend(
                [
                    f"relationship '{name}'",
                    "\tfromCardinality: many",
                    "\ttoCardinality: one",
                    "\tcrossFilteringBehavior: oneDirection",
                    f"\tfromColumn: {from_table}.{from_column}",
                    f"\ttoColumn: {to_table}.{to_column}",
                    "",
                ]
            )
    write_text(
        root / "definition" / "relationships.tmdl",
        "\n".join(relationships),
    )
    for table_name in table_names:
        write_text(
            root / "definition" / "tables" / f"{table_name}.tmdl",
            table_tmdl(table_name),
        )


ONTOLOGY_ENTITIES = {
    "Organization": ("dim_organization", ["organization_key", "health_system", "market_name", "region", "state"], "organization_key", "health_system"),
    "Facility": ("dim_facility", ["facility_key", "organization_key", "facility_id", "cms_provider_id", "facility_name", "facility_type", "city", "state", "bed_size", "teaching_status", "market_name"], "facility_key", "facility_name"),
    "Patient": ("dim_patient", ["patient_key", "patient_id", "age_group", "gender", "race", "ethnicity", "medicare_indicator", "risk_score"], "patient_key", "patient_id"),
    "Provider": ("dim_provider", ["provider_key", "provider_id", "provider_name", "provider_type", "specialty", "department", "service_line"], "provider_key", "provider_name"),
    "ServiceLine": ("dim_service_line", ["service_line_key", "service_line", "clinical_program"], "service_line_key", "service_line"),
    "CMSMeasure": ("dim_cms_measure", ["measure_key", "measure_id", "measure_name", "cms_domain", "directionality", "measure_weight"], "measure_key", "measure_name"),
    "MeasureResult": ("fact_cms_measure_result", ["measure_result_key", "measure_key", "facility_key", "measure_id", "cms_domain", "score_numeric", "denominator", "start_date", "end_date", "source_release"], "measure_result_key", "measure_id"),
    "Benchmark": ("fact_cms_benchmark", ["benchmark_key", "measure_key", "measure_id", "cms_domain", "benchmark_scope", "benchmark_geography", "average_value", "median_value", "benchmark_target", "source_release"], "benchmark_key", "measure_id"),
    "ReportingPeriod": ("dim_date", ["date_key", "full_date", "calendar_year", "fiscal_period", "cms_reporting_period"], "date_key", "cms_reporting_period"),
    "StarRatingAssessment": ("fact_star_rating_scorecard", ["scorecard_key", "facility_key", "date_key", "source_release", "available_group_count", "published_overall_star_score", "calculated_overall_star_score", "overall_star_score", "overall_star_score_source", "benchmark_target", "scenario_score"], "scorecard_key", "source_release"),
    "ReadmissionEvent": ("fact_readmission", ["readmission_fact_key", "discharge_encounter_id", "length_of_stay", "readmitted_30_days_flag", "readmission_days", "ed_visit_after_discharge_flag", "risk_score", "preventable_risk_flag"], "readmission_fact_key", "discharge_encounter_id"),
    "MortalityEncounter": ("fact_mortality", ["mortality_fact_key", "encounter_id", "mortality_flag", "expected_mortality", "risk_adjusted_mortality", "icu_flag", "sepsis_flag"], "mortality_fact_key", "encounter_id"),
    "ExperienceSurvey": ("fact_hcahps", ["survey_key", "overall_score", "nurse_communication_score", "physician_communication_score", "responsiveness_score", "care_transition_score", "recommend_hospital_flag", "comment_text"], "survey_key", "survey_key"),
    "SafetyEvent": ("fact_patient_safety", ["event_key", "event_type", "harm_level", "hai_flag", "fall_flag", "pressure_injury_flag", "medication_event_flag"], "event_key", "event_type"),
    "PreventiveCareOpportunity": ("fact_preventive_care", ["opportunity_key", "eligible_flag", "completed_flag", "compliance_percent", "outreach_needed_flag"], "opportunity_key", "opportunity_key"),
    "AccessEvent": ("fact_access_effectiveness", ["access_fact_key", "encounter_id", "appointment_created_date", "appointment_date", "days_to_appointment", "referral_conversion_flag", "time_to_treatment_minutes", "no_show_flag"], "access_fact_key", "encounter_id"),
}

ONTOLOGY_RELATIONSHIPS = [
    ("Organization contains Facility", "Organization", "Facility", "dim_facility", "organization_key", "facility_key"),
    ("Provider belongs to Service Line", "Provider", "ServiceLine", "dim_provider", "provider_key", "service_line_key"),
    ("Facility has Measure Result", "Facility", "MeasureResult", "fact_cms_measure_result", "facility_key", "measure_result_key"),
    ("CMS Measure has Measure Result", "CMSMeasure", "MeasureResult", "fact_cms_measure_result", "measure_key", "measure_result_key"),
    ("CMS Measure has Benchmark", "CMSMeasure", "Benchmark", "fact_cms_benchmark", "measure_key", "benchmark_key"),
    ("Facility has Star Rating Assessment", "Facility", "StarRatingAssessment", "fact_star_rating_scorecard", "facility_key", "scorecard_key"),
    ("Reporting Period has Star Rating Assessment", "ReportingPeriod", "StarRatingAssessment", "fact_star_rating_scorecard", "date_key", "scorecard_key"),
    ("Patient experienced Readmission Event", "Patient", "ReadmissionEvent", "fact_readmission", "patient_key", "readmission_fact_key"),
    ("Facility recorded Readmission Event", "Facility", "ReadmissionEvent", "fact_readmission", "facility_key", "readmission_fact_key"),
    ("Provider managed Readmission Event", "Provider", "ReadmissionEvent", "fact_readmission", "provider_key", "readmission_fact_key"),
    ("Reporting Period includes Readmission Event", "ReportingPeriod", "ReadmissionEvent", "fact_readmission", "date_key", "readmission_fact_key"),
    ("Patient had Mortality Encounter", "Patient", "MortalityEncounter", "fact_mortality", "patient_key", "mortality_fact_key"),
    ("Facility recorded Mortality Encounter", "Facility", "MortalityEncounter", "fact_mortality", "facility_key", "mortality_fact_key"),
    ("Provider managed Mortality Encounter", "Provider", "MortalityEncounter", "fact_mortality", "provider_key", "mortality_fact_key"),
    ("Reporting Period includes Mortality Encounter", "ReportingPeriod", "MortalityEncounter", "fact_mortality", "date_key", "mortality_fact_key"),
    ("Patient submitted Experience Survey", "Patient", "ExperienceSurvey", "fact_hcahps", "patient_key", "survey_key"),
    ("Facility received Experience Survey", "Facility", "ExperienceSurvey", "fact_hcahps", "facility_key", "survey_key"),
    ("Provider associated with Experience Survey", "Provider", "ExperienceSurvey", "fact_hcahps", "provider_key", "survey_key"),
    ("Service Line received Experience Survey", "ServiceLine", "ExperienceSurvey", "fact_hcahps", "service_line_key", "survey_key"),
    ("Reporting Period includes Experience Survey", "ReportingPeriod", "ExperienceSurvey", "fact_hcahps", "date_key", "survey_key"),
    ("Patient experienced Safety Event", "Patient", "SafetyEvent", "fact_patient_safety", "patient_key", "event_key"),
    ("Facility recorded Safety Event", "Facility", "SafetyEvent", "fact_patient_safety", "facility_key", "event_key"),
    ("Provider associated with Safety Event", "Provider", "SafetyEvent", "fact_patient_safety", "provider_key", "event_key"),
    ("Reporting Period includes Safety Event", "ReportingPeriod", "SafetyEvent", "fact_patient_safety", "date_key", "event_key"),
    ("Patient has Preventive Care Opportunity", "Patient", "PreventiveCareOpportunity", "fact_preventive_care", "patient_key", "opportunity_key"),
    ("Facility offers Preventive Care Opportunity", "Facility", "PreventiveCareOpportunity", "fact_preventive_care", "facility_key", "opportunity_key"),
    ("Provider manages Preventive Care Opportunity", "Provider", "PreventiveCareOpportunity", "fact_preventive_care", "provider_key", "opportunity_key"),
    ("CMS Measure defines Preventive Care Opportunity", "CMSMeasure", "PreventiveCareOpportunity", "fact_preventive_care", "measure_key", "opportunity_key"),
    ("Reporting Period includes Preventive Care Opportunity", "ReportingPeriod", "PreventiveCareOpportunity", "fact_preventive_care", "date_key", "opportunity_key"),
    ("Patient has Access Event", "Patient", "AccessEvent", "fact_access_effectiveness", "patient_key", "access_fact_key"),
    ("Facility provides Access Event", "Facility", "AccessEvent", "fact_access_effectiveness", "facility_key", "access_fact_key"),
    ("Provider supports Access Event", "Provider", "AccessEvent", "fact_access_effectiveness", "provider_key", "access_fact_key"),
    ("Reporting Period includes Access Event", "ReportingPeriod", "AccessEvent", "fact_access_effectiveness", "date_key", "access_fact_key"),
]


def create_ontology(*, source_annotations: dict[str, str] | None = None) -> None:
    """Generate the generation 2 TMDL contract, not the legacy entity JSON tree."""
    display_name = "AMC_Shared_Ontology"
    description = "Common healthcare quality vocabulary for hackathon teams to extend."
    root = MODELING_ROOT / f"{display_name}.Ontology"
    if root.exists():
        shutil.rmtree(root)
    write_ontology_text(root / ".platform", platform(display_name, "Ontology", description))
    write_text(root / "database.tmdl", "database\n\tcompatibilityLevel: 1000000")
    # Graph source discovery requires the SQL connector and ONT partition metadata.
    write_text(root / "expressions.tmdl", gold_expression(display_name, use_sql_endpoint=True))
    annotations = {
        "ONT_WorkspaceId": SOURCE_WORKSPACE_ID,
        "ONT_ItemId": GOLD_LAKEHOUSE_ID,
        "ONT_ItemKind": "Lakehouse",
        "ONT_SqlEndpoint": GOLD_SQL_SERVER,
        "ONT_SqlDatabase": GOLD_DATABASE,
        **(source_annotations or {}),
    }
    write_text(root / "namespaces" / "default.tmdl", "namespace default\n\tlineageTag: default")
    write_text(
        root / "namespaces" / "usertypes.tmdl",
        f"namespace usertypes\n\tlineageTag: {stable_uuid('namespace:usertypes')}",
    )
    table_names = list(dict.fromkeys(entity[0] for entity in ONTOLOGY_ENTITIES.values()))
    refs = [
        *(f"ref table {name}" for name in table_names),
        *(f"ref entity usertypes#{name}" for name in ONTOLOGY_ENTITIES),
        "ref namespace default",
        "ref namespace usertypes",
    ]
    write_text(root / "model.tmdl", "model Model\n\n" + "\n".join(refs))
    for table_name in table_names:
        write_text(
            root / "tables" / f"{table_name}.tmdl",
            # Ontology backing keys must match entity keys, not DAX date marking.
            table_tmdl(table_name, include_measures=False, mark_date_table=False)
            + "\n\n"
            + "\n".join(f"\t\tannotation {name} = {value}" for name, value in annotations.items()),
        )
    for entity_name, (table_name, property_names, key_name, label_name) in ONTOLOGY_ENTITIES.items():
        source_columns = dict(TABLES[table_name][1] + PROVENANCE_COLUMNS)
        lines = [
            f"entity usertypes#{entity_name}",
            f"\tlineageTag: {stable_uuid('entity:' + entity_name)}",
            f"\tbackingTable: {table_name}",
            f"\tkeyProperty: {key_name}",
            # Generation 2 has no displayNamePropertyId; retain the label intent.
            f"\tannotation AMC_DisplayNameProperty = {label_name}",
            "",
        ]
        for property_name in property_names:
            lines.extend(
                [
                    f"\tproperty {property_name}",
                    f"\t\tdataType: {tmdl_type(source_columns[property_name])}",
                    f"\t\tlineageTag: {stable_uuid('property:' + entity_name + ':' + property_name)}",
                    "",
                    "\t\tbackingConfiguration",
                    f"\t\t\tvalueColumn: {table_name}.{property_name}",
                    "",
                ]
            )
        write_text(
            root / "entities" / f"usertypes#{entity_name}.tmdl",
            "\n".join(lines),
        )

    relationships = []
    entity_relationships = []
    for (
        relationship_name,
        source_entity,
        target_entity,
        binding_table,
        source_column,
        target_column,
    ) in ONTOLOGY_RELATIONSHIPS:
        source_table, _, source_key, _ = ONTOLOGY_ENTITIES[source_entity]
        target_table, _, target_key, _ = ONTOLOGY_ENTITIES[target_entity]
        if binding_table == source_table and source_column == source_key:
            from_table, from_column = source_table, target_column
            to_table, to_column = target_table, target_key
        elif binding_table == target_table and target_column == target_key:
            from_table, from_column = target_table, source_column
            to_table, to_column = source_table, source_key
        else:
            raise ValueError(f"{relationship_name} needs a dedicated junction-table binding")
        relationship_id = stable_uuid("ontology-relationship:" + relationship_name)
        # Keep the ontology edge without a second ServiceLine -> HCAHPS filter path.
        activity = ["\tisActive: false"] if relationship_name == "Provider belongs to Service Line" else []
        relationships.extend(
            [
                f"relationship '{relationship_id}'",
                *activity,
                "\tfromCardinality: many",
                "\ttoCardinality: one",
                "\tcrossFilteringBehavior: oneDirection",
                f"\tfromColumn: {from_table}.{from_column}",
                f"\ttoColumn: {to_table}.{to_column}",
                "",
            ]
        )
        entity_relationships.extend(
            [
                f"entityRelationship usertypes#{relationship_name.replace(' ', '_')}",
                f"\tlineageTag: {stable_uuid('relationship:' + relationship_name)}",
                f"\tlabel: {relationship_name}",
                f"\tfromEntity: usertypes#{source_entity}",
                f"\ttoEntity: usertypes#{target_entity}",
                "",
                "\tbackingConfiguration",
                f"\t\trelationship: '{relationship_id}'",
                "",
            ]
        )
    write_text(root / "relationships.tmdl", "\n".join(relationships))
    write_text(root / "entityRelationships.tmdl", "\n".join(entity_relationships))


def generate_artifacts() -> None:
    create_semantic_model(
        "AMC Shared Foundation.SemanticModel",
        "AMC Shared Foundation",
        "Governed Direct Lake foundation with conformed dimensions and domain facts.",
        FOUNDATION_TABLES,
    )
    create_semantic_model(
        "AMC CMS Stars Reference.SemanticModel",
        "AMC CMS Stars Reference",
        "Governed CMS results, benchmarks, published ratings, and labeled demo scenarios.",
        CMS_TABLES,
    )
    create_ontology()


def main() -> None:
    target = resolve_target()
    apply_target(target)
    generate_artifacts()
    print("Generated shared semantic models and Fabric IQ ontology.")
    print(f"  source_workspace_id: {SOURCE_WORKSPACE_ID}")
    print(f"  gold_lakehouse_id:   {GOLD_LAKEHOUSE_ID}")
    print(f"  gold_sql_server:     {GOLD_SQL_SERVER}")
    print(f"  gold_database:       {GOLD_DATABASE}")


if __name__ == "__main__":
    main()
