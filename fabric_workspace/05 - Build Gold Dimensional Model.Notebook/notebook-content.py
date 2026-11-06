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

# # 05 - Build Gold Dimensional Model
# Builds conformed dimensions, quality facts, CMS benchmarks, and the integrated Star Rating scorecard in GoldLakehouse.


# CELL ********************

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F

import uuid
from datetime import datetime, timezone


CONFIG = notebookutils.variableLibrary.getLibrary("AMC-OMOP")
SILVER_LAKEHOUSE = notebookutils.lakehouse.get(CONFIG.silver_lakehouse_name)
GOLD_LAKEHOUSE = notebookutils.lakehouse.get(CONFIG.gold_lakehouse_name)
SILVER_ROOT = (
    f"abfss://{SILVER_LAKEHOUSE.workspaceId}"
    "@onelake.dfs.fabric.microsoft.com/"
    f"{SILVER_LAKEHOUSE.id}/Tables"
)
GOLD_ROOT = (
    f"abfss://{GOLD_LAKEHOUSE.workspaceId}"
    "@onelake.dfs.fabric.microsoft.com/"
    f"{GOLD_LAKEHOUSE.id}/Tables"
)
MODEL_VERSION = CONFIG.gold_model_version
# CMS publishes State as a two-letter postal code, so the configured
# abbreviation is a drop-in for the state benchmark scope.
SYNTHEA_STATE_ABBREVIATION = CONFIG.synthea_state_abbreviation
# Every table written by this run carries the same identifier, so a consumer can
# prove the whole Gold layer came from one successful build rather than a mix of
# a completed run and a later failed one.
PUBLICATION_RUN_ID = str(uuid.uuid4())
PUBLICATION_STARTED_AT = datetime.now(timezone.utc)
PUBLISH_RESULTS = []
print(f"Publication run {PUBLICATION_RUN_ID} started at {PUBLICATION_STARTED_AT.isoformat()}")


def silver(schema_name: str, table_name: str) -> DataFrame:
    return spark.read.format("delta").load(
        f"{SILVER_ROOT}/{schema_name}/{table_name}"
    )


def write_gold(schema_name: str, table_name: str, df: DataFrame) -> None:
    target = f"{GOLD_ROOT}/{schema_name}/{table_name}"
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(target)
    )
    row_count = df.count()
    PUBLISH_RESULTS.append((schema_name, table_name, row_count))
    print(f"Wrote {schema_name}.{table_name}: {row_count:,} rows")


def surrogate_key(*columns):
    source_columns = [
        F.col(column) if isinstance(column, str) else column
        for column in columns
    ]
    normalized = [
        F.coalesce(column.cast("string"), F.lit("<NULL>"))
        for column in source_columns
    ]
    has_business_key = source_columns[0].isNotNull()
    for column in source_columns[1:]:
        has_business_key = has_business_key | column.isNotNull()
    return F.when(has_business_key, F.xxhash64(*normalized))


def date_key(column):
    return F.date_format(column, "yyyyMMdd").cast("int")


# Synthea has emitted the condition coding system as "SNOMED-CT", "SNOMED" and
# as a URI across releases. The dimension and every fact must hash the same
# canonical value or the diagnosis foreign key can never resolve.
CODE_SYSTEM_SNOMED = "SNOMED-CT"


def canonical_code_system(column):
    """Normalize any SNOMED spelling to one canonical coding-system value."""
    source = F.col(column) if isinstance(column, str) else column
    return F.when(
        F.lower(source).rlike("snomed|snomed.info/sct"),
        F.lit(CODE_SYSTEM_SNOMED),
    ).otherwise(F.upper(F.trim(source)))


def gold_provenance(
    df: DataFrame,
    source_system: str,
    source_dataset: str,
    is_synthetic: bool,
) -> DataFrame:
    return (
        df.withColumn("source_system", F.lit(source_system))
        .withColumn("source_dataset", F.lit(source_dataset))
        .withColumn("is_synthetic", F.lit(is_synthetic))
        .withColumn("model_version", F.lit(MODEL_VERSION))
        .withColumn("publication_run_id", F.lit(PUBLICATION_RUN_ID))
        .withColumn("loaded_at", F.current_timestamp())
    )


VALIDATION_TARGET = f"{GOLD_ROOT}/scorecard/model_validation"
PUBLICATION_STATE_TARGET = f"{GOLD_ROOT}/scorecard/publication_state"


def write_validation(metrics) -> None:
    # metric_value is a bigint. Spark infers this column's type from the tuples,
    # so a single float anywhere in the list makes inference fail with
    # "Can not merge type LongType and DoubleType" -- and it fails *here*, after
    # every Gold table has already been rewritten, leaving the run with no
    # terminal publication_state row. Coerce explicitly so a ratio-valued metric
    # can never abort a publication that otherwise succeeded. Express fractional
    # metrics in scaled integer units (percent, basis points) instead.
    coerced = [
        (
            metric_group,
            metric_name,
            int(metric_value) if metric_value is not None else None,
            validation_status,
        )
        for metric_group, metric_name, metric_value, validation_status in metrics
    ]
    frame = spark.createDataFrame(
        coerced,
        ["metric_group", "metric_name", "metric_value", "validation_status"],
    )
    (
        gold_provenance(frame, "Gold validation", "model publication checks", False)
        .write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(VALIDATION_TARGET)
    )


def write_publication_state(state: str) -> None:
    """Append the run's publication state without disturbing model_validation.

    The claim has to be visible before any Gold table is rewritten, otherwise a
    run that fails partway leaves the previous run's PASS rows looking current.

    This table is append-only and carries publication_run_id, so it is the only
    record a later run cannot overwrite. model_validation is still replaced on
    every completed run, including a failed one, because by the time validation
    executes the Gold tables it describes have already been rewritten and the
    previous run's verdict no longer describes anything that exists. A run that
    dies before reaching validation leaves IN_PROGRESS with no terminal row,
    which is the signal that model_validation describes an earlier publication.
    """
    frame = spark.createDataFrame(
        [(state,)],
        ["publication_state"],
    )
    (
        gold_provenance(frame, "Gold validation", "model publication state", False)
        .write.format("delta")
        .mode("append")
        .option("mergeSchema", "true")
        .save(PUBLICATION_STATE_TARGET)
    )


def fail_publication(message: str) -> None:
    """Record the run as failed, then stop.

    Every deliberate abort goes through here so the state machine cannot end on
    IN_PROGRESS when the notebook itself detected the problem. An abrupt kill
    still leaves IN_PROGRESS, which the runbook already treats as failure.
    """
    write_publication_state("FAILED")
    raise ValueError(message)


write_publication_state("IN_PROGRESS")

patients = silver("synthea", "patients")
encounters = silver("synthea", "encounters")
conditions = silver("synthea", "conditions")
facilities = silver("synthea", "facilities")
providers = silver("synthea", "providers")
payers = silver("synthea", "payers")
payer_transitions = silver("synthea", "payer_transitions")
service_line_mapping = silver("reference", "service_line_mapping")
diagnosis_classification = silver("reference", "diagnosis_classification")
measure_catalog = silver("reference", "cms_measure_catalog")
facility_crosswalk = silver("reference", "facility_cms_crosswalk")
cms_results = silver("cms", "measure_results")

