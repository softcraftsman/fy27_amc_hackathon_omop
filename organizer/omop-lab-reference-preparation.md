# Organizer: prepare the OMOP lab reference tables

> Organizer-only. This is the reviewed scaffold behind notebook `08 - Prepare OMOP Lab Reference`. Participants do not run it; they attach the prepared lakehouse in Lab 1.


**Goal:** Build and verify small, reusable analytical tables without confusing
fictional screening evidence with recorded Synthea diagnoses.

**Time:** 30–40 minutes; aim for 35. Complete the environment check first.

**You build:** A Fabric notebook named `Lab 1 - OMOP evidence`, with Markdown
navigation, a read-only publication gate, two distinct evidence explorations,
and four Delta tables in your team's lakehouse. This optional reference scaffold
is separate from the core [analytical-table lab](../hackathon_guidance/04_lab2_omop_analytical_tables.md),
[notebook-chart lab](../hackathon_guidance/05_lab3_omop_notebook_charts.md),
and [lakehouse agent lab](../hackathon_guidance/06_lab4_omop_data_agent.md).

**You need**

- Complete [environment check](02_environment_check.md). Your **team-owned,
  schema-enabled lakehouse must be the notebook's default**. Restart the
  Spark session after changing the default.
- Your facilitator supplies the technical **Tables ABFSS URI** for the
  shared `OMOPLakehouse` in `AMC-HDAA-DE`, plus your team's Tables URI and
  confirmation that it is your writable destination. Use all-GUID URIs,
  with no credentials, signed query strings, or real IDs in shared examples.
- A facilitator must publish and freeze the OMOP source for the exercise.
  The reference environment has completed publication and notebook 07
  exploration. Verify the newest publication and your access again for this
  session; table existence and past cohort sizes are not readiness evidence.
- Read the [OMOP data reference](11_omop_data_reference.md) as needed.
  References are available at any time; no unlock code is required.

!!! warning "Two populations, two purposes"
    The controlled FIT fixture supplies an exact ten-person teaching result.
    Synthea OMOP supplies supported recorded-diagnosis exploration with dynamic
    counts and a proposed scenario pending organizer review. Complete both;
    never join the fixture to Synthea/Gold or substitute it for an unsupported
    Synthea cohort. This is not a clinical guideline or screening measure.

## Your 35-minute route

**Learn:** read a table, select columns, group and count, then explain the
result. You do not need to author publication checks or a Delta publisher.
The supplied starter runs those checks for you; they are not optional.

| Activity | Minutes |
|---|---:|
| Import your starter, attach your lakehouse, and run setup | 7 |
| Ask Copilot to explain a schema and try a small exploration | 8 |
| Build a simple fixture summary and explain its denominator | 10 |
| Run supplied validation/write cells and record your handoff | 10 |

### Start with your own notebook

In the learning App, select **Download starter notebook** on this lesson.
The facilitator can also supply the same reviewed file. In your initially
blank team workspace, **import the `.ipynb` as a new notebook** and rename it
`Lab 1 - OMOP evidence`. You create the item; no team items are predeployed.
Attach your schema-enabled team lakehouse as its default, restarting the
session after changing it. Never use shared OMOP or Gold as the default.

Fill only the four parameters in **Configure** using the facilitator's
environment card. Run **Configure**, **Guard destination**, and
**Pin publication** in order. If a check fails, stop and ask the facilitator.
The full source is in the expandable reference below if you need to inspect
or copy a cell. Do not run all cells before trying the learning steps.

### Ask, inspect, run: a small exploration

Use approved **in-product Fabric Copilot** for these prompts. External
GitHub Copilot/terminal chat must not receive business rows or notebook
outputs. Schema-only prompts and the explicitly fictional exercise below
also work when data context is disabled. If Copilot is unavailable, use
the short example and explain it to a partner.

> Explain a PySpark DataFrame in three sentences. Using the existing
> `source(schema, table)` helper, show how to read the pinned
> `workshop.candidate_readiness` table and print only its schema.
> Do not sample rows, collect patient records, or write anything.

Review the suggested code, then add a cell after **Pin publication**:

```pyspark
readiness = source("workshop", "candidate_readiness")
readiness.printSchema()
```

Predict the grain: one **track/candidate pair**, not one patient.
Run the supplied **Explore source families** and **Explore supported Synthea**
cells. Read the dynamic `exploration_checks` inside Fabric. Explain one
supportable question, such as recorded visits by year, and one unsupported
claim, such as clinical treatment effectiveness. Do not assume T2D is selected.
The proposed scenario still needs organizer review.

### Create something small, then understand it

