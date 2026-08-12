# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse_name": "BronzeLakehouse",
# META       "default_lakehouse_workspace_id": "",
# META       "known_lakehouses": []
# META     }
# META   }
# META }

# MARKDOWN ********************

# # Transform Enhanced Synthea Bronze to Silver
# 
# Validates CSV headers, applies data types, ingests provider references and FHIR R4 Organization/Location resources, and publishes a dimension-ready `dbo.facilities` table in the schema-enabled SilverLakehouse.


# CELL ********************

import re

from pyspark.sql import DataFrame, Window
from pyspark.sql import functions as F


CONFIG = notebookutils.variableLibrary.getLibrary("MultiAMC_Config")
# Bronze is resolved from configuration like Silver, so bronze_lakehouse_name is
# honoured instead of silently falling back to the Git auto-bound default.
BRONZE_LAKEHOUSE = notebookutils.lakehouse.get(CONFIG.bronze_lakehouse_name)
BRONZE_FILES = (
    f"abfss://{BRONZE_LAKEHOUSE.workspaceId}"
    "@onelake.dfs.fabric.microsoft.com/"
    f"{BRONZE_LAKEHOUSE.id}/Files"
)
SOURCE_ROOT = f"{BRONZE_FILES}/synthea"
FHIR_ROOT = f"{BRONZE_FILES}/synthea_fhir"
REFERENCE_ROOT = f"{BRONZE_FILES}/synthea_reference"
SILVER_LAKEHOUSE = notebookutils.lakehouse.get(CONFIG.silver_lakehouse_name)
TARGET_ROOT = (
    f"abfss://{SILVER_LAKEHOUSE.workspaceId}"
    "@onelake.dfs.fabric.microsoft.com/"
    f"{SILVER_LAKEHOUSE.id}/Tables/dbo"
)