# ---------------------------------------------------------------------------
# Conformed dimensions
# ---------------------------------------------------------------------------
date_bounds = encounters.agg(
    F.min(F.to_date("start")).alias("minimum_date"),
    F.max(F.to_date("stop")).alias("maximum_date"),
).first()
# Encounters alone do not bound the calendar. HCAHPS surveys land 14 days after
# discharge and preventive opportunities are dated with current_date(), which is
# later still whenever the Silver and Gold notebooks run on different days. Pad
# both ends so no fact can emit a date_key outside dim_date.
DATE_PADDING_DAYS = 400
dim_date = (
    spark.range(1)
    .select(
        F.explode(
            F.sequence(
                F.date_sub(F.lit(date_bounds["minimum_date"]), 1),
                F.date_add(
                    F.greatest(
                        F.lit(date_bounds["maximum_date"]), F.current_date()
                    ),
                    DATE_PADDING_DAYS,
                ),
            )
        ).alias("full_date")
    )
    .select(
        date_key("full_date").alias("date_key"),
        "full_date",
        F.dayofweek("full_date").alias("day_of_week_number"),
        F.date_format("full_date", "EEEE").alias("day_name"),
        F.weekofyear("full_date").alias("week_of_year"),
        F.month("full_date").alias("month_number"),
        F.date_format("full_date", "MMMM").alias("month_name"),
        F.quarter("full_date").alias("quarter_number"),
        F.year("full_date").alias("calendar_year"),
        F.concat(F.lit("FY"), F.year("full_date")).alias("fiscal_period"),
        F.concat(
            F.year("full_date"),
            F.lit(" Q"),
            F.quarter("full_date"),
        ).alias("cms_reporting_period"),
    )
)
write_gold(
    "conformed",
    "dim_date",
    gold_provenance(dim_date, "Derived", "Silver clinical dates", True),
)

chronic_counts = (
    conditions.filter(F.col("stop").isNull() | (F.col("stop") >= F.current_date()))
    .groupBy("patient")
    .agg(F.countDistinct("code").alias("chronic_condition_count"))
)
coverage = (
    payer_transitions.alias("pt")
    .join(
        payers.select(
            F.col("id").alias("payer_id"),
            F.col("name").alias("payer_name"),
        ),
        F.col("pt.payer") == F.col("payer_id"),
        "left",
    )
    .groupBy("pt.patient")
    .agg(
        F.max(F.lower("payer_name").contains("medicare").cast("int")).alias(
            "medicare_indicator"
        ),
        F.max(
            F.lower("payer_name").contains("dual").cast("int")
        ).alias("dual_eligibility_indicator"),
    )
    .withColumnRenamed("patient", "coverage_patient")
)
dim_patient = (
    patients.alias("p")
    .join(chronic_counts, F.col("p.id") == F.col("patient"), "left")
    .drop("patient")
    .join(coverage, F.col("p.id") == F.col("coverage_patient"), "left")
    .drop("coverage_patient")
    .withColumn(
        "age",
        F.floor(F.months_between(F.current_date(), F.col("birthdate")) / 12),
    )
    .withColumn(
        "age_group",
        F.when(F.col("age") < 18, "0-17")
        .when(F.col("age") < 45, "18-44")
        .when(F.col("age") < 65, "45-64")
        .when(F.col("age") < 75, "65-74")
        .otherwise("75+"),
    )
    .withColumn(
        "risk_score",
        F.least(
            F.lit(100.0),
            F.coalesce("chronic_condition_count", F.lit(0)) * 10
            + F.col("age") / 10,
        ),
    )
    .select(
        surrogate_key("p.id").alias("patient_key"),
        F.col("p.id").alias("patient_id"),
        "birthdate",
        "deathdate",
        "age",
        "age_group",
        "gender",
        "race",
        "ethnicity",
        "city",
        "state",
        "zip",
        F.coalesce("medicare_indicator", F.lit(0))
        .cast("boolean")
        .alias("medicare_indicator"),
        F.coalesce("dual_eligibility_indicator", F.lit(0))
        .cast("boolean")
        .alias("dual_eligibility_indicator"),
        F.coalesce("chronic_condition_count", F.lit(0)).alias(
            "chronic_condition_count"
        ),
        "risk_score",
    )
)
write_gold(
    "conformed",
    "dim_patient",
    gold_provenance(dim_patient, "Synthea + Derived", "patients/conditions/coverage", True),
)

dim_organization = (
    facilities.select(
        "health_system_id",
        "health_system_name",
        "market_name",
        "state",
    )
    .filter(F.col("health_system_id").isNotNull())
    # A health system can span markets, so market is not a function of the
    # system. Choosing deterministically keeps the dimension stable across runs
    # instead of retaining whichever row dropDuplicates happened to keep.
    .groupBy("health_system_id")
    .agg(
        F.min("health_system_name").alias("health_system_name"),
        # F.min("market_name") was deterministic but systematically wrong: it
        # returns the alphabetically first market, which put all five systems in
        # "Charlotte Metro" on the live run even though each operates in four
        # markets. Label span honestly instead of picking a winner.
        F.when(
            F.countDistinct("market_name") > 1, F.lit("Multi-Market")
        )
        .otherwise(F.min("market_name"))
        .alias("market_name"),
        F.min("state").alias("state"),
    )
    .select(
        surrogate_key("health_system_id").alias("organization_key"),
        F.col("health_system_id").alias("organization_id"),
        F.col("health_system_name").alias("health_system"),
        "market_name",
        F.col("market_name").alias("region"),
        "state",
    )
)
# Market is not a function of health system, so record how many systems span
# more than one market rather than silently hiding it behind a single value.
multi_market_organizations = (
    facilities.filter(F.col("health_system_id").isNotNull())
    .groupBy("health_system_id")
    .agg(F.countDistinct("market_name").alias("market_count"))
    .filter(F.col("market_count") > 1)
    .count()
)
write_gold(
    "conformed",
    "dim_organization",
    gold_provenance(
        dim_organization,
        "Synthea + Synthetic hierarchy",
        "facilities",
        True,
    ),
)

dim_facility = facilities.select(
    surrogate_key("facility_id").alias("facility_key"),
    surrogate_key("health_system_id").alias("organization_key"),
    "facility_id",
    "cms_provider_id",
    "npi",
    "facility_name",
    "facility_type",
    "address",
    "city",
    "state",
    "zip",
    "bed_count",
    F.when(F.col("bed_count") < 100, "Small")
    .when(F.col("bed_count") < 300, "Medium")
    .when(F.col("bed_count").isNotNull(), "Large")
    .otherwise("Unknown")
    .alias("bed_size"),
    "teaching_status",
    "ownership_type",
    "market_name",
    "rural_urban_classification",
    "supplemental_is_synthetic",
    "matched_provider_reference",
    "has_fhir_organization",
    "fhir_location_count",
)
write_gold(
    "conformed",
    "dim_facility",
    gold_provenance(
        dim_facility,
        "Synthea + CMS reference + Synthetic supplement",
        "facilities",
        True,
    ),
)

