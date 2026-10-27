# Architecture

## Goal, prerequisites and named output

Trace **one trustworthy analytical answer** from its source to a team report
and agent. Your output is an **Architecture Walkthrough** in your existing
notebook Markdown: a small diagram plus a source/grain/provenance explanation.
This reference is available at any point in the course; no new deployment,
image generation or slide deck is needed.

Use the [setup checks](02_environment_check.md),
[OMOP reference](11_omop_data_reference.md) and your
[challenge slice](08_open_hack_challenges.md). The design below describes local
implementation and intended placement, not proof of a completed live install.
Central Fabric item definitions reside in
[`fabric_workspace`](../fabric_workspace/Readme.md); their presence in Git
does not establish deployed items or permissions.

## Data flow and boundaries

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
    G --> SM[Shared Foundation model]
    CG --> SM
    CG --> CR[CMS Stars Reference model]
    G --> ON[Shared ontology bound directly to Gold tables]
    CG --> ON

    AT[Private Athena pinned package] --> V[Isolated OMOPLakehouse vocab]
    SS --> CD[Isolated OMOPLakehouse cdm]
    V --> CD
    CD --> W[Workshop concept sets cohorts evidence readiness]
    V --> W
    FI[Standalone fictional FIT inputs] --> FX[OMOPLakehouse fixture]
    V --> FX
    CD --> PG[ops COMPLETE and matching output inventory gate]
    W --> PG
    FX --> PG

    PG --> NB[Read-only pinned inputs to team notebook]
    NB --> LO[Team lakehouse lab fixture copies and separate aggregates]
    LO --> TM[Team-owned AI-ready semantic model]
    TM --> RP[Team report draft]
    TM --> DA[Team Data Agent draft]
    RP --> RV[Organizer review]
    DA --> RV
    RV --> AP[Native Fabric App Rayfin learning hub and release controls]
```

CMS is not a patient-level OMOP input. The diagram's shared Gold/model context
does not authorize a causal link from Synthea events to real CMS outcomes.
Fixture outputs are separately namespaced and never joined to Synthea or
Gold patient keys. A vocabulary dependency is not a patient crosswalk.
The shared ontology's bindings and contextualizations read Gold lakehouse
tables directly; the ontology is not downstream of either semantic model.

## What each Fabric item does

| Item or layer | Responsibility and learner boundary |
|---|---|
| `AMC-HDAA-DE` | Central workspace for baseline lakehouses, both shared semantic models, shared ontology and isolated `OMOPLakehouse`; learners do not modify shared artifacts |
| BronzeLakehouse | Preserves source-separated raw inputs and ingestion provenance |
| SilverLakehouse | Typed source-separated `synthea`, `cms`, `reference` and `synthetic` schemas; pinned Synthea Delta versions feed OMOP |
| GoldLakehouse | Existing `conformed`, `quality`, `benchmark` and `scorecard` contracts; six legacy quality domains remain contextual |
| `OMOPLakehouse` | Separate schema-enabled teaching layer with `cdm`, `vocab`, `workshop`, `fixture` and `ops`; additive, not a rewrite of baseline Gold |
| Notebook | Reproducible exploration and team-owned transformation; data operations stay inside approved Fabric |
| `AMC Shared Foundation` and `AMC CMS Stars Reference` | Baseline semantic definitions and the separate CMS reference; not the team OMOP model and not proof of source readiness |
| `AMC_Shared_Ontology` | Shared entity/relationship vocabulary; optional team sketches do not modify it |
| Team lakehouse/model | Team-controlled outputs and explicit analytical contracts; schema `lab` contains the controlled lab reference |
| Team report/Data Agent | Visible analytical evidence and natural-language access to the governed model; neither establishes clinical validity |
| Fabric App (Rayfin) | Planned native learning application with Fabric SSO, protected lesson delivery, and persistent workshop release controls. **Not an Org app or authoring permission**; linked lab items and data require separate access |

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
[catalog](08_open_hack_challenges.md) includes heart failure in tracks 1/2
and COPD in tracks 2/6; dementia is cross-cutting. Count distinct people/events
across overlapping groups, not summed group counts. Runtime proposals in
`workshop.scenario_selection` need organizer review; support is adaptive,
without universal numeric minima or a promise to run every candidate.

## Two deliberate learner data contracts

1. **Controlled fictional reference:** team-owned `lab.fact_fit_assessment`
   (`person_id`, `assessment_date`, `classification`, `reason`, `provenance`)
   at one fictional person/assessment, with `lab.dim_person`
   (`person_id`, `person_label`, `year_of_birth`) and
   `lab.dim_classification` (`classification`, `classification_label`,
   `display_order`, `is_assessable`). The fixed **2026-10-01** result is
   3 up to date, 2 potential gaps, 3 unknown and 2 not eligible; **2 / 5 = 40%**
   uses assessable eligible people. No fixture-to-Gold/Synthea join exists.
2. **Actual supported exploration:** a disconnected `lab.candidate_readiness`
   copy of the real aggregate register, plus the organizer-reviewed
   `workshop.selected_cohort`, `workshop.selected_cohort_utilization` and
   `workshop.selected_cohort_lab_coverage`. Team-derived outputs keep their
   own grains and provenance. Real counts come from a completed run; they are
   not predetermined by the fixture.

## Starter steps

1. Trace your chosen answer through the diagram. Identify synthetic Synthea,
   fictional fixture, vocabulary, technical metadata and public CMS separately.
2. Ask the organizer to verify that the **newest run is `COMPLETE`**, with
   `Workshop.ready()` and matching `ops.output_inventory` versions/commit
   lineage **before source use**. Multiple Delta writes are not one transaction.
   SQL endpoint synchronization may lag Spark; do not accept partial outputs.
   Never select an older success after a newer failure or interruption.
   Learners use Lab 1's read-only checks, not organizer build-runtime imports.
3. Record the pinned snapshot, assessment date and vocabulary/definition
   versions in notebook Markdown. Inspect readiness and review the proposed
   scenario with the organizer; technical completion is not final workshop
   readiness or clinical validation.
4. Trace a schema-level person/visit/domain-event relationship and the
   source-to-standard mapping path without exporting any business-row sample.
   Explain one uncertainty and one overlapping membership.
5. Trace your team notebook output into model measures, report and agent.
   Reconcile aggregate grains and denominators, and show provenance in the
   user experience.
6. Save the walkthrough and artifacts as drafts for organizer review.
   App-ready does not mean published.

## Checkpoint, recovery and stretch

- No shared source/Gold/model/ontology modifications; no fixture crosswalk.
- Publication gate and organizer selection reviewed; no hardcoded real counts.
- Exact fictional totals and overlap-aware actual aggregates reconcile.
- CMS remains an authoritative public aggregate reference, never an explanation
  of synthetic outcomes or comparison of participating AMCs.
- No source rows, vocabulary files, credentials or signed URLs in Git,
  external AI or exports. Fabric Copilot is the approved data surface;
  GitHub Copilot is metadata/aggregate/fabricated-only.

If source gate, access or SQL synchronization is unresolved, pause source
consumption and ask the facilitator. Do not reset shared data, regenerate
Synthea or alter identity/networking. Continue a schema-only walkthrough or an
already approved fictional reference and label remaining readiness explicitly.

**Bounded stretch:** sketch one trusted aggregate tool boundary using the
[optional Foundry guide](10_foundry_stretch.md), with no Azure deployment.

**Next:** [Foundry Stretch](10_foundry_stretch.md)
