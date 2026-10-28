# Lab 3: Build a Report with Copilot

**Goal:** Turn your model into a two-page report that states its denominator
and keeps the two datasets apart.

**Time:** 30–35 minutes.

**You build:** A report named `OMOP Teaching Report`.

**You need:** The `OMOP Teaching Model` from [Lab 2](04_lab2_omop_semantic_model.md).

## Part A: Create the report (5 minutes)

1. In your workspace, create a new report from the `OMOP Teaching Model`.
2. Open the **Copilot** pane and ask:

    > Create a page with four cards for FIT Assessable, FIT Potential Gaps,
    > FIT Assessment Count and FIT Gap Proportion, plus a bar chart of FIT
    > Assessment Count by classification_label.

3. Review what it created. If Copilot cannot draft it, build the cards and chart
   by hand.

!!! tip "Microsoft Learn: reports and Copilot"
    - [Create a report with Copilot](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-create-report-service)
    - [Slicers in Power BI](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-slicers)

## Part B: Check the first page (10 minutes)

1. Rename the page `Fictional FIT exercise`.
2. Check the numbers: cards **10 / 5 / 2 / 40.0%** and bars **3 / 2 / 3 / 2**.
3. Add a text box:

    > Fictional teaching data. Gap share = potential gaps ÷ assessable = 2 ÷ 5 = 40%.
    > Unknown means not enough evidence.

4. Add a slicer on `classification_label` and select *Potential gap*. The bars
   shrink, but the headline stays **40%**.

!!! note "Why the headline stays"
    The measures ignore the classification filter on purpose, so the rate is
    always potential gaps ÷ assessable and never 100%.

## Part C: Add the readiness page (10 minutes)

1. Add a page named `Synthetic readiness`.
2. Ask Copilot:

    > Add a table of track, candidate, readiness and person_count from
    > candidate_readiness with no totals.

3. Set the columns to **Don't summarize** and turn totals off.
4. Add a text box:

    > Synthetic data. Candidates overlap, so counts cannot be added into a
    > patient total.

5. Make sure you can scroll to all **26 rows**.

## Part D: Polish and save (5 minutes)

Give each page a clear title, check that text is readable, and add alt text to
the chart. Save the report, close it and reopen it.

!!! tip "Microsoft Learn: accessible reports"
    - [Create accessible reports](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-accessibility-creating-reports), including alt text and tab order

## Expected result

A saved two-page report whose first page matches Lab 1 and whose second page
shows 26 readiness rows without a total.

## If you get stuck

- **Copilot not available:** Build the visuals by hand with the steps above.
- **Cannot connect to the model:** Confirm it was saved in your workspace.
- **Still stuck:** Ask your facilitator for the checkpoint report.

**Previous:** [04 Lab 2: Semantic model](04_lab2_omop_semantic_model.md)  
**Next:** [06 Lab 4: Data agent](06_lab4_omop_data_agent.md)