dim_service_line = (
    service_line_mapping.select("service_line", "clinical_program")
    .dropDuplicates()
    .select(
        surrogate_key("service_line").alias("service_line_key"),
        "service_line",
        "clinical_program",
    )
)
write_gold(
    "conformed",
    "dim_service_line",
    gold_provenance(
        dim_service_line,
        "Derived reference",
        "service_line_mapping",
        True,
    ),
)

dim_provider = (
    providers.alias("p")
    .join(
        service_line_mapping.alias("sl"),
        F.col("p.speciality") == F.col("sl.provider_specialty"),
        "left",
    )
    .select(
        surrogate_key("p.id").alias("provider_key"),
        F.col("p.id").alias("provider_id"),
        F.col("p.organization").alias("facility_id"),
        F.col("p.name").alias("provider_name"),
        F.col("p.speciality").alias("provider_type"),
        F.col("p.speciality").alias("specialty"),
        F.lit(None).cast("string").alias("department"),
        surrogate_key("sl.service_line").alias("service_line_key"),
        F.col("sl.service_line"),
    )
)
write_gold(
    "conformed",
    "dim_provider",
    gold_provenance(dim_provider, "Synthea + Derived", "providers", True),
)

diagnosis_reference = (
    # The upstream reference deduplicates (system, code, description) but the
    # dimension keys on (system, code) only, so one code carrying two
    # descriptions would emit duplicate surrogate keys. Collapse to one row per
    # key deterministically.
    diagnosis_classification.withColumn(
        "system", canonical_code_system("system")
    )
    .groupBy("system", "code")
    .agg(
        F.min("description").alias("description"),
        F.min("icd10_code").alias("icd10_code"),
        F.min("condition_category").alias("condition_category"),
        F.min("cms_inclusion_category").alias("cms_inclusion_category"),
    )
)
# Facts key on encounters.reasoncode, which Synthea does not guarantee to be
# present in conditions.csv. Add only the codes the reference is missing, so the
# dimension is a superset of what the facts reference without overriding any
# classified reference row.
encounter_reason_diagnoses = (
    encounters.filter(F.col("reasoncode").isNotNull())
    .select(
        F.lit(CODE_SYSTEM_SNOMED).alias("system"),
        F.col("reasoncode").cast("string").alias("code"),
        F.col("reasondescription").alias("description"),
    )
    .groupBy("system", "code")
    .agg(F.min("description").alias("description"))
    .join(diagnosis_reference.select("system", "code"), ["system", "code"], "left_anti")
    .select(
        "system",
        "code",
        F.coalesce(
            F.col("description"), F.lit("Unclassified encounter reason")
        ).alias("description"),
        F.lit(None).cast("string").alias("icd10_code"),
        F.lit("Other").alias("condition_category"),
        F.lit("Not classified").alias("cms_inclusion_category"),
    )
)

dim_diagnosis = (
    diagnosis_reference.unionByName(encounter_reason_diagnoses)
    .select(
        surrogate_key("system", "code").alias("diagnosis_key"),
        "system",
        "code",
        "description",
        "icd10_code",
        "condition_category",
        "cms_inclusion_category",
    )
)
write_gold(
    "conformed",
    "dim_diagnosis",
    gold_provenance(
        dim_diagnosis,
        "Synthea + Derived",
        "diagnosis_classification",
        True,
    ),
)

dim_payer = (
    # synthea.payers concatenates one export per market run. Payer UUIDs are
    # deterministic across runs but the per-run financial columns are not, so a
    # full-row dropDuplicates upstream cannot collapse them. Reduce to one row
    # per payer id or the dimension key is not unique and Direct Lake cannot
    # build the many-to-one relationships that reference it.
    payers.groupBy("id")
    .agg(
        F.min("name").alias("name"),
        F.min("ownership").alias("ownership"),
        F.min("state_headquartered").alias("state_headquartered"),
    )
    .select(
        surrogate_key("id").alias("payer_key"),
        F.col("id").alias("payer_id"),
        F.col("name").alias("payer_name"),
        F.when(F.lower("name").contains("medicare"), "Medicare")
        .when(F.lower("name").contains("medicaid"), "Medicaid")
        .when(F.lower("name").contains("dual"), "Dual Eligible")
        .otherwise("Commercial/Other")
        .alias("payer_type"),
        F.when(F.lower("name").contains("medicare"), F.col("name"))
        .otherwise(F.lit(None))
        .alias("medicare_program"),
        "ownership",
        "state_headquartered",
    )
)
write_gold(
    "conformed",
    "dim_payer",
    gold_provenance(dim_payer, "Synthea", "payers", True),
)

supplemental_measures = spark.createDataFrame(
    [
        (
            "PREV_FLU",
            "Annual influenza vaccination",
            "Preventive Care",
            "Higher is better",
            1.0,
            "Demo eligibility rules",
        ),
        (
            "PREV_CRC",
            "Colorectal cancer screening",
            "Preventive Care",
            "Higher is better",
            1.0,
            "Demo eligibility rules",
        ),
        (
            "PREV_MAMMO",
            "Breast cancer screening",
            "Preventive Care",
            "Higher is better",
            1.0,
            "Demo eligibility rules",
        ),
        (
            "PREV_BP",
            "Blood pressure screening",
            "Preventive Care",
            "Higher is better",
            1.0,
            "Demo eligibility rules",
        ),
    ],
    [
        "measure_id",
        "measure_name",
        "cms_domain",
        "directionality",
        "measure_weight",
        "benchmark_method",
    ],
).withColumn("source_dataset", F.lit("synthetic preventive catalog"))

dim_cms_measure = (
    measure_catalog.select(
        "measure_id",
        "measure_name",
        "cms_domain",
        "directionality",
        "measure_weight",
        "benchmark_method",
        "source_dataset",
    )
    .unionByName(supplemental_measures)
    .dropDuplicates(["measure_id", "cms_domain"])
    .select(
        surrogate_key("measure_id", "cms_domain").alias("measure_key"),
        "measure_id",
        "measure_name",
        "cms_domain",
        "directionality",
        "measure_weight",
        "benchmark_method",
        "source_dataset",
    )
)
write_gold(
    "conformed",
    "dim_cms_measure",
    gold_provenance(
        dim_cms_measure,
        "CMS + Synthetic reference",
        "cms_measure_catalog",
        False,
    ),
)

# ---------------------------------------------------------------------------
# Domain facts
# ---------------------------------------------------------------------------
patient_keys = dim_patient.select("patient_id", "patient_key")
inpatient = encounters.filter(F.lower("encounterclass") == "inpatient")
# Synthea records the payer that covered each encounter. Carrying it into the
# encounter-grain facts connects dim_payer, which otherwise loads into both
# semantic models without being able to filter a single fact.
ENCOUNTER_PAYER = (
    F.col("e.payer") if "payer" in encounters.columns else F.lit(None)
)