Run **Build model inputs**. It provides the exact four output DataFrames;
you will not have to design a clinical cohort or type their schema checks.
Add a new cell **before** the supplied validation/write cells:

> Using the existing fictional `fact_fit_assessment` DataFrame, write a
> short read-only PySpark cell that groups by `classification` and counts
> assessments. Explain why this is not a real screening rate.
> Use no joins to Synthea and make no writes.

Compare Copilot's suggestion with this fallback, then run one version:

```pyspark
fixture_summary = fact_fit_assessment.groupBy("classification").count()
display(fixture_summary)
```

The fixture summary must show **3 up to date / 2 potential gap / 3 unknown /
2 not eligible**. Discuss: which groups are assessable? Why is the result
**2 / 5 = 40%**, not 2 / 10? Unknown means insufficient evidence, not negative.

Now ask Copilot to explain this small projection using only its code:

```pyspark
person_preview = dim_person.select("person_id", "person_label")
person_preview.printSchema()
```

Add a Markdown cell explaining why selecting columns is different from
filtering people, and why the readiness register must stay separate.
These learning cells do not replace or redefine the four supplied outputs.

### Validate and hand off

Run **Validate outputs**, then **Write and read back** once. These supplied
cells enforce unique keys, fixture counts, exact readiness copy, approved
destination, no overwrite, and final readback. Keep them unchanged.
If tables already exist or a write fails, ask for recovery; do not delete
or overwrite outputs yourself.

Complete the starter's final Markdown checkpoint. You are done when
`handoff_ready` is true and you can explain:

- The four `lab` tables: `dim_person`, `dim_classification`,
  `fact_fit_assessment`, and disconnected `candidate_readiness`.
- The fictional baseline **10 assessments / 5 assessable / 2 gaps / 40%**.
- The separate **26-pair** Synthea register, whose actual counts are dynamic.
- The pinned source lineage and your team-only destination.

**Stop here for the core lab.** Detailed OMOP mapping, the full guard
implementation, and additional transformation exercises are reference/stretch,
not extra code you must author within the 35 minutes. Capacity startup,
access failures, or source changes require facilitator recovery, not skipped
checks or a claim that the lab completed.

The organizer's `08 - Prepare OMOP Lab Reference` uses these same safeguards
to create an isolated, frozen comparison snapshot. It is not your starter
notebook or a routine refresh: existing outputs stop its write-once execution.
Do not run organizer notebooks 01-08 or change their bindings. If your own
destination already contains `lab` outputs, follow the guard and ask the
facilitator for recovery; do not remove checks or overwrite tables.

::: details Supplied scaffold and extended walkthrough (reference; not additional core tasks)

The starter already contains the eight Python cells below, with Markdown
navigation. Read this when investigating a check or extending the notebook.
Its broader authoring exercises are optional; execution of its safety cells
and both evidence explorations remains required.

## 1. Create your notebook and its navigation

Create the notebook in your team workspace. Attach only your team lakehouse
as default. The shared source is read by absolute Delta paths; do not make
`OMOPLakehouse` or shared Gold the default, run a shared build notebook,
import organizer build modules, or use `%run`.

Add a **Markdown** cell:

```markdown
# OMOP evidence notebook
1. Configure and guard the destination
2. Verify and pin the source publication
3. Inspect source families and supported Synthea evidence
4. Build the controlled FIT model inputs
5. Validate and hand off to Lab 2

The FIT fixture and Synthea recorded-diagnosis cohorts are separate populations.
No patient/event rows are sent to GitHub Copilot or external AI.
Approved in-product Fabric Copilot follows the workshop's data-use policy.
```

Use Python (PySpark) code cells below, in order, in the built-in `spark`
session. Do not create a new Spark session or install packages.

**AI practice:** For external assistants, explain a code fragment using only
technical table/column metadata or the fabricated fixture rules. Disable
automatic data/output inclusion where available; if you cannot ensure that
boundary, use the supplied cells without Copilot. Never attach business
DataFrames, row samples, query results, private Athena files, or row-bearing
exceptions to a prompt. Inspect the generated code before running it.

## 2. Parameterize and guard the write target

Populate these parameters privately from the facilitator's environment card.
The source URI ends in `/Tables`; neither URI is a file-download URL.
`environment` is explicit so the same code can be reviewed for dev/test/prod,
but this workshop permits team writes only in dev/test.

```python
environment = "dev"  # dev, test, prod; production writes are blocked below
source_tables_uri = ""  # facilitator-supplied OMOPLakehouse Tables ABFSS URI
team_tables_uri = ""  # facilitator-confirmed team lakehouse Tables ABFSS URI
team_target_confirmed = False  # set True only after confirming team ownership
```

