# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse_name": "",
# META       "default_lakehouse_workspace_id": ""
# META     }
# META   }
# META }

# MARKDOWN ********************

# # 04 - Build Source-Separated Silver
# Publishes source-separated Synthea, CMS, reference, and synthetic schemas in SilverLakehouse.


# CELL ********************

import re

from pyspark.sql import DataFrame
from pyspark.sql import functions as F


CONFIG = notebookutils.variableLibrary.getLibrary("AMC-OMOP")
# Bronze is resolved from configuration like Silver, so bronze_lakehouse_name is
# honoured rather than being dead configuration behind the Git auto-bound
# default lakehouse.
BRONZE_LAKEHOUSE = notebookutils.lakehouse.get(CONFIG.bronze_lakehouse_name)
BRONZE_ROOT = (
    f"abfss://{BRONZE_LAKEHOUSE.workspaceId}"
    "@onelake.dfs.fabric.microsoft.com/"
    f"{BRONZE_LAKEHOUSE.id}"
)
BRONZE_CMS_ROOT = f"{BRONZE_ROOT}/{CONFIG.bronze_cms_root}"
BRONZE_SYNTHETIC_ROOT = f"{BRONZE_ROOT}/{CONFIG.bronze_synthetic_root}"
SILVER_LAKEHOUSE = notebookutils.lakehouse.get(CONFIG.silver_lakehouse_name)
SILVER_TABLES_ROOT = (
    f"abfss://{SILVER_LAKEHOUSE.workspaceId}"
    "@onelake.dfs.fabric.microsoft.com/"
    f"{SILVER_LAKEHOUSE.id}/Tables"
)
SYNTHETIC_VERSION = CONFIG.synthetic_version

SYNTHEA_TABLES = [
    "allergies",
    "careplans",
    "claims",
    "claims_transactions",
    "conditions",
    "devices",
    "encounters",
    "facilities",
    "fhir_locations",
    "fhir_organizations",
    "imaging_studies",
    "immunizations",
    "medications",
    "observations",
    "organizations",
    "patient_expenses",
    "patients",
    "payer_transitions",
    "payers",
    "procedures",
    "providers",
    "supplies",
]


def normalize_column(name: str) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", name.strip()).strip("_").lower()


def clean_strings(df: DataFrame) -> DataFrame:
    expressions = []
    for field in df.schema.fields:
        if field.dataType.simpleString() == "string":
            value = F.trim(F.col(field.name))
            expressions.append(
                F.when(
                    value.isin(
                        "",
                        "Not Available",
                        "Not Applicable",
                        "N/A",
                        "NULL",
                        "null",
                    ),
                    F.lit(None),
                )
                .otherwise(value)
                .alias(field.name)
            )
        else:
            expressions.append(F.col(field.name))
    return df.select(*expressions)


def read_csv(path: str) -> DataFrame:
    df = (
        spark.read.option("header", True)
        .option("multiLine", True)
        .option("escape", '"')
        .csv(path)
    )
    normalized = [normalize_column(column) for column in df.columns]
    if len(normalized) != len(set(normalized)):
        raise ValueError(f"Column collision in {path}: {normalized}")
    return clean_strings(df.toDF(*normalized))


def write_delta(schema_name: str, table_name: str, df: DataFrame) -> None:
    target = f"{SILVER_TABLES_ROOT}/{schema_name}/{table_name}"
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(target)
    )
    print(f"Wrote {schema_name}.{table_name}: {df.count():,} rows")


def add_provenance(
    df: DataFrame,
    source_system: str,
    source_dataset: str,
    source_release: str = None,
    *,
    is_synthetic: bool,
) -> DataFrame:
    return (
        df.withColumn("source_system", F.lit(source_system))
        .withColumn("source_dataset", F.lit(source_dataset))
        .withColumn("source_release", F.lit(source_release))
        .withColumn("is_synthetic", F.lit(is_synthetic))
        .withColumn(
            "generation_version",
            F.lit(SYNTHETIC_VERSION if is_synthetic else None),
        )
        .withColumn("loaded_at", F.current_timestamp())
    )


