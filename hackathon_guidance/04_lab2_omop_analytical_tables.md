# Lab 2: Prepare Analytical Tables with Dataflow Gen2

[Learning resources and help](#learning-resources)

**Goal:** Use Dataflow Gen2 and Copilot to save two summaries in your lakehouse.

**Time:** About 40 minutes, plus refresh time.

**You build:** `OMOP Learning Dataflow`, saving `lab.population_summary` and
`lab.visits_by_type` in your existing `OMOP_Learning_Lakehouse`.

**You need:** Your assigned participant workspace, the lakehouse and shortcuts
from [Setup](02_environment_check.md), and the checked results in
`OMOP Learning Notebook` from [Lab 1](03_lab1_omop_notebook.md).
Use your workshop sign-in. The documented refresh prerequisites require
**Member or higher** access to your assigned workspace and access to the
dataflow's connections. Ask your coach to confirm these before starting;
do not change permissions yourself.
Copilot requires eligible paid F2+ capacity and enabled tenant settings.

## Why this matters

Dataflow Gen2 prepares data using Power Query. Copilot helps create the
transformations; you check the saved summaries against your Lab 1 results.
These tables will supply the charts and Data Agent in the next labs.

---

## Part A: Prepare your refresh (5 minutes)

1. Open your existing `OMOP Learning Notebook` with `OMOP_Learning_Lakehouse`
   as the default lakehouse. Run **all four Spark SQL fallback cells in
   Lab 1 Part C**, in order. Continue only when all six key checks and the
   reconciliation show **PASS**. Save the checked totals and raw visit-type
   counts in your notebook's Markdown notes.
2. Add a **Python** cell to label this refresh:

```python
from datetime import datetime, timezone
from uuid import uuid4

analysis_run_id = str(uuid4())
generated_at_utc = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)
print("AnalysisRunId:", analysis_run_id)
print("GeneratedAtUtc:", generated_at_utc.isoformat())
```

3. Record both printed values in a Markdown cell. Keep your checked Lab 1
   totals and raw visit-type counts available.
4. In your lakehouse's **Tables** explorer, create the **`lab`** schema if it
   does not exist. It must be your own local schema, not a shortcut.

Keep any coach-supplied source publication/version notes from Lab 1.
If none were supplied, record **not supplied**; do not invent a version.
The new ID labels your analysis refresh; it is not the source publication ID.

---

## Part B: Create the dataflow and connect (7 minutes)

1. In **`fw-amc-fabric-lab-participant-<seat>`**, select
   **New item -> Dataflow Gen2**. Name it **`OMOP Learning Dataflow`**.
2. Select **Get data**, search for **Lakehouse**, and choose that connector.
   Use your workshop organizational account. In the connection's
   **Advanced options**, enable **Navigate using full hierarchy**.
3. Browse to **your assigned workspace -> OMOP_Learning_Lakehouse -> cdm**.
   Select **person** and **visit_occurrence**, then **Create**.
   If either shortcut cannot be read, stop and ask your coach.
4. Rename the queries **`PersonSource`** and **`VisitsSource`**.
   Use **Choose columns** to keep:

| Query | Columns to keep |
|---|---|
| `PersonSource` | `person_id` |
| `VisitsSource` | `visit_occurrence_id`, `person_id`, `visit_source_value` |

5. Do not filter rows, remove duplicates, or replace null or empty source values.
   Leave these source queries without data destinations. If **Enable staging**
   is selected on either query's context menu, deselect it.
6. Under **Home -> Manage parameters -> New parameter**, create two
   **Text**, **Required** parameters. Use **Any value** and paste the
   corresponding values printed in Part A:

| Parameter name | Current value |
|---|---|
| `AnalysisRunId` | The printed analysis run ID |
| `GeneratedAtUtc` | The printed UTC timestamp, in `YYYY-MM-DDTHH:MM:SS` format |

Keep source previews and any diagnostics inside Fabric. Do not copy source
rows, credentials, or screenshots containing them into external assistants.

---

## Part C: Prepare the two summaries with Copilot (15 minutes)

### 1. Population summary

Right-click **PersonSource -> Reference** and name the new query
**`population_summary`**. Select it, then open **Home -> Copilot**.

!!! copilot "Dataflow Copilot: create the population summary"
    Replace this query's output with exactly one summary row. Use PersonSource
    and VisitsSource, with no join or row filters. total_people is the row
    count of PersonSource; recorded_visits is the row count of VisitsSource;
    people_with_visits counts distinct person_id in VisitsSource.
    visits_per_person is recorded_visits / total_people, or null when
    total_people is zero. denominator_basis is the text "all rows in cdm.person,
    including people without visits". analysis_run_id uses the Text parameter
    AnalysisRunId. generated_at_utc parses the Text parameter GeneratedAtUtc
    as Date/Time using format yyyy-MM-dd'T'HH:mm:ss and culture en-US.
    Use Whole Number for the three counts, Decimal Number for the nullable
    ratio, Text for denominator_basis and analysis_run_id, and Date/Time for
    generated_at_utc. Do not return person-level rows.

Review **Applied steps** and the output. Confirm one row, the exact column
names below, and the all-people denominator.

::: details "Optional fallback: population_summary Power Query"
With `population_summary` selected, open **Advanced editor** and replace its
contents with:

```powerquery
let
    TotalPeople = Table.RowCount(PersonSource),
    RecordedVisits = Table.RowCount(VisitsSource),
    PeopleWithVisits = Table.RowCount(
        Table.Distinct(Table.SelectColumns(VisitsSource, {"person_id"}))
    ),
    Ratio = if TotalPeople = 0 then null else RecordedVisits / TotalPeople,
    Timestamp = DateTime.FromText(
        GeneratedAtUtc, [Format = "yyyy-MM-dd'T'HH:mm:ss", Culture = "en-US"]
    ),
    Result = #table(
        type table [
            total_people = Int64.Type,
            recorded_visits = Int64.Type,
            people_with_visits = Int64.Type,
            visits_per_person = nullable number,
            denominator_basis = text,
            analysis_run_id = text,
            generated_at_utc = datetime
        ],
        {{
            TotalPeople, RecordedVisits, PeopleWithVisits, Ratio,
            "all rows in cdm.person, including people without visits",
            AnalysisRunId, Timestamp
        }}
    )
in
    Result
```
:::

### 2. Visits by type

Right-click **VisitsSource -> Reference** and name the new query
**`visits_by_type`**. Select it before sending this prompt:

!!! copilot "Dataflow Copilot: count visits by raw type"
    Group VisitsSource by the unchanged visit_source_value column and count
    all rows in each group as recorded_visits, typed as Whole Number.
    Keep null and empty string as separate groups; do not trim, replace,
    filter, or invent categories. Add analysis_run_id from the Text parameter
    AnalysisRunId and generated_at_utc as Date/Time parsed from the Text
    parameter GeneratedAtUtc using format yyyy-MM-dd'T'HH:mm:ss and culture
    en-US. Return only visit_source_value, recorded_visits, analysis_run_id
    and generated_at_utc. If there are no visits, return an empty typed table.

Review the applied steps. The output has one row per raw type, not one row
per person. Do not join the two summary queries.

::: details "Optional fallback: visits_by_type Power Query"
With `visits_by_type` selected, open **Advanced editor** and replace its
contents with:

```powerquery
let
    Grouped = Table.Group(
        VisitsSource, {"visit_source_value"},
        {{"recorded_visits", each Table.RowCount(_), Int64.Type}}
    ),
    WithRun = Table.AddColumn(
        Grouped, "analysis_run_id", each AnalysisRunId, type text
    ),
    WithTime = Table.AddColumn(
        WithRun, "generated_at_utc",
        each DateTime.FromText(
            GeneratedAtUtc, [Format = "yyyy-MM-dd'T'HH:mm:ss", Culture = "en-US"]
        ),
        type datetime
    )
in
    WithTime
```
:::

---

## Part D: Set destinations and run (5 minutes, plus refresh)

For **each summary query**, select **Add data destination -> Lakehouse**:

1. Use your workshop account and enable **Navigate using full hierarchy**.
   Leave **Synchronize SQL Analytics Endpoint metadata** enabled.
2. Select **Tables** in **your assigned workspace -> OMOP_Learning_Lakehouse
   -> lab**. Use a **New table** on the first run; use the matching
   **Existing table** if you already created it in your own lakehouse:

| Query | Destination |
|---|---|
| `population_summary` | `lab.population_summary` |
| `visits_by_type` | `lab.visits_by_type` |

3. Turn off **Use automatic settings**. Choose **Replace** and **Fixed schema**.
   Check that every output column maps to the same-named destination column.
   Counts are Whole Number, the ratio is Decimal Number, and
   `generated_at_utc` is Date/Time.
4. Check that **only the two summary queries** have data destinations.
   Never target `cdm`, a shortcut, or the shared source lakehouse.
5. Select **Save and run**. In the workspace, open the dataflow's
   **Recent runs** and wait for the run to complete successfully.
   Do not continue after a failed or cancelled run.

The two table replacements are not one atomic update. After an interrupted
or failed refresh, ask your coach before using either table.

---

## Part E: Check the saved results (8 minutes)

Return to **your existing Lab 1 notebook** with the same default lakehouse.
These read-only Spark SQL cells recalculate the source aggregates; they do
not need Python variables from Lab 1.

### 1. Check the population summary

In this cell, replace `PASTE_RUN_ID` and `PASTE_UTC_TIMESTAMP` with the two
values printed in Part A and used in your dataflow parameters.

```sql
%%sql
WITH expected AS (
    SELECT
        (SELECT COUNT(*) FROM cdm.person) AS total_people,
        (SELECT COUNT(*) FROM cdm.visit_occurrence) AS recorded_visits,
        (SELECT COUNT(DISTINCT person_id) FROM cdm.visit_occurrence) AS people_with_visits,
        'PASTE_RUN_ID' AS analysis_run_id,
        CAST('PASTE_UTC_TIMESTAMP' AS TIMESTAMP) AS generated_at_utc
),
matching_rows AS (
    SELECT COUNT(*) AS matching_population_rows
    FROM lab.population_summary AS p
    CROSS JOIN expected AS e
    WHERE p.total_people = e.total_people
      AND p.recorded_visits = e.recorded_visits
      AND p.people_with_visits = e.people_with_visits
      AND (
          (e.total_people = 0 AND p.visits_per_person IS NULL)
          OR (e.total_people > 0 AND p.visits_per_person IS NOT NULL
              AND ABS(p.visits_per_person - CAST(e.recorded_visits AS DOUBLE) / e.total_people)
                  <= 1e-9 * ABS(CAST(e.recorded_visits AS DOUBLE) / e.total_people))
      )
      AND p.denominator_basis = 'all rows in cdm.person, including people without visits'
      AND p.analysis_run_id = e.analysis_run_id
      AND p.generated_at_utc = e.generated_at_utc
)
SELECT
    e.total_people,
    e.recorded_visits,
    e.people_with_visits,
    CASE WHEN e.total_people = 0 THEN CAST(NULL AS DOUBLE)
         ELSE CAST(e.recorded_visits AS DOUBLE) / e.total_people
    END AS visits_per_person,
    e.analysis_run_id,
    e.generated_at_utc,
    CASE
        WHEN (SELECT COUNT(*) FROM lab.population_summary) = 1
             AND m.matching_population_rows = 1 THEN 'PASS'
        ELSE 'STOP'
    END AS population_check
FROM expected AS e
CROSS JOIN matching_rows AS m;
```

Continue only if `population_check` shows **PASS** and the totals match your
saved Lab 1 notes. If the source totals changed, stop and ask your coach before
accepting a new answer.

### 2. Check the visit-type summary

```sql
%%sql
WITH source_counts AS (
    SELECT visit_source_value, COUNT(*) AS recorded_visits
    FROM cdm.visit_occurrence
    GROUP BY visit_source_value
),
missing_counts AS (
    SELECT visit_source_value, recorded_visits FROM source_counts
    EXCEPT ALL
    SELECT visit_source_value, recorded_visits FROM lab.visits_by_type
),
unexpected_counts AS (
    SELECT visit_source_value, recorded_visits FROM lab.visits_by_type
    EXCEPT ALL
    SELECT visit_source_value, recorded_visits FROM source_counts
),
checks AS (
    SELECT 'Missing or changed type counts' AS check_name, COUNT(*) AS failures
    FROM missing_counts
    UNION ALL
    SELECT 'Unexpected or duplicate type counts', COUNT(*) FROM unexpected_counts
    UNION ALL
    SELECT 'Mixed or missing refresh metadata', COUNT(*)
    FROM lab.visits_by_type AS t
    CROSS JOIN lab.population_summary AS p
    WHERE NOT (t.analysis_run_id <=> p.analysis_run_id)
       OR NOT (t.generated_at_utc <=> p.generated_at_utc)
    UNION ALL
    SELECT 'Visit-count reconciliation',
        CASE WHEN COALESCE((SELECT SUM(recorded_visits) FROM lab.visits_by_type), 0)
                       = (SELECT COUNT(*) FROM cdm.visit_occurrence)
             THEN 0 ELSE 1 END
    UNION ALL
    SELECT 'Category limit',
        CASE WHEN (SELECT COUNT(*) FROM lab.visits_by_type) <= 100
             THEN 0 ELSE 1 END
)
SELECT
    check_name,
    failures,
    CASE WHEN failures = 0 THEN 'PASS' ELSE 'STOP' END AS status
FROM checks
ORDER BY check_name;
```

All five checks must show **0 failures** and **PASS**.
`EXCEPT ALL` compares both directions without merging null and empty source
values or hiding duplicate groups. An empty type table is valid when there
are no recorded visits.

### 3. Review and save the checked results

Only after both checks pass, run:

```sql
%%sql
SELECT visit_source_value, recorded_visits
FROM lab.visits_by_type
ORDER BY visit_source_value ASC NULLS LAST
LIMIT 100;
```

Compare every raw type and count with your saved Lab 1 notes.
Save the notebook. Add a Markdown cell headed **Lab 2 — Dataflow results** with
the run ID, UTC timestamp, checked counts, ratio, and the Lab 1 source version
(or **not supplied**).
Proceed only when the saved summaries match.

## Expected result and recovery

Your dataflow has saved two checked summaries in your existing lakehouse.
No shared source tables were changed.

| If this happens | What to do |
|---|---|
| Copilot unavailable or incorrect | Use the two Power Query fallbacks in Part C |
| Source connection or `lab` destination unavailable | Check full-hierarchy navigation and your account; ask your coach without changing permissions |
| Refresh fails, or saved results differ | Stop. With your coach, repeat Part A with new metadata, update both parameters, and rerun the complete dataflow |
| Notebook session restarted | Reattach the same default lakehouse and rerun Part E with the saved Part A metadata; no Lab 1 Python variables are required |
| Refresh metadata was lost | Repeat Part A with new metadata, update both parameters, and rerun the dataflow before checking |

## Learning resources

- [Connect Dataflow Gen2 to a lakehouse](https://learn.microsoft.com/en-us/fabric/data-factory/connector-lakehouse)
- [Copilot in Dataflow Gen2](https://learn.microsoft.com/en-us/fabric/data-factory/copilot-fabric-data-factory-get-started#get-started-with-copilot-for-dataflow-gen2)
- [Power Query parameters](https://learn.microsoft.com/en-us/power-query/power-query-query-parameters)
- [Lakehouse destinations, schemas, and update settings](https://learn.microsoft.com/en-us/fabric/data-factory/dataflow-gen2-data-destinations-and-managed-settings)
- [Save and run a Dataflow Gen2](https://learn.microsoft.com/en-us/fabric/data-factory/dataflow-gen2-cicd-and-git-integration#create-a-dataflow-gen2-with-cicd-and-git-integration)
- [Refresh monitoring](https://learn.microsoft.com/en-us/fabric/data-factory/dataflows-gen2-monitor)
- [Refresh permissions and cancellation behavior](https://learn.microsoft.com/en-us/fabric/data-factory/dataflow-gen2-refresh)

**Previous:** [03 Lab 1: Explore OMOP in a notebook](03_lab1_omop_notebook.md)

**Next:** [05 Lab 3: Visualize and explain](05_lab3_omop_notebook_charts.md)
