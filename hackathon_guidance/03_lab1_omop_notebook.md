# Lab 1: Explore the OMOP Lab Data with Copilot in a Notebook

**Goal:** Learn what is in the four lab tables by asking Copilot questions,
then check its answers yourself.

**Time:** 30–35 minutes.

**You build:** A notebook that profiles the lab data. Labs 2–4 reuse the
numbers you record here.

**You need:** A blank notebook in your own workspace and read access to the
facilitator's lab lakehouse (see the [environment check](02_environment_check.md)).

!!! note "About the screens"
    Fabric changes often. If a button has a different name, ask Copilot or
    your facilitator.

## Two datasets, never mixed

| Dataset | What it is |
|---|---|
| **Fictional FIT exercise** | Ten invented people. It gives an exact answer you can check. |
| **Synthetic OMOP readiness** | An overview of which health conditions the synthetic Synthea data can support. It is not real patient data. |

You will see both. They are never joined together.

!!! tip "Microsoft Learn: notebooks and Copilot"
    - [Author and run Fabric notebooks](https://learn.microsoft.com/en-us/fabric/data-engineering/how-to-use-notebook)
    - [Overview of Copilot in Fabric notebooks](https://learn.microsoft.com/en-us/fabric/get-started/copilot-notebooks-overview)
    - [Copilot in Fabric: overview and data-use considerations](https://learn.microsoft.com/en-us/fabric/fundamentals/copilot-fabric-overview)

## Part A: Attach the data (5 minutes)

1. Open a new notebook in your workspace and name it `Lab 1 - Explore OMOP`.
2. In the Explorer pane, choose **Add data items** and add the existing lab
   lakehouse `AMC_OMOP_Lab_Reference` from the facilitator's workspace.
3. Expand it. Open the `lab` schema and note the four tables:
   `dim_person`, `dim_classification`, `fact_fit_assessment`, and
   `candidate_readiness`.

!!! note "Why attach instead of copy"
    The facilitator has already prepared and checked these tables. You learn
    the data first. Building data pipelines comes later in the hackathon.

!!! tip "Microsoft Learn: lakehouses and schemas"
    - [What is a lakehouse?](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-overview)
    - [Lakehouse schemas](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-schemas)
    - [OneLake shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/onelake-shortcuts), for reading data that lives in another workspace

## Part B: Ask Copilot what is there (8 minutes)

1. Open the **Copilot** pane from the notebook ribbon.
2. Ask:

    > List the tables in the lab schema with their row counts.

3. Insert the code into a cell and run it. If you have no Copilot, run this:

    ```python
    for t in ["dim_person", "dim_classification", "fact_fit_assessment", "candidate_readiness"]:
        print(t, spark.table(f"lab.{t}").count())
    ```

4. Compare with what you saw in the Explorer. You should see **10, 4, 10 and 26** rows.

!!! note "Why verify"
    Copilot writes plausible code. Read it, run it, and compare the result
    with something you already know.

## Part C: Understand the fictional FIT exercise (10 minutes)

`fact_fit_assessment` has **one row per fictional person**. Each row has a
`classification`. Ask Copilot:

> Show the columns of lab.fact_fit_assessment and explain what each one
> likely means.

Then ask:

> Count the rows in lab.fact_fit_assessment for each classification.

Compare the result with this snippet:

```python
display(spark.table("lab.fact_fit_assessment").groupBy("classification").count())
```

You should see **up_to_date 3, potential_gap 2, unknown 3, not_eligible 2**.

Now work out the headline number with your partner:

- Only `up_to_date` and `potential_gap` people can be judged. That is **5** people.
- Two of them are potential gaps: **2 ÷ 5 = 40%**.

!!! note "Why not 2 ÷ 10"
    *Unknown* means there is not enough evidence. It does not mean negative.
    *Not eligible* people are outside the question. Neither belongs in the
    denominator. A good analyst states the denominator every time.

Add a Markdown cell and write one sentence explaining the 40% in your own words.

## Part D: Look at the readiness overview (7 minutes)

`candidate_readiness` has **one row per condition we could study**, not one
per patient. Ask Copilot:

> Show the track, candidate, readiness and person_count columns of
> lab.candidate_readiness, sorted by track and candidate.

Run it, then ask:

> How many candidates are in each readiness value?

Check that there are **26 rows** in total.

!!! warning "Do not add these counts up"
    Many people appear under more than one condition. Adding the
    `person_count` values does **not** give the number of patients.

## Part E: Try Data Wrangler (optional, 3 minutes)

Load `lab.candidate_readiness` into a DataFrame, open **Data Wrangler** on the
**Data** tab, and find columns that contain missing values. The eligibility
columns are empty on purpose: *not assessed* is not the same as zero.

!!! tip "Microsoft Learn: Data Wrangler"
    - [Data Wrangler in Microsoft Fabric](https://learn.microsoft.com/en-us/fabric/data-science/data-wrangler)

## Record your numbers

In a Markdown cell, copy and fill in this table. Lab 2 checks your model against it.

| Item | Your value |
|---|---|
| Rows in `dim_person` |  |
| Fictional assessments / assessable / potential gaps |  |
| Gap share of assessable (as a percent) |  |
| Rows in `candidate_readiness` |  |

## Expected result

You can explain the four tables, you can explain why the answer is 40%
rather than 20%, and you have a notebook with working queries.

## If you get stuck

- **Table not found:** Check that the lab lakehouse is attached and use the
  `lab.` prefix, for example `lab.dim_person`.
- **Copilot code fails:** Paste the error message back into Copilot and ask it
  to fix the code.
- **No access:** Ask your facilitator. Do not create replacement data.
- **Still stuck:** Open the checkpoint notebook from your facilitator.

**Previous:** [02 Environment check](02_environment_check.md)  
**Next:** [04 Lab 2: Semantic model](04_lab2_omop_semantic_model.md)  
**Reference anytime:** [11 OMOP data reference](11_omop_data_reference.md) ·
[12 CMS reference](12_cms_reference.md) · [Workshop introduction](01_intro.md)