```python
import re
from uuid import UUID
from datetime import date
from pyspark.sql import functions as F

assert environment in {"dev", "test", "prod"}, "Unknown environment"
assert environment != "prod", "No production writes in this exercise"
assert team_target_confirmed is True, "Confirm the team destination first"
endpoint = notebookutils.conf.get("trident.onelake.endpoint")
endpoint = endpoint.replace("https://", "").rstrip("/").lower()

def parse_tables_uri(value):
    match = re.fullmatch(
        r"abfss://([0-9a-fA-F-]+)@([^/]+)/([0-9a-fA-F-]+)/Tables",
        value.rstrip("/"),
    )
    assert match is not None, "Use a credential-free, all-GUID Tables ABFSS URI"
    workspace, host, lakehouse = match.groups()
    assert host.lower() == endpoint, "Unexpected OneLake endpoint"
    return str(UUID(workspace)), str(UUID(lakehouse))

source_identity = parse_tables_uri(source_tables_uri)
team_identity = parse_tables_uri(team_tables_uri)
source_tables_uri = (
    f"abfss://{source_identity[0]}@{endpoint}/{source_identity[1]}/Tables"
)
team_tables_uri = (
    f"abfss://{team_identity[0]}@{endpoint}/{team_identity[1]}/Tables"
)

def guard_target():
    context = notebookutils.runtime.context
    actual = (
        str(UUID(context["defaultLakehouseWorkspaceId"])),
        str(UUID(context["defaultLakehouseId"])),
    )
    assert actual == team_identity, "Default lakehouse is not the approved team target"
    assert actual != source_identity, "Never write the shared source"
    assert context["defaultLakehouseName"].lower() not in {
        "omoplakehouse", "goldlakehouse"
    }, "Shared OMOP/Gold is not a team write target"
    return context

context = guard_target()
def quoted(value):
    return "`" + value.replace("`", "``") + "`"

target_namespace = ".".join([
    quoted(context["defaultLakehouseWorkspaceName"]),
    quoted(context["defaultLakehouseName"]), quoted("lab"),
])
spark.conf.set("spark.sql.session.timeZone", "UTC")
print("Destination identity guard passed; no tables written.")
```

**Check:** A missing parameter, wrong default, mixed name/ID URI, or shared
destination must stop the notebook. Do not remove the guard to get past it.
Confirm schema support in the lakehouse properties/Explorer before continuing.

## 3. Verify a complete publication and pin every input

Why this gate? Delta table presence is not a transaction across many tables.
A failed/newer build can leave old and new outputs side by side. The following
cell implements the actual `omop-workshop-v1` publication contract rather than
calling an unavailable notebook helper.

It reads only technical metadata into Python: latest state by `sequence`,
the exact required inventory, current-run lineage, and each Delta version.
An empty clinical output is allowed if inventoried; an empty inventory is not.
The required list includes **all** outputs, not just the four copied here.
Quarantined date ranges are excluded from clinical/cohort evidence. Their
original values remain private in `workshop.event_quarantine`; aggregate
exclusion counts are available in `ops.event_quality` and notebook `07`.

```python
managed = {
    "cdm": """person observation_period visit_occurrence condition_occurrence
        drug_exposure procedure_occurrence measurement observation death
        location care_site provider""".split(),
    "vocab": """concept concept_ancestor concept_class concept_metadata
        concept_relationship concept_relationship_metadata concept_synonym
        domain drug_strength pack_content relationship vocabulary""".split(),
    "fixture": """person observation_period measurement observation
        procedure_occurrence screening_evidence screening_events
        screening_assessment screening_summary screening_gap_proportion""".split(),
    "workshop": """terminology_map coverage_assertion person_crosswalk
        visit_crosswalk event_target_crosswalk event_evidence event_quarantine concept_set
        candidate_catalog cohort_membership cohort_evidence candidate_readiness
        candidate_evidence_inventory overall_cohort_totals selected_cohort
        scenario_selection selected_cohort_utilization selected_cohort_lab_coverage
        gold_patient_crosswalk""".split(),
    "ops": """source_inventory publication_state output_inventory validation
        build_summary stage_timings event_quality conditions_reconciliation
        medications_reconciliation immunizations_reconciliation
        procedures_reconciliation observations_reconciliation""".split(),
}
required = {
    (schema, table) for schema, tables in managed.items() for table in tables
    if (schema, table) not in {
        ("ops", "publication_state"), ("ops", "output_inventory")
    }
}

def source_path(schema, table):
    assert schema in managed and table in managed[schema], "Source outside allowlist"
    return f"{source_tables_uri}/{schema}/{table}"