EXPECTED_DATASETS = [
    "allergies",
    "careplans",
    "claims",
    "claims_transactions",
    "conditions",
    "devices",
    "encounters",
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

REQUIRED_COLUMNS = {
    "allergies": {"patient"},
    "careplans": {"patient"},
    "claims": {"id", "patientid"},
    "claims_transactions": {"id", "claimid"},
    "conditions": {"patient"},
    "devices": {"patient"},
    "encounters": {"id", "patient", "organization"},
    "imaging_studies": {"id", "patient"},
    "immunizations": {"patient"},
    "medications": {"patient"},
    "observations": {"patient"},
    "organizations": {"id", "name"},
    "patient_expenses": {"patient_id"},
    "patients": {"id", "birthdate"},
    "payer_transitions": {"patient"},
    "payers": {"id", "name"},
    "procedures": {"patient"},
    "providers": {"id", "organization"},
    "supplies": {"patient"},
}

DATE_COLUMNS = {
    "allergies": ["start", "stop"],
    "careplans": ["start", "stop"],
    "conditions": ["start", "stop"],
    "patient_expenses": ["date"],
    "patients": ["birthdate", "deathdate"],
    "payer_transitions": ["start_date", "end_date"],
    "supplies": ["date"],
}

TIMESTAMP_COLUMNS = {
    "claims": ["currentillnessdate", "servicedate"],
    "claims_transactions": ["fromdate", "todate"],
    "devices": ["start", "stop"],
    "encounters": ["start", "stop"],
    "imaging_studies": ["date"],
    "immunizations": ["date"],
    "medications": ["start", "stop"],
    "observations": ["date"],
    "procedures": ["start", "stop"],
}

INTEGER_COLUMNS = {
    "medications": ["dispenses"],
    "patient_expenses": ["year", "month"],
    "supplies": ["quantity"],
}

DECIMAL_COLUMNS = {
    "claims": ["outstanding1", "outstanding2", "outstandingp", "outstandings"],
    "claims_transactions": ["amount"],
    "encounters": ["base_encounter_cost", "total_claim_cost", "payer_coverage"],
    "immunizations": ["base_cost"],
    "medications": ["base_cost", "payer_coverage", "totalcost"],
    "organizations": ["revenue", "utilization"],
    "patient_expenses": ["healthcare_expenses", "insurance_costs", "covered_costs"],
    "patients": ["healthcare_expenses", "healthcare_coverage", "income"],
    "payers": [
        "amount_covered",
        "amount_uncovered",
        "revenue",
        "covered_encounters",
        "uncovered_encounters",
        "covered_medications",
        "uncovered_medications",
        "covered_procedures",
        "uncovered_procedures",
        "covered_immunizations",
        "uncovered_immunizations",
        "unique_customers",
        "qols_avg",
        "member_months",
    ],
    "procedures": ["base_cost"],
}

DOUBLE_COLUMNS = {
    "organizations": ["lat", "lon"],
    "patients": ["lat", "lon"],
    "providers": ["lat", "lon"],
}


def normalize_column(name: str) -> str:
    normalized = re.sub(r"[^a-zA-Z0-9]+", "_", name.strip()).strip("_").lower()
    if not normalized:
        raise ValueError(f"Column name cannot be normalized: {name!r}")
    return normalized


def clean_strings(df: DataFrame) -> DataFrame:
    expressions = []
    for field in df.schema.fields:
        value = F.trim(F.col(field.name))
        expressions.append(
            F.when(value.isin("", "null", "NULL"), F.lit(None))
            .otherwise(value)
            .alias(field.name)
        )
    return df.select(*expressions)


def cast_existing(df: DataFrame, columns: list[str], data_type: str) -> DataFrame:
    for column in columns:
        if column in df.columns:
            df = df.withColumn(column, F.col(column).cast(data_type))
    return df


def read_csv(path: str) -> DataFrame:
    df = (
        spark.read.option("header", True)
        .option("multiLine", True)
        .option("escape", '"')
        .csv(path)
    )
    normalized = [normalize_column(column) for column in df.columns]
    if len(normalized) != len(set(normalized)):
        raise ValueError(f"Normalized column collision in {path}: {normalized}")
    return clean_strings(df.toDF(*normalized))


def transform(dataset: str) -> DataFrame:
    df = read_csv(f"{SOURCE_ROOT}/{dataset}.csv")
    missing_columns = sorted(REQUIRED_COLUMNS[dataset] - set(df.columns))
    if missing_columns:
        raise ValueError(
            f"{dataset}.csv has an invalid header. Missing required columns: {missing_columns}; "
            f"actual columns: {df.columns[:10]}"
        )
    df = df.dropDuplicates()
    df = cast_existing(df, DATE_COLUMNS.get(dataset, []), "date")
    df = cast_existing(df, TIMESTAMP_COLUMNS.get(dataset, []), "timestamp")
    df = cast_existing(df, INTEGER_COLUMNS.get(dataset, []), "int")
    df = cast_existing(df, DECIMAL_COLUMNS.get(dataset, []), "decimal(18,2)")
    df = cast_existing(df, DOUBLE_COLUMNS.get(dataset, []), "double")
    return (
        df.withColumn("_source_file", F.lit(f"{dataset}.csv"))
        .withColumn("_loaded_at", F.current_timestamp())
    )


results = []


def write_table(table_name: str, df: DataFrame) -> None:
    target = f"{TARGET_ROOT}/{table_name}"
    df = df.dropDuplicates().persist()
    row_count = df.count()
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("overwriteSchema", "true")
        .save(target)
    )
    column_count = len(df.columns)
    df.unpersist()
    results.append((table_name, row_count, column_count, target))
    print(f"Wrote {table_name}: {row_count:,} rows, {column_count} columns")


available = {
    item.name.rsplit(".", 1)[0]
    for item in notebookutils.fs.ls(SOURCE_ROOT)
    if item.name.lower().endswith(".csv")
}
missing = sorted(set(EXPECTED_DATASETS) - available)
if missing:
    raise FileNotFoundError(f"Missing expected Synthea datasets: {missing}")

for dataset in EXPECTED_DATASETS:
    write_table(dataset, transform(dataset))


provider_reference = read_csv(f"{REFERENCE_ROOT}/provider_facilities.csv")
provider_reference = cast_existing(provider_reference, ["bed_count"], "int")
provider_reference = cast_existing(provider_reference, ["lat", "lon"], "double")
provider_reference = cast_existing(provider_reference, ["emergency"], "boolean")
provider_reference = (
    provider_reference.withColumn("_source_file", F.col("source_file"))
    .withColumn("_loaded_at", F.current_timestamp())
)
write_table("provider_facilities_reference", provider_reference)

facility_supplemental = read_csv(f"{REFERENCE_ROOT}/facility_supplemental.csv")
facility_supplemental = cast_existing(
    facility_supplemental, ["supplemental_is_synthetic"], "boolean"
)
facility_supplemental = (
    facility_supplemental.withColumn(
        "_source_file", F.lit("facility_supplemental.csv")
    )
    .withColumn("_loaded_at", F.current_timestamp())
)
write_table("facility_supplemental", facility_supplemental)


