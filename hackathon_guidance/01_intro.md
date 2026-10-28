# Welcome: Learn Fabric Through OMOP

Build confidence in four guided labs, then use the same skills to investigate
a healthcare question with your team. You will create the Fabric items yourself,
not only browse somebody else's solution.

## What you will build

| Stage | Fabric item you create | What you learn about the data |
|---|---|---|
| [Lab 1](03_lab1_omop_notebook.md) | A notebook that explores the prepared lab tables | The grain of each table, the denominator, and fictional versus synthetic data |
| [Lab 2](04_lab2_omop_semantic_model.md) | A semantic model with relationships, measures, and AI preparation | Why a denominator, an unknown, and a relationship change an answer |
| [Lab 3](05_lab3_omop_report.md) | A report using that model | How to communicate evidence without combining incompatible populations |
| [Lab 4](06_lab4_omop_data_agent.md) | A Data Agent using the governed model | How to scope, instruct, test, and challenge conversational answers |
| [Open hack](07_open_hack_kickoff.md) | A small team solution using these skills | Which disease-track questions the recorded evidence can actually support |

Lakehouses store data; notebooks transform it; semantic models give it governed
meaning; reports and agents provide different ways to use it. The planned native
Fabric App, built with Rayfin, hosts the learning experience and workshop release
controls. App access is not permission to author lab items or read their source data.
[Architecture](09_architecture.md) explains the complete solution when you need
the bigger picture. [Foundry](10_foundry_stretch.md) is an optional extension,
not a prerequisite for the labs.

## Two examples, deliberately different

**A controlled fictional FIT example** gives everyone the same reference check:
10 fictional people, 3 up to date, 2 potential gaps, 3 unknown, and 2 not eligible.
Only 5 are assessable and eligible, so the potential-gap proportion is
**2 / 5 = 40%**, not 2 / 10. Its asserted eligibility and coverage are teaching
fixtures, not conclusions inferred from ordinary patient records.

**Shared Synthea-derived OMOP data** lets you explore recorded people, visits,
conditions, drugs, procedures, measurements, and observations. You will inspect
the 26 track/candidate entries and the supported examples selected by the
organizer. Their counts depend on the completed build; a diagnosis does not
establish disease severity, complete follow-up, or screening eligibility.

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
Plan **30–35 minutes per lab**. Every lab starts with a blank item in your own
workspace. Ask in-product Copilot a short question, run the code it suggests,
and check the result; a short snippet is provided when Copilot is unavailable.
Keep your notebook checks: later labs must reconcile to them. Review AI-generated
code and verify an answer before changing a description or trusting a chart.
Manual paths remain available when Copilot or a preview feature is unavailable.

The facilitator moves the group forward at checkpoints. The learning hub's
navigation is not a password gate or a security control. Each lesson is an
independent page, but later labs still depend on earlier checked outputs.
All pages are accessible in the current static review package. The separate
learning App implements gates so Admin can release pages, Coach can read all
pages without changing controls, and Participant read only released pages.
Its local preview uses simulated identities; native Fabric sign-in and
deployment remain to be piloted. Reference pages are intended for use
throughout; do not skip a failed data or permissions check simply because the
next page can be opened.

## Working safely

- Create artifacts only in your assigned team workspace and lakehouse.
- Treat the shared OMOP, vocabulary, Gold tables, and shared models as read-only.
- Keep row-level data and detailed errors in the approved Fabric environment.
  External assistants and Git receive only approved technical metadata,
  redacted aggregates, code, and explicitly fictional examples.
- Do not upload Athena files, credentials, or patient extracts to the app or Git.
- Label synthetic, fictional, and public authoritative sources visibly.

**Next:** [02 Environment check](02_environment_check.md)
