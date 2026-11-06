# Welcome: Learn Fabric Through OMOP

Build confidence in four guided labs, then use the same skills to investigate
a healthcare question with your team. You will create the Fabric items yourself,
not only browse somebody else's solution.

## What you will build

| Stage | Fabric item you create | What you learn about the data |
|---|---|---|
| [Lab 1](03_lab1_omop_notebook.md) | A notebook over OMOP shortcuts in your own lakehouse | People, recorded visits, table grain, and aggregate checks |
| [Lab 2](04_lab2_omop_semantic_model.md) | A semantic model with relationships, measures, and AI preparation | Why a denominator, an unknown, and a relationship change an answer |
| [Lab 3](05_lab3_omop_report.md) | A report using that model | How to communicate evidence without combining incompatible populations |
| [Lab 4](06_lab4_omop_data_agent.md) | A Data Agent using the governed model | How to scope, instruct, test, and challenge conversational answers |
| [Open hack](07_open_hack_kickoff.md) | A small team solution using these skills | Which disease-track questions the recorded evidence can actually support |

Lakehouses store data; notebooks explore and transform it; semantic models give
it governed meaning; reports and agents provide different ways to use it.
The deployed native Fabric App hosts the learning experience. App access is not
permission to author lab items or read their source data.
[Architecture](09_architecture.md) explains the complete solution when you need
the bigger picture. [Foundry](10_foundry_stretch.md) is an optional extension,
not a prerequisite for the labs.

## The dataset you will explore

**Shared Synthea-derived OMOP data** contains synthetic people, visits,
conditions, drugs, procedures, measurements, and observations. In your own
schema-enabled lakehouse, OneLake shortcuts point to approved shared tables
without copying their data. Start with one simple question:
**How many people and visits are recorded, and how are visits distributed by type?**
Carry that question through all four labs, using Copilot first and the supplied
copy/paste steps when needed. Counts come from the approved source, not a fixed
answer printed in the lesson.

**Bronze, Silver, and Gold** are the shared preparation layers: raw inputs,
cleaned data, and curated analytics. **OMOPLakehouse** is a separate standardized
clinical teaching layer. Your lakehouse is a learner workspace over selected
sources, not another Bronze/Silver/Gold stage.

The Open Hack introduces the broader disease-readiness catalog and the shared
**Gold-backed ontology**, a way to explore domain entities and relationships.
It does not cover every OMOP table.

An **optional fictional FIT example** in `AMC_OMOP_Lab_Reference` demonstrates
denominators with a known answer: 2 potential gaps among 5 assessable people =
**40%**. It is a separate teaching fixture, not the source for the core labs.

Never join the fictional people to Synthea or Gold people. Never add overlapping
candidate counts together and call the result unique patients.

## Know which kind of data you are using

| Source | What it contributes | What it does not prove |
|---|---|---|
| Synthea, mapped into OMOP | Synthetic recorded clinical events | Real patient outcomes or validated phenotypes |
| Athena vocabulary | Concepts, domains, relationships, and standard mappings | That a patient has an event or meets a clinical rule |
| Fictional FIT fixture | Explicit assertions and exact test results | A general screening measure for the shared population |
| Public CMS data | Authoritative facility-level published aggregates | That synthetic events caused a published CMS result |
| OMOP operational metadata | Build, snapshot, validation, and output lineage | Clinical or statistical adequacy |

The [OMOP data reference](11_omop_data_reference.md) is your map to these sources.
The [CMS reference](12_cms_reference.md) keeps public benchmarks separate from
synthetic and fictional examples.

## How to learn progressively

Each lab has a goal, prerequisites, guided steps, a check, and a recovery path.
Plan **30–40 minutes per lab**.
Setup creates your lakehouse and shortcuts. Each lab builds one new item in
your assigned workspace and reuses the earlier work. Ask in-product Copilot a
short question, review what it suggests, and check the result; copy/paste or
manual steps are provided when Copilot is unavailable.
Keep your notebook checks: later labs must reconcile to them. Review AI-generated
code and verify an answer before changing a description or trusting a chart.
Manual paths remain available when Copilot or a preview feature is unavailable.

The facilitator moves the group forward at checkpoints. Fabric item access
controls entry to the learning hub; SQL release settings control which lessons
are available. There are no separate Admin/Coach/Participant app roles.
Select **Refresh lessons** when instructed to pick up releases. Opening a
lesson does not grant data permissions or remove dependencies on earlier labs.
Use reference pages when released; do not skip a failed data or permissions check.

## Working safely

- Create artifacts only in your assigned participant workspace and lakehouse;
  collaborate with your team using the coach-approved arrangement.
- Treat the shared OMOP, vocabulary, Gold tables, and shared models as read-only.
- Keep row-level data and detailed errors in the approved Fabric environment.
  External assistants and Git receive only approved technical metadata,
  redacted aggregates, code, and explicitly fictional examples.
- Do not upload Athena files, credentials, or patient extracts to the app or Git.
- Label synthetic, fictional, and public authoritative sources visibly.

**Next:** [02 Environment check](02_environment_check.md)