manifest = read_csv(f"{BRONZE_CMS_ROOT}/manifest.csv")
release_by_dataset = {
    row["dataset_key"]: row["released"]
    for row in manifest.select("dataset_key", "released").collect()
}

# Preserve the current Synthea model under a source-specific schema.
for table_name in SYNTHEA_TABLES:
    source = spark.read.format("delta").load(
        f"{SILVER_TABLES_ROOT}/dbo/{table_name}"
    )
    write_delta(
        "synthea",
        table_name,
        add_provenance(source, "Synthea", table_name, is_synthetic=True),
    )

provider_reference = spark.read.format("delta").load(
    f"{SILVER_TABLES_ROOT}/dbo/provider_facilities_reference"
)
write_delta(
    "reference",
    "provider_facilities",
    add_provenance(
        provider_reference,
        "Synthea",
        "provider reference files",
        is_synthetic=True,
    ),
)

facility_supplemental = spark.read.format("delta").load(
    f"{SILVER_TABLES_ROOT}/dbo/facility_supplemental"
)

# Normalize each authoritative CMS source independently.
cms_tables = {}
for dataset_key in release_by_dataset:
    df = read_csv(f"{BRONZE_CMS_ROOT}/{dataset_key}.csv")
    for date_column in ("start_date", "end_date"):
        if date_column in df.columns:
            df = df.withColumn(
                date_column, F.to_date(F.col(date_column), "MM/dd/yyyy")
            )
    cms_tables[dataset_key] = add_provenance(
        df,
        "CMS Provider Data Catalog",
        dataset_key,
        release_by_dataset[dataset_key],
        is_synthetic=False,
    )
    write_delta("cms", dataset_key, cms_tables[dataset_key])


def numeric(column_name: str):
    return F.regexp_replace(F.col(column_name), ",", "").cast("double")


def common_result(
    df: DataFrame,
    dataset_key: str,
    measure_id,
    measure_name,
    score_raw,
    domain,
    denominator=F.lit(None),
    compared_to_national=F.lit(None),
    lower_estimate=F.lit(None),
    higher_estimate=F.lit(None),
    footnote=F.lit(None),
    start_date=F.lit(None).cast("date"),
    end_date=F.lit(None).cast("date"),
) -> DataFrame:
    return df.select(
        F.col("facility_id"),
        F.col("facility_name"),
        F.col("state"),
        measure_id.alias("measure_id"),
        measure_name.alias("measure_name"),
        F.lit(domain).alias("cms_domain"),
        score_raw.alias("score_raw"),
        F.regexp_replace(score_raw, ",", "").cast("double").alias(
            "score_numeric"
        ),
        F.regexp_replace(denominator, ",", "").cast("double").alias(
            "denominator"
        ),
        compared_to_national.alias("compared_to_national"),
        F.regexp_replace(lower_estimate, ",", "")
        .cast("double")
        .alias("lower_estimate"),
        F.regexp_replace(higher_estimate, ",", "")
        .cast("double")
        .alias("higher_estimate"),
        footnote.alias("footnote"),
        start_date.alias("start_date"),
        end_date.alias("end_date"),
        F.lit(dataset_key).alias("source_dataset"),
        F.lit(release_by_dataset[dataset_key]).alias("source_release"),
        F.lit("CMS Provider Data Catalog").alias("source_system"),
        F.lit(False).alias("is_synthetic"),
        F.lit(None).cast("string").alias("generation_version"),
        F.current_timestamp().alias("loaded_at"),
    )


general = cms_tables["hospital_general_information"]
general_results = common_result(
    general,
    "hospital_general_information",
    F.lit("HOSPITAL_OVERALL_RATING"),
    F.lit("Hospital overall rating"),
    F.col("hospital_overall_rating"),
    "Overall",
    footnote=F.col("hospital_overall_rating_footnote"),
    end_date=F.to_date(F.lit(release_by_dataset["hospital_general_information"])),
)

