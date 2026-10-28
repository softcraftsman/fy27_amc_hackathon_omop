# Lab 2: Build a Semantic Model Copilot Can Understand

**Goal:** Build a small semantic model and prepare it so Copilot and Data
Agents give accurate, well-explained answers.

**Time:** 30–35 minutes.

**You build:** A model named `OMOP Teaching Model` in your workspace. Labs 3
and 4 use it.

**You need:** The numbers you recorded in [Lab 1](03_lab1_omop_notebook.md).

## Why this matters

AI tools answer from the names, descriptions and relationships in your model.
Cryptic names and missing descriptions produce confident but wrong answers.
Preparing the model is the most effective way to improve AI results.

!!! tip "Microsoft Learn: semantic models"
    - [Create a semantic model from a lakehouse](https://learn.microsoft.com/en-us/fabric/data-warehouse/semantic-models)
    - [Direct Lake overview](https://learn.microsoft.com/en-us/fabric/fundamentals/direct-lake-overview)

## Part A: Create the model (7 minutes)

1. In your workspace, create a new semantic model from the lab lakehouse
   `AMC_OMOP_Lab_Reference`. If the option is missing, ask your facilitator.
2. Select the four tables in the `lab` schema: `dim_person`,
   `dim_classification`, `fact_fit_assessment` and `candidate_readiness`.
3. Name the model `OMOP Teaching Model`.

## Part B: Relationships (5 minutes)

Open the model view and make these **many-to-one, single-direction**
relationships. The dimension is on the "one" side.

| From (fact) | To (dimension) |
|---|---|
| `fact_fit_assessment[person_id]` | `dim_person[person_id]` |
| `fact_fit_assessment[classification]` | `dim_classification[classification]` |

Leave `candidate_readiness` unconnected. It describes a different dataset.

!!! tip "Microsoft Learn: relationships"
    - [Create and manage relationships](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-create-and-manage-relationships)

## Part C: Add measures with Copilot (10 minutes)

Ask Copilot:

> Add a DAX measure named FIT Assessment Count to fact_fit_assessment that
> counts its rows.

Then add the remaining measures yourself. Select `fact_fit_assessment`, choose
**New measure** and paste each one.

```dax
FIT Assessment Count = COUNTROWS('fact_fit_assessment')
```

```dax
FIT Assessable =
CALCULATE(
    [FIT Assessment Count],
    'fact_fit_assessment'[classification] IN { "up_to_date", "potential_gap" },
    REMOVEFILTERS('dim_classification'),
    REMOVEFILTERS('fact_fit_assessment'[classification])
)
```

```dax
FIT Potential Gaps =
CALCULATE(
    [FIT Assessment Count],
    'fact_fit_assessment'[classification] = "potential_gap",
    REMOVEFILTERS('dim_classification'),
    REMOVEFILTERS('fact_fit_assessment'[classification])
)
```

```dax
FIT Gap Proportion = DIVIDE([FIT Potential Gaps], [FIT Assessable])
```

Ask Copilot to explain `FIT Gap Proportion`:

> Why does FIT Gap Proportion divide by FIT Assessable instead of all
> assessments?

!!! note "Why DIVIDE"
    With no assessable people, `DIVIDE` returns blank instead of an error or a
    misleading 0%. Unknown is not the same as zero.

Set `FIT Gap Proportion` to a percentage with one decimal place.

!!! tip "Microsoft Learn: measures and DAX"
    - [Create measures](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-measures)
    - [Tutorial: create your own measures](https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-tutorial-create-measures)
    - [CALCULATE](https://learn.microsoft.com/en-us/dax/calculate-function-dax), [REMOVEFILTERS](https://learn.microsoft.com/en-us/dax/removefilters-function-dax) and [DIVIDE](https://learn.microsoft.com/en-us/dax/divide-function-dax)

## Part D: Check against Lab 1 (5 minutes)

Create a quick table or card visual, or use the DAX query view. With no
filters you must see **10 assessments, 5 assessable, 2 potential gaps and 40.0%**.
If not, check the relationships before you continue.

## Part E: Describe and tidy (5 minutes)

1. Hide the `person_id` key columns from report authors.
2. Add a description to the fact table and to each measure. Say what it means,
   what one row is, and the unit. Ask Copilot for a first draft, then correct it.
3. In the fact table description, say: *fictional teaching data, not real screening results*.
4. For `candidate_readiness`, say: *overlapping candidates; counts cannot be added into a patient total*.

## Part F: Prepare the model for AI (optional, 3 minutes)

Open **Prep data for AI** if you can see it. Choose only the tables and
measures people should ask about. Add this instruction:

> The data is fictional or synthetic. Always show gap share with its
> numerator and denominator. Unknown means insufficient evidence, not negative.
> Never present a value as an official rating.

If the option is missing, write "unavailable" in your notes and move on.

## Part G: Test it (optional)

Ask Copilot, "What is the potential gap share?" The answer should be 40%,
based on 2 of 5. If it is vague, improve a description and ask again.

!!! tip "Microsoft Learn: preparing data for AI"
    - [Prepare your data for AI (Prep data for AI)](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-prepare-data-ai)

## Expected result

A saved model with two relationships, four measures, numbers that match
Lab 1, and clear descriptions.

## If you get stuck

- **Numbers do not match:** Check the relationships and look for a filter.
- **Cannot create a model:** Ask your facilitator.
- **Still stuck:** Use the checkpoint model from your facilitator.

**Previous:** [03 Lab 1: Notebook](03_lab1_omop_notebook.md)  
**Next:** [05 Lab 3: Report](05_lab3_omop_report.md)  
**Reference anytime:** [11 OMOP data reference](11_omop_data_reference.md)
