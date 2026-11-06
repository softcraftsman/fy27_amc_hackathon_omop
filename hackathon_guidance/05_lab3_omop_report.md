# Lab 3: Build a Report with Copilot

[Learning resources and help](#learning-resources)

**Goal:** Make the people-and-visits answer visible and learn how filters
change it.

**Time:** 30–40 minutes.

**You build:** `OMOP Learning Report`, one clear report page.

**You need:** Your checked `OMOP Learning Model` from
[Lab 2](04_lab2_omop_semantic_model.md).

## Why this matters

A report turns checked measures into an answer someone can explore. You need
this skill to choose useful visuals, make filters understandable, and explain
what a number means without asking every reader to inspect notebook code.

## Part A: Ask Copilot for a page (10 minutes)

1. Create a report from your `OMOP Learning Model` in your assigned workspace.
2. Open **Copilot** and ask:

    !!! copilot "Report Copilot: draft the page"
        Create a report page called Recorded visits overview. Use cards for
        Total People, Recorded Visits, People with Visits and Visits per Person.
        Add a bar chart of Recorded Visits by visit_occurrence.visit_source_value
        and a slicer for person.year_of_birth. Use the existing measures.
        Label the page as synthetic Synthea-derived OMOP data.

3. Review the result. If Copilot is unavailable or misses a visual, add four
   **Cards**, a **bar chart**, and a **slicer** manually with the fields above.
   Do not accept newly invented measures in place of the checked ones.

## Part B: Check the answer (10 minutes)

1. Clear all filters. Compare the cards with Lab 1 and Lab 2.
2. Confirm the visit-type bars, including a blank/unknown category when present,
   sum to **Recorded Visits**.
3. Add a text box:

    > Synthetic recorded activity, not real patient outcomes.
    > Visits per Person = recorded visits / all people in the current
    > person filter context. This is not an annual or readmission rate.
    > Missing evidence does not prove that no care occurred.

!!! info "The report uses your checked model"
    The report makes your model's definitions visible; it does not create new evidence.

## Part C: Try a filter (10 minutes)

1. Select a year of birth present in the slicer.
2. Confirm the people and visit measures respond to that **person filter**.
   Visits per Person still divides the filtered visits by the filtered people.
3. Ask Report Copilot to explain the change using the prompt below.
4. Clear the slicer and confirm the original totals return.

If you select a visit-type bar, it filters visits but does not filter the
person table back through the single-direction relationship. **Total People**
may therefore stay unchanged. Explain the context rather than changing the
relationship to force every card to move.

!!! copilot "Report Copilot: explain the filter"
    Explain how the selected year of birth changes the people and visit measures.
    State the Visits per Person denominator. Do not infer eligibility or clinical risk.

Compare the explanation with the cards. If Copilot is unavailable, write the
filtered visits / filtered people calculation in a text box yourself.

!!! caution "A filter is not clinical evidence"
    Year of birth alone does not establish eligibility or risk. Keep the report
    labeled synthetic and do not infer complete care from recorded visits.

## Part D: Make it readable and save (5 minutes)

Use a light canvas, dark labels, distinct card backgrounds, and a colorful
high-contrast chart. Give visuals clear titles and the chart useful alt text.
Keep missing values visible. Save as `OMOP Learning Report`, close, and reopen it.

## Expected result and recovery

A saved one-page report with checked cards, a visit-type chart, a working
person slicer, and a visible explanation of the source and denominator.

- **Copilot unavailable:** Build the visuals manually using Part A.
- **Wrong totals:** Clear filters and return to the model checks.
- **Cannot connect:** Check the model and source access with the coach.
- **Checkpoint needed:** Request a recovery report over the same people/visits model.

## Learning resources

- [Create a report with Copilot](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-create-report-service)
- [Slicers](https://learn.microsoft.com/en-us/power-bi/visuals/power-bi-visualization-slicers)
- [Accessible reports](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-accessibility-creating-reports)
- If totals differ, clear filters and compare with your Lab 2 checks before asking your coach.

**Previous:** [04 Lab 2: Semantic model](04_lab2_omop_semantic_model.md)  
**Next:** [06 Lab 4: Data Agent](06_lab4_omop_data_agent.md)
