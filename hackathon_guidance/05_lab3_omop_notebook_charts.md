# Lab 3: Visualize and Explain Your Findings

[Learning resources and help](#learning-resources)

**Goal:** Read your saved Delta summaries, draw clear notebook charts, and
explain what the evidence does and does not establish.

**Time:** 30–40 minutes.

**You build:** Checked charts and a narrative in the same `OMOP Learning Notebook`.
Use the notebook to communicate your findings visually and establish evidence
you can use to check AI-generated answers in Lab 4.

**You need:** `lab.population_summary` and `lab.visits_by_type` saved in your
schema-enabled `OMOP_Learning_Lakehouse` in your capacity-backed **assigned workspace**
from [Lab 2](04_lab2_omop_analytical_tables.md). Keep your saved numeric checks and
coach-supplied source publication/version notes. Eligible paid F2+ capacity,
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
session: it reads Delta tables, not Lab 2's transient DataFrames.

!!! copilot "Notebook Copilot: check chart inputs"
    Read lab.population_summary and lab.visits_by_type from my default lakehouse.
    Verify one population row, matching analysis_run_id and generated_at_utc
    across both grains, and visit-type counts summing to recorded_visits.
    Keep null visit types. Empty visits are valid; empty population has a null
    ratio. Do not join the tables, read patient rows, or write data.

Review, insert, and run the suggested cells, or run this complete fallback:

```python
from math import isclose
from pyspark.sql import functions as F

population = spark.table("lab.population_summary")
types = spark.table("lab.visits_by_type")
assert population.count() == 1, "Expected exactly one population summary row"
p = population.first()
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

assert types.filter(
    F.col("analysis_run_id").isNull()
    | (F.col("analysis_run_id") != p.analysis_run_id)
    | F.col("generated_at_utc").isNull()
    | (F.col("generated_at_utc") != p.generated_at_utc)
).count() == 0, "Mixed or missing refresh metadata"
assert types.filter(
    F.col("recorded_visits").isNull() | (F.col("recorded_visits") <= 0)
).count() == 0
assert types.groupBy("visit_source_value").count().filter("count > 1").count() == 0
assert (types.agg(F.sum("recorded_visits")).first()[0] or 0) == p.recorded_visits
type_count = types.count()
assert type_count <= 100, "Too many categories: ask your coach before collecting"
type_rows = types.orderBy(
    F.col("recorded_visits").desc(),
    F.col("visit_source_value").asc_nulls_last(),
).limit(100).collect()
print(p.asDict())
print("Saved refresh verified:", p.analysis_run_id, p.generated_at_utc, "UTC")
```

Only one summary row and at most 100 aggregate type rows reach the notebook
driver. Compare the printed results and run ID with your Lab 2 Markdown notes.
If the type table is empty, there are no type-row run IDs to compare: accept it
only when the population summary records zero visits. Do not fabricate an
unknown category with zero visits.

---

## Part B: Make two readable charts (10 minutes)

!!! copilot "Notebook Copilot: visualize checked aggregates"
    Use only the verified saved summaries to draw matplotlib charts: total
    people versus distinct people with recorded visits, and recorded visits
    by raw visit_source_value. Collect only bounded aggregates, never patient
    rows. Include clear titles, axis units, unknown handling, source and run
    labels. If there are no visits, show a no-recorded-visits message instead
    of invented bars. Do not turn a null ratio into a zero rate.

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

Supply only approved aggregates, code, or schemas to Copilot, never patient
rows or business data. Check every number in the suggestion against Part A.
Without Copilot, add a Markdown cell using this manual template, replacing
bracketed fields with the saved evidence:

> In the coach-supplied publication **[source version]**, the synthetic OMOP
> summaries contain **[total_people]** people, **[recorded_visits]** recorded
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

---

## Part D: Check, save, and reopen (5 minutes)

1. Confirm chart type counts sum to recorded visits, including the null group.
2. Confirm people with visits never exceeds all people; the ratio uses all people.
3. Verify units, readable labels, and the source/version and run notes.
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

**Previous:** [04 Lab 2: Prepare Trustworthy Analytical Tables](04_lab2_omop_analytical_tables.md)

**Next:** [06 Lab 4: Build and Check a Lakehouse Data Agent](06_lab4_omop_data_agent.md)
