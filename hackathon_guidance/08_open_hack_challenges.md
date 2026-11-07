# Open Hack: Your Ideas, Your Tools

[Learning resources and help](#learning-resources)

**Goal:** Choose a question or useful tool that interests you, explore the
available data, and build something you can demonstrate and check.

**You build:** Whatever best serves your idea. There is no assigned topic,
disease track, formula, technology, or artifact count.

## Start anywhere

Extend the labs, adapt an idea below, combine ideas, or propose something else.
You might explore a pattern, explain a dataset, test data quality, visualize an
answer, or build a conversational helper. You do not need a clinical metric.

Begin with [the kickoff](07_open_hack_kickoff.md). Use your own learner items
and approved shared sources. Ask your coach when you need access or help
understanding a table; do not repair the shared platform.

---

## Optional ideas from the available data

These are starting points, not required challenges or promised findings.
Check the source schema, available rows, and permissions before committing to
an idea. Explore the approved lakehouse tables, identify useful fields and
relationships, and define the calculations your solution will use.

| What you might explore | Relevant source tables | One possible result |
|---|---|---|
| Recorded utilization | OMOP `cdm.person`, `cdm.visit_occurrence` | Notebook charts by time or visit type |
| Evidence availability across measurements, drugs, and procedures | OMOP event tables and `workshop.candidate_evidence_inventory` | A coverage explainer that distinguishes available evidence from missing evidence |
| Overlap among recorded-condition cohorts | OMOP `workshop.cohort_membership`, `workshop.candidate_readiness`, `workshop.overall_cohort_totals` | An overlap visualization using distinct people and explaining overlapping groups |
| Terminology mapping and event targets | OMOP `workshop.terminology_map`, `workshop.event_target_crosswalk` | A mapping-quality exploration; one source event can map to multiple targets |
| Synthetic appointment access | Gold `quality.fact_access_effectiveness` | Explore `days_to_appointment`, `no_show_flag`, or `referral_conversion_flag` without claiming causality |
| Synthetic survey experience | Gold `quality.fact_hcahps` | Compare fields such as `nurse_communication_score` and `care_transition_score` |
| Published facility measures | Gold `benchmark.fact_cms_measure_result`, `conformed.dim_cms_measure` | A period- and release-aware comparison that preserves measure units and suppression |
| Technical quality and publication evidence | OMOP `ops.output_inventory`, `ops.publication_state`, `ops.validation` | A monitor of inventory, publication state, and validation status; technical readiness is not clinical approval |
| Relationships among domain entities | Existing Gold-backed ontology and its backing Gold tables | An optional relationship walkthrough with source explanations |
| A question answered conversationally | Approved OMOP or Gold lakehouse tables | A Data Agent with checked answers and clear limitations |

Gold access and experience rows are synthetic; they are not real institutional
outcomes. Public CMS facility data are separate and are not caused by synthetic
people or events. The fictional FIT example is independent: its optional
2/5 = 40% assessable calculation describes only that fictional ten-person
exercise, not the Synthea population.

For recorded-diagnosis exploration, consult the
[OMOP readiness reference](11_omop_data_reference.md#candidate-readiness-register).
Its 26 pairs are an optional evidence catalog, not assigned challenges.
Populations overlap: do not add group counts into a unique-person total.
Likewise, do not treat one-to-many terminology or event-target mappings as
independent source events.

For CMS comparisons, keep the same measure, compatible units, reporting
period, and source release in view. Preserve raw/suppressed or unavailable
values rather than turning them into zero. Keep the published actual rating
separate from demo-calculated and scenario values; a demo score is not a
reproduction of CMS methodology. See the [CMS reference](12_cms_reference.md).

---

## Choose your Fabric tools

Start with the smallest set that helps. Build a notebook investigation, a
reproducible SQL analysis, a conversational Data Agent, or a small automated
analysis workflow. Combine tools when they make your result more useful.

| Tool | Useful for | Before you start |
|---|---|---|
| **Notebook + charts** | Explore, calculate, visualize, explain, and reproduce checks | Confirm capacity, source access, and the notebook's default lakehouse |
| **Schema-enabled lakehouse + shortcuts** | Organize approved sources and store your own derived Delta tables | Confirm schemas, source permissions, and ownership of your output tables |
| **SQL analytics endpoint** | Read-only SQL exploration and aggregate verification over lakehouse tables | Confirm endpoint access and synchronization of the selected tables |
| **Lakehouse-backed Data Agent** | Ask questions in plain language over selected lakehouse tables | Confirm eligible paid capacity (F2+), AI settings, permissions, and source access |
| **Fabric Notebook Copilot** | Help draft notebook code and explain work in supported notebook surfaces | Confirm supported capacity and enabled AI settings; review suggestions before running |
| **Fabric pipeline** | Automate approved refresh steps for your analytical work when available | Confirm pipeline availability, permissions, and supported connections |

Build in your assigned capacity-backed participant workspace using the
features enabled for your workshop account. Optional features may have
additional prerequisites. If an option is blocked, ask your coach and choose
an available way to explore or demonstrate your idea. See
[Setup](02_environment_check.md) for the account and access requirements.

For a Data Agent, select approved **lakehouse tables directly**. Describe the
selected tables' grains, fields, and calculation rules in the agent's
instructions, and verify generated answers with a notebook or SQL query.
This keeps conversational analysis grounded in evidence you can inspect. Read the
[Data Agent requirements](https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent)
and [Fabric licensing](https://learn.microsoft.com/en-us/fabric/enterprise/licenses).

---

## A simple way to get started

1. Describe who your idea helps and what you want to learn or make easier.
2. Inspect the relevant schemas and read-only aggregates. Confirm the grain,
   keys, dates, and evidence you actually have.
3. Choose an available tool and build a small first version.
4. Check a result using a reproducible calculation or another source-backed
   verification. Improve anything the check reveals.
5. Demonstrate what works and explain one limitation or next step.

You can revise your question or change tools as you learn. None of the example
calculations is a required formula. If your idea uses a measure, define it
clearly; if it does not, you do not need to invent a rate or denominator.

!!! copilot "Notebook Copilot: help shape my idea"
    I will describe my question and the approved source tables I can access.
    Help me choose a small first version and a reproducible check. Inspect
    schemas before naming fields. Generate read-only exploration and aggregate
    results, preserve unknowns, and identify what the data cannot establish.
    Suggest a notebook analysis, a SQL-based check, a lakehouse-backed Data Agent,
    or an available automated workflow that fits my idea. Explain how each
    suggested tool helps answer the question.

Review code before running it. Without Copilot, use the schema and key-check
patterns from [Lab 1](03_lab1_omop_notebook.md), then sketch your result in
notebook Markdown or create an aggregate chart.

---

## Keep your work trustworthy

- Build only in your own approved learner items. Never write through a shortcut
  or edit shared sources. If you save a derived table, use your own lakehouse's
  separate `lab` schema and a new name.
- Keep synthetic Synthea OMOP, synthetic Gold, the independent fictional FIT
  exercise, and public CMS evidence distinguishable. Do not invent patient
  crosswalks, causal comparisons, or institutional findings.
- Recorded events do not prove complete care, eligibility, disease severity,
  adherence, or treatment effectiveness. Missing evidence remains unknown.
- Cohort counts can overlap; one-to-many mappings are not independent events.
  Never treat incomplete history as no care or eligibility.
- Use Fabric Notebook Copilot and approved Fabric surfaces for data-bearing
  work. Keep source rows, detailed diagnostics, credentials, and private
  vocabulary files out of repositories, external assistants, and exported
  demonstrations. Keep data-bearing work in approved Fabric surfaces.
- Keep your own credentials. Discuss, pair, and screen-share through approved
  workshop channels; do not assume teammates can open another seat's items.

An honest explanation of unavailable evidence is useful. If your first idea
needs data you do not have, narrow it, investigate the missing evidence, or
choose another direction. Ask a coach for help; do not attempt shared repair.

## Learning resources

- [Open Hack kickoff](07_open_hack_kickoff.md)
- [Architecture and source boundaries](09_architecture.md)
- [OMOP data reference](11_omop_data_reference.md)
- [CMS reference](12_cms_reference.md)
- [Create a Fabric Data Agent](https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent)
- [Lakehouse SQL analytics endpoint](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-sql-analytics-endpoint)
- [Fabric licensing](https://learn.microsoft.com/en-us/fabric/enterprise/licenses)

**Previous:** [07 Open Hack kickoff](07_open_hack_kickoff.md)

**Next:** [09 Architecture](09_architecture.md)
