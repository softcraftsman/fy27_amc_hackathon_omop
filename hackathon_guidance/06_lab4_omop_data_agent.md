# Lab 4: Build and Test a Data Agent

[Learning resources and help](#learning-resources)

**Goal:** Ask conversational questions about the same checked people-and-visits
model, then improve one answer.

**Time:** 30–40 minutes.

**You build:** A draft `OMOP Learning Agent`.

**You need:** Your model, report, and notebook checks from Labs 1–3.

## Why this matters

A Data Agent lets someone ask analytical questions in everyday language.
You need this skill to choose its sources, give it useful instructions, and
test whether it answers from the same definitions as your report.
A fluent answer still needs a check.

## Part A: Create the agent (7 minutes)

1. In your assigned workspace, create a **Data agent** named `OMOP Learning Agent`.
2. Add your `OMOP Learning Model` as its source. Scope it to `person`,
   `visit_occurrence`, and the measures you checked.
3. Keep it a **draft**. Do not publish or share it.

## Part B: Give it instructions (6 minutes)

Use in-product Copilot where available to draft instructions. Do not assume the
Data Agent editor has a separate Copilot authoring pane.

!!! copilot "Fabric Copilot, where available: draft instructions"
    Draft short Data Agent instructions for OMOP Learning Model. Use its four
    named measures, explain the all-people denominator and filters, return only
    aggregates, and identify questions the synthetic people/visits data cannot answer.

Review the draft and paste it into the agent's instructions. If Copilot is
unavailable, paste this fallback:

> Use only OMOP Learning Model and its named measures. This is synthetic
> Synthea-derived recorded activity, not clinical advice or real patient outcomes.
> Total People counts exported people; Recorded Visits counts encounters;
> People with Visits counts distinct people with a recorded visit.
> Visits per Person divides visits by all people in the current person filter
> context, including people with no recorded visit. It is not a percentage,
> annual rate or readmission rate. State filters and denominator.
> Missing evidence is unknown, not proof of no care. Use aggregates, not patient
> listings. Do not infer screening eligibility, disease severity or causation.
> If the model cannot answer, explain what evidence is missing.

!!! info "Measures and instructions have different jobs"
    Measures define the calculation; agent instructions explain how to answer.
    Fix wrong arithmetic in the model rather than instructing the agent to invent it.

## Part C: Ask and check (15 minutes)

Start a fresh chat for each question. Use unfiltered totals unless the question
explicitly requests a filter.

| Ask | Check against |
|---|---|
| How many people, recorded visits, and people with visits are there? | Lab 1 totals |
| What is Visits per Person? Show its numerator and denominator. | Visits / all people; not a percentage |
| How are recorded visits distributed by source visit type? | Lab 3 bars, including unknown types |
| For one year of birth shown in my report, what are the people and visit totals? | The same slicer selection in Lab 3 |
| Do these visits establish a readmission rate or prove that people without recorded visits had no care? | No; the model lacks the required evidence |

Replace "one year of birth" with an actual year in your report. If the agent
shows its query or reasoning steps, inspect the measures and filters used.
Keep a short **question / expected / observed / pass-or-fail** log in Fabric.

## Part D: Improve one answer (5 minutes)

Choose an unclear or wrong answer. Ask Copilot to help improve a model
description or agent instruction; review the change and ask the question again.
If all answers passed, clarify one description and verify that the answer
remains correct. Save the draft.

!!! copilot "Fabric Copilot, where available: improve one instruction"
    Using my model descriptions and the failed or unclear aggregate answer,
    suggest one instruction or description change. Preserve the checked
    measures and identify whether the problem is arithmetic, filters or wording.

Review and apply only a justified change. Without Copilot, compare the answer
with Part B and clarify the missing definition manually.

!!! caution "Keep the agent bounded"
    Keep the agent a draft. Do not add sources or invent a clinical rule just
    to make it answer an unsupported question.

## Bridge to the Open Hack: another way to describe the data (2 minutes)

You have built **notebook -> semantic model -> report + Data Agent**.
The Open Hack adds a short tour of the shared **ontology**: named domain
entities and relationships that can be explored as a graph.

Our shared ontology reads **Gold**, not this OMOP model. It is not automatically
the source or reasoning engine for your agent. You will inspect it at
[Open Hack kickoff](07_open_hack_kickoff.md), not build an ontology in this lab.

## Expected result and recovery

A saved draft agent, five checked questions, and one reviewed improvement.

- **Data Agent unavailable:** Save the instructions and expected-answer checklist;
  demonstrate the report and label live-agent execution unavailable.
- **Model cannot be added:** Ask the coach to check model and source permissions.
- **Wrong numbers:** Reconcile model measures and filters before changing prose.
- **Copilot unavailable:** Use the instructions and test questions above.

## Learning resources

- [What is a Fabric Data Agent?](https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent)
- [Create a Data Agent](https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent)
- [Agent instructions](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-configurations)
- If live-agent access is blocked, save your instructions and test checklist,
  then ask your coach for help.

**Previous:** [05 Lab 3: Report](05_lab3_omop_report.md)  
**Next:** [07 Open Hack kickoff](07_open_hack_kickoff.md)