hcahps = cms_tables["hcahps_hospital"]
hcahps_score = F.coalesce(
    F.col("hcahps_linear_mean_value"),
    F.col("hcahps_answer_percent"),
    F.col("patient_survey_star_rating"),
)
hcahps_results = common_result(
    hcahps,
    "hcahps_hospital",
    F.col("hcahps_measure_id"),
    F.col("hcahps_question"),
    hcahps_score,
    "Patient Experience",
    denominator=F.col("number_of_completed_surveys"),
    footnote=F.coalesce(
        F.col("hcahps_answer_percent_footnote"),
        F.col("patient_survey_star_rating_footnote"),
    ),
    start_date=F.col("start_date"),
    end_date=F.col("end_date"),
)

complications = cms_tables["complications_deaths_hospital"]
complications_domain = (
    F.when(F.col("measure_id").startswith("MORT"), "Mortality")
    .when(F.col("measure_id") == "Hybrid_HWM", "Mortality")
    .otherwise("Safety")
)
complications_results = common_result(
    complications,
    "complications_deaths_hospital",
    F.col("measure_id"),
    F.col("measure_name"),
    F.col("score"),
    "Safety",
    denominator=F.col("denominator"),
    compared_to_national=F.col("compared_to_national"),
    lower_estimate=F.col("lower_estimate"),
    higher_estimate=F.col("higher_estimate"),
    footnote=F.col("footnote"),
    start_date=F.col("start_date"),
    end_date=F.col("end_date"),
).withColumn("cms_domain", complications_domain)

unplanned = cms_tables["unplanned_hospital_visits"]
unplanned_domain = F.when(
    F.col("measure_id").rlike("^(READM|EDAC|Hybrid_HWR)"),
    "Readmission",
).otherwise("Timeliness & Effectiveness")
unplanned_results = common_result(
    unplanned,
    "unplanned_hospital_visits",
    F.col("measure_id"),
    F.col("measure_name"),
    F.col("score"),
    "Readmission",
    denominator=F.col("denominator"),
    compared_to_national=F.col("compared_to_national"),
    lower_estimate=F.col("lower_estimate"),
    higher_estimate=F.col("higher_estimate"),
    footnote=F.col("footnote"),
    start_date=F.col("start_date"),
    end_date=F.col("end_date"),
).withColumn("cms_domain", unplanned_domain)

hai = cms_tables["healthcare_associated_infections"]
hai_results = common_result(
    hai,
    "healthcare_associated_infections",
    F.col("measure_id"),
    F.col("measure_name"),
    F.col("score"),
    "Safety",
    compared_to_national=F.col("compared_to_national"),
    footnote=F.col("footnote"),
    start_date=F.col("start_date"),
    end_date=F.col("end_date"),
)

timely = cms_tables["timely_effective_care"]
timely_domain = F.when(
    F.col("measure_id").rlike("^(IMM|TOB|SUB|PC_)")
    | F.lower(F.col("measure_name")).rlike(
        "prevent|vaccin|tobacco|screen"
    ),
    "Preventive Care",
).otherwise("Timeliness & Effectiveness")
timely_results = common_result(
    timely,
    "timely_effective_care",
    F.col("measure_id"),
    F.col("measure_name"),
    F.col("score"),
    "Timeliness & Effectiveness",
    denominator=F.col("sample"),
    footnote=F.col("footnote"),
    start_date=F.col("start_date"),
    end_date=F.col("end_date"),
).withColumn("cms_domain", timely_domain)

cms_measure_results = (
    general_results.unionByName(hcahps_results)
    .unionByName(complications_results)
    .unionByName(unplanned_results)
    .unionByName(hai_results)
    .unionByName(timely_results)
    .dropDuplicates(
        ["facility_id", "measure_id", "start_date", "end_date", "source_dataset"]
    )
)
write_delta("cms", "measure_results", cms_measure_results)

# Directionality is classified explicitly, never inferred by default.
# An earlier revision inferred direction from an anchored prefix regex and sent
# everything unmatched to "Higher is better". A live run against CMS release
# 2026-08-13 showed 27 measures scored backwards, including H_RECMND_DN
# ("patients who reported NO, they would probably not or definitely not
# recommend the hospital") and, worse, Hybrid_HWM and Hybrid_HWR -- a mortality
# rate and a readmission rate that escaped the ^(MORT|READM|...) prefixes
# because CMS publishes them under a Hybrid_ prefix. The listed prefixes were
# all correct; the *unsafe default* was the defect. Anything not positively
# classified is now "Not directional" and is excluded from benchmark targets
# and percentiles rather than being silently scored.