def latest_commit(schema, table):
    path = source_path(schema, table)
    row = spark.sql(f"DESCRIBE HISTORY delta.`{path}`").select(
        "version", "userMetadata"
    ).orderBy(F.desc("version")).first()
    assert row is not None, "Missing Delta history"
    return int(row["version"]), row["userMetadata"]

def read_version(schema, table, version):
    return spark.read.format("delta").option("versionAsOf", version).load(
        source_path(schema, table)
    )

def publication_snapshot():
    state_commit = latest_commit("ops", "publication_state")
    state_rows = read_version(
        "ops", "publication_state", state_commit[0]
    ).select("run_id", "sequence", "state", "etl_version").orderBy(
        F.desc("sequence")
    ).limit(2).collect()
    assert state_rows, "Publication state is empty"
    state = state_rows[0]
    assert len(state_rows) == 1 or state["sequence"] != state_rows[1]["sequence"], (
        "Ambiguous latest publication state"
    )
    assert state["state"] == "COMPLETE", "Latest publication must be COMPLETE"
    assert state["etl_version"] == "omop-workshop-v1", "Review changed runtime contract"
    run_id = state["run_id"]
    assert run_id, "Missing publication run ID"
    inventory_commit = latest_commit("ops", "output_inventory")
    assert inventory_commit[1] == run_id, "Stale inventory commit lineage"
    rows = read_version(
        "ops", "output_inventory", inventory_commit[0]
    ).select("schema_name", "table_name", "row_count", "delta_version", "run_id").collect()
    keys = [(row["schema_name"], row["table_name"]) for row in rows]
    assert rows and len(keys) == len(set(keys)) and set(keys) == required, (
        "Required output inventory is missing, extra, or duplicated"
    )
    versions = {}
    counts = {}
    for row in rows:
        key = (row["schema_name"], row["table_name"])
        assert row["run_id"] == run_id, "Output belongs to a different run"
        assert row["delta_version"] is not None and row["row_count"] is not None, (
            "Incomplete inventory metadata"
        )
        assert row["row_count"] >= 0, "Invalid inventory count"
        commit = latest_commit(*key)
        assert commit == (int(row["delta_version"]), run_id), (
            "Output version or commit lineage changed"
        )
        versions[key] = commit[0]
        counts[key] = int(row["row_count"])
    # Detect a new publisher/state or inventory commit during the scan.
    assert latest_commit("ops", "publication_state") == state_commit, "Source changed"
    assert latest_commit("ops", "output_inventory") == inventory_commit, "Source changed"
    return {
        "run_id": run_id, "sequence": state["sequence"],
        "state_commit": state_commit, "inventory_commit": inventory_commit,
        "versions": versions, "counts": counts,
    }

publication = publication_snapshot()

def assert_source_unchanged():
    assert publication_snapshot() == publication, (
        "Source changed: stop, do not hand off; ask the facilitator to freeze/restart"
    )

def source(schema, table):
    return read_version(schema, table, publication["versions"][(schema, table)])

assert_source_unchanged()
print("Publication inventory and Delta lineage checks passed.")
```

**Check:** All required outputs match the same completed run. This does not
approve a clinical phenotype or final scenario selection. Reads below use
`versionAsOf`, not “whatever is latest.”

The facilitator must keep the source unchanged until handoff. Rechecks detect
changes; they do not create a distributed lock or prevent another writer.
Keep pinned Delta versions retained. If the source changes or a version was
vacuumed, stop; do not silently repin, rebuild, or reset the shared source.
SQL endpoint synchronization may lag: use Spark Delta metadata for this gate.

## 4. Inspect the OMOP source families, without row samples

**Learner-authored exploration:** Start a new cell with the `inspection_tables`
list and schema/count loop below. Add `("workshop", "terminology_map")` to
that list to answer the mapping question. Predict which table grains can
expand before running it. Keep the inventory-count and source-recheck lines;
these are supplied safety checks, not values to change after seeing results.

Add a **Markdown** navigation cell:

```markdown
## Evidence exploration
Back: publication gate. Next: controlled FIT tables.
Compare table/column metadata and aggregate checks only inside Fabric.
Source codes, standard concepts, people, and events are different things.
```

Inspect the following schemas and counts inside the notebook. `printSchema`
shows technical column metadata, not record contents. Do not use `.show()`,
`display()` on patient/event frames, `.toPandas()`, or exports to give AI a
sample. Do not attach these DataFrames to Copilot.

```python
inspection_tables = [
    ("vocab", "concept"), ("vocab", "concept_relationship"),
    ("cdm", "person"), ("cdm", "condition_occurrence"),
    ("cdm", "measurement"), ("cdm", "observation_period"),
    ("workshop", "event_evidence"), ("workshop", "coverage_assertion"),
    ("workshop", "candidate_readiness"),
    ("fixture", "screening_evidence"), ("fixture", "screening_assessment"),
    ("ops", "source_inventory"), ("ops", "validation"),
]
observed_counts = {}
for schema, table in inspection_tables:
    frame = source(schema, table)
    frame.printSchema()
    observed_counts[(schema, table)] = frame.count()
    assert observed_counts[(schema, table)] == publication["counts"][(schema, table)], (
        "Observed count differs from published inventory"
    )
