# Hackathon Kickoff

## Goal and named output

Turn the four lab skills into **one small, trustworthy OMOP exploration**.
Your output is a **Team Demo Slice**: a notebook, an AI-ready semantic model,
a report and a Data Agent that answer the same bounded question. Reuse your
lab artifacts; you do not need to implement an entire healthcare platform.

The six disease tracks are the primary hackathon catalog. The older Gold
quality domains remain contextual extensions, not six required team assignments.
All participants use the same baseline; this is not an AMC performance contest.

## Prerequisites

- Complete [setup](02_environment_check.md) and
  [Lab 1](03_lab1_omop_notebook.md),
  [Lab 2](04_lab2_omop_semantic_model.md),
  [Lab 3](05_lab3_omop_report.md) and
  [Lab 4](06_lab4_omop_data_agent.md).
- Identify your team-owned notebook, schema-enabled lakehouse, model, report
  and agent. Ask the facilitator where your team may create items; a dedicated
  workspace, Git integration or new service is not assumed.
- Confirm organizer approval of the source publication and selected scenario.
  Local implementation exists; that is **not** evidence of a live Fabric build.

Shared `OMOPLakehouse` in `AMC-HDAA-DE` is read-only for learners. That central
workspace also contains the baseline lakehouses, shared models and ontology.
Do not modify them. Fabric notebooks perform reproducible exploration and write
only team outputs; semantic models define measures and relationships; reports
make those measures visible; Data Agents answer governed analytical questions.
Use [Architecture](09_architecture.md) as an optional reference at any time.

## Starter steps

1. **Reconcile the controlled reference.** Retain these tables in your team's
   `lab` schema:

   | Table | Contract |
   |---|---|
   | `lab.fact_fit_assessment` | `person_id`, `assessment_date`, `classification`, `reason`, `provenance`; one fictional person per assessment |
   | `lab.dim_person` | `person_id`, `person_label`, `year_of_birth` |
   | `lab.dim_classification` | `classification`, `classification_label`, `display_order`, `is_assessable` |
   | `lab.candidate_readiness` | Disconnected copy of the real aggregate `workshop.candidate_readiness` register |

   On **2026-10-01**, the fictional FIT reference has 3 up to date, 2 potential
   gaps, 3 unknown and 2 not eligible. The assessable denominator is 5, so the
   potential-gap proportion is **2 / 5 = 40%**, not 2 / 10. Keep uncertainty
   visible. Never join these fictional people to Synthea or Gold.

2. **Read the live-readiness evidence before using shared sources.** Have the
   organizer confirm `Workshop.ready()` with the **newest run** in `COMPLETE` and
   matching `ops.output_inventory` versions and run lineage. A table existing,
   an old success or SQL endpoint visibility alone is not sufficient. Then
   review `workshop.scenario_selection`: `proposed_pending_organizer_review`
   requires organizer review, not automatic acceptance.
   Never fall back to an older completed run after a newer failed or
   interrupted run. Learners reuse Lab 1's read-only publication checks;
   they do not import or invoke the organizer's build runtime.

3. **Choose from evidence, not the disease label.** Inspect all **26
   track/candidate pairs**, including cross-cutting dementia, in
   `lab.candidate_readiness`. Keep `readiness`, `reason`, `missing_evidence`,
   `permissible_demo`, `assessment_date` and `definition_version` visible.
   The [challenge catalog](08_open_hack_challenges.md) lists the exact pairs.
   There is no universal numeric minimum or promise that every candidate runs.

4. **Choose one supported Synthea question.** Start with the organizer-reviewed
   `workshop.selected_cohort`; inspect its recorded visit distribution in
   `workshop.selected_cohort_utilization` and HbA1c availability by original
   unit in `workshop.selected_cohort_lab_coverage`. Counts come from the
   completed run, never from a fixed expected Synthea total. Selection prefers
   T2D when supported, otherwise another supported track-1 cohort. HbA1c
   absence is an evidence limitation, not uncontrolled diabetes.

5. **Write a one-question scope in your notebook Markdown.** State the
   population, recorded-diagnosis definition, assessment date, definition and
   vocabulary versions, time window, person/event grain, source provenance,
   denominator, unknown handling and prohibited conclusions. A recorded
   diagnosis is not a validated phenotype, severity, screening eligibility or
   clinical recommendation.

6. **Build the smallest coherent chain.** Reuse the lab model/report/agent
   for the FIT explanation and disconnected real readiness view. Add only the
   reviewed aggregate needed for your chosen Synthea question. Preserve its
   grain in a separate team-owned output; do not graft real people onto the
   fixture model. Add model descriptions, explicit measures and a report
   limitation panel before asking the agent the same question.

7. **Rehearse and prepare for review.** Reconcile notebook/model/report/agent
   aggregates. Keep source rows and vocabulary files inside the approved
   Fabric environment. Fabric Copilot is the approved data surface;
   GitHub Copilot may receive only metadata, safe aggregates or fabricated
   examples. Do not commit or export source rows, vocabulary files or secrets.
   Save team artifacts as drafts; prepare App-ready content for organizer
   review, **not publication**.

## Checkpoint: demo evidence

- Show the four linked team artifacts and the question each answers.
- Reproduce the exact fictional totals, 5-person denominator and 40%, including
  duplicate-event, date-boundary, eligibility, coverage and intent safeguards
  from [Lab 1](03_lab1_omop_notebook.md).
- Display the full 26-pair readiness register without converting null
  eligibility/exclusion counts to zero or hiding unavailable candidates.
- Reconcile distinct people and source events across overlapping memberships;
  do not sum COPD, heart-failure or dementia subgroup counts into a union.
- Explain source code versus standard concept, `Maps to` versus descendant
  expansion, and why missing evidence remains unknown; consult the
  [OMOP reference](11_omop_data_reference.md).
- Check agent answers against the model and report, including an unsupported
  question that should receive a bounded refusal or evidence limitation.
- Keep synthetic findings separate from
  [authoritative public CMS aggregates](12_cms_reference.md).

## Recovery and bounded stretch

If publication is incomplete or selection is unreviewed, stop shared-source
queries and ask the facilitator. Continue only with an approved, already
available fictional reference and label the Synthea exploration pending.
Do not replace missing shared-data support with invented fixture links,
generate more data, reset a shared lakehouse or change identity/network access.
If the agent is unavailable, preserve its instructions and question/expected
aggregate checklist as a draft and demo the report; label the live-agent
prerequisite unresolved.

Once the slice reconciles, choose **one** extension: an overlap-aware comparison,
an evidence-coverage view or the conceptual [Foundry stretch](10_foundry_stretch.md).
New clinical rules or source-specific deep dives require supporting data and
organizer review. No patient outreach or automated clinical action.

**Next:** [Hack Challenges](08_open_hack_challenges.md)