# dim_patient.risk_score is a current (Type 1) attribute. Joining it to
# historical encounters would apply present-day age and present-day chronic
# burden retroactively to encounters that happened years earlier, leaking the
# future into any model trained on these facts. Encounter facts therefore carry
# a risk score recomputed as of the encounter start date.
encounter_risk = (
    inpatient.select(
        F.col("id").alias("risk_encounter_id"),
        F.col("patient").alias("risk_patient"),
        F.to_date("start").alias("risk_as_of"),
    )
    .join(
        conditions.select(
            F.col("patient").alias("condition_patient"),
            F.col("code").alias("condition_code"),
            F.to_date("start").alias("condition_start"),
            F.to_date("stop").alias("condition_stop"),
        ),
        (F.col("risk_patient") == F.col("condition_patient"))
        & (F.col("condition_start") <= F.col("risk_as_of"))
        & (
            F.col("condition_stop").isNull()
            | (F.col("condition_stop") >= F.col("risk_as_of"))
        ),
        "left",
    )
    .groupBy("risk_encounter_id", "risk_patient", "risk_as_of")
    .agg(
        F.countDistinct("condition_code").alias("active_chronic_condition_count")
    )
    .join(
        patients.select(
            F.col("id").alias("risk_patient_id"), F.col("birthdate")
        ),
        F.col("risk_patient") == F.col("risk_patient_id"),
        "left",
    )
    .withColumn(
        "age_at_encounter",
        F.floor(F.months_between(F.col("risk_as_of"), F.col("birthdate")) / 12),
    )
    .withColumn(
        "risk_score",
        F.least(
            F.lit(100.0),
            F.coalesce("active_chronic_condition_count", F.lit(0)) * 10
            + F.coalesce(F.col("age_at_encounter"), F.lit(0)) / 10,
        ),
    )
    .select("risk_encounter_id", "risk_score")
)
inpatient_window = Window.partitionBy("patient").orderBy("start")
inpatient_index = (
    inpatient.withColumn("next_inpatient_start", F.lead("start").over(inpatient_window))
    .withColumn("next_inpatient_id", F.lead("id").over(inpatient_window))
)
ed_after_discharge = (
    inpatient.select(
        F.col("id").alias("index_encounter_id"),
        F.col("patient"),
        F.col("stop").alias("discharge_time"),
    )
    .join(
        encounters.filter(F.lower("encounterclass") == "emergency").select(
            F.col("patient").alias("ed_patient"),
            F.col("start").alias("ed_start"),
        ),
        F.col("patient") == F.col("ed_patient"),
        "left",
    )
    .filter(
        (F.col("ed_start") > F.col("discharge_time"))
        & (F.col("ed_start") <= F.col("discharge_time") + F.expr("INTERVAL 30 DAYS"))
    )
    .groupBy("index_encounter_id")
    .agg(F.min("ed_start").alias("first_ed_after_discharge"))
)

fact_readmission = (
    inpatient_index.alias("e")
    .join(patient_keys.alias("p"), F.col("e.patient") == F.col("p.patient_id"), "left")
    .join(
        encounter_risk.alias("r"),
        F.col("e.id") == F.col("r.risk_encounter_id"),
        "left",
    )
    .join(
        ed_after_discharge.alias("ed"),
        F.col("e.id") == F.col("ed.index_encounter_id"),
        "left",
    )
    .withColumn(
        "readmission_days",
        F.datediff(F.to_date("next_inpatient_start"), F.to_date("e.stop")),
    )
    .select(
        surrogate_key("e.id", "e.patient").alias("readmission_fact_key"),
        F.col("e.id").alias("discharge_encounter_id"),
        F.col("p.patient_key"),
        surrogate_key("e.organization").alias("facility_key"),
        surrogate_key("e.provider").alias("provider_key"),
        F.when(
            F.col("e.reasoncode").isNotNull(),
            surrogate_key(F.lit(CODE_SYSTEM_SNOMED), "e.reasoncode"),
        ).alias("diagnosis_key"),
        surrogate_key(ENCOUNTER_PAYER).alias("payer_key"),
        date_key("e.stop").alias("date_key"),
        (
            (F.unix_timestamp("e.stop") - F.unix_timestamp("e.start")) / 86400
        ).alias("length_of_stay"),
        (
            F.col("readmission_days").between(0, 30)
        ).alias("readmitted_30_days_flag"),
        "readmission_days",
        F.col("ed.first_ed_after_discharge")
        .isNotNull()
        .alias("ed_visit_after_discharge_flag"),
        F.col("r.risk_score"),
        (
            F.col("readmission_days").between(0, 30)
            & (F.col("r.risk_score") < 50)
        ).alias("preventable_risk_flag"),
    )
)
write_gold(
    "quality",
    "fact_readmission",
    gold_provenance(
        fact_readmission,
        "Synthea + Derived",
        "encounters",
        True,
    ),
)

sepsis_encounters = (
    conditions.filter(F.lower("description").contains("sepsis"))
    .select("encounter")
    .dropDuplicates()
    .withColumn("sepsis_flag", F.lit(True))
)
fact_mortality = (
    inpatient.alias("e")
    .join(patient_keys.alias("k"), F.col("e.patient") == F.col("k.patient_id"), "left")
    .join(
        encounter_risk.alias("r"),
        F.col("e.id") == F.col("r.risk_encounter_id"),
        "left",
    )
    .join(
        patients.select("id", "deathdate").alias("p"),
        F.col("e.patient") == F.col("p.id"),
        "left",
    )
    .join(
        sepsis_encounters.alias("s"),
        F.col("e.id") == F.col("s.encounter"),
        "left",
    )
    .withColumn(
        # Survivors must be an explicit false, not null, so that they remain in
        # the denominator of every mortality rate and training set.
        "mortality_flag",
        F.coalesce(
            F.col("p.deathdate").between(
                F.to_date("e.start"),
                F.date_add(F.to_date("e.stop"), 30),
            ),
            F.lit(False),
        ),
    )
    .withColumn(
        "expected_mortality",
        F.least(F.lit(0.95), F.lit(0.01) + F.col("r.risk_score") / 200),
    )
    .select(
        surrogate_key("e.id", F.lit("MORTALITY")).alias("mortality_fact_key"),
        F.col("e.id").alias("encounter_id"),
        F.col("k.patient_key"),
        surrogate_key("e.organization").alias("facility_key"),
        surrogate_key("e.provider").alias("provider_key"),
        F.when(
            F.col("e.reasoncode").isNotNull(),
            surrogate_key(F.lit(CODE_SYSTEM_SNOMED), "e.reasoncode"),
        ).alias("diagnosis_key"),
        surrogate_key(ENCOUNTER_PAYER).alias("payer_key"),
        date_key("e.stop").alias("date_key"),
        F.col("mortality_flag"),
        F.col("expected_mortality"),
        (
            F.col("mortality_flag").cast("double") - F.col("expected_mortality")
        ).alias("risk_adjusted_mortality"),
        F.lower("e.description")
        .rlike("intensive|critical")
        .alias("icu_flag"),
        F.coalesce("s.sepsis_flag", F.lit(False)).alias("sepsis_flag"),
    )
)
write_gold(
    "quality",
    "fact_mortality",
    gold_provenance(
        fact_mortality,
        "Synthea + Demo risk model",
        "encounters/patients/conditions",
        True,
    ),
)