lower_is_better = (
    # Outcome and safety families where a higher rate is unambiguously worse.
    # OP_23 is deliberately NOT in this list: it sits between OP_22 and OP_29 by
    # id but it is "Head CT results", the percentage of stroke patients whose
    # scan was interpreted within 45 minutes, so a higher score is better. It
    # was in the original prefix list and scored backwards from the start.
    # Scores confirm the reading: OP_23 spans 0-100 averaging 70.5, the shape of
    # SEP_1 (a higher-is-better percentage), whereas the genuine delay measure
    # OP_18b spans 42-413 minutes.
    F.col("measure_id").rlike("^(MORT|READM|EDAC|HAI|PSI|COMP|OP_18|OP_22)")
    # CMS publishes hospital-wide mortality and readmission under a Hybrid_
    # prefix, which the family prefixes above do not reach.
    | F.col("measure_id").rlike("^(Hybrid_HWM|Hybrid_HWR)$")
    # Hospital Harm events: hyper/hypoglycaemia, opioid adverse events.
    | F.col("measure_id").rlike("^HH_")
    # Outpatient measures expressed as unplanned-visit or admission rates.
    | F.col("measure_id").rlike("^(OP_32|OP_35_ADM|OP_35_ED|OP_36)$")
    # Concurrent opioid/benzodiazepine prescribing. The name reads as a positive
    # ("Safe Use of Opioids") but the measure reports the rate of unsafe
    # concurrent prescribing, so lower is better. Scores average 15% with a
    # 57% ceiling, consistent with an adverse rate rather than a compliance rate.
    | (F.col("measure_id") == F.lit("SAFE_USE_OF_OPIOIDS"))
    # HCAHPS bottom-box responses. The suffix carries the polarity:
    #   _SN_P  "Sometimes or Never"      _N_P  "NO, they did not"
    #   _DN    "definitely/probably not" _0_6  hospital rated 6 or lower
    | F.col("measure_id").rlike("(_SN_P|_N_P|_DN|_0_6)$")
)
# Middle-box and volume measures have no direction of goodness at all. Scoring
# them in either direction is a fabricated judgement, so they are excluded.
not_directional = (
    # HCAHPS middle box: "Usually", a 7-8 rating, "probably would recommend".
    F.col("measure_id").rlike("(_U_P|_7_8|_PY)$")
    # Emergency department volume is a census, not a quality result.
    | (F.col("measure_id") == F.lit("EDV"))
)
measure_catalog = (
    cms_measure_results.select(
        "measure_id",
        "measure_name",
        "cms_domain",
        "source_dataset",
        "source_release",
    )
    .dropDuplicates(["measure_id", "cms_domain"])
    .withColumn(
        "directionality",
        F.when(lower_is_better, "Lower is better")
        .when(not_directional, "Not directional")
        .otherwise("Higher is better"),
    )
    .withColumn("measure_weight", F.lit(1.0))
    .withColumn("benchmark_method", F.lit("National distribution"))
    .withColumn("source_system", F.lit("CMS Provider Data Catalog"))
    .withColumn("is_synthetic", F.lit(False))
    .withColumn("generation_version", F.lit(None).cast("string"))
    .withColumn("loaded_at", F.current_timestamp())
)
write_delta("reference", "cms_measure_catalog", measure_catalog)

facilities = spark.read.format("delta").load(
    f"{SILVER_TABLES_ROOT}/synthea/facilities"
)
facility_crosswalk = (
    facilities.select(
        F.col("facility_id").alias("synthea_facility_id"),
        F.col("facility_name").alias("synthea_facility_name"),
        F.col("cms_provider_id"),
        "npi",
        "state",
    )
    .join(
        general.select(
            F.col("facility_id").alias("cms_provider_id"),
            F.col("facility_name").alias("cms_facility_name"),
            F.col("hospital_type"),
            F.col("hospital_ownership"),
            F.col("hospital_overall_rating"),
        ),
        "cms_provider_id",
        "left",
    )
    .withColumn(
        "match_status",
        F.when(F.col("cms_facility_name").isNotNull(), "Matched").otherwise(
            "No CMS hospital match"
        ),
    )
)
write_delta(
    "reference",
    "facility_cms_crosswalk",
    add_provenance(
        facility_crosswalk,
        "Derived crosswalk",
        "Synthea facility to CMS provider",
        max(release_by_dataset.values()),
        is_synthetic=False,
    ),
)

