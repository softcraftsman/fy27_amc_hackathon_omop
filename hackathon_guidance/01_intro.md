# Welcome: Learn Fabric Through OMOP

[Learning resources and help](#learning-resources)

Build confidence in four guided labs, then use the same skills to investigate
a question or useful tool of your choice with your team. You will create the Fabric items yourself,
not only browse somebody else's solution.

## What you will build

| Stage | Fabric item you create | What you learn about the data |
|---|---|---|
| [Lab 1](03_lab1_omop_notebook.md) | A notebook using Copilot-assisted Spark SQL over your OMOP shortcuts | Explore schemas, check keys, and calculate and reconcile people/visit aggregates |
| [Lab 2](04_lab2_omop_analytical_tables.md) | A Dataflow Gen2 saving two analytical tables in your lakehouse | How to prepare reusable evidence with Copilot and Power Query |
| [Lab 3](05_lab3_omop_notebook_charts.md) | Copilot-assisted charts and a checked explanation in the same notebook | Verify the saved summaries with Spark SQL, draw Python charts, and explain the evidence |
| [Lab 4](06_lab4_omop_data_agent.md) | A Data Agent reading those lakehouse tables directly | How to scope, instruct, test, and challenge conversational answers |
| [Open hack](07_open_hack_kickoff.md) | A result or tool you choose, using the Fabric capabilities you need | How to turn the available data into a useful, checked result |

Lakehouses store data; Spark SQL explores and checks it; Dataflow Gen2 prepares
reusable summaries; Python charts communicate the checked results.
Copilot helps draft queries, transformations, charts, and explanations.
Data Agents provide a conversational way to use selected tables.
Together, they support AI-assisted analysis grounded in checked data: investigate
a question in a notebook, make the results reusable, and test conversational
answers against the same evidence. [Setup](02_environment_check.md) explains
your workshop account, capacity, data access, and AI-feature prerequisites.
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
**How many people and recorded visits are there, how many distinct people have
visits, what is visits / all people, and how are visits distributed by source type?**
Carry that question through all four labs, using Copilot first and the supplied
copy/paste steps when needed. Counts come from the approved source, not a fixed
answer printed in the lesson.

**Bronze, Silver, and Gold** are the shared preparation layers: raw inputs,
cleaned data, and curated analytics. **OMOPLakehouse** is a separate standardized
clinical teaching layer. Your lakehouse is a learner workspace over selected
sources, not another Bronze/Silver/Gold stage.

The Open Hack is open-ended: choose your own question and tools. You can explore
the OMOP events, synthetic Gold experience/access examples, separate public CMS
references, or the shared **Gold-backed ontology**. The disease-readiness catalog
is one optional starting point, not a set of assigned challenges. The ontology
is a way to explore domain entities and relationships; it does not cover every
OMOP table. A notebook, a lakehouse-backed agent, or another useful result can be
your demo; you do not have to repeat all four lab steps.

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
Plan **30–40 minutes per lab**, plus dataflow refresh time in Lab 2.
Setup creates your lakehouse and shortcuts in your **assigned participant
workspace** (`fw-amc-fabric-lab-participant-<seat>`). Labs 1-3 reuse
`OMOP Learning Notebook` for Spark SQL exploration, saved-summary verification,
and Python charts. Lab 2 creates `OMOP Learning Dataflow` to save analytical
tables, and Lab 4 adds a lakehouse-backed Data Agent.
Ask in-product Fabric Copilot a
short question, review what it suggests, and check the result; copy/paste or
manual steps are provided when Copilot is unavailable.
Keep your notebook checks: later labs must reconcile to them. Review AI-generated
code and verify an answer before changing a description or trusting a chart.
Manual paths remain available when Copilot or a preview feature is unavailable.

Keep the checked totals, raw visit-type counts, and refresh labels in notebook
Markdown so later labs do not depend on an earlier Python session.
Ask your coach for the approved source publication/version. Record it if
supplied; otherwise write **not supplied**. A learner-generated analysis run
ID identifies your summary refresh, not the shared source publication.
If the source data itself is unavailable, stop and ask your coach.

!!! info "Follow the course at your own checkpoint"
    Select **Refresh lessons** when instructed to see newly available pages.
    Keep the learning hub and your workspace in separate tabs. If a lesson or
    data source is unavailable, ask your coach before moving ahead.

!!! caution "Keep shared data safe"
    Build only in your assigned workspace. Shared data and reference items stay
    read-only. Keep source rows, detailed diagnostics, credentials, and private
    vocabulary files out of Git and external assistants.

## Learning resources

- [Microsoft Fabric overview](https://learn.microsoft.com/en-us/fabric/fundamentals/microsoft-fabric-overview)
- [Fabric Free and capacity licensing](https://learn.microsoft.com/en-us/fabric/enterprise/licenses#per-user-or-individual-licenses)
- [Architecture](09_architecture.md), [OMOP data reference](11_omop_data_reference.md),
  and [CMS reference](12_cms_reference.md) explain the sample sources.
- Need help? Share your lesson, step, expected result, and last successful check
  with your coach. Keep data-bearing diagnostics inside Fabric.

**Next:** [02 Environment check](02_environment_check.md)