hcahps = silver("synthetic", "hcahps_responses")
provider_service_line = dim_provider.select("provider_id", "service_line_key")
fact_hcahps = (
    hcahps.alias("h")
    .join(
        provider_service_line.alias("p"),
        F.col("h.provider") == F.col("p.provider_id"),
        "left",
    )
    .select(
        surrogate_key("h.survey_id").alias("survey_key"),
        surrogate_key("h.patient").alias("patient_key"),
        surrogate_key("h.facility_id").alias("facility_key"),
        surrogate_key("h.provider").alias("provider_key"),
        F.col("p.service_line_key"),
        date_key("h.survey_date").alias("date_key"),
        "overall_score",
        "nurse_communication_score",
        "physician_communication_score",
        "responsiveness_score",
        "care_transition_score",
        "recommend_hospital_flag",
        "comment_text",
    )
)
write_gold(
    "quality",
    "fact_hcahps",
    gold_provenance(
        fact_hcahps,
        "Multi-AMC synthetic generator",
        "hcahps_responses",
        True,
    ),
)

safety = silver("synthetic", "patient_safety_events")
fact_patient_safety = safety.select(
    surrogate_key("event_id").alias("event_key"),
    surrogate_key("patient").alias("patient_key"),
    surrogate_key("facility_id").alias("facility_key"),
    surrogate_key("provider").alias("provider_key"),
    date_key("event_date").alias("date_key"),
    "event_type",
    "harm_level",
    "hai_flag",
    "fall_flag",
    "pressure_injury_flag",
    "medication_event_flag",
)
write_gold(
    "quality",
    "fact_patient_safety",
    gold_provenance(
        fact_patient_safety,
        "Multi-AMC synthetic generator",
        "patient_safety_events",
        True,
    ),
)

latest_encounter_window = Window.partitionBy("patient").orderBy(F.col("start").desc())
latest_patient_encounter = (
    encounters.withColumn("_rank", F.row_number().over(latest_encounter_window))
    .filter("_rank = 1")
    .select("patient", "organization", "provider")
)
preventive = silver("synthetic", "preventive_opportunities")
fact_preventive_care = (
    preventive.alias("o")
    .join(
        latest_patient_encounter.alias("e"),
        F.col("o.patient") == F.col("e.patient"),
        "left",
    )
    .select(
        surrogate_key("o.opportunity_id").alias("opportunity_key"),
        surrogate_key("o.patient").alias("patient_key"),
        surrogate_key("e.organization").alias("facility_key"),
        surrogate_key("e.provider").alias("provider_key"),
        date_key("o.opportunity_date").alias("date_key"),
        surrogate_key("o.measure_id", F.lit("Preventive Care")).alias(
            "measure_key"
        ),
        "eligible_flag",
        "completed_flag",
        "compliance_percent",
        "outreach_needed_flag",
    )
)
write_gold(
    "quality",
    "fact_preventive_care",
    gold_provenance(
        fact_preventive_care,
        "Synthea + Demo eligibility rules",
        "preventive_opportunities",
        True,
    ),
)

access = silver("synthetic", "access_events")
fact_access_effectiveness = access.select(
    surrogate_key("scheduled_service_id").alias("access_fact_key"),
    "encounter_id",
    surrogate_key("patient").alias("patient_key"),
    surrogate_key("facility_id").alias("facility_key"),
    surrogate_key("provider").alias("provider_key"),
    date_key("appointment_date").alias("date_key"),
    "appointment_created_date",
    "appointment_date",
    "days_to_appointment",
    "referral_conversion_flag",
    "time_to_treatment_minutes",
    "no_show_flag",
)
write_gold(
    "quality",
    "fact_access_effectiveness",
    gold_provenance(
        fact_access_effectiveness,
        "Multi-AMC synthetic generator",
        "access_events",
        True,
    ),
)

# ---------------------------------------------------------------------------
# Authoritative CMS results, benchmarks, and integrated scorecard
# ---------------------------------------------------------------------------
catalog_keys = dim_cms_measure.select(
    "measure_key", "measure_id", "cms_domain", "directionality"
)
crosswalk_keys = (
    # dropDuplicates picks an arbitrary surviving row, which could bind a CMS
    # hospital to a different Synthea facility on every run. Order the choice so
    # the crosswalk is stable, and surface collisions in validation below.
    facility_crosswalk.select("cms_provider_id", "synthea_facility_id")
    .filter(F.col("cms_provider_id").isNotNull())
    .groupBy("cms_provider_id")
    .agg(
        F.min("synthea_facility_id").alias("synthea_facility_id"),
        F.countDistinct("synthea_facility_id").alias(
            "_facility_candidate_count"
        ),
    )
)
ambiguous_crosswalk_rows = crosswalk_keys.filter(
    F.col("_facility_candidate_count") > 1
).count()
crosswalk_keys = crosswalk_keys.drop("_facility_candidate_count")

fact_cms_measure_result = (
    cms_results.alias("r")
    .join(
        catalog_keys.alias("m"),
        (F.col("r.measure_id") == F.col("m.measure_id"))
        & (F.col("r.cms_domain") == F.col("m.cms_domain")),
        "left",
    )
    .join(
        crosswalk_keys.alias("x"),
        F.col("r.facility_id") == F.col("x.cms_provider_id"),
        "left",
    )
    .select(
        surrogate_key(
            "r.facility_id",
            "r.measure_id",
            "r.start_date",
            "r.end_date",
            "r.source_dataset",
        ).alias("measure_result_key"),
        F.col("m.measure_key"),
        surrogate_key("x.synthea_facility_id").alias("facility_key"),
        F.col("r.facility_id").alias("cms_provider_id"),
        F.col("r.measure_id"),
        F.col("r.cms_domain"),
        F.col("r.score_numeric"),
        F.col("r.score_raw"),
        F.col("r.denominator"),
        F.col("r.compared_to_national"),
        F.col("r.lower_estimate"),
        F.col("r.higher_estimate"),
        F.col("r.start_date"),
        F.col("r.end_date"),
        date_key("r.end_date").alias("date_key"),
        F.col("r.source_release"),
        F.col("r.source_dataset").alias("source_dataset_detail"),
    )
)
write_gold(
    "benchmark",
    "fact_cms_measure_result",
    gold_provenance(
        fact_cms_measure_result,
        "CMS Provider Data Catalog",
        "measure_results",
        False,
    ),
)

