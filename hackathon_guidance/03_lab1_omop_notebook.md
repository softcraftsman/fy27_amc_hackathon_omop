# Lab 1: Explore OMOP with Copilot in a Notebook

[Learning resources and help](#learning-resources)

**Goal:** Use Copilot to explore actual shared OMOP tables through your
lakehouse's shortcuts, then check a simple analytical answer.

**Time:** 30–40 minutes.

**You build:** `OMOP Learning Notebook`. Labs 2–4 reuse its question and checks.

**You need:** Your schema-enabled `OMOP Learning Lakehouse` and the shortcuts
from [Setup](02_environment_check.md).

**Our question:** How many people and visits are recorded, and how are visits
distributed by type? This is synthetic recorded activity, not real outcomes
or a measure of complete care.

## Why this matters

A notebook lets you explore an unfamiliar dataset and check an answer before
you build a report or ask an agent. You will use this skill whenever you need
to understand tables, test a join, or verify Copilot's suggested calculation.
Here, people and visits give you a small starting point for the broader OMOP data.

## Part A: Attach your own lakehouse (5 minutes)

1. In your assigned workspace, create a notebook named `OMOP Learning Notebook`.
2. Add **your** `OMOP Learning Lakehouse` and set it as the **default lakehouse**
   before starting Spark. If a session is already running, stop it and restart
   after changing the default.
3. Expand `cdm.person`, `cdm.visit_occurrence`, and `cdm.condition_occurrence`.
   Notice `person_id` in each and `visit_occurrence_id` in the event tables.

The shortcut points to shared data; the notebook belongs to you. We will read
sources, not change them.

## Part B: Ask Copilot about the tables (8 minutes)

Open the notebook **Copilot** pane and ask:

!!! copilot "Notebook Copilot: discover the tables"
    Using cdm.person, cdm.visit_occurrence and cdm.condition_occurrence in my
    default lakehouse, show their schemas and row counts, not patient rows.
    Explain what one row represents and which keys connect the tables.
    Generate PySpark code that only reads these tables.

Review the code, insert it into a cell, and run it. If Copilot is unavailable,
paste this into a Python cell:

```python
for table in [
    "cdm.person",
    "cdm.visit_occurrence",
    "cdm.condition_occurrence",
]:
    df = spark.table(table)
    df.printSchema()
    print(table, df.count())
```

!!! info "One row does not always mean one person"
    People and visits have different grains. One person can have many visits.
    A source condition event can map to multiple target rows. Its table's row
    count is not automatically a count of independent diagnoses.
    Use the [OMOP reference](11_omop_data_reference.md) for definitions.

## Part C: Answer the visits question (12 minutes)

Ask Copilot:

!!! copilot "Notebook Copilot: answer the visits question"
    Generate read-only PySpark for cdm.person and cdm.visit_occurrence. Check
    non-null unique person and visit keys, and that every visit person_id exists
    in person. Report total people, recorded visits, distinct people with visits,
    and visits divided by ALL people. Show visit counts by visit_source_value,
    preserving unknown types. Display only aggregates. Do not infer clinical outcomes.

Review the suggested code before running it. It should read the two shortcut
tables without writing data or displaying patient rows.

!!! caution "Stop if a key check fails"
    Ask your coach before proceeding. Do not repair or deduplicate shared tables.

**Copy/paste fallback:** Run the following cells in order. Keep each check;
if one fails, ask the coach before proceeding.

```python
people = spark.table("cdm.person")
visits = spark.table("cdm.visit_occurrence")

assert people.filter("person_id IS NULL").count() == 0, "Missing person key"
assert people.groupBy("person_id").count().filter("count > 1").count() == 0, "Duplicate person key"
assert visits.filter("visit_occurrence_id IS NULL OR person_id IS NULL").count() == 0, "Missing visit key"
assert visits.groupBy("visit_occurrence_id").count().filter("count > 1").count() == 0, "Duplicate visit key"
assert visits.join(people.select("person_id"), "person_id", "left_anti").count() == 0, "Unmatched visit person"
```

```python
from pyspark.sql import functions as F

total_people = people.count()
recorded_visits = visits.count()
people_with_visits = visits.select("person_id").distinct().count()
visits_per_person = recorded_visits / total_people if total_people else None

print({
    "total_people": total_people,
    "recorded_visits": recorded_visits,
    "people_with_visits": people_with_visits,
    "visits_per_person": visits_per_person,
})

display(
    visits.groupBy("visit_source_value").agg(
        F.count("*").alias("recorded_visits")
    ).orderBy("visit_source_value")
)
```

Compare the Copilot result with the fallback or your partner's checked query.
There is no fixed expected population count. The visit-type counts, including
unknown types, must sum to total recorded visits. People with visits must not
exceed total people.

## Part D: Explain your answer (5 minutes)

Add a **Markdown cell** after the checks. Record:

| Check | Your value |
|---|---|
| Total people | |
| Recorded visits | |
| People with recorded visits | |
| Visits per person: visits / all people | |
| Visit-type counts sum to total visits | |

Also record the source workspace/lakehouse and the coach-supplied publication
run/version information. Explain that visits per person includes people with
no recorded visits in the denominator. No recorded visit is not proof of no
care, and this is not an annual rate or a readmission measure.

Save the notebook. You do not need to copy source tables or write new tables
for the core labs; the model will read the same approved shortcuts.

## Explore next (optional, 5 minutes)

!!! copilot "Notebook Copilot: explore what is available"
    Explain the columns of workshop.candidate_readiness. Show track, candidate,
    readiness and reason, and suggest one question the evidence can support.

Review the generated query before running it. If Copilot is unavailable, inspect
the table's column names and the [readiness reference](11_omop_data_reference.md#candidate-readiness-register).
It has 26 **track/candidate pairs**,
not 26 distinct patient populations. Save a question you might explore in the
Open Hack. Do not add overlapping candidate person counts.

The broader shared OMOP source also includes drugs, procedures, measurements,
observations, and terminology. Add only coach-approved shortcuts when needed.
The separate fictional FIT reference is optional: its 2/5 = 40% check teaches
denominators but is never joined to these synthetic people.

## Expected result and recovery

A saved notebook with aggregate checks, a clear denominator, and a description
of how your shortcuts reach the shared dataset.

- **Table not found:** Check your default lakehouse, schema, shortcut names,
  and source permissions with the coach.
- **A key check fails:** Stop; do not deduplicate or repair shared tables yourself.
- **Copilot unavailable:** Use the cells above.
- **Code fails:** Use approved Fabric Copilot for in-environment troubleshooting.
  Keep row-bearing errors out of GitHub Copilot; share only redacted technical
  details outside Fabric.

## Learning resources

- [Author and run Fabric notebooks](https://learn.microsoft.com/en-us/fabric/data-engineering/how-to-use-notebook)
- [Copilot in notebooks](https://learn.microsoft.com/en-us/fabric/get-started/copilot-notebooks-overview)
- [Data Wrangler](https://learn.microsoft.com/en-us/fabric/data-science/data-wrangler) is an optional way to inspect aggregate results.
- If you are blocked, share the lesson step and last successful check with your coach.

**Previous:** [02 Setup](02_environment_check.md)

**Next:** [04 Lab 2: Semantic model](04_lab2_omop_semantic_model.md)