def read_fhir(resource_name: str) -> DataFrame:
    raw = spark.read.json(f"{FHIR_ROOT}/{resource_name}.ndjson")
    resource_json = raw.withColumn(
        "_resource_json",
        F.to_json(F.struct(*[F.col(column) for column in raw.columns])),
    )
    return resource_json


fhir_organization_raw = read_fhir("Organization")
fhir_organizations = fhir_organization_raw.select(
    F.get_json_object("_resource_json", "$.id").alias("organization_id"),
    F.get_json_object("_resource_json", "$.active").cast("boolean").alias("active"),
    F.get_json_object("_resource_json", "$.name").alias("name"),
    F.get_json_object("_resource_json", "$.address[0].line[0]").alias("address"),
    F.get_json_object("_resource_json", "$.address[0].city").alias("city"),
    F.get_json_object("_resource_json", "$.address[0].state").alias("state"),
    F.get_json_object("_resource_json", "$.address[0].postalCode").alias("postal_code"),
    F.get_json_object("_resource_json", "$.telecom[0].value").alias("phone"),
    F.get_json_object("_resource_json", "$.identifier").alias("identifier_json"),
    F.get_json_object("_resource_json", "$.type").alias("organization_type_json"),
    F.col("_resource_json"),
    F.lit("Organization.ndjson").alias("_source_file"),
    F.current_timestamp().alias("_loaded_at"),
)
write_table("fhir_organizations", fhir_organizations)

fhir_location_raw = read_fhir("Location")
fhir_locations = fhir_location_raw.select(
    F.get_json_object("_resource_json", "$.id").alias("location_id"),
    F.get_json_object("_resource_json", "$.status").alias("status"),
    F.get_json_object("_resource_json", "$.mode").alias("mode"),
    F.get_json_object("_resource_json", "$.name").alias("name"),
    F.get_json_object("_resource_json", "$.address.line[0]").alias("address"),
    F.get_json_object("_resource_json", "$.address.city").alias("city"),
    F.get_json_object("_resource_json", "$.address.state").alias("state"),
    F.get_json_object("_resource_json", "$.address.postalCode").alias("postal_code"),
    F.get_json_object("_resource_json", "$.position.latitude")
    .cast("double")
    .alias("latitude"),
    F.get_json_object("_resource_json", "$.position.longitude")
    .cast("double")
    .alias("longitude"),
    F.coalesce(
        F.get_json_object("_resource_json", "$.managingOrganization.reference"),
        F.get_json_object(
            "_resource_json", "$.managingOrganization.identifier.value"
        ),
    ).alias("managing_organization_reference"),
    F.get_json_object("_resource_json", "$.physicalType.coding[0].code").alias(
        "physical_type_code"
    ),
    F.get_json_object("_resource_json", "$.physicalType.coding[0].display").alias(
        "physical_type_display"
    ),
    F.col("_resource_json"),
    F.lit("Location.ndjson").alias("_source_file"),
    F.current_timestamp().alias("_loaded_at"),
)
write_table("fhir_locations", fhir_locations)


organizations_raw = spark.read.format("delta").load(f"{TARGET_ROOT}/organizations")
# Synthea exports one organizations row per market run for any organization that
# saw encounters in that run, and the per-run REVENUE/UTILIZATION columns differ,
# so a full-row dropDuplicates cannot collapse them. Sum the run-scoped activity
# and keep one row per organization id, otherwise the supplement join fans out
# and dim_facility.facility_key is not unique.
organization_window = Window.partitionBy("id").orderBy(
    F.col("revenue").desc_nulls_last(), F.col("utilization").desc_nulls_last()
)
organization_totals = organizations_raw.groupBy("id").agg(
    F.sum("revenue").alias("_total_revenue"),
    F.sum("utilization").alias("_total_utilization"),
)
organizations = (
    organizations_raw.withColumn("_rank", F.row_number().over(organization_window))
    .filter(F.col("_rank") == 1)
    .drop("_rank")
    .join(organization_totals, "id")
    # sum() widens decimal precision, so cast back to the declared Silver type.
    .withColumn("revenue", F.col("_total_revenue").cast("decimal(18,2)"))
    .withColumn("utilization", F.col("_total_utilization").cast("decimal(18,2)"))
    .drop("_total_revenue", "_total_utilization")
)
references = spark.read.format("delta").load(
    f"{TARGET_ROOT}/provider_facilities_reference"
)
supplements = (
    spark.read.format("delta")
    .load(f"{TARGET_ROOT}/facility_supplemental")
    # The supplement is emitted once per organizations.csv row, so it inherits
    # the same duplication. Its values are a deterministic function of
    # organization_id, so keeping one row per id is lossless.
    .dropDuplicates(["organization_id"])
)
fhir_orgs = spark.read.format("delta").load(f"{TARGET_ROOT}/fhir_organizations")
fhir_locs = spark.read.format("delta").load(f"{TARGET_ROOT}/fhir_locations")