benchmark_source = cms_results.filter(F.col("score_numeric").isNotNull())
national_benchmarks = (
    benchmark_source.groupBy(
        "measure_id",
        "cms_domain",
        "start_date",
        "end_date",
        "source_release",
    )
    .agg(
        F.count("*").alias("facility_count"),
        F.avg("score_numeric").alias("average_value"),
        F.expr("percentile_approx(score_numeric, 0.25)").alias("p25_value"),
        F.expr("percentile_approx(score_numeric, 0.5)").alias("median_value"),
        F.expr("percentile_approx(score_numeric, 0.75)").alias("p75_value"),
    )
    .withColumn("benchmark_scope", F.lit("National"))
    .withColumn("benchmark_geography", F.lit("US"))
)
state_benchmarks = (
    # The state benchmark has to follow synthea_state_abbreviation. Leaving it
    # on a literal would compare the configured state's facilities against North
    # Carolina hospitals, and nothing would fail: the national scope still
    # populates fact_cms_benchmark, so row_count validation stays green while
    # benchmark_target feeds the scorecard from the wrong geography.
    benchmark_source.filter(F.col("state") == SYNTHEA_STATE_ABBREVIATION)
    .groupBy(
        "measure_id",
        "cms_domain",
        "start_date",
        "end_date",
        "source_release",
    )
    .agg(
        F.count("*").alias("facility_count"),
        F.avg("score_numeric").alias("average_value"),
        F.expr("percentile_approx(score_numeric, 0.25)").alias("p25_value"),
        F.expr("percentile_approx(score_numeric, 0.5)").alias("median_value"),
        F.expr("percentile_approx(score_numeric, 0.75)").alias("p75_value"),
    )
    .withColumn("benchmark_scope", F.lit("State"))
    .withColumn("benchmark_geography", F.lit(SYNTHEA_STATE_ABBREVIATION))
)
fact_cms_benchmark = (
    national_benchmarks.unionByName(state_benchmarks)
    .join(
        catalog_keys.select(
            "measure_id",
            "cms_domain",
            "measure_key",
            "directionality",
        ),
        ["measure_id", "cms_domain"],
        "left",
    )
    .withColumn(
        "benchmark_target",
        # "Not directional" measures (HCAHPS middle box, ED volume) have no
        # direction of goodness, so neither percentile is a target. Emitting
        # NULL is honest; defaulting to p75 would invent a goal.
        F.when(F.col("directionality") == "Lower is better", F.col("p25_value"))
        .when(F.col("directionality") == "Higher is better", F.col("p75_value"))
        .otherwise(F.lit(None).cast("double")),
    )
    .select(
        surrogate_key(
            "measure_id",
            "cms_domain",
            "benchmark_scope",
            "benchmark_geography",
            "start_date",
            "end_date",
        ).alias("benchmark_key"),
        "measure_key",
        "measure_id",
        "cms_domain",
        "benchmark_scope",
        "benchmark_geography",
        "start_date",
        "end_date",
        date_key("end_date").alias("date_key"),
        "facility_count",
        "average_value",
        "p25_value",
        "median_value",
        "p75_value",
        "benchmark_target",
        "source_release",
    )
)
write_gold(
    "benchmark",
    "fact_cms_benchmark",
    gold_provenance(
        fact_cms_benchmark,
        "CMS-derived benchmark",
        "CMS hospital-level measure distribution",
        False,
    ),
)

performance_window = Window.partitionBy(
    "measure_id", "cms_domain", "source_release"
).orderBy("score_numeric")
scored_results = (
    cms_results.filter(F.col("score_numeric").isNotNull())
    .join(
        catalog_keys.select(
            "measure_id", "cms_domain", "directionality"
        ),
        ["measure_id", "cms_domain"],
        "left",
    )
    .withColumn("_percent_rank", F.percent_rank().over(performance_window))
    .withColumn(
        "performance_percentile",
        # A percentile only means something once a direction is established.
        # Unclassified measures get NULL rather than a rank that would read as
        # good or bad performance.
        F.when(
            F.col("directionality") == "Lower is better",
            1 - F.col("_percent_rank"),
        )
        .when(
            F.col("directionality") == "Higher is better",
            F.col("_percent_rank"),
        )
        .otherwise(F.lit(None).cast("double")),
    )
    .join(
        crosswalk_keys,
        F.col("facility_id") == F.col("cms_provider_id"),
        "inner",
    )
    .withColumn("facility_key", surrogate_key("synthea_facility_id"))
    .withColumn("reporting_date", F.to_date("source_release"))
)

domain_scores = (
    scored_results.groupBy("facility_key")
    .agg(
        F.avg(
            F.when(
                F.col("cms_domain") == "Readmission",
                F.col("performance_percentile"),
            )
        ).alias("readmission_performance"),
        F.avg(
            F.when(
                F.col("cms_domain") == "Mortality",
                F.col("performance_percentile"),
            )
        ).alias("mortality_performance"),
        F.avg(
            F.when(
                F.col("cms_domain") == "Patient Experience",
                F.col("performance_percentile"),
            )
        ).alias("hcahps_performance"),
        F.avg(
            F.when(
                F.col("cms_domain") == "Safety",
                F.col("performance_percentile"),
            )
        ).alias("safety_performance"),
        F.avg(
            F.when(
                F.col("cms_domain") == "Preventive Care",
                F.col("performance_percentile"),
            )
        ).alias("preventive_care_performance"),
        F.avg(
            F.when(
                F.col("cms_domain") == "Timeliness & Effectiveness",
                F.col("performance_percentile"),
            )
        ).alias("timeliness_performance"),
        F.max(
            F.when(
                F.col("measure_id") == "HOSPITAL_OVERALL_RATING",
                F.col("score_numeric"),
            )
        ).alias("published_overall_star_score"),
        # The six CMS datasets publish independently, so a facility can carry a
        # different source_release per domain. Aggregating to one row per
        # facility keeps the scorecard an integrated cross-domain assessment
        # instead of several partial rows, while preserving release provenance.
        F.max("source_release").alias("publication_release"),
        F.concat_ws(
            ",", F.array_sort(F.collect_set("source_release"))
        ).alias("source_release_set"),
        F.countDistinct("source_release").alias("contributing_release_count"),
    )
    .withColumn("reporting_date", F.to_date("publication_release"))
)

