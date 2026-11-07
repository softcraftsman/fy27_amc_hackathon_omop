# Architecture

[Learning resources and help](#learning-resources)

## Goal, prerequisites and named output

Trace **one trustworthy answer** from its source to the notebook, agent,
or other experience you choose. Your output is an **Architecture Walkthrough** in your existing
notebook Markdown: a small diagram plus a source/grain/provenance explanation.
Use this reference to connect the items you build to the shared platform.

Use the [setup checks](02_environment_check.md),
[OMOP reference](11_omop_data_reference.md) and your
[Open Hack idea](08_open_hack_challenges.md).

## Data flow and boundaries

### Workshop architecture at a glance

The platform has three separate responsibilities: **prepare shared evidence**,
**build analytical experiences**, and **deliver workshop instructions**.

| Built item | What it is for | How it relates to other items |
|---|---|---|
| `AMC-OMOP` Variable Library | Organizer environment settings | Preparation notebooks use it to select source locations and configuration |
| `AMC - Run Data Steps` pipeline | Organizer orchestration | Runs the preparation notebooks in dependency order; participants do not run it |
| BronzeLakehouse | Raw source storage | Supplies source-separated inputs to Silver |
| SilverLakehouse | Typed, source-separated data | Supplies synthetic clinical inputs to Gold and the OMOP transformation; CMS stays separate |
| GoldLakehouse | Quality facts, dimensions, CMS benchmarks and scorecards | Supplies the Shared Foundation/CMS models and the ontology directly |
| OMOPLakehouse | Standardized clinical teaching data, vocabulary, evidence and publication metadata | Supplies approved OneLake shortcuts in participant lakehouses and organizer exploration |
| `AMC_OMOP_Lab_Reference` | Four small, frozen teaching tables | Optional fictional FIT and readiness comparison, not the core-lab source |
| Three reference semantic models | Relationships, named measures and analytical meaning | Supply matching sample reports; the Shared and Lab agents use their designated model scopes |
| Three sample reports | Worked visual examples and reconciliation references | Query their semantic models; they do not generate or prepare source data |
| Shared and Lab reference Data Agents | Conversational examples over designated model scopes | Return answers to inspect against measures and provenance; publication does not prove accuracy |
| Shared ontology and materialized graph | Entity definitions and relationship traversal | Ontology binds directly to Gold; graph materialization is separate from model/report refresh |
| `AMC_Imaging_Sample` and notebook 09 | Pinned DICOM teaching files and demonstration linkage | Support the instructor Patient Journey; demonstration links are not verified clinical links |
| Learning hub Fabric App | Protected participant instructions | Independent of analytical reports; use it alongside your assigned workspace |
| Participant lakehouse, notebook and agent | Learner-owned analytical work | Read approved shortcuts, save checked summaries, chart them in the notebook, and query them directly with an agent |

Shared data items are in **HDAA-DataEngineering**; the learning hub is in
**HDAA-Instructor**. Build your own core-lab artifacts in capacity-backed
**assigned participant workspace** (`fw-amc-fabric-lab-participant-<seat>`)
and read shared sources through approved shortcuts.
The organizer's reference assets illustrate additional analytical experiences.
Your learner-owned lakehouse, notebook, and Data Agent connect source exploration
to reusable evidence and conversational analysis.

**Core lab path:** create your own schema-enabled lakehouse with OMOP shortcuts,
check people and visits in your notebook, save two small analytical Delta
tables in your own `lab` schema, chart their results in the same notebook,
then select those tables directly in a Data Agent to answer questions using
the same checked evidence.
See the current
[notebook lab](03_lab1_omop_notebook.md) and
[analytical-tables lab](04_lab2_omop_analytical_tables.md) for the exact source and
authoring steps.

!!! info "The hub delivers instructions, not analytical data"
    Use **Refresh lessons** when instructed. The hub is separate from the
    notebook/analytical-table/chart/agent chain and is not an analytical output.

```mermaid
flowchart TD
    SY[Synthea synthetic export] --> SB[BronzeLakehouse Synthea source folders]
    CM[CMS public facility aggregates] --> CB[BronzeLakehouse CMS source folders]
    SB --> SS[SilverLakehouse synthea schema]
    CB --> SC[SilverLakehouse cms schema]
    RF[Separate reference and synthetic inputs] --> SX[Silver reference and synthetic schemas]
    SS --> G[GoldLakehouse baseline quality and conformed tables]
    SC --> CG[Gold benchmark and scorecard tables]
    SX --> G
    G --> ON[Shared ontology bound directly to Gold tables]
    CG --> ON

    AT[Private Athena pinned package] --> V[Isolated OMOPLakehouse vocab]
    SS --> CD[Isolated OMOPLakehouse cdm]
    V --> CD
    CD --> W[Workshop concept sets cohorts evidence readiness]
    V --> W
    FI[Standalone fictional FIT inputs] --> FX[OMOPLakehouse fixture]
    V --> FX
    CD --> PG[Approved shared publication]
    W --> PG
    FX --> PG

    PG --> SL[Approved OMOP shortcuts in participant lakehouse]
    SL --> NB[Participant notebook explores people and visits]
    NB --> CK[Checked notebook results]
    PG --> LR[Optional frozen FIT and readiness reference]
    CK --> LT[Local lab.population_summary and lab.visits_by_type]
    LT --> CH[Charts and explanation in the same notebook]
    LT --> DA[Data Agent selects lakehouse tables directly]
    CH --> RV[Review results and limitations]
    CK -. verify answers .-> DA
    DA --> RV
    AP[Learning hub delivers participant instructions] -. instructions .-> NB
    AP -. instructions .-> DA
```

CMS is not a patient-level OMOP input. The diagram's shared Gold/model context
does not authorize a causal link from Synthea events to real CMS outcomes.
Fixture outputs are separately namespaced and never joined to Synthea or
Gold patient keys. A vocabulary dependency is not a patient crosswalk.
The generation-two shared ontology reads Gold tables through its SQL
connector and source annotations; it is not downstream of either semantic
model. Its 16 entity types and 33 relationship types feed an ontology-owned
graph for relationship exploration.
The graph is a separate representation of the ontology's entities and
relationships. Explore it read-only during the Open Hack introduction; do not
change shared bindings, refresh the graph, or change security roles.

## What each Fabric item does

| Item or layer | Responsibility and learner boundary |
|---|---|
| Shared data-engineering workspace | Central workspace for baseline lakehouses, shared models, shared ontology and isolated `OMOPLakehouse`; learners do not modify shared artifacts |
| BronzeLakehouse | Preserves source-separated raw inputs and ingestion provenance |
| SilverLakehouse | Typed source-separated `synthea`, `cms`, `reference` and `synthetic` schemas; pinned Synthea Delta versions feed OMOP |
| GoldLakehouse | Existing `conformed`, `quality`, `benchmark` and `scorecard` contracts; six legacy quality domains remain contextual |
| `OMOPLakehouse` | Separate schema-enabled teaching layer with `cdm`, `vocab`, `workshop`, `fixture` and `ops`; additive, not a rewrite of baseline Gold |
| Notebook | Reproducible exploration and team-owned transformation; data operations stay inside approved Fabric |
| `AMC Shared Foundation` and `AMC CMS Stars Reference` | Baseline semantic definitions and the separate CMS reference; not the team OMOP model and not proof of source readiness |
| `AMC_Shared_Ontology` | Generation-two TMDL ontology and separately materialized graph over Gold; optional team sketches do not modify either |
| `AMC_OMOP_Lab_Reference` and its model/report/draft agent | Frozen organizer comparison built by write-once notebook 08; not a learner destination or an automatically refreshed team copy |
| Participant lakehouse | Read-only `cdm`/`workshop` shortcuts; checked, learner-owned outputs in a separate local `lab` schema |
| Notebook charts/Data Agent | Visible analytical evidence and natural-language access to selected lakehouse summary tables; neither establishes clinical validity |
| Fabric App (Rayfin) | Native learning application with Fabric sign-in and protected instructions; linked lab items and data require separate access |

Creating an artifact, granting access and packaging an app are different actions.
Use approved team locations and existing permissions. This workshop does not
authorize identity, network or deployment changes. Navigation/page codes do
not secure data; actual workspace, item and data permissions do.

## Read OMOP without inventing evidence

`cdm.person` represents people; `cdm.visit_occurrence` represents recorded
visits. `condition_occurrence`, `drug_exposure`, `procedure_occurrence`,
`measurement` and `observation` hold domain-specific events linked to people
and, where available, visits. Missing optional visit links are not evidence
that an event did not occur. Recorded providers/care sites preserve available
source relationships. Event-derived `observation_period` bounds do not prove
complete history, screening coverage or follow-up.

Source codes are not OMOP concept IDs. The transformation resolves source
vocabulary plus code through active standard concepts or valid `Maps to`
relationships, then routes by the **standard concept's domain**. It preserves
source evidence and reports unmapped/unsupported cases; concept `0` is unknown,
not normal. A single source event may legitimately map to multiple targets.

`vocab.concept_ancestor` expands reviewed seed concepts into descendants;
it is a hierarchy, not the same operation as `Maps to`. Workshop concept sets
pin vocabulary and definition versions. `workshop.cohort_membership` records
historical recorded-diagnosis membership and index dates;
`workshop.cohort_evidence` preserves source-event/concept links. These are
extensions, not validated phenotypes or disease severity.

`workshop.candidate_readiness` assesses all **26 track/candidate pairs**
across six tracks plus dementia. The
[catalog](11_omop_data_reference.md#candidate-readiness-register) includes heart failure in tracks 1/2
and COPD in tracks 2/6; dementia is cross-cutting. Count distinct people/events
across overlapping groups, not summed group counts. Runtime proposals in
`workshop.scenario_selection` need organizer review; support is adaptive,
without universal numeric minima or a promise to run every candidate.

## Core labs and optional evidence paths

**Core labs:** `cdm.person` has one row per exported synthetic person;
`cdm.visit_occurrence` has one row per recorded encounter. Learner notebooks
check keys and aggregate counts. `lab.population_summary` stores one population
row: total people, recorded visits, people with visits, and visits per person.
`lab.visits_by_type` has one row per raw visit type, including unknown types.
Both carry the same analysis run ID and generation time. The denominator
includes all source people, even those without recorded visits. Do not join
the independent summary grains or sum population across visit types.
No clinical outcome or complete-history claim follows.

The Data Agent reads these lakehouse tables directly. Configure its table scope
and instructions around their grains, definitions, and limitations, then verify
answers against your notebook's checked results. SQL synchronization and data
permissions must work separately from the notebook's Spark reads.

**Open Hack:** choose your own question and only the tools you need. A notebook
with charts, a data-quality exploration, or a lakehouse-backed Data Agent can
be a complete demonstration. An available automated workflow can also help
keep an analytical result current.
`workshop.candidate_readiness` and cohort/evidence tables are optional sources
for diagnosis questions. Gold experience/access tables and separate public CMS
tables offer other directions. Add only approved shortcuts you need and keep
derived outputs' grain and provenance explicit. The optional Gold-backed
ontology tour introduces relationship traversal; it does not automatically
connect the graph to your agent or OMOP shortcuts.

**Optional fictional FIT reference:** the frozen reference has 3 up to date,
2 potential gaps, 3 unknown, and 2 not eligible; **2 / 5 = 40%**.
It is separate from the core people/visits chain and never joined to OMOP/Gold.

## Starter steps

1. Trace your chosen answer through the diagram. Identify synthetic Synthea,
   fictional fixture, vocabulary, technical metadata and public CMS separately.
2. Record the source and publication information supplied for your session.
   Keep Lab 1's key and aggregate checks beside your explanation.
3. Record the assessment date and vocabulary/definition versions relevant to
   your question. Inspect readiness and discuss the scenario with your coach.
4. Trace a schema-level person/visit/domain-event relationship and the
   source-to-standard mapping path without exporting any business-row sample.
   Explain one uncertainty and one overlapping membership.
5. Trace the sources into the tools you chose. Check charts and agent answers
   against a reproducible notebook or SQL query. Reconcile
   grain and any metric definitions, and explain provenance.
6. Save the walkthrough and artifacts as drafts for organizer review.
   App-ready does not mean published.

## Checkpoint, recovery and stretch

- No shared source/Gold/model/ontology modifications; no fixture crosswalk.
- Source/version information recorded; use notebook checks rather than hardcoded
  synthetic population counts.
- People/visit aggregates reconcile; optional fixture checks and overlapping
  disease populations stay separate.
- CMS remains an authoritative public aggregate reference, never an explanation
  of synthetic outcomes or comparison of participating AMCs.
- No source rows, vocabulary files, credentials or signed URLs in Git,
  external AI or exports. Fabric Copilot is the approved data surface;
  External assistants receive only approved metadata, redacted aggregates,
  code, or fabricated examples.

If access or SQL synchronization is blocked, ask your coach. Do not reset shared
data or change permissions. You can still trace the diagram and explain the
table grains without querying source rows.

**Bounded stretch:** sketch one trusted aggregate tool boundary using the
[optional Foundry guide](10_foundry_stretch.md), with no Azure deployment.

**Next:** [Foundry Stretch](10_foundry_stretch.md)

## Learning resources

- [Fabric overview](https://learn.microsoft.com/en-us/fabric/fundamentals/microsoft-fabric-overview)
- [Setup](02_environment_check.md) explains the shared-source shortcut path.
- [OMOP reference](11_omop_data_reference.md) and [CMS reference](12_cms_reference.md)
  explain the different source types.
- Ask your coach for help tracing a table or relationship you cannot identify.
