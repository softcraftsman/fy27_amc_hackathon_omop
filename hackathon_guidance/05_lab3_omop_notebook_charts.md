# Lab 3: Visualize and Explain Your Findings

[Learning resources and help](#learning-resources)

**Goal:** Use Copilot to check your saved summaries, create two readable
charts, and explain the findings without overstating the evidence.

**Time:** 30–40 minutes.

**You build:** Checked charts and a narrative in the same `OMOP Learning Notebook`.
Use the notebook to communicate your findings visually and establish evidence
you can use to check AI-generated answers in Lab 4.

**You need:** `lab.population_summary` and `lab.visits_by_type` saved in your
schema-enabled `OMOP_Learning_Lakehouse` in your capacity-backed **assigned workspace**
from [Lab 2](04_lab2_omop_analytical_tables.md), and `OMOP Learning Notebook`
created in [Lab 1](03_lab1_omop_notebook.md). Keep your Lab 2 checked results,
run ID, UTC timestamp, and any source publication/version notes.
If no source version was supplied, keep **not supplied** in your notes.
Eligible paid F2+ capacity,
AI settings, and source access remain prerequisites; ask your coach if blocked.

**Our question:** Total people, recorded visits, distinct people with visits,
visits / all people, and visits by raw `visit_source_value`.

## Why this matters

A chart makes an answer easier to understand, but can hide a bad denominator,
missing categories, or mismatched refreshes. You learn to visualize saved,
verified aggregates and write a source-aware explanation rather than trust
a plausible-looking picture.

---

## Part A: Read and verify saved evidence (10 minutes)

Reopen your existing notebook with your lakehouse as default. Add a Markdown
heading `Lab 3 — Visualize saved summaries`. This lab can run in a fresh Spark
session: it reads the Delta tables saved by Lab 2's dataflow.
Use Python notebook cells below: `spark.sql` runs Spark SQL for the reads
and grouped checks; Python stops failed checks and draws the charts.
No Python variables from Labs 1 or 2 are required.

!!! copilot "Notebook Copilot: check chart inputs"
    Use Spark SQL through spark.sql in Python notebook cells to read only
    lab.population_summary and lab.visits_by_type from my default lakehouse.
    Do not depend on Python variables from earlier labs. Verify exactly one
    population row, nonnegative counts, people_with_visits not exceeding
    total_people or recorded_visits, and visits_per_person using all people.
    Check the denominator text and nonempty analysis_run_id and generated_at_utc.
    Verify matching refresh metadata, positive type counts, one row per raw
    visit_source_value, and type counts summing to recorded_visits. Keep null
    and empty source values separate. Empty visits are valid; empty population
    has a null ratio. Stop failed checks with Python assertions. Define p as
    the checked population row and type_rows as the checked type rows, sorted
    by count descending. Check the 100-group limit before collecting type rows.
    Do not join the summary grains, read patient tables, or write data.

Review, insert, and run the suggested cells, or run this complete fallback:

```python
from math import isclose

population_rows = spark.sql("""
    SELECT total_people, recorded_visits, people_with_visits, visits_per_person,
           denominator_basis, analysis_run_id, generated_at_utc
    FROM lab.population_summary
    LIMIT 2
""").collect()
assert len(population_rows) == 1, "Expected exactly one population summary row"
p = population_rows[0]
assert p.analysis_run_id and p.generated_at_utc is not None
assert p.denominator_basis == "all rows in cdm.person, including people without visits"
assert all(
    value is not None and value >= 0
    for value in [
        p.total_people,
        p.recorded_visits,
        p.people_with_visits,
    ]
)
assert p.people_with_visits <= min(p.total_people, p.recorded_visits)
assert (p.recorded_visits == 0) == (p.people_with_visits == 0)
if p.total_people:
    assert p.visits_per_person is not None
    assert isclose(p.visits_per_person, p.recorded_visits / p.total_people)
else:
    assert p.recorded_visits == 0 and p.visits_per_person is None

type_checks = spark.sql("""
    SELECT
        COUNT(*) AS type_count,
        COALESCE(SUM(recorded_visits), 0) AS grouped_visits,
        COALESCE(SUM(CASE WHEN recorded_visits IS NULL OR recorded_visits <= 0
                         THEN 1 ELSE 0 END), 0) AS invalid_counts,
        COALESCE(SUM(CASE
            WHEN NOT (analysis_run_id <=> (SELECT analysis_run_id FROM lab.population_summary))
              OR NOT (generated_at_utc <=> (SELECT generated_at_utc FROM lab.population_summary))
            THEN 1 ELSE 0 END), 0) AS invalid_metadata,
        (SELECT COUNT(*) FROM (
            SELECT visit_source_value
            FROM lab.visits_by_type
            GROUP BY visit_source_value
        ) AS raw_types) AS distinct_type_count
    FROM lab.visits_by_type
""").first()
assert type_checks.invalid_metadata == 0, "Mixed or missing refresh metadata"
assert type_checks.invalid_counts == 0, "Missing or nonpositive visit-type count"
assert type_checks.type_count == type_checks.distinct_type_count, "Duplicate raw visit type"
assert type_checks.grouped_visits == p.recorded_visits, "Visit counts do not reconcile"
assert type_checks.type_count <= 100, "Too many categories: ask your coach before collecting"
type_rows = spark.sql("""
    SELECT visit_source_value, recorded_visits
    FROM lab.visits_by_type
    ORDER BY recorded_visits DESC, visit_source_value ASC NULLS LAST
    LIMIT 100
""").collect()
print(p.asDict())
print("Saved refresh verified:", p.analysis_run_id, p.generated_at_utc, "UTC")
```

Only bounded summary rows reach the notebook driver; type rows are collected
only after the checks pass. Compare every printed population value, the run ID,
UTC timestamp, and the raw type counts with your Lab 2 Markdown notes.
If anything differs, stop and ask your coach before drawing charts.
If the type table is empty, there are no type-row run IDs to compare: accept it
only when the population summary records zero visits. Do not fabricate an
unknown category with zero visits.

---

## Part B: Make two readable charts (10 minutes)

!!! copilot "Notebook Copilot: visualize checked aggregates"
    Use only p and type_rows verified in Part A to draw Python matplotlib charts: total
    people versus distinct people with recorded visits, and recorded visits
    by raw visit_source_value. Collect only bounded aggregates, never patient
    rows. Do not reread patient tables or depend on variables from earlier labs.
    Include clear titles, axis units, separate labels for null and empty source
    values, source and run
    labels. If there are no visits, show a no-recorded-visits message instead
    of invented bars. Do not turn a null ratio into a zero rate. Use recorded
    source values as labels, not inferred clinical categories.

Review and run the suggestion or use this fallback **after Part A**:

```python
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
if p.total_people:
    axes[0].bar(
        ["All exported people", "People with recorded visits"],
        [p.total_people, p.people_with_visits],
        color=["#245B91", "#26734D"],
    )
else:
    axes[0].text(
        0.5, 0.5, "Empty population\nVisits per person is undefined",
        ha="center", va="center", transform=axes[0].transAxes,
    )
axes[0].set_title("Population and distinct people with visits")
axes[0].set_ylabel("People (count)")
axes[0].set_ylim(bottom=0)
axes[0].yaxis.set_major_locator(MaxNLocator(integer=True))

if type_rows:
    labels = [
        "Unknown (null)" if row.visit_source_value is None
        else "Empty string (recorded)" if row.visit_source_value == ""
        else f"Raw: {row.visit_source_value}"
        for row in type_rows
    ]
    axes[1].bar(
        range(len(type_rows)),
        [row.recorded_visits for row in type_rows],
        color="#245B91",
    )
    axes[1].set_xticks(range(len(labels)))
    axes[1].set_xticklabels(labels, rotation=45, ha="right")
else:
    axes[1].text(
        0.5, 0.5, "No recorded visits in this refresh",
        ha="center", va="center", transform=axes[1].transAxes,
    )
axes[1].set_title("Recorded visits by source visit type")
axes[1].set_xlabel("Raw visit_source_value; null remains unknown")
axes[1].set_ylabel("Recorded visits (count)")
axes[1].set_ylim(bottom=0)
axes[1].yaxis.set_major_locator(MaxNLocator(integer=True))
ratio_text = (
    "undefined (empty population)" if p.visits_per_person is None
    else f"{p.visits_per_person:.4f} recorded visits per person"
)
fig.suptitle("Synthetic OMOP recorded activity — not clinical outcomes")
fig.text(
    0.01, 0.01,
    f"Visits / ALL exported people: {ratio_text}\n"
    f"Source: HDAA-DataEngineering / OMOPLakehouse | analysis run: {p.analysis_run_id}",
    fontsize=9,
)
fig.tight_layout(rect=(0, 0.13, 1, 0.92))
plt.show()
print("Recorded visits:", p.recorded_visits, "| denominator:", p.total_people)
```

Zero visits with a nonempty population is a valid zero **recorded visits per
person**; it is not evidence that no care occurred. With no population, do not
interpret a blank or zero-height chart as a meaningful zero rate.
The two population bars overlap: people with visits are a subset, not an
additional population to add. For unusually crowded labels, ask your coach
before changing the bounded chart; do not silently drop categories.

---

## Part C: Explain the finding and its limits (10 minutes)

!!! copilot "Notebook Copilot: explain evidence, not outcomes"
    Using only my approved aggregate totals and schema metadata, draft three
    sentences about synthetic recorded visits. Name the all-people denominator,
    preserve unknown source types, and say what cannot be inferred. Do not
    invent dates, facilities, clinical meaning, or a source publication version.

Supply the checked population totals and a few checked raw type counts from
Part A. Supply only approved aggregates, code, or schemas to Copilot, never patient
rows or business data. Check every number in the suggestion against Part A.
Without Copilot, add a Markdown cell using this manual template, replacing
bracketed fields with the saved evidence:

> The checked synthetic OMOP summaries, with source version
> **[source version, or not supplied]**, contain **[total_people]** people,
> **[recorded_visits]** recorded
> visits, and **[people_with_visits]** distinct people with recorded visits.
> Visits per person is **[ratio, or undefined for an empty population]**,
> using all **[total_people]** people, including those without recorded visits.
> Visit types use the raw source values, with **[null-group count or no null
> group]**; these records do not establish complete care, causation, clinical
> outcomes, an annual rate, or readmissions.

For an empty type table, write “no recorded visits; no visit-type comparison is
available” rather than ranking absent categories. If types exist, compare two
actual labels and their counts; with only one label, say comparison is limited.
Record the analysis run ID and UTC generation time beside the source version.
Check each sentence against Part A and the Lab 2 notes. Delete any claim about
events, dates, or outcomes that these summaries do not contain.

---

## Part D: Check, save, and reopen (5 minutes)

1. Confirm chart type counts sum to recorded visits, including the null group.
2. Confirm people with visits never exceeds all people; the ratio uses all people.
3. Verify units, readable labels, and the source/version and run notes.
   Save a Markdown cell headed **Lab 3 — Checked findings** with the totals,
   ratio, raw type counts, refresh metadata, and your checked explanation.
4. Save and reopen the same notebook. Keep the saved numeric results for Lab 4.
   To regenerate charts after a session restart, run Parts A and B in order.

## Expected result and safe recovery

Two notebook charts or explicit empty-data messages, plus a checked narrative.

- **Missing tables:** Return to Lab 2; do not substitute transient DataFrames.
- **Mixed run IDs, missing metadata, or wrong totals:** Stop and rerun the full
  Lab 2 refresh with your coach. Do not join or manually patch the summaries.
- **Copilot unavailable:** Run the fallback cells and write the template manually.
- **Capacity, AI, or access blocked:** Ask your coach; do not broaden permissions,
  enable trials, or expose row-bearing errors to assistants.

## Learning resources

- [Notebook visualization](https://learn.microsoft.com/en-us/fabric/data-engineering/notebook-visualization)
- [Copilot in notebooks](https://learn.microsoft.com/en-us/fabric/get-started/copilot-notebooks-overview)
- [Matplotlib bar charts](https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.bar.html)
- Ask your coach if saved evidence no longer matches your source notes.

**Previous:** [04 Lab 2: Prepare analytical tables with Dataflow Gen2](04_lab2_omop_analytical_tables.md)

**Next:** [06 Lab 4: Build and Check a Lakehouse Data Agent](06_lab4_omop_data_agent.md)