# CMS Overall Star Rating group weights for the documented methodology release.
# Preventive Care is a hackathon domain, not a CMS Overall Star group, so it is
# scored and surfaced separately and excluded from the overall demo score.
CMS_GROUP_WEIGHTS = {
    "readmission_performance": 0.22,
    "mortality_performance": 0.22,
    "hcahps_performance": 0.22,
    "safety_performance": 0.22,
    "timeliness_performance": 0.12,
}
weighted_performance_sum = sum(
    F.coalesce(F.col(column) * F.lit(weight), F.lit(0.0))
    for column, weight in CMS_GROUP_WEIGHTS.items()
)
available_group_weight = sum(
    F.when(F.col(column).isNotNull(), F.lit(weight)).otherwise(F.lit(0.0))
    for column, weight in CMS_GROUP_WEIGHTS.items()
)
available_group_count = sum(
    F.col(column).isNotNull().cast("int") for column in CMS_GROUP_WEIGHTS
)
fact_star_rating_scorecard = (
    domain_scores.withColumn(
        "readmission_score", 1 + 4 * F.col("readmission_performance")
    )
    .withColumn("mortality_score", 1 + 4 * F.col("mortality_performance"))
    .withColumn("hcahps_score", 1 + 4 * F.col("hcahps_performance"))
    .withColumn("safety_score", 1 + 4 * F.col("safety_performance"))
    .withColumn(
        "preventive_care_score", 1 + 4 * F.col("preventive_care_performance")
    )
    .withColumn("timeliness_score", 1 + 4 * F.col("timeliness_performance"))
    .withColumn("available_group_count", available_group_count)
    # Weighted across available CMS groups with redistribution. Null when no
    # group is available, so an Overall-only row is not published as 1.0 star.
    .withColumn(
        "calculated_overall_star_score",
        F.when(
            available_group_weight > 0,
            1 + 4 * weighted_performance_sum / available_group_weight,
        ),
    )
    .withColumn(
        "overall_star_score",
        F.coalesce(
            "published_overall_star_score", "calculated_overall_star_score"
        ),
    )
    # Make the authority of the blended field explicit rather than inferred.
    .withColumn(
        "overall_star_score_source",
        F.when(
            F.col("published_overall_star_score").isNotNull(),
            F.lit("CMS published"),
        ).when(
            F.col("calculated_overall_star_score").isNotNull(),
            F.lit("Demo calculated"),
        ),
    )
    .withColumn("benchmark_target", F.lit(4.0))
    .withColumn(
        "scenario_score",
        F.when(
            F.col("overall_star_score").isNotNull(),
            F.least(F.lit(5.0), F.col("overall_star_score") + F.lit(0.5)),
        ),
    )
    .select(
        surrogate_key("facility_key", "publication_release").alias(
            "scorecard_key"
        ),
        "facility_key",
        date_key("reporting_date").alias("date_key"),
        F.col("publication_release").alias("source_release"),
        "source_release_set",
        "contributing_release_count",
        "available_group_count",
        "readmission_score",
        "mortality_score",
        "hcahps_score",
        "safety_score",
        "preventive_care_score",
        "timeliness_score",
        "published_overall_star_score",
        "calculated_overall_star_score",
        "overall_star_score",
        "overall_star_score_source",
        "benchmark_target",
        "scenario_score",
    )
)
write_gold(
    "scorecard",
    "fact_star_rating_scorecard",
    gold_provenance(
        fact_star_rating_scorecard,
        "CMS + Derived scenario",
        "CMS measure results",
        False,
    ),
)

# Fail the notebook if a required model surface is empty, a surrogate key is not
# unique, a documented grain is violated, or a populated foreign key cannot
# resolve to its conformed dimension.
empty_tables = [
    f"{schema_name}.{table_name}"
    for schema_name, table_name, row_count in PUBLISH_RESULTS
    if row_count == 0
]
if empty_tables:
    fail_publication(f"Required Gold tables are empty: {empty_tables}")

DIMENSIONS = {
    "dim_date": (dim_date, "date_key"),
    "dim_patient": (dim_patient, "patient_key"),
    "dim_organization": (dim_organization, "organization_key"),
    "dim_facility": (dim_facility, "facility_key"),
    "dim_service_line": (dim_service_line, "service_line_key"),
    "dim_provider": (dim_provider, "provider_key"),
    "dim_diagnosis": (dim_diagnosis, "diagnosis_key"),
    "dim_payer": (dim_payer, "payer_key"),
    "dim_cms_measure": (dim_cms_measure, "measure_key"),
}
KEY_TO_DIMENSION = {
    key_column: name for name, (_, key_column) in DIMENSIONS.items()
}

# Each entry is the documented grain of the fact, not merely its surrogate key.
FACTS = {
    "fact_readmission": (fact_readmission, ["readmission_fact_key"]),
    "fact_mortality": (fact_mortality, ["mortality_fact_key"]),
    "fact_hcahps": (fact_hcahps, ["survey_key"]),
    "fact_patient_safety": (fact_patient_safety, ["event_key"]),
    "fact_preventive_care": (fact_preventive_care, ["opportunity_key"]),
    "fact_access_effectiveness": (
        fact_access_effectiveness,
        ["access_fact_key"],
    ),
    "fact_cms_measure_result": (
        fact_cms_measure_result,
        ["measure_result_key"],
    ),
    "fact_cms_benchmark": (fact_cms_benchmark, ["benchmark_key"]),
    "fact_star_rating_scorecard": (
        fact_star_rating_scorecard,
        ["scorecard_key"],
    ),
}
# The scorecard is one integrated row per facility, so assert that directly
# rather than trusting the surrogate key alone.
ADDITIONAL_GRAINS = [
    ("fact_star_rating_scorecard", fact_star_rating_scorecard, ["facility_key"]),
    (
        "fact_cms_measure_result",
        fact_cms_measure_result,
        ["measure_key", "facility_key", "source_release"],
    ),
]


def duplicate_key_count(frame: DataFrame, key_columns):
    """Return (duplicates, tested_rows, total_rows) for a key or grain.

    Rows with a NULL key component are excluded from the test because a NULL is
    not an identity -- grouping them would collapse genuinely distinct entities
    into one bucket and manufacture duplicates. The consequence is that the test
    can silently examine a fraction of the table: on the live run,
    fact_cms_measure_result reported 0 duplicates having tested 3,215 of 804,523
    rows, because facility_key is null wherever a CMS provider has no Synthea
    counterpart. The tested and total counts are returned so callers can report
    coverage instead of presenting a partial check as a clean pass.
    """
    total_rows = frame.count()
    keyed = frame
    for column in key_columns:
        keyed = keyed.filter(F.col(column).isNotNull())
    tested_rows = keyed.count()
    duplicates = (
        keyed.groupBy(*key_columns).count().filter(F.col("count") > 1).count()
    )
    return duplicates, tested_rows, total_rows


def grain_status(duplicates: int, tested_rows: int, total_rows: int) -> str:
    """PASS only when the check actually covered the table it claims to cover."""
    if duplicates > 0:
        return "FAIL"
    if total_rows == 0:
        return "INFO"
    if tested_rows < total_rows:
        # Uniqueness holds over the rows that could be tested, but calling that
        # a PASS would overstate what was verified.
        return "INFO"
    return "PASS"


def null_count(frame: DataFrame, column: str) -> int:
    return frame.filter(F.col(column).isNull()).count()


def orphan_count(
    frame: DataFrame,
    key_column: str,
    dimension: DataFrame,
    dimension_key: str,
) -> int:
    return (
        frame.select(F.col(key_column).alias("_referenced_key"))
        .filter(F.col("_referenced_key").isNotNull())
        .distinct()
        .join(
            dimension.select(
                F.col(dimension_key).alias("_referenced_key")
            ).distinct(),
            "_referenced_key",
            "left_anti",
        )
        .count()
    )