assert source("ops", "validation").filter(F.col("status") == "FAIL").count() == 0
assert_source_unchanged()
print("Source family schemas and inventory count checks passed.")
```

Answer in your own Markdown:

1. In `cdm.condition_occurrence`, why is `condition_source_value` not the
   same as `condition_concept_id`? Use `vocab.concept` and
   `workshop.terminology_map` metadata to explain mapping by vocabulary/code,
   not by a clinical description. Concept ID `0` means unmapped/unknown,
   **not** absence of disease.
2. Why can a person have many events and one source event have several
   standard targets? Count distinct `source_event_id` for source-event
   questions; mapped row count is a different grain.
3. Why do `unit_source_value`, source date precision, assessment date, and
   `workshop.coverage_assertion` limit interpretations? No unit conversion,
   normal-result inference, complete follow-up, or screening coverage is
   established by first/last recorded visits.

**Alternative:** Schema Explorer plus the publication inventory can teach the
same concepts without an AI assistant. Do not browse or copy private Athena
package files; their table schemas are sufficient for this exercise.

## 5. Explore the supported Synthea scenario, read-only

**Learner-authored analysis:** Before using the reference cell, write down
which selected table gives distinct people, which gives grouped visits,
and which gives unit-level laboratory availability. Construct the four
expressions in `exploration_checks` yourself, then compare them with the
reference. Keep its selection/support checks unchanged. Your candidate and
counts must come from the frozen source, not a typed `t2d` assumption.

This is the second evidence path, not an expansion of the FIT fixture.
The build proposes T2D first, otherwise another supported track-1 cohort.
Never assume which cohort or how many people are available. The runtime
selection remains `proposed_pending_organizer_review`; obtain facilitator
review before treating it as the live open-hack scenario.

```python
readiness_source = source("workshop", "candidate_readiness")
selection = source("workshop", "scenario_selection")
selected = source("workshop", "selected_cohort")
utilization = source("workshop", "selected_cohort_utilization")
lab_coverage = source("workshop", "selected_cohort_lab_coverage")
evidence_inventory = source("workshop", "candidate_evidence_inventory")
for frame in (selection, selected, utilization, lab_coverage, evidence_inventory):
    frame.printSchema()

assert selection.count() == 1, "One proposed scenario is required"
assert selection.filter(
    F.col("selection_status").isNull()
    | (F.col("selection_status") != "proposed_pending_organizer_review")
).count() == 0, "Review changed scenario-selection contract"
chosen = selection.select("candidate", "assessment_date")
supported = readiness_source.filter(
    (F.col("track") == 1) & (F.col("readiness") == "supported")
).join(chosen, ["candidate", "assessment_date"], "inner")
assert supported.count() == 1, "No supported selected shared-data cohort"
assert selected.count() > 0, "Do not replace an unavailable Synthea cohort with the fixture"
assert selected.filter(F.col("track").isNull() | (F.col("track") != 1)).count() == 0
assert selected.join(chosen, ["candidate", "assessment_date"], "left_anti").count() == 0
assert selected.select("person_id").distinct().count() == selected.count()
assert selected.count() == supported.select("person_count").first()["person_count"]

