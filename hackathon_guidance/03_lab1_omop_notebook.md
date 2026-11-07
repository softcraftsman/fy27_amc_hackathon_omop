# Lab 1: Explore OMOP with Copilot in a Notebook

[Learning resources and help](#learning-resources)

**Goal:** Explore shared OMOP schemas and verify an aggregate answer without
displaying patient rows or changing sources.

**Time:** 30–40 minutes.

**You build:** `OMOP Learning Notebook`, reused in Labs 2 and 3.

**You need:** Your schema-enabled `OMOP_Learning_Lakehouse` in your capacity-backed
**assigned participant workspace**, with the shortcuts from [Setup](02_environment_check.md).
The workshop requires eligible paid **F2 or higher** capacity, enabled AI tenant
settings, and approved source access. If a prerequisite is missing, ask your
coach; do not start a trial, change tenant settings, or repair shared resources.
Use Fabric's browser notebook and Copilot to explore the sources and establish
checked results for your later visualizations and agent answers.

**Our question across all four labs:** How many people and recorded visits are
there, how many distinct people have visits, what is visits / **all people**,
and how are visits distributed by raw `visit_source_value`?

## Why this matters

A notebook lets you understand table grain, check keys, and test an answer
before trusting a chart or an agent. Fabric notebook Copilot can draft code;
you still review and run it, then check its evidence.

---

## Part A: Attach your own lakehouse (5 minutes)

1. In **your assigned participant workspace**, create `OMOP Learning Notebook`
   if it does not exist.
2. Attach **your** `OMOP_Learning_Lakehouse` and set it as the default lakehouse
   before starting Spark. If already running, stop the session and restart
   after changing the default.
3. Confirm these read-only shortcuts lead to `OMOPLakehouse` in
   `HDAA-DataEngineering`:

   - `cdm.person`
   - `cdm.visit_occurrence`
   - `cdm.condition_occurrence`
   - `workshop.candidate_readiness`

Shortcuts organize access; they do not grant permissions, freeze source versions,
or inherently prevent writes. Treat all four as read-only. This lab writes no tables.

---

## Part B: Discover schemas, not patient rows (7 minutes)

Open the **notebook Copilot** pane:

!!! copilot "Notebook Copilot: discover the tables"
    Generate read-only PySpark to show schemas and row counts for cdm.person,
    cdm.visit_occurrence, cdm.condition_occurrence and workshop.candidate_readiness.
    Never display patient rows. Explain table grain and keys using only schema
    metadata. Do not write data.

Review the suggestion, insert it into a Python (PySpark) cell, and run it.
If Copilot is unavailable, use this complete fallback:

```python
for table in [
    "cdm.person",
    "cdm.visit_occurrence",
    "cdm.condition_occurrence",
    "workshop.candidate_readiness",
]:
    source = spark.table(table)
    source.printSchema()
    print(table, "rows:", source.count())
```

!!! info "Different grains answer different questions"
    Person has one row per exported person; visit_occurrence has one row per
    recorded encounter. One person can have many visits. A condition event can
    map to multiple target rows, so a condition row count is not automatically
    independent diagnoses. The readiness register describes track/candidate
    pairs, not distinct populations; never add overlapping candidate counts.

---

## Part C: Check and calculate (15 minutes)

!!! copilot "Notebook Copilot: answer with checked aggregates"
    Read cdm.person and cdm.visit_occurrence. Check unique nonnull person_id
    and visit_occurrence_id, nonnull visit person_id, and orphan visits.
    Calculate total people, recorded visits, distinct people with visits,
    visits divided by ALL people, and counts by raw visit_source_value including
    null. Empty population means a null ratio. Reconcile grouped counts.
    Output aggregates only, with no writes or clinical inference.

Review and run the code only if it preserves these checks. The fallback below
also defines `check_sources`, which Lab 2 reuses. Run these two cells in order;
keep the function cell in your notebook.

### Cell 1 — Read-only source checks

```python
from pyspark.sql import functions as F

def check_sources(people, visits):
    assert people.filter(F.col("person_id").isNull()).count() == 0, "Missing person key"
    assert people.groupBy("person_id").count().filter("count > 1").count() == 0, "Duplicate person key"
    assert visits.filter(
        F.col("visit_occurrence_id").isNull() | F.col("person_id").isNull()
    ).count() == 0, "Missing visit key"
    assert visits.groupBy("visit_occurrence_id").count().filter("count > 1").count() == 0, "Duplicate visit key"
    assert visits.join(
        people.select("person_id"), "person_id", "left_anti"
    ).count() == 0, "Unmatched visit person"

people = spark.table("cdm.person")
visits = spark.table("cdm.visit_occurrence")
check_sources(people, visits)
print("Source key and orphan checks passed")
```

!!! caution "A failed check is a stop sign"
    Ask your coach. Do not deduplicate, repair, or write through shared shortcuts.
    A source refresh can change counts; no population size is hardcoded here.

### Cell 2 — Aggregate answer

Run Cell 1 immediately before this cell. Keep all diagnostics aggregate-only.

```python
total_people = people.count()
recorded_visits = visits.count()
people_with_visits = visits.select("person_id").distinct().count()
visits_per_person = recorded_visits / total_people if total_people else None
by_type = visits.groupBy("visit_source_value").agg(
    F.count("*").alias("recorded_visits")
)
grouped_total = by_type.agg(F.sum("recorded_visits")).first()[0] or 0
assert grouped_total == recorded_visits, "Visit-type counts do not reconcile"
assert 0 <= people_with_visits <= min(total_people, recorded_visits)
assert by_type.count() <= 100, "Unexpected category count: ask your coach"
print({
    "total_people": total_people,
    "recorded_visits": recorded_visits,
    "people_with_visits": people_with_visits,
    "visits_per_person": visits_per_person,
    "denominator_basis": "all rows in cdm.person, including people without visits",
})
display(by_type.orderBy(F.col("visit_source_value").asc_nulls_last()).limit(100))
```

Compare the Copilot result with this fallback. Null visit types remain an
unknown group; do not discard them or relabel them as a clinical category.
An empty visits table produces zero visits and zero people with visits.
An empty population produces a **null**, not zero, visits-per-person ratio.

---

## Part D: Explain and save (8 minutes)

Add a **Markdown cell** headed `Source and checked answer`:

| Record | Your evidence |
|---|---|
| Source | `HDAA-DataEngineering` / `OMOPLakehouse`, accessed through local shortcuts |
| Publication/run/version | Coach-supplied publication identifier and version; ask if unavailable |
| Source kind | Synthetic Synthea-derived OMOP; confirm the supplied publication notes |
| Checked totals | Total people, recorded visits, distinct people with visits |
| Denominator and units | Recorded visits / all exported people; visits per person, not a percent |
| Reconciliation | Sum of visit-type counts, including null, equals recorded visits |
| Limitations | Recorded activity is not complete care or clinical outcomes |

People without recorded visits remain in the denominator. Missing evidence is
not proof of no care. This is not an annual rate, readmission measure, or
clinical assessment. Save the notebook; Lab 2 will create only small local summaries.

## Explore next (optional, outside the timebox)

Use the readiness schema and [OMOP reference](11_omop_data_reference.md) to choose
a possible Open Hack question. Ask notebook Copilot to explain columns using
metadata, not patient examples. A separate fictional FIT known-answer exercise
is optional; never join its fixture people to OMOP or use it as the core answer.

## Expected result and safe recovery

A saved notebook with checked aggregates, source publication notes, and an
all-people denominator.

- **Table not found:** Check default lakehouse, schemas, and shortcut names;
  ask your coach about source permissions.
- **Keys fail or numbers change:** Stop and compare publication notes with your
  coach. Do not repair shared tables.
- **Copilot unavailable:** Use the fallback cells; you need no separate assistant.
- **Troubleshooting:** Keep patient rows and row-bearing errors inside approved
  Fabric surfaces. Never put credentials or tokens in prompts or screenshots.
  Outside Fabric, share only source code, schema metadata, fabricated examples,
  and approved aggregates, not business-row data.

## Learning resources

- [Author and run Fabric notebooks](https://learn.microsoft.com/en-us/fabric/data-engineering/how-to-use-notebook)
- [Copilot in notebooks](https://learn.microsoft.com/en-us/fabric/get-started/copilot-notebooks-overview)
- [OMOP data reference](11_omop_data_reference.md)
- If blocked, give your coach the step and last successful aggregate check.

**Previous:** [02 Setup](02_environment_check.md)

**Next:** [04 Lab 2: Prepare Trustworthy Analytical Tables](04_lab2_omop_analytical_tables.md)