conditions = spark.read.format("delta").load(
    f"{SILVER_TABLES_ROOT}/synthea/conditions"
)
diagnosis_classification = (
    conditions.select("system", "code", "description")
    .dropDuplicates()
    .withColumn(
        "condition_category",
        F.when(
            F.lower("description").rlike("heart|cardiac|myocard"),
            "Cardiovascular",
        )
        .when(F.lower("description").rlike("lung|pneum|asthma|copd"), "Respiratory")
        .when(F.lower("description").rlike("diabetes|glucose"), "Endocrine")
        .when(F.lower("description").rlike("cancer|carcinoma|neoplasm"), "Oncology")
        .when(F.lower("description").rlike("mental|depress|anxiety"), "Behavioral Health")
        .otherwise("Other"),
    )
    .withColumn(
        "cms_inclusion_category",
        F.when(
            F.lower("description").rlike(
                "heart failure|myocardial infarction|pneumonia|copd|stroke|sepsis"
            ),
            "Common CMS outcome cohort",
        ).otherwise("Not classified"),
    )
    .withColumn("icd10_code", F.lit(None).cast("string"))
)
write_delta(
    "reference",
    "diagnosis_classification",
    add_provenance(
        diagnosis_classification,
        "Derived reference",
        "Synthea diagnosis classification",
        is_synthetic=True,
    ),
)

providers = spark.read.format("delta").load(
    f"{SILVER_TABLES_ROOT}/synthea/providers"
)
service_line_mapping = (
    providers.select(F.col("speciality").alias("provider_specialty"))
    .filter(F.col("provider_specialty").isNotNull())
    .dropDuplicates()
    .withColumn(
        "service_line",
        F.when(F.lower("provider_specialty").rlike("card"), "Cardiology")
        .when(F.lower("provider_specialty").rlike("ortho"), "Orthopedics")
        .when(F.lower("provider_specialty").rlike("oncol"), "Oncology")
        .when(
            F.lower("provider_specialty").rlike("obstet|gynecol"),
            "Women's Health",
        )
        .when(F.lower("provider_specialty").rlike("pediatr"), "Pediatrics")
        .when(F.lower("provider_specialty").rlike("emergency"), "Emergency Care")
        .otherwise("General Medicine"),
    )
    .withColumn("clinical_program", F.col("service_line"))
)
write_delta(
    "reference",
    "service_line_mapping",
    add_provenance(
        service_line_mapping,
        "Derived reference",
        "Provider specialty service-line mapping",
        is_synthetic=True,
    ),
)

# Generate clearly labeled supplemental events at the grains required by Gold.
# Checkpoints are wiped at the start of every run rather than at the end, so a
# failed run leaves its breadcrumbs behind for diagnosis without them ever
# accumulating across runs.
DEBUG_ROOT = f"{BRONZE_ROOT}/Files/_silver_build_checkpoints"
if notebookutils.fs.exists(DEBUG_ROOT):
    notebookutils.fs.rm(DEBUG_ROOT, recurse=True)
notebookutils.fs.mkdirs(DEBUG_ROOT)
print(f"Build checkpoints: {DEBUG_ROOT}")


def checkpoint(name: str) -> None:
    notebookutils.fs.put(f"{DEBUG_ROOT}/{name}.txt", "ok", overwrite=True)


encounters = spark.read.format("delta").load(
    f"{SILVER_TABLES_ROOT}/synthea/encounters"
)
patients = spark.read.format("delta").load(
    f"{SILVER_TABLES_ROOT}/synthea/patients"
)

inpatient = encounters.filter(F.lower("encounterclass") == "inpatient")
hash_value = F.pmod(F.xxhash64("id"), F.lit(1000))