validation_metrics = [
    (
        "row_count",
        f"{schema_name}.{table_name}",
        row_count,
        "PASS" if row_count > 0 else "FAIL",
    )
    for schema_name, table_name, row_count in PUBLISH_RESULTS
]

for dimension_name, (dimension_frame, key_column) in DIMENSIONS.items():
    duplicates, tested_rows, total_rows = duplicate_key_count(
        dimension_frame, [key_column]
    )
    nulls = null_count(dimension_frame, key_column)
    validation_metrics.append(
        (
            "dimension_key_uniqueness",
            f"{dimension_name}.{key_column}_duplicates",
            duplicates,
            grain_status(duplicates, tested_rows, total_rows),
        )
    )
    validation_metrics.append(
        (
            "dimension_key_completeness",
            f"{dimension_name}.{key_column}_nulls",
            nulls,
            "PASS" if nulls == 0 else "FAIL",
        )
    )

for fact_name, (fact_frame, grain_columns) in FACTS.items():
    duplicates, tested_rows, total_rows = duplicate_key_count(
        fact_frame, grain_columns
    )
    validation_metrics.append(
        (
            "fact_grain_uniqueness",
            f"{fact_name}.{'+'.join(grain_columns)}_duplicates",
            duplicates,
            grain_status(duplicates, tested_rows, total_rows),
        )
    )
    validation_metrics.append(
        (
            "fact_grain_coverage",
            f"{fact_name}.{'+'.join(grain_columns)}_rows_tested",
            tested_rows,
            "PASS" if tested_rows == total_rows else "INFO",
        )
    )

for fact_name, fact_frame, grain_columns in ADDITIONAL_GRAINS:
    duplicates, tested_rows, total_rows = duplicate_key_count(
        fact_frame, grain_columns
    )
    validation_metrics.append(
        (
            "fact_grain_uniqueness",
            f"{fact_name}.{'+'.join(grain_columns)}_duplicates",
            duplicates,
            grain_status(duplicates, tested_rows, total_rows),
        )
    )
    validation_metrics.append(
        (
            "fact_grain_coverage",
            f"{fact_name}.{'+'.join(grain_columns)}_rows_tested",
            tested_rows,
            "PASS" if tested_rows == total_rows else "INFO",
        )
    )

# Every declared foreign key is checked, including the snowflake edges inside
# dim_facility and dim_provider, rather than only patient and facility.
RELATIONSHIP_SOURCES = [
    (name, frame, {key_column})
    for name, (frame, key_column) in DIMENSIONS.items()
] + [(name, frame, set(grain)) for name, (frame, grain) in FACTS.items()]

for source_name, source_frame, own_keys in RELATIONSHIP_SOURCES:
    for column in source_frame.columns:
        dimension_name = KEY_TO_DIMENSION.get(column)
        if dimension_name is None or dimension_name == source_name:
            continue
        if column in own_keys:
            continue
        dimension_frame, dimension_key = DIMENSIONS[dimension_name]
        orphans = orphan_count(
            source_frame, column, dimension_frame, dimension_key
        )
        validation_metrics.append(
            (
                "referential_integrity",
                f"{source_name}.{column}_orphans",
                orphans,
                "PASS" if orphans == 0 else "FAIL",
            )
        )
        # Unresolved keys are reported but do not fail the build: CMS results
        # for facilities outside the Synthea network legitimately have none.
        unresolved = null_count(source_frame, column)
        validation_metrics.append(
            (
                "key_coverage",
                f"{source_name}.{column}_nulls",
                unresolved,
                "INFO",
            )
        )

unmapped_cms_measures = fact_cms_measure_result.filter(
    F.col("measure_key").isNull()
).count()
matched_cms_facilities = (
    fact_cms_measure_result.filter(F.col("facility_key").isNotNull())
    .select("facility_key")
    .distinct()
    .count()
)
scorecard_facilities = fact_star_rating_scorecard.select(
    "facility_key"
).distinct().count()
# The crosswalk gate used to assert only "> 0", so 23 matched facilities out of
# 459 passed exactly as cleanly as 450 would have. Report the rate as well as
# the count, and reserve PASS for coverage that clears a declared floor. The
# floor is deliberately low and the shortfall is INFO rather than FAIL, because
# most CMS providers in this crosswalk are legitimately not hospitals (skilled
# nursing, home health, hospice) and Hospital Compare publishes hospital
# measures only -- a low match rate is expected, but it must be *visible*.
CMS_FACILITY_COVERAGE_FLOOR = 0.02
total_facilities_for_coverage = dim_facility.select("facility_key").distinct().count()
cms_facility_coverage_rate = (
    matched_cms_facilities / total_facilities_for_coverage
    if total_facilities_for_coverage
    else 0.0
)

validation_metrics += [
    (
        "referential_integrity",
        "unmapped_cms_measure_keys",
        unmapped_cms_measures,
        "PASS" if unmapped_cms_measures == 0 else "FAIL",
    ),
    (
        "coverage",
        "matched_cms_facilities",
        matched_cms_facilities,
        "PASS" if matched_cms_facilities > 0 else "FAIL",
    ),
    (
        "coverage",
        # metric_value is a bigint, so the rate is reported in basis points
        # rather than as a percentage float. 500 = 5.00%.
        "cms_facility_coverage_basis_points",
        int(round(cms_facility_coverage_rate * 10000)),
        "PASS"
        if cms_facility_coverage_rate >= CMS_FACILITY_COVERAGE_FLOOR
        else "INFO",
    ),
    (
        "coverage",
        "scorecard_facilities",
        scorecard_facilities,
        "PASS" if scorecard_facilities > 0 else "FAIL",
    ),
    # Reported, not enforced: these describe how much source ambiguity the
    # deterministic collapse above had to resolve.
    (
        "data_quality",
        "ambiguous_cms_crosswalk_providers",
        ambiguous_crosswalk_rows,
        "INFO",
    ),
    (
        "data_quality",
        "multi_market_organizations",
        multi_market_organizations,
        "INFO",
    ),
    ("publication", "run_state", 0, "COMPLETE"),
]
failed_metrics = [
    metric_name
    for _, metric_name, _, status in validation_metrics
    if status == "FAIL"
]
if failed_metrics:
    # Restate the run as failed before publishing, so model_validation can never
    # claim COMPLETE for a run that aborted.
    validation_metrics = [
        metric
        for metric in validation_metrics
        if metric[:2] != ("publication", "run_state")
    ] + [("publication", "run_state", 0, "FAILED")]
    # publication_state stays FAILED, so a consumer that trusts only COMPLETE
    # runs is never misled, while operators can still see which checks failed.
    write_validation(validation_metrics)
    fail_publication(f"Gold model validation failed: {failed_metrics}")

write_validation(validation_metrics)
write_publication_state("COMPLETE")
PUBLISH_RESULTS.append(
    ("scorecard", "model_validation", len(validation_metrics))
)
print(
    f"Gold dimensional model publication completed: run {PUBLICATION_RUN_ID}, "
    f"{len(validation_metrics)} validation metrics"
)


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
