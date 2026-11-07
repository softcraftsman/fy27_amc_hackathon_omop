# Lab 2: Prepare Trustworthy Analytical Tables

[Learning resources and help](#learning-resources)

**Goal:** Save two checked aggregate Delta tables for reproducible charts and
a lakehouse-backed Data Agent.

**Time:** 30–40 minutes.

**You build:** `lab.population_summary` and `lab.visits_by_type` in your own
`OMOP_Learning_Lakehouse`, in your capacity-backed **assigned participant workspace**.

**You need:** Reopen `OMOP Learning Notebook` from
[Lab 1](03_lab1_omop_notebook.md), with your schema-enabled lakehouse still
default. Extend this notebook with reusable analytical tables that will support
your charts and Data Agent answers.
Eligible paid F2+ capacity, AI tenant settings, and source access must already
be available. Ask your coach if blocked; do not change licensing or start a trial.

**Our question:** Total people, recorded visits, distinct people with visits,
visits / all people, and visits by raw `visit_source_value`.

## Why this matters

Saving small, well-described summaries makes an answer reusable without exposing
patient rows. You learn to separate read-only shared sources from learner-owned
outputs, check table grain, and detect summaries from different refreshes.

**How you work:** Use notebook Copilot to plan, prepare, write, and verify in
separate steps. Review each suggestion before inserting and running it.
The collapsed reference cells are optional fallbacks, not the main exercise.

---

## Part A: Name the outputs and their meaning (6 minutes)

In the same notebook, add a Markdown heading `Lab 2 — Checked analytical tables`.
Keep Lab 1's coach-supplied publication/version notes beside it. The analysis
run ID below identifies **your refresh**, not the source publication.

| Table | Grain and columns |
|---|---|
| `lab.population_summary` | Exactly one row: `total_people` (long), `recorded_visits` (long), `people_with_visits` (long), `visits_per_person` (nullable double), `denominator_basis` (string), `analysis_run_id` (string), `generated_at_utc` (timestamp) |
| `lab.visits_by_type` | One row per **raw** `visit_source_value` (including null): `visit_source_value` (source type), `recorded_visits` (long), `analysis_run_id` (string), `generated_at_utc` (timestamp) |

These are independent grains, not related tables to join. The first table is
the only source of population totals. The second partitions visits, not people.

!!! caution "Only two exact local targets may be overwritten"
    In your lakehouse explorer, confirm `lab` is a learner-owned local schema,
    not a shortcut. If either target exists, confirm it is your own local Delta
    table. This refresh intentionally replaces ONLY `lab.population_summary`
    and `lab.visits_by_type`. Never change the target names to `cdm`, `workshop`,
    a shared lakehouse, or a shortcut path. Ask your coach if ownership is unclear.

---

## Part B: Ask Copilot to plan the refresh (5 minutes)

Open the **notebook Copilot** pane. Include Part A's two-row column contract
with this prompt, and keep the same Copilot conversation for the following
steps. Start with a plan, not an all-in-one script:

!!! copilot "Notebook Copilot: plan a checked refresh"
    Plan three separate PySpark cells in my existing notebook: prepare checked
    summaries without writing; save only two local Delta tables; then read back
    and verify them. Sources are cdm.person and cdm.visit_occurrence.
    Outputs are lab.population_summary and lab.visits_by_type in my default
    OMOP_Learning_Lakehouse. Use the Part A column contract. Explain why these
    summaries have independent grains, why visits / all people includes people
    without visits, and why the two writes are not atomic.
    Give the plan only. Do not generate or run code yet.

**Review checkpoint:** Explain in your own words why joining the two summaries
could repeat the population total. Confirm that the plan keeps source tables
read-only and separates preparation from writes. If not, ask Copilot to revise
the plan before continuing.

Use your reviewed Copilot cells throughout Parts C–E. If Copilot is unavailable
or you need the reference path, expand the optional fallback in each part and
use **all three reference cells in order**. Start again at Part C when switching
paths; do not mix reference cells with differently named Copilot variables or
run both versions of a write.

---

## Part C: Materialize and check before writing (12 minutes)

First run **Lab 1 Cell 1** to define `check_sources` and its import.
Fabric provides `spark`, `display`, and `notebookutils` in this notebook.
Ask Copilot for the preparation cell only:

!!! copilot "Notebook Copilot: prepare and reconcile, without writes"
    Generate only the preparation cell from our plan, using the Part A column
    names and types. Define check_lab_target using notebookutils.runtime.context:
    defaultLakehouseName must equal OMOP_Learning_Lakehouse; currentWorkspaceId
    must be nonempty and equal defaultLakehouseWorkspaceId; currentWorkspaceName
    must fully match fw-amc-fabric-lab-participant-[0-9]+. Call it before reads.
    Read and cache the person keys and visit keys, person_id and visit_source_value.
    Reuse check_sources before and after materializing both summaries.
    Build population_summary and visits_by_type DataFrames, not tables yet.
    Keep null and empty visit_source_value as separate raw categories.
    Count distinct visit person_id values for people_with_visits. Calculate
    visits_per_person as recorded_visits / all person rows; null if no people.
    Set denominator_basis to "all rows in cdm.person, including people without visits".
    Create one new analysis_run_id and generated_at_utc shared by both summaries
    per refresh, with Spark's session timezone set to UTC.
    Assert one population row and reconcile visit-type counts to recorded visits.
    Display only that population row and at most 100 visit-type aggregates;
    stop if there are more than 100 types. Do not write or display source rows.

**Review checkpoint:** Inspect the suggestion before running it:

- The target guard runs before preparation. Confirm your account's seat also
  matches the workspace; a name-pattern check cannot verify your seat.
- `check_sources` rejects missing or duplicate keys and orphan visits.
- There are no table writes, patient previews, or patient-row collections.
- Both summaries share one run ID and timestamp, retain unknown visit types,
  and reconcile to the same people/visit counts you checked in Lab 1.

Ask Copilot to correct any mismatch. When the checks are present, insert the
suggestion into a new Python (PySpark) cell and run it. Compare the aggregates
to Lab 1 and explain any difference before continuing; stop and ask your coach
if the source publication has changed. Empty visits means zero recorded visits
and no type rows. An empty population means a null ratio, not a zero rate.

Run preparation anew for **every refresh**, followed by Parts D and E. Do not
reuse old summary variables or refresh concurrently. Materializing cached
summaries is not a cross-table publication transaction; keep the source-version
notes from Lab 1.

::: details Optional fallback C: prepare checked summaries

Use this cell instead of Copilot's preparation cell, then use fallback D and E.

```python
from datetime import datetime, timezone
import re
from uuid import uuid4
from pyspark.sql import functions as F

def check_lab_target():
    context = notebookutils.runtime.context
    assert context["defaultLakehouseName"] == "OMOP_Learning_Lakehouse", (
        "Wrong default lakehouse: attach your own OMOP_Learning_Lakehouse"
    )
    assert context["currentWorkspaceId"], "Missing notebook workspace identity"
    assert context["defaultLakehouseWorkspaceId"] == context["currentWorkspaceId"], (
        "Default lakehouse must belong to the same assigned workspace as this notebook"
    )
    assert re.fullmatch(
        r"fw-amc-fabric-lab-participant-[0-9]+", context["currentWorkspaceName"]
    ), (
        "Open this notebook in your assigned participant workspace, not a personal, shared, or demo workspace"
    )

check_lab_target()
spark.conf.set("spark.sql.session.timeZone", "UTC")
analysis_run_id = str(uuid4())
generated_at_utc = datetime.now(timezone.utc)
denominator_basis = "all rows in cdm.person, including people without visits"

people_snapshot = spark.table("cdm.person").select("person_id").cache()
visits_snapshot = spark.table("cdm.visit_occurrence").select(
    "visit_occurrence_id",
    "person_id",
    "visit_source_value",
).cache()
people_snapshot.count()
visits_snapshot.count()
check_sources(people_snapshot, visits_snapshot)

total_people = people_snapshot.count()
recorded_visits = visits_snapshot.count()
people_with_visits = visits_snapshot.select("person_id").distinct().count()
visits_per_person = recorded_visits / total_people if total_people else None
population_summary = spark.createDataFrame(
    [(
        total_people,
        recorded_visits,
        people_with_visits,
        visits_per_person,
        denominator_basis,
        analysis_run_id,
        generated_at_utc,
    )],
    """total_people long, recorded_visits long, people_with_visits long,
       visits_per_person double, denominator_basis string,
       analysis_run_id string, generated_at_utc timestamp""",
).cache()
visits_by_type = (
    visits_snapshot.groupBy("visit_source_value")
    .agg(F.count("*").alias("recorded_visits"))
    .withColumn("analysis_run_id", F.lit(analysis_run_id))
    .withColumn("generated_at_utc", F.lit(generated_at_utc).cast("timestamp"))
).cache()

assert population_summary.count() == 1
type_count = visits_by_type.count()
assert type_count <= 100, "Unexpected category count: ask your coach"
summary = population_summary.first()
assert summary.total_people == total_people
assert summary.recorded_visits == recorded_visits
assert 0 <= summary.people_with_visits <= min(total_people, recorded_visits)
assert (visits_by_type.agg(F.sum("recorded_visits")).first()[0] or 0) == recorded_visits
assert summary.visits_per_person == visits_per_person
check_sources(people_snapshot, visits_snapshot)
print("Materialized summaries and repeated source checks passed", analysis_run_id)
display(population_summary)
display(visits_by_type.orderBy(F.col("visit_source_value").asc_nulls_last()).limit(100))
```

:::

---

## Part D: Write only your two named Delta tables (5 minutes)

Continue only after confirming local ownership in Part A and passing Part C.
Return to notebook Copilot:

!!! copilot "Notebook Copilot: write only the two approved targets"
    Generate a separate write cell using the materialized DataFrames from Part C.
    Call check_lab_target first, before any schema or table operation.
    Create schema lab only if needed. Before either write, check both existing
    targets: spark.catalog.getTable must report MANAGED and DESCRIBE DETAIL
    must report delta. Stop on any failed check.
    Save population_summary as lab.population_summary and visits_by_type as
    lab.visits_by_type using Delta overwrite, with the exact literal target names.
    Do not recompute the summaries, run the cell, or perform any other writes.

**Review checkpoint:** Locate the two exact target names in the generated code.
Confirm the guard is first and both existing-table checks precede either write.
These checks do not prove ownership: keep your Part A ownership check.
Reject broad schema/path writes, source writes, drops, or automatic retries.
Ask Copilot to revise anything unsafe. Only then insert the separate cell and
run it once.

::: details Optional fallback D: write the two local Delta tables

Use only after fallback C has passed for this refresh.

```python
check_lab_target()
spark.sql("CREATE SCHEMA IF NOT EXISTS lab")
for target in [
    "lab.population_summary",
    "lab.visits_by_type",
]:
    if spark.catalog.tableExists(target):
        assert spark.catalog.getTable(target).tableType == "MANAGED", "Not a local managed table"
        detail = spark.sql(f"DESCRIBE DETAIL {target}").first()
        assert detail.format == "delta", "Not a Delta output"

population_summary.write.format("delta").mode("overwrite").saveAsTable(
    "lab.population_summary"
)
visits_by_type.write.format("delta").mode("overwrite").saveAsTable(
    "lab.visits_by_type"
)
print("Replaced only lab.population_summary and lab.visits_by_type")
```

:::

These are two separate writes, not an atomic pair. If interrupted, stop charts
and agent questions until you rerun **all of Parts C–E** successfully with a
new run ID. Never retry just one write with stale variables.

---

## Part E: Read back, reconcile, and save (7 minutes)

Return to notebook Copilot immediately after Part D. A successful write message
is not proof that the saved results are correct.

!!! copilot "Notebook Copilot: verify the saved refresh"
    Generate a separate readback cell, with no writes. Read lab.population_summary
    and lab.visits_by_type from storage, not just the cached DataFrames.
    Assert exactly one population row; compare every population field with this
    refresh's prepared values, including the null-safe ratio, denominator_basis,
    analysis_run_id and UTC timestamp. Check type-row count, reject null or
    mismatched run metadata, and compare the saved types with the prepared
    visits_by_type in both directions, preserving null and empty types.
    Reconcile type counts to recorded_visits; an empty type table sums to zero.
    Display only the verified population aggregate and then unpersist the cached
    sources and summaries. Do not repair a mismatch or run the cell for me.

**Review checkpoint:** Confirm the cell reads both saved tables and compares
them with **this refresh**, not hardcoded answers or a newly generated run ID.
If correct, insert and run it. If a check fails, stop; do not chart or query the
agent until a complete new preparation/write/readback succeeds.

::: details Optional fallback E: read back and verify the refresh

Run immediately after fallback D. This uses the variables from fallback C.

```python
saved_population = spark.table("lab.population_summary")
saved_types = spark.table("lab.visits_by_type")
assert saved_population.count() == 1
saved = saved_population.first()
assert saved.analysis_run_id == analysis_run_id
assert saved.generated_at_utc == summary.generated_at_utc
assert saved.total_people == total_people
assert saved.recorded_visits == recorded_visits
assert saved.people_with_visits == people_with_visits
assert saved.visits_per_person == visits_per_person
assert saved.denominator_basis == denominator_basis
assert saved_types.count() == type_count
assert saved_types.filter(
    F.col("analysis_run_id").isNull()
    | (F.col("analysis_run_id") != saved.analysis_run_id)
    | F.col("generated_at_utc").isNull()
    | (F.col("generated_at_utc") != saved.generated_at_utc)
).count() == 0, "Mixed refreshes"
assert (saved_types.agg(F.sum("recorded_visits")).first()[0] or 0) == saved.recorded_visits
assert saved_types.exceptAll(visits_by_type).count() == 0
assert visits_by_type.exceptAll(saved_types).count() == 0
print("Saved refresh verified:", saved.analysis_run_id)
display(saved_population)

for cached in [
    people_snapshot,
    visits_snapshot,
    population_summary,
    visits_by_type,
]:
    cached.unpersist()
```

:::

Record the run ID, UTC timestamp, checked numbers, and raw visit-type totals in
a notebook Markdown cell. Retain the source publication/version separately.
Labs 3 and 4 compare against these saved numeric results, not a fixed fixture.
Finish with two sentences in your own words: what the saved tables establish,
and why visits per person is not the percentage of people who had a visit.

## Expected result and safe recovery

Two local Delta summaries with matching refresh metadata and reconciled counts.
The raw `visit_source_value`, including null, is preserved.

- **A check fails:** Stop before writing; ask your coach. Never repair shared data.
- **Write fails:** Confirm the default lakehouse and local `lab` ownership with
  your coach. Do not broaden source permissions or enable a trial.
- **Mixed run IDs or interrupted write:** Rerun Parts C–E together; do not use
  the outputs until all checks pass.
- **Copilot unavailable:** Expand fallbacks C, D, and E and run those reference
  cells in order, starting with a fresh Part C. Do not mix the two paths.
- **Need help with a suggestion:** Use the approved notebook Copilot surface.
  Keep business rows out of external assistant context; share only code, schemas,
  fabricated examples, or approved aggregates.

## Learning resources

- [Lakehouse schemas](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-schemas)
- [Delta tables in a lakehouse](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-and-delta-tables)
- [Copilot in notebooks](https://learn.microsoft.com/en-us/fabric/get-started/copilot-notebooks-overview)
- Ask your coach about missing capacity, source access, or ownership.

**Previous:** [03 Lab 1: Explore OMOP with Copilot in a Notebook](03_lab1_omop_notebook.md)

**Next:** [05 Lab 3: Visualize and Explain Your Findings](05_lab3_omop_notebook_charts.md)