hcahps_responses = (
    inpatient.filter(hash_value % 3 == 0)
    .select(
        F.sha2(F.concat_ws("|", F.col("id"), F.lit("HCAHPS")), 256).alias(
            "survey_id"
        ),
        F.col("patient"),
        F.col("organization").alias("facility_id"),
        F.col("provider"),
        F.col("id").alias("encounter_id"),
        F.date_add(F.to_date("stop"), 14).alias("survey_date"),
        (F.pmod(F.xxhash64("id", F.lit("overall")), F.lit(5)) + 1).alias(
            "overall_score"
        ),
        (F.pmod(F.xxhash64("id", F.lit("nurse")), F.lit(5)) + 1).alias(
            "nurse_communication_score"
        ),
        (F.pmod(F.xxhash64("id", F.lit("physician")), F.lit(5)) + 1).alias(
            "physician_communication_score"
        ),
        (F.pmod(F.xxhash64("id", F.lit("responsive")), F.lit(5)) + 1).alias(
            "responsiveness_score"
        ),
        (F.pmod(F.xxhash64("id", F.lit("transition")), F.lit(5)) + 1).alias(
            "care_transition_score"
        ),
    )
    .withColumn("recommend_hospital_flag", F.col("overall_score") >= 4)
    .withColumn(
        "comment_text",
        F.when(
            F.col("overall_score") >= 4,
            "The care team communicated clearly and supported my transition home.",
        ).otherwise(
            "Communication and responsiveness could have been more consistent."
        ),
    )
)
checkpoint("01_hcahps_constructed")

event_type = F.element_at(
    F.array(
        F.lit("Healthcare-associated infection"),
        F.lit("Patient fall"),
        F.lit("Pressure injury"),
        F.lit("Medication event"),
    ),
    (F.pmod(F.xxhash64("id", F.lit("event")), F.lit(4)) + 1).cast("int"),
)
safety_events = (
    inpatient.filter(hash_value % 20 == 0)
    .select(
        F.sha2(F.concat_ws("|", F.col("id"), F.lit("SAFETY")), 256).alias(
            "event_id"
        ),
        F.col("patient"),
        F.col("organization").alias("facility_id"),
        F.col("provider"),
        F.col("id").alias("encounter_id"),
        F.to_date("stop").alias("event_date"),
        event_type.alias("event_type"),
        F.element_at(
            F.array(F.lit("None"), F.lit("Low"), F.lit("Moderate"), F.lit("Severe")),
            (F.pmod(F.xxhash64("id", F.lit("harm")), F.lit(4)) + 1).cast(
                "int"
            ),
        ).alias("harm_level"),
    )
    .withColumn(
        "hai_flag", F.col("event_type") == "Healthcare-associated infection"
    )
    .withColumn("fall_flag", F.col("event_type") == "Patient fall")
    .withColumn("pressure_injury_flag", F.col("event_type") == "Pressure injury")
    .withColumn("medication_event_flag", F.col("event_type") == "Medication event")
)
checkpoint("02_safety_constructed")

access_events = (
    encounters.filter(
        F.lower("encounterclass").isin("ambulatory", "outpatient", "wellness")
    )
    .select(
        F.sha2(F.concat_ws("|", F.col("id"), F.lit("ACCESS")), 256).alias(
            "scheduled_service_id"
        ),
        F.col("id").alias("encounter_id"),
        F.col("patient"),
        F.col("organization").alias("facility_id"),
        F.col("provider"),
        F.to_date("start").alias("appointment_date"),
        (
            F.pmod(F.xxhash64("id", F.lit("wait")), F.lit(45)) + 1
        ).alias("days_to_appointment"),
        (
            F.pmod(F.xxhash64("id", F.lit("treatment")), F.lit(240)) + 15
        ).alias("_candidate_treatment_minutes"),
        (
            F.pmod(F.xxhash64("id", F.lit("referral")), F.lit(10)) != 0
        ).alias("_candidate_referral_conversion"),
        (
            F.pmod(F.xxhash64("id", F.lit("noshow")), F.lit(20)) == 0
        ).alias("no_show_flag"),
    )
    # The no-show flag is authoritative. Realized-care attributes are derived
    # from it so a row can never be a no-show that also received treatment or
    # converted a referral.
    .withColumn(
        "time_to_treatment_minutes",
        F.when(
            ~F.col("no_show_flag"), F.col("_candidate_treatment_minutes")
        ),
    )
    .withColumn(
        "referral_conversion_flag",
        F.when(F.col("no_show_flag"), F.lit(False)).otherwise(
            F.col("_candidate_referral_conversion")
        ),
    )
    .drop("_candidate_treatment_minutes", "_candidate_referral_conversion")
    .withColumn(
        "appointment_created_date",
        F.expr(
            "date_sub(appointment_date, cast(days_to_appointment as int))"
        ),
    )
)
checkpoint("03_access_constructed")

