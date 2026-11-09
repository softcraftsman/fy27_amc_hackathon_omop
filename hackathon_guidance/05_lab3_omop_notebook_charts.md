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
created in [Lab 1](03_lab1_omop_notebook.md). Keep your Lab 2 checked results
and any source publication/version notes.
If no source version was supplied, keep **not supplied** in your notes.
Eligible paid F2+ capacity,
AI settings, and source access remain prerequisites; ask your coach if blocked.

**Our question:** Total people, recorded visits, distinct people with visits,
visits / all people, and visits by raw `visit_source_value`.

## Why this matters

A chart makes an answer easier to understand, but can hide a bad denominator,
missing categories, or inconsistent summaries. You learn to visualize saved,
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
Start a **new notebook Copilot chat** for each prompt. Request code without
automatic editing or execution, then review and insert the suggestion.

!!! copilot "Notebook Copilot: check chart inputs"
    Return one complete Python code block for a fresh Fabric Spark session.
    Do not edit or execute the notebook. Read only these two tables through
    spark.sql in my default lakehouse. These are their COMPLETE schemas:
    lab.population_summary(total_people BIGINT, recorded_visits BIGINT,
    people_with_visits BIGINT, visits_per_person DOUBLE NULL,
    denominator_basis STRING); lab.visits_by_type(visit_source_value STRING
    NULL, recorded_visits BIGINT). Ignore earlier notebook schemas; no run ID,
    timestamp, source version, or other columns exist.
    Read at most two population rows with LIMIT 2 and assert exactly one;
    define p as that PySpark Row, using field access, not dict.get.
    Assert all three counts are nonnull and nonnegative; people_with_visits
    <= min(total_people, recorded_visits); and (recorded_visits == 0) ==
    (people_with_visits == 0). Assert denominator_basis equals exactly
    "all rows in cdm.person, including people without visits".
    When total_people > 0, assert a nonnull ratio and math.isclose(
    visits_per_person, recorded_visits / total_people, rel_tol=1e-9,
    abs_tol=0.0). Otherwise assert recorded_visits == 0 and ratio is None.
    Before collecting type rows, use Spark SQL aggregate diagnostics:
    COUNT(*) as type_count; COALESCE(SUM(recorded_visits), 0) as grouped_visits;
    count invalid rows with CASE WHEN recorded_visits IS NULL OR
    recorded_visits <= 0 THEN 1 ELSE 0 END, coalescing that sum to zero.
    Count distinct raw groups with COUNT(*) over a GROUP BY
    visit_source_value subquery, NOT COUNT(DISTINCT visit_source_value),
    which excludes null. Do not rely on MIN to detect missing counts.
    Assert zero invalid rows, type_count equals the raw-group count,
    grouped_visits equals p.recorded_visits, and type_count <= 100.
    Only then collect visit_source_value, recorded_visits ordered by
    recorded_visits DESC, visit_source_value ASC NULLS LAST, LIMIT 100,
    into type_rows (a list of PySpark Rows). Print p.asDict() and raw pairs.
    Valid cases include zero visits with an empty type table, an empty
    population with a null ratio, and separate null and empty-string groups.
    Stop invalid cases with assertions; never silently drop failing rows.
    No joins between summaries, patient-table reads, writes, or earlier variables.

Review, insert, and run the suggested cells, or run this complete fallback:

```python
from math import isclose

population_rows = spark.sql("""
    SELECT total_people, recorded_visits, people_with_visits, visits_per_person,
           denominator_basis
    FROM lab.population_summary
    LIMIT 2
""").collect()
assert len(population_rows) == 1, "Expected exactly one population summary row"
p = population_rows[0]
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
        (SELECT COUNT(*) FROM (
            SELECT visit_source_value
            FROM lab.visits_by_type
            GROUP BY visit_source_value
        ) AS raw_types) AS distinct_type_count
    FROM lab.visits_by_type
""").first()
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
print("Raw visit-type counts:", [
    (row.visit_source_value, row.recorded_visits) for row in type_rows
])
```

Only bounded summary rows reach the notebook driver; type rows are collected
only after the checks pass. Compare every printed population value and raw type
count with your Lab 2 Markdown notes.
If anything differs, stop and ask your coach before drawing charts.
If the source changes or the dataflow runs again after Lab 2's checks, repeat
those checks and update your notes before continuing.
If the type table is empty, accept it only when the population summary records
zero visits. Do not fabricate an unknown category with zero visits.

---

## Part B: Make two readable charts (10 minutes)

!!! copilot "Notebook Copilot: visualize checked aggregates"
    Return one Python matplotlib code block; do not edit or execute the notebook.
    Use only p, the checked PySpark Row from Part A with total_people,
    recorded_visits, people_with_visits, visits_per_person, denominator_basis,
    and type_rows, a checked list of PySpark Rows with visit_source_value and
    recorded_visits. Use row.field access, not dict.get. No new reads or collect.
    These inputs already passed validation; do not replace missing counts
    with zero or invent defaults.
    Create fig and axes with two subplots: all exported people versus distinct
    people with visits, and recorded visits by raw visit_source_value.
    Keep the population bars when people exist even if visits are zero.
    For zero population, show "Empty population; visits per person undefined".
    For an empty type_rows, show "No recorded visits", not invented bars.
    Use numeric bar positions. Label None "Unknown (null)", empty string
    "Empty string (recorded)", and every other value "Raw: " + the raw value
    so literal values cannot impersonate the null or empty labels.
    Include titles, count units, zero-based axes and integer count ticks.
    Display a null ratio as undefined, not zero; otherwise label it recorded
    visits per ALL exported people. These are not percentages or annual rates.
    Put source and ratio on separate lines in a figure footer, NOT below the type-chart axis
    where it would overlap rotated tick labels. Reserve separate space for
    the footer and title with fig.tight_layout(rect=(0, 0.18, 1, 0.90)).
    Source: HDAA-DataEngineering / OMOPLakehouse, synthetic recorded activity,
    not clinical outcomes. Rotate type labels 45 degrees; never omit categories.
    Finish with plt.show().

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
    "Source: HDAA-DataEngineering / OMOPLakehouse",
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
    Do not edit or execute the notebook. Using only my supplied approved
    aggregate totals and schema metadata, draft exactly three
    sentences about synthetic recorded visits. Name the all-people denominator,
    preserve unknown source types, and say what cannot be inferred. Do not
    invent dates, facilities, clinical meaning, or a source publication version.
    If I supply only selected type counts, do not claim other or unknown types
    are absent. Distinguish a missing value from zero and an undefined ratio.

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
Check each sentence against Part A and the Lab 2 notes. Delete any claim about
events, dates, or outcomes that these summaries do not contain.

---

## Part D: Check, save, and reopen (5 minutes)

1. Confirm chart type counts sum to recorded visits, including the null group.
2. Confirm people with visits never exceeds all people; the ratio uses all people.
3. Verify units, readable labels, and the source/version notes.
   Save a Markdown cell headed **Lab 3 — Checked findings** with the totals,
   ratio, raw type counts, and your checked explanation.
4. Save and reopen the same notebook. Keep the saved numeric results for Lab 4.
   To regenerate charts after a session restart, run Parts A and B in order.

## Expected result and safe recovery

Two notebook charts or explicit empty-data messages, plus a checked narrative.

- **Missing tables:** Return to Lab 2; do not substitute transient DataFrames.
- **Wrong totals or type counts:** Stop and rerun the full Lab 2 refresh and
  checks with your coach. Do not join or manually patch the summaries.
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