def match_name(column):
    return F.regexp_replace(F.upper(F.coalesce(column, F.lit(""))), "[^A-Z0-9]", "")


def match_zip(column):
    return F.substring(
        F.regexp_replace(F.coalesce(column, F.lit("")), "[^0-9]", ""), 1, 5
    )


reference_window = Window.partitionBy("_match_name", "_match_zip").orderBy(
    F.col("bed_count").desc_nulls_last(),
    F.col("source_file"),
)
references_deduplicated = (
    references.withColumn("_match_name", match_name(F.col("name")))
    .withColumn("_match_zip", match_zip(F.col("zip")))
    .withColumn("_match_rank", F.row_number().over(reference_window))
    .filter(F.col("_match_rank") == 1)
    .drop("_match_rank")
)

location_counts = (
    fhir_locs.withColumn(
        "organization_id",
        F.regexp_extract(
            F.coalesce(F.col("managing_organization_reference"), F.lit("")),
            r"([^/]+)$",
            1,
        ),
    )
    .filter(F.col("organization_id") != "")
    .groupBy("organization_id")
    .agg(F.countDistinct("location_id").alias("fhir_location_count"))
)

facilities = (
    organizations.alias("o")
    .withColumn("_match_name", match_name(F.col("o.name")))
    .withColumn("_match_zip", match_zip(F.col("o.zip")))
    .join(
        references_deduplicated.alias("r"),
        on=["_match_name", "_match_zip"],
        how="left",
    )
    .join(
        supplements.alias("s"),
        F.col("o.id") == F.col("s.organization_id"),
        "left",
    )
    .join(
        fhir_orgs.select("organization_id").dropDuplicates().alias("fo"),
        F.col("o.id") == F.col("fo.organization_id"),
        "left",
    )
    .join(
        location_counts.alias("fl"),
        F.col("o.id") == F.col("fl.organization_id"),
        "left",
    )
    .select(
        F.col("o.id").alias("facility_id"),
        F.col("o.name").alias("facility_name"),
        F.coalesce(F.col("r.facility_type"), F.lit("Encounter Organization")).alias(
            "facility_type"
        ),
        F.col("o.address"),
        F.col("o.city"),
        F.col("o.state"),
        F.col("o.zip"),
        F.col("o.lat"),
        F.col("o.lon"),
        F.col("o.phone"),
        F.col("o.revenue"),
        F.col("o.utilization"),
        F.col("r.provider_num").alias("cms_provider_id"),
        F.col("r.npi"),
        F.col("r.provider_type_code"),
        F.col("r.category"),
        F.col("r.emergency"),
        F.col("r.region_code"),
        F.col("r.bed_count"),
        F.col("r.clia_lab_number"),
        F.col("r.source_file").alias("provider_reference_source"),
        F.col("s.health_system_id"),
        F.col("s.health_system_name"),
        F.col("s.market_name"),
        F.col("s.teaching_status"),
        F.col("s.ownership_type"),
        F.col("s.rural_urban_classification"),
        F.col("s.supplemental_is_synthetic"),
        F.col("s.supplemental_source"),
        F.col("r.npi").isNotNull().alias("matched_provider_reference"),
        F.col("fo.organization_id").isNotNull().alias("has_fhir_organization"),
        F.coalesce(F.col("fl.fhir_location_count"), F.lit(0)).alias(
            "fhir_location_count"
        ),
        F.lit("organizations.csv").alias("_source_file"),
        F.current_timestamp().alias("_loaded_at"),
    )
)
write_table("facilities", facilities)

summary_df = spark.createDataFrame(
    results, ["table_name", "row_count", "column_count", "target_path"]
)
display(summary_df.orderBy("table_name"))


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
