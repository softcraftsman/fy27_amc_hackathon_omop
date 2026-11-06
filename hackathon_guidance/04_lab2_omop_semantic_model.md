# Lab 2: Build a Semantic Model Copilot Can Understand

[Learning resources and help](#learning-resources)

**Goal:** Give the people-and-visits question reusable relationships, measures,
and descriptions.

**Time:** 30–40 minutes.

**You build:** `OMOP Learning Model` in your assigned workspace.

**You need:** Your lakehouse shortcuts and checked numbers from
[Lab 1](03_lab1_omop_notebook.md).

## Why this matters

A notebook explores data. A **semantic model** gives reports and agents a
consistent definition of the answer. You need this skill when several visuals
or users should calculate the same metric the same way, without rebuilding
the logic in every report or prompt.

## Part A: Create the model (7 minutes)

1. Open **your** `OMOP Learning Lakehouse` or its SQL analytics endpoint and
   choose **New semantic model**. If the route differs, ask the coach.
2. Select only `cdm.person` and `cdm.visit_occurrence`.
3. Name it `OMOP Learning Model` and save it in your assigned workspace.

Use the model's actual table names in the DAX below; the examples assume
`person` and `visit_occurrence`. Do not add the condition/readiness tables yet.
If the shortcut tables are missing or inaccessible, ask the coach to check
SQL synchronization and the model's source identity/access. Do not copy shared
data or broaden permissions to work around a failure.

## Part B: Connect people and visits (5 minutes)

Ask Copilot, where available:

!!! copilot "Model Copilot, where available: explain the relationship"
    Explain the relationship between person and visit_occurrence on person_id.
    Which side is unique, and which direction should filters flow?

In **model view**, create or verify:

| From | To | Settings |
|---|---|---|
| `person[person_id]` | `visit_occurrence[person_id]` | One-to-many; active; single direction from person to visits |

!!! caution "Check the relationship, not just the total"
    Lab 1 checked the unique keys and matching people. Do not accept an unexpected
    many-to-many relationship or enable bidirectional filtering to make totals fit.

## Part C: Add four measures (10 minutes)

Ask Copilot:

!!! copilot "Model Copilot, where available: draft the measures"
    Write DAX measures for Total People, Recorded Visits, People with Visits,
    and Visits per Person using person and visit_occurrence. The last measure
    divides recorded visits by ALL people in the current person filter context,
    including people with no recorded visits. Return blank for a zero denominator.

Review the suggestions. Use **New measure** to add each measure; the fallback is:

```dax
Total People = COUNTROWS('person')
```

```dax
Recorded Visits = COALESCE(COUNTROWS('visit_occurrence'), 0)
```

```dax
People with Visits = COALESCE(DISTINCTCOUNT('visit_occurrence'[person_id]), 0)
```

```dax
Visits per Person = DIVIDE([Recorded Visits], [Total People])
```

!!! info "Choose the right unit"
    Format the first three as whole numbers and the last with two decimal places,
    **not as a percentage**. It is a count per person, not a share of people.
    Zero recorded visits describes the available rows, not proof that no care occurred.

## Part D: Reconcile and describe (10 minutes)

1. Use a temporary report/card or DAX query view to check all four measures
   with **no filters**. They must match Lab 1; compare the average before rounding.
2. Hide key/source-identifier columns from report authors; keep the relationship.
3. Use the prompt below for short descriptions, or use the supplied wording.
   Review and save the descriptions in the model's properties.

!!! copilot "Model Copilot, where available: describe the model"
    Draft short descriptions for person, visit_occurrence and the four measures.
    State the grain, source, denominator and units. Do not infer clinical outcomes.

Use this meaning in the descriptions:

> Synthetic Synthea-derived OMOP data. Person has one row per exported person;
> visit_occurrence has one row per recorded encounter. Visits per Person uses
> all people in the current person filter context. It is not an annual rate,
> readmission rate, clinical outcome, or evidence of complete history.

`visit_source_value` identifies the recorded source visit type, not a validated
clinical classification. Missing values remain unknown.

## Prepare for AI (optional, 3 minutes)

If **Prep data for AI** is available, select these two tables and four measures.
Add instructions to use the named measures, explain the denominator, and avoid
clinical conclusions. If the feature is unavailable, keep the descriptions and
continue; they also support the Data Agent exercise.

## Expected result and recovery

A saved two-table model with one relationship, four checked measures, and
plain-language descriptions.

- **Numbers differ:** Clear filters, check the source publication and relationship,
  then compare against Lab 1. If the shared source changed, ask the coach before
  rerunning and replacing your recorded checks.
- **Copilot unavailable:** Paste the DAX and descriptions above.
- **Model route blocked:** Ask the coach for an approved recovery model matching
  this people/visits contract, not the fictional FIT reference.

## Learning resources

- [Create a semantic model from a lakehouse](https://learn.microsoft.com/en-us/fabric/data-warehouse/semantic-models)
- [Create relationships](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-create-and-manage-relationships)
- [Create measures](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-measures)
- [Prepare data for AI](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-prepare-data-ai)
- If a model option is missing, use the manual steps or ask your coach.

**Previous:** [03 Lab 1: Notebook](03_lab1_omop_notebook.md)  
**Next:** [05 Lab 3: Report](05_lab3_omop_report.md)