selected_evidence = evidence_inventory.filter(F.col("track") == 1).join(
    chosen.select("candidate"), "candidate", "inner"
)
# Keep dynamic values in Fabric; no clinical rows or result tables sent to AI.
exploration_checks = {
    "selected_people": selected.select("person_id").distinct().count(),
    "utilization_groups": utilization.count(),
    "hba1c_unit_groups": lab_coverage.count(),
    "selected_evidence_groups": selected_evidence.count(),
}
assert_source_unchanged()
print("Supported Synthea exploration checks passed; organizer scenario review still required.")
```

Inside Fabric, inspect the aggregate outputs using the notebook's Variables
explorer or approved table viewer; keep them out of AI context and shared
screenshots. Compare:

- `selected_cohort`: one person per selected track/candidate, with first
  recorded matching diagnosis (`index_date`), `recorded_condition_events`,
  assessment date, and definition version. It is not clinical eligibility.
- `selected_cohort_utilization`: `calendar_year`, `visit_source_value`,
  `people_with_recorded_visit`, `recorded_visits`. The same person can occur
  in several groups: never sum grouped people as a unique cohort total.
- `selected_cohort_lab_coverage`: `unit_source_value`,
  `people_with_recorded_hba1c`, `recorded_hba1c_events`,
  `numeric_result_rows`. Empty output means no matching recorded evidence,
  not normal HbA1c; numeric availability is not disease control.
- `candidate_evidence_inventory`: availability by track/candidate, source,
  mapped domain, concept, and unit. Counts overlap across groups and are not
  disease-specific treatment/outcome evidence.

**Check:** Write one supported exploration and one prohibited inference in a
Markdown cell. For example, recorded visit counts by year are supportable;
a clinical effectiveness claim or validated 30-day readmission rate is not.
Do not invent CMS formulas or causal comparisons to Gold.

## 6. Build the four Lab 2 inputs

**Learner-authored transformations:** Use the output-contract table below
to write `dim_person` and `fact_fit_assessment` projections: select only the
required columns, rename the person label, cast the types, and label the
verified fixture provenance. Compare your expressions with the complete
reference cell before running; retain only one definition of each output.
Explain why the register is copied without filtering or filling nulls.
The schema contract, fixture-lineage assertion, fixed classification
dimension, caching, and source recheck are provided scaffolding; retain them.

Add a **Markdown** navigation cell:

```markdown
## Controlled model inputs
Back: separate Synthea exploration. Next: validation and Lab 2 handoff.
Only fixture projections and the aggregate readiness register are copied.
The readiness register will be disconnected from the FIT star model.
```

Use explicit projections so no extra patient fields leak into the model.
`candidate_readiness` deliberately preserves the entire published register.
Its full schema is checked here, including null eligibility/exclusion counts.

```python
readiness_contract = [
    ("track", "int"), ("candidate", "string"), ("population", "bigint"),
    ("concept_count", "bigint"), ("person_count", "bigint"), ("event_count", "bigint"),
    ("inpatient_visit_count", "bigint"), ("first_evidence", "date"),
    ("last_evidence", "date"), ("readiness", "string"), ("reason", "string"),
    ("assessment_date", "date"), ("eligibility_count", "bigint"),
    ("exclusion_count", "bigint"), ("unknown_eligibility_count", "bigint"),
    ("count_basis", "string"), ("prohibited_claims", "string"),
    ("definition_version", "string"), ("reference_check_version", "string"),
    ("permissible_demo", "string"), ("missing_evidence", "string"),
    ("dependency", "string"),
]
def schema_contract(frame):
    return [(field.name, field.dataType.simpleString()) for field in frame.schema.fields]

assert schema_contract(readiness_source) == readiness_contract, "Register schema changed"
fixture_assessments = source("fixture", "screening_assessment")
assert fixture_assessments.filter(
    F.col("provenance").isNull() | (F.col("provenance") != "fictional_fit_v1")
).count() == 0, "Review changed fixture definition lineage"
dim_person = source("fixture", "person").select(
    F.col("person_id").cast("long"),
    F.col("person_source_value").cast("string").alias("person_label"),
    F.col("year_of_birth").cast("int"),
)
dim_classification = spark.createDataFrame([
    ("up_to_date", "Up to date", 1, True),
    ("potential_gap", "Potential gap", 2, True),
    ("unknown", "Needs evidence review", 3, False),
    ("not_eligible", "Not eligible", 4, False),
], "classification string,classification_label string,display_order int,is_assessable boolean")
fact_fit_assessment = fixture_assessments.select(
    F.col("person_id").cast("long"), F.col("assessment_date").cast("date"),
    F.col("classification").cast("string"), F.col("reason").cast("string"),
    F.lit("fictional_fixture").alias("provenance"),
)
candidate_readiness = readiness_source  # exact copy; no filters, fillna, or made-up counts
outputs = {
    "dim_person": dim_person,
    "dim_classification": dim_classification,
    "fact_fit_assessment": fact_fit_assessment,
    "candidate_readiness": candidate_readiness,
}
# Materialize all outputs before validating or writing; Spark is lazy.
for frame in outputs.values():
    frame.cache()
    frame.count()
