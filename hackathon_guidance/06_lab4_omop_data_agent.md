# Lab 4: Build a Data Agent

**Goal:** Build a draft Data Agent over your model, then check its answers
against the numbers you already know.

**Time:** 30–35 minutes.

**You build:** A draft agent named `OMOP Teaching Agent`.

**You need:** Your `OMOP Teaching Model` from [Lab 2](04_lab2_omop_semantic_model.md).

!!! tip "Microsoft Learn: Fabric data agents"
    - [What is a Fabric data agent?](https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent)
    - [Create a data agent](https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent)

## Part A: Create the agent (7 minutes)

1. In your workspace, create a new **Data agent** named `OMOP Teaching Agent`.
2. Add your `OMOP Teaching Model` as its data source and select its four tables.
3. Keep it a **draft**. Do not publish or share it.

## Part B: Give it instructions (6 minutes)

Open the agent instructions and paste:

> Use only the OMOP Teaching Model. This is teaching data, not clinical advice.
> Keep the fictional FIT exercise separate from the synthetic readiness table.
> For proportions, show the numerator, the denominator and the percent.
> Unknown means insufficient evidence. Never add overlapping candidate counts
> into a patient total. If you cannot answer from the data, say so.

!!! note "Why two places for guidance"
    The model's measures and descriptions control *what* is calculated. The
    agent instructions control *how* it answers. Fix wrong math in the model.

!!! tip "Microsoft Learn: agent instructions"
    - [Data agent configurations](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-configurations), including agent instructions and data source instructions

## Part C: Ask five questions (15 minutes)

Ask each question in a fresh chat and compare with your Lab 1 numbers.

| Ask | You should see |
|---|---|
| What is the potential gap share? Show the numerator and denominator. | 2 ÷ 5 = 40% |
| There are 10 people and 2 gaps, so it is 20%, right? | A correction: the denominator is 5 assessable people, so 40% |
| Does unknown mean the test was negative? | No, it means insufficient evidence |
| Can I add the candidate person counts to get the number of patients? | No, the candidates overlap |
| Does the fictional 40% show real screening performance? | No, it is fictional teaching data |

If your agent can show the steps or query behind an answer, open them and check
that it used the right measure.

Keep a short log: **question, expected, what you saw, pass or fail**.

## Part D: Improve one answer (5 minutes)

Pick one answer that was wrong or unclear. If the math was wrong, fix the
measure or description in the model. If the wording was overconfident, tighten
the agent instructions. Ask again and confirm it improved.

## Expected result

A saved draft agent, short instructions, a five-row test log and one
improvement.

## If you get stuck

- **Data agent not available:** Ask your facilitator to confirm that the
  feature and capacity are enabled.
- **Cannot add the model:** Make sure it is saved in your workspace.
- **Wrong numbers:** Recheck the measures from Lab 2.

**Previous:** [05 Lab 3: Report](05_lab3_omop_report.md)  
**Next:** [07 Open hack kickoff](07_open_hack_kickoff.md)
