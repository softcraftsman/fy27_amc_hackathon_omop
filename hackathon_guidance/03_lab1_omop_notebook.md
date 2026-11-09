# Lab 1: Explore OMOP with Copilot and Spark SQL

[Learning resources and help](#learning-resources)

**Goal:** Use Copilot-assisted Spark SQL to explore schemas, check keys, and
calculate and reconcile an aggregate answer.

**Time:** 30–40 minutes.

**You build:** `OMOP Learning Notebook` with checked results and source notes.

**You need:** Your schema-enabled `OMOP_Learning_Lakehouse` in your **assigned
participant workspace**, with the shortcuts from [Setup](02_environment_check.md).
Use your workshop sign-in. Eligible paid F2+ capacity, enabled AI tenant
settings, and approved source access are required for notebook Copilot.
Ask your coach if blocked; do not change permissions or tenant settings.

**Our question:** How many people and recorded visits are there, how many
distinct people have visits, what is visits / **all people**, and how are
visits distributed by raw `visit_source_value`?

## Why this matters

Copilot can turn a question into SQL. You check the table grain, keys, and
results before treating its answer as evidence.

---

## Part A: Open your notebook (5 minutes)

1. In **your assigned participant workspace**, create or open
   `OMOP Learning Notebook`.
2. Attach **your** `OMOP_Learning_Lakehouse` and set it as the default lakehouse
   before starting Spark. If Spark is already running, stop and restart the
   session after changing the default.
3. Confirm `cdm.person` and `cdm.visit_occurrence` are the read-only shortcuts
   created in Setup.
4. Add a Markdown heading `Lab 1 — Explore and check with Spark SQL`.

Use a separate notebook code cell for each SQL block below. Keep `%%sql` as
the first line; it runs Spark SQL in the notebook.
Treat shortcuts as read-only: this lab creates no tables and changes no data.

---

## Part B: Explore the schemas (7 minutes)

Open the **notebook Copilot** pane. Start a **new chat** for each prompt.
Ask for code only; review it before inserting or running it. The table names
in these prompts refer to your default lakehouse, not an earlier notebook.

!!! copilot "Notebook Copilot: discover the schemas"
    Return exactly two read-only Spark SQL code blocks, each starting with
    %%sql: DESCRIBE TABLE cdm.person; and DESCRIBE TABLE cdm.visit_occurrence;
    Use my default lakehouse. Do not edit or execute the notebook.
    Show column names and data types, never patient rows. Explain the table
    grain and the roles of person_id, visit_occurrence_id, and visit_source_value.
    Do not write data.

Review, insert, and run the suggested cells. If Copilot is unavailable, run:

```sql
%%sql
DESCRIBE TABLE cdm.person;
```

```sql
%%sql
DESCRIBE TABLE cdm.visit_occurrence;
```

Find the two key columns and `visit_source_value` in the schema results.
Person has one row per exported person; visit_occurrence has one row per
recorded encounter. One person can have many visits.

---

## Part C: Check, calculate, and reconcile (18 minutes)

### 1. Check the keys

!!! copilot "Notebook Copilot: check keys without displaying people"
    Return one read-only Spark SQL code block starting with %%sql.
    Do not edit or execute the notebook. Use only cdm.person(person_id) and
    cdm.visit_occurrence(visit_occurrence_id, person_id, visit_source_value).
    Check cdm.person for null and duplicate person_id values. Check
    cdm.visit_occurrence for null and duplicate visit_occurrence_id values,
    null person_id values, and visits whose person_id has no matching person.
    Count nulls as COUNT(*) - COUNT(key), and duplicate nonnull key rows as
    COUNT(key) - COUNT(DISTINCT key), not the number of duplicate groups.
    Use a LEFT ANTI JOIN for unmatched visits. Return exactly six rows with
    check_name, failures, and status; status is PASS for zero failures and
    STOP otherwise. Empty input must produce six zero-failure PASS rows.
    Do not display identifiers, patient rows, or write data.

Review and run the suggestion, or use this fallback:

```sql
%%sql
WITH people_keys AS (
    SELECT
        COUNT(*) - COUNT(person_id) AS missing_person_keys,
        COUNT(person_id) - COUNT(DISTINCT person_id) AS duplicate_person_keys
    FROM cdm.person
),
visit_keys AS (
    SELECT
        COUNT(*) - COUNT(visit_occurrence_id) AS missing_visit_keys,
        COUNT(visit_occurrence_id) - COUNT(DISTINCT visit_occurrence_id) AS duplicate_visit_keys,
        COUNT(*) - COUNT(person_id) AS missing_visit_person_keys
    FROM cdm.visit_occurrence
),
orphan_visits AS (
    SELECT COUNT(*) AS unmatched_visit_people
    FROM cdm.visit_occurrence AS v
    LEFT ANTI JOIN cdm.person AS p ON v.person_id = p.person_id
),
checks AS (
    SELECT 'Missing person key' AS check_name, missing_person_keys AS failures FROM people_keys
    UNION ALL
    SELECT 'Duplicate person key', duplicate_person_keys FROM people_keys
    UNION ALL
    SELECT 'Missing visit key', missing_visit_keys FROM visit_keys
    UNION ALL
    SELECT 'Duplicate visit key', duplicate_visit_keys FROM visit_keys
    UNION ALL
    SELECT 'Missing visit person key', missing_visit_person_keys FROM visit_keys
    UNION ALL
    SELECT 'Unmatched visit person', unmatched_visit_people FROM orphan_visits
)
SELECT
    check_name,
    failures,
    CASE WHEN failures = 0 THEN 'PASS' ELSE 'STOP' END AS status
FROM checks
ORDER BY check_name;
```

!!! caution "Check the results before continuing"
    All six checks must show **0 failures** and **PASS**. If any check shows
    STOP, ask your coach before running the aggregate queries. Do not
    deduplicate, repair, or write through shared shortcuts.

### 2. Calculate the answer

!!! copilot "Notebook Copilot: calculate and reconcile the answer"
    Return exactly THREE separate read-only Spark SQL code blocks, each
    starting with %%sql, in the order below. Do not edit or execute the notebook.
    Use only cdm.person(person_id) and cdm.visit_occurrence(
    visit_occurrence_id, person_id, visit_source_value) in my default lakehouse.
    Cell 1: one row with total_people = COUNT(*) of person,
    recorded_visits = COUNT(*) of visit_occurrence, people_with_visits =
    COUNT(DISTINCT person_id) of visit_occurrence, visits_per_person =
    CAST(recorded_visits AS DOUBLE) / total_people or CAST(NULL AS DOUBLE)
    when total_people is zero, and denominator_basis exactly
    'all rows in cdm.person, including people without visits'.
    Aggregate each source separately; only those single-row aggregates may
    be CROSS JOINed. Never count people after joining person rows to visits.
    Cell 2: always return one diagnostic row with grouped_recorded_visits,
    recorded_visits, type_group_count, and reconciliation. Group raw
    visit_source_value using COUNT(*), then COALESCE(SUM(recorded_visits), 0).
    reconciliation is PASS only if the grouped sum equals all recorded visits
    AND type_group_count <= 100; otherwise STOP. Do not use WHERE or HAVING
    to hide a failed check, and do not display categories in this cell.
    Cell 3: display visit_source_value and COUNT(*) AS recorded_visits,
    grouped by unchanged raw value, ordered ASC NULLS LAST, LIMIT 100.
    Explain that I must run Cell 3 ONLY after Cell 2 shows PASS.
    Keep null and empty strings as separate groups, never filter or normalize
    them. Empty visits give zero totals, PASS, and no type rows.
    No writes, patient rows, extra metadata columns, or clinical inference.

Review and run the suggestion in that order, or run these three fallback cells.

**Population and recorded visits**

```sql
%%sql
WITH population AS (
    SELECT COUNT(*) AS total_people FROM cdm.person
),
visit_totals AS (
    SELECT
        COUNT(*) AS recorded_visits,
        COUNT(DISTINCT person_id) AS people_with_visits
    FROM cdm.visit_occurrence
)
SELECT
    total_people,
    recorded_visits,
    people_with_visits,
    CASE
        WHEN total_people = 0 THEN CAST(NULL AS DOUBLE)
        ELSE CAST(recorded_visits AS DOUBLE) / total_people
    END AS visits_per_person,
    'all rows in cdm.person, including people without visits' AS denominator_basis
FROM population
CROSS JOIN visit_totals;
```

Both inputs to this `CROSS JOIN` contain exactly one aggregate row.
Confirm people with visits does not exceed either total people or recorded
visits. An empty visits table gives zero visits and zero people with visits.
An empty population gives a **null**, not zero, ratio.

**Reconcile the visit-type counts**

```sql
%%sql
WITH visits_by_type AS (
    SELECT visit_source_value, COUNT(*) AS recorded_visits
    FROM cdm.visit_occurrence
    GROUP BY visit_source_value
),
grouped_totals AS (
    SELECT
        COALESCE(SUM(recorded_visits), 0) AS grouped_recorded_visits,
        COUNT(*) AS type_group_count
    FROM visits_by_type
),
visit_totals AS (
    SELECT COUNT(*) AS recorded_visits FROM cdm.visit_occurrence
)
SELECT
    grouped_recorded_visits,
    recorded_visits,
    type_group_count,
    CASE
        WHEN grouped_recorded_visits = recorded_visits AND type_group_count <= 100
        THEN 'PASS'
        ELSE 'STOP'
    END AS reconciliation
FROM grouped_totals
CROSS JOIN visit_totals;
```

Continue only if reconciliation shows **PASS**. If it shows STOP, ask your
coach; do not silently drop categories.

**Display the checked visit-type counts**

```sql
%%sql
SELECT visit_source_value, COUNT(*) AS recorded_visits
FROM cdm.visit_occurrence
GROUP BY visit_source_value
ORDER BY visit_source_value ASC NULLS LAST
LIMIT 100;
```

Null remains an unknown source value; do not discard it or label it as a
clinical category. An empty visits table returns no groups.
Check the three outputs against the rules above before saving them.

---

## Part D: Explain and save (7 minutes)

Add a **Markdown cell** headed `Source and checked answer`:

| Record | Your evidence |
|---|---|
| Source | `HDAA-DataEngineering` / `OMOPLakehouse`, accessed through local shortcuts |
| Publication/version | Coach-supplied publication identifier and version; ask if unavailable |
| Source kind | Synthetic Synthea-derived OMOP; confirm the supplied publication notes |
| Key checks | Six PASS results with zero failures |
| Checked totals | Total people, recorded visits, distinct people with visits |
| Denominator and units | Recorded visits / all exported people; visits per person, not a percent |
| Reconciliation | Grouped counts equal recorded visits; record raw visit-type counts, including null |
| Limitations | Recorded activity is not complete care or clinical outcomes |

People without recorded visits remain in the denominator. Missing evidence is
not proof of no care. This is not an annual rate, readmission measure, or
clinical assessment. Save your notebook and checked results.

## Expected result and safe recovery

A saved notebook with Spark SQL schema exploration, six passing key checks,
reconciled aggregates, and source notes.

- **Table not found:** Check the default lakehouse, schema, and shortcut names;
  ask your coach about source permissions.
- **Checks fail or numbers change:** Stop and compare publication notes with
  your coach. Do not repair shared tables. Rerun the checks and aggregates
  together when the source is confirmed.
- **Copilot unavailable:** Use the supplied Spark SQL cells.
- **Troubleshooting:** Keep patient rows and row-bearing errors inside approved
  Fabric surfaces. Outside Fabric, share only source code, schema metadata,
  fabricated examples, and approved aggregates, never business-row data or secrets.

## Learning resources

- [Author and execute Fabric notebooks](https://learn.microsoft.com/en-us/fabric/data-engineering/author-execute-notebook)
- [Copilot in notebooks](https://learn.microsoft.com/en-us/fabric/get-started/copilot-notebooks-overview)
- [OMOP data reference](11_omop_data_reference.md)
- If blocked, give your coach the step and last successful aggregate check.

**Previous:** [02 Setup](02_environment_check.md)

**Next:** [04 Lab 2: Prepare analytical tables with Dataflow Gen2](04_lab2_omop_analytical_tables.md)