assert_source_unchanged()
```

Why Spark here? Explicit schema checks, Delta time travel, and reusable
DataFrame transformations keep the evidence lineage visible. SQL notebook
cells are an alternative for projections; pipelines are useful for approved
repeatable orchestration later. Neither alternative removes the publication,
population, or destination guards.

The source definition provenance is `fictional_fit_v1`; the team fact explicitly
labels that verified source as `fictional_fixture` for the shared Lab 2–4
contract. This is a label normalization, not a population change. Record the
source definition version separately in the checkpoint.

## 7. Validate before writing

**Provided scaffolding—copy-run unchanged:** First predict what a duplicate
person, an unknown classification, or a zero-filled eligibility count would
do. Run the checks and explain the denominator in your own words. Passing
means your authored transformations satisfy the shared contract; it does not
make the Synthea cohort a screening population.

```python
handoff_ready = False

def require_unique(frame, columns, expected_rows):
    assert frame.count() == expected_rows, "Unexpected row count"
    assert frame.select(*columns).distinct().count() == expected_rows, "Duplicate key"
    for column in columns:
        assert frame.filter(F.col(column).isNull()).count() == 0, "Null key"

require_unique(dim_person, ["person_id"], 10)
require_unique(dim_classification, ["classification"], 4)
require_unique(fact_fit_assessment, ["person_id", "assessment_date"], 10)
require_unique(candidate_readiness, ["track", "candidate"], 26)
assert dim_person.filter(
    F.col("person_label").isNull() | F.col("year_of_birth").isNull()
).count() == 0
assert fact_fit_assessment.join(dim_person, "person_id", "left_anti").count() == 0
assert fact_fit_assessment.join(
    dim_classification, "classification", "left_anti"
).count() == 0
assert fact_fit_assessment.filter(
    F.col("assessment_date").isNull()
    | (F.col("assessment_date") != F.lit(date(2026, 10, 1)))
    | F.col("provenance").isNull()
    | (F.col("provenance") != "fictional_fixture")
    | F.col("reason").isNull()
).count() == 0

# These are controlled fictional classifications, not Synthea cohort counts.
fixture_counts = {
    row["classification"]: row["count"]
    for row in fact_fit_assessment.groupBy("classification").count().collect()
}
assert fixture_counts == {
    "up_to_date": 3, "potential_gap": 2, "unknown": 3, "not_eligible": 2
}
assessable = fact_fit_assessment.join(
    dim_classification.filter("is_assessable"), "classification"
).count()
gap_count = fixture_counts["potential_gap"]
assert assessable == 5 and gap_count / assessable == 0.4
assert candidate_readiness.filter(
    F.col("eligibility_count").isNotNull()
    | F.col("exclusion_count").isNotNull()
    | F.col("unknown_eligibility_count").isNotNull()
).count() == 0, "Unassessed eligibility must remain null, not zero"
assert candidate_readiness.exceptAll(readiness_source).count() == 0
assert readiness_source.exceptAll(candidate_readiness).count() == 0
assert_source_unchanged()
print("Controlled fixture and exact readiness-copy checks passed.")
```

**Check:** The fixture has ten fictional people/assessments, but only five
assessable eligible people. The proportion is **2 / 5 = 40%**, never 2 / 10.
`unknown` is a visible evidence-review category, not “no gap.”

The next cell is the only write step. It creates the team `lab` schema,
refuses any existing output table/path, and specifies team-owned storage
explicitly. It never writes shared OMOP, Silver, Gold, or Athena files.
Run it only after all checks pass. Do not weaken the no-overwrite behavior.

```python
handoff_ready = False
guard_target()
assert_source_unchanged()
spark.sql(f"CREATE SCHEMA IF NOT EXISTS {target_namespace}")
for name in outputs:
    qualified = f"{target_namespace}.{quoted(name)}"
    assert not spark.catalog.tableExists(qualified), "Target exists; facilitator review required"
    assert not notebookutils.fs.exists(f"{team_tables_uri}/lab/{name}"), (
        "Target storage exists; do not overwrite or reuse a shortcut"
    )

for name, frame in outputs.items():
    guard_target()
    assert_source_unchanged()
    frame.write.format("delta").mode("errorifexists").option(
        "path", f"{team_tables_uri}/lab/{name}"
    ).option("userMetadata", f"lab1:{publication['run_id']}").saveAsTable(
        f"{target_namespace}.{quoted(name)}"
    )

for name, expected in outputs.items():
    actual = spark.table(f"{target_namespace}.{quoted(name)}")
    assert schema_contract(actual) == schema_contract(expected), "Output schema mismatch"
    assert actual.exceptAll(expected).count() == 0, "Output differs"
    assert expected.exceptAll(actual).count() == 0, "Output incomplete"