# One explicit measurement period anchors preventive eligibility, completion
# windows, and opportunity identity. Previously the identity hash embedded a
# literal 2026 while ages and dates used the runtime date, so reruns in a
# different year silently reused identifiers for different results.
MEASUREMENT_PERIOD_END = F.current_date()
MEASUREMENT_YEAR = F.year(MEASUREMENT_PERIOD_END)
# Clinically appropriate lookback windows, in months, for "currently up to
# date" rather than "ever happened".
PREVENTIVE_LOOKBACK_MONTHS = {
    "PREV_FLU": 12,
    "PREV_CRC": 120,
    "PREV_MAMMO": 24,
    "PREV_BP": 12,
}

patient_age = F.floor(
    F.months_between(MEASUREMENT_PERIOD_END, F.col("birthdate")) / F.lit(12)
)
# SNOMED codes Synthea uses for these screenings. Matching on code as well as
# description keeps the measure working if a release renames the description.
CRC_PROCEDURE_CODES = ["73761001", "310634005"]
MAMMO_PROCEDURE_CODES = ["71651007", "24623002"]
patient_base = patients.select("id", "gender", "birthdate").withColumn(
    "age", patient_age
)
preventive_measures = spark.createDataFrame(
    [
        ("PREV_FLU", "Annual influenza vaccination"),
        ("PREV_CRC", "Colorectal cancer screening"),
        ("PREV_MAMMO", "Breast cancer screening"),
        ("PREV_BP", "Blood pressure screening"),
    ],
    ["measure_id", "measure_name"],
)
patient_events = (
    patients.select(F.col("id").alias("patient"))
    .join(
        spark.read.format("delta")
        .load(f"{SILVER_TABLES_ROOT}/synthea/immunizations")
        .filter(F.lower("description").contains("influenza"))
        .groupBy("patient")
        .agg(F.max(F.to_date("date")).alias("last_flu")),
        "patient",
        "left",
    )
    .join(
        spark.read.format("delta")
        .load(f"{SILVER_TABLES_ROOT}/synthea/procedures")
        # Synthea labels these "Colonoscopy (procedure)" and
        # "Mammography (procedure)"/"Screening mammography (procedure)", so
        # match on the word stems and the SNOMED codes rather than "mammogram".
        .filter(
            F.lower("description").rlike("colonoscopy|mammogra")
            | F.col("code").isin(CRC_PROCEDURE_CODES + MAMMO_PROCEDURE_CODES)
        )
        .groupBy("patient")
        .agg(
            F.max(
                F.when(
                    F.lower("description").contains("colonoscopy")
                    | F.col("code").isin(CRC_PROCEDURE_CODES),
                    F.to_date("start"),
                )
            ).alias("last_crc"),
            F.max(
                F.when(
                    F.lower("description").rlike("mammogra")
                    | F.col("code").isin(MAMMO_PROCEDURE_CODES),
                    F.to_date("start"),
                )
            ).alias("last_mammo"),
        ),
        "patient",
        "left",
    )
    .join(
        spark.read.format("delta")
        .load(f"{SILVER_TABLES_ROOT}/synthea/observations")
        .filter(F.lower("description").contains("blood pressure"))
        .groupBy("patient")
        .agg(F.max(F.to_date("date")).alias("last_bp")),
        "patient",
        "left",
    )
)
checkpoint("04_patient_events_constructed")
preventive_opportunities = (
    patient_base.alias("pb")
    .crossJoin(preventive_measures.alias("pm"))
    .withColumn(
        "eligible_flag",
        F.when(F.col("measure_id") == "PREV_FLU", F.col("age") >= 18)
        .when(
            F.col("measure_id") == "PREV_CRC",
            F.col("age").between(45, 75),
        )
        .when(
            F.col("measure_id") == "PREV_MAMMO",
            (F.col("gender") == "F") & F.col("age").between(50, 74),
        )
        .when(F.col("measure_id") == "PREV_BP", F.col("age") >= 18)
        .otherwise(False),
    )
    .filter("eligible_flag")
    .join(
        patient_events.alias("pe"),
        F.col("pb.id") == F.col("pe.patient"),
        "left",
    )
    .withColumn(
        "last_qualifying_event_date",
        F.when(F.col("measure_id") == "PREV_FLU", F.col("last_flu"))
        .when(F.col("measure_id") == "PREV_CRC", F.col("last_crc"))
        .when(F.col("measure_id") == "PREV_MAMMO", F.col("last_mammo"))
        .when(F.col("measure_id") == "PREV_BP", F.col("last_bp")),
    )
    .withColumn(
        "lookback_months",
        F.when(F.col("measure_id") == "PREV_FLU", F.lit(PREVENTIVE_LOOKBACK_MONTHS["PREV_FLU"]))
        .when(F.col("measure_id") == "PREV_CRC", F.lit(PREVENTIVE_LOOKBACK_MONTHS["PREV_CRC"]))
        .when(F.col("measure_id") == "PREV_MAMMO", F.lit(PREVENTIVE_LOOKBACK_MONTHS["PREV_MAMMO"]))
        .when(F.col("measure_id") == "PREV_BP", F.lit(PREVENTIVE_LOOKBACK_MONTHS["PREV_BP"])),
    )
    .withColumn(
        # Complete means "up to date within the clinical lookback window", not
        # "this ever happened at any point in the patient's life".
        "completed_flag",
        F.coalesce(
            F.col("last_qualifying_event_date").isNotNull()
            & (
                F.months_between(
                    MEASUREMENT_PERIOD_END, F.col("last_qualifying_event_date")
                )
                <= F.col("lookback_months")
            ),
            F.lit(False),
        ),
    )
    .select(
        F.sha2(
            F.concat_ws(
                "|", F.col("pb.id"), "measure_id", MEASUREMENT_YEAR
            ),
            256,
        ).alias("opportunity_id"),
        F.col("pb.id").alias("patient"),
        "measure_id",
        "measure_name",
        MEASUREMENT_PERIOD_END.alias("opportunity_date"),
        MEASUREMENT_YEAR.alias("measurement_year"),
        "lookback_months",
        "last_qualifying_event_date",
        "eligible_flag",
        "completed_flag",
        F.when(F.col("completed_flag"), F.lit(100.0))
        .otherwise(F.lit(0.0))
        .alias("compliance_percent"),
        (~F.col("completed_flag")).alias("outreach_needed_flag"),
    )
)
checkpoint("05_preventive_constructed")

synthetic_tables = {
    "facility_supplemental": facility_supplemental,
    "hcahps_responses": hcahps_responses,
    "patient_safety_events": safety_events,
    "access_events": access_events,
    "preventive_opportunities": preventive_opportunities,
}

if notebookutils.fs.exists(BRONZE_SYNTHETIC_ROOT):
    notebookutils.fs.rm(BRONZE_SYNTHETIC_ROOT, recurse=True)
notebookutils.fs.mkdirs(BRONZE_SYNTHETIC_ROOT)

for table_name, df in synthetic_tables.items():
    enriched = add_provenance(
        df,
        "Multi-AMC synthetic generator",
        table_name,
        SYNTHETIC_VERSION,
        is_synthetic=True,
    )
    raw_path = f"{BRONZE_SYNTHETIC_ROOT}/{table_name}"
    enriched.write.mode("overwrite").parquet(raw_path)
    write_delta(
        "synthetic",
        table_name,
        spark.read.parquet(raw_path),
    )

print("Source-separated Silver publication completed")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