assert_source_unchanged()
handoff_ready = True
print("Four team lab tables validated. Ready for Lab 2.")
```

**Why refuse overwrite?** A notebook can be rerun out of order. An existing
table could be a shortcut or another team's work. A facilitator can approve
a fresh team lakehouse or deliberate cleanup of only your four lab outputs.
There is no automatic delete/reset cell. These four writes are not a single
transaction: a failure means **no handoff**, even if some outputs exist.

## 8. Record the checkpoint for Lab 2

Add a final **Markdown** cell:

```markdown
## Lab 1 checkpoint → Lab 2
- Source run ID / publication sequence / inventory Delta version:
- Source frozen throughout derivation and final recheck: pass / stop
- Destination identity and schema checks: pass / stop
- Fixture date: 2026-10-01; source definition: fictional_fit_v1
- Team fact provenance label: fictional_fixture (verified source normalized)
- lab.dim_person: 10 rows; unique person_id
- lab.dim_classification: 4 rows; unique classification
- lab.fact_fit_assessment: 10 rows; unique (person_id, assessment_date)
- Fixture classes: 3 up to date / 2 potential gap / 3 unknown / 2 not eligible
- Assessable eligible: 5; potential gaps: 2; proportion: 40% (2/5)
- lab.candidate_readiness: 26 rows; unique (track, candidate); exact source copy
- Selected Synthea candidate / assessment date / definition version:
- Selected Synthea distinct people (dynamic, kept inside Fabric):
- Utilization groups / HbA1c unit groups / selected evidence groups (dynamic):
- Organizer review of proposed selection: pending / reviewed by facilitator
- Four-table readback and handoff_ready: pass / stop
- Never relate candidate_readiness to the fixture model; do not sum overlapping counts.
```

Fill technical lineage from `publication`, and dynamic counts from
`exploration_checks` inside Fabric. Do not paste result tables or patient
rows into Copilot or an external handoff. Save the notebook in your team
workspace; no shared publication is needed.

### Exact output contract

| Team table | Columns and types | Grain / expected rows |
|---|---|---|
| `lab.dim_person` | `person_id` long, `person_label` string, `year_of_birth` int | One fictional fixture person; 10; unique non-null `person_id`. Label comes from `fixture.person.person_source_value`. |
| `lab.dim_classification` | `classification` string, `classification_label` string, `display_order` int, `is_assessable` boolean | Four unique classification codes; true only for `up_to_date` / `potential_gap`. |
| `lab.fact_fit_assessment` | `person_id` long, `assessment_date` date, `classification` string, `reason` string, `provenance` string | One fictional person/assessment; 10; date `2026-10-01`; source `fixture.screening_assessment`; normalized provenance `fictional_fixture`. |
| `lab.candidate_readiness` | All 22 source columns, unchanged; see [full schema](11_omop_data_reference.md#candidate-readiness-register) | One `(track, candidate)`; 26 rows; aggregate Synthea register; intentionally disconnected. |

Lab 2 connects each fixture dimension **one-to-many, single-direction** to
the fixture fact on `person_id` and `classification`. No fixture-to-Synthea,
Gold, or readiness relationship is permitted. Preserve these names verbatim.
AI properties in Lab 2 must explain provenance, assessable denominator,
unknowns, and unsupported claims—not manufacture clinical meaning.

## Checkpoint and fallback

You are done when your notebook explains both populations, all gates pass,
four team tables read back identically, and your Lab 2 checkpoint is filled.

- **Source missing / latest state not COMPLETE / lineage changed:** Stop.
  Ask the facilitator for a completed, frozen publication. Never run the
  shared build/reset to repair a learner lab.
- **No supported Synthea cohort:** Preserve the missing-support condition.
  The exact fixture remains a teaching example, not a cohort replacement.
- **Write/schema permission error:** Recheck the team default and schema
  support with the facilitator. Do not fall back to writing shared Gold.
- **Copilot unavailable:** Follow the cells and explain the transformations
  yourself. Only metadata and fabricated definitions may be used in prompts.
- **Runtime not published or capacity unavailable:** Use this page and the
  [reference](11_omop_data_reference.md) for a code/rule walkthrough. The
  expected fixture results are a reference, **not** a passed live checkpoint.
  A facilitator may provide an approved checkpoint containing only these
  fixture projections and the exact aggregate register, with the same
  lineage/readback checks. Never copy private Athena files or Synthea rows.

:::

**Previous:** [02 Environment check](02_environment_check.md)  
**Next:** [04 Lab 2: Analytical tables](../hackathon_guidance/04_lab2_omop_analytical_tables.md)
**Reference anytime:** [11 OMOP data reference](11_omop_data_reference.md) ·
[12 CMS reference](12_cms_reference.md) · [Workshop introduction](01_intro.md)
