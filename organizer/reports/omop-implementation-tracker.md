# OMOP Implementation Priority and Dependency Tracker

Date: October 26, 2026

Source: [OMOP workshop requirements](omop-workshop-requirements.md).
This tracker decomposes that specification; it does not approve proposed
architecture choices or expand the scope.

## How to monitor implementation

Work in priority order, but start a task only when its listed dependencies
are done. Rows within a priority are not implicitly sequential. Dependencies
are completion prerequisites, not merely suggested reading. Drafting can
start earlier against agreed interfaces, but a task cannot be marked done
until its prerequisites and acceptance evidence are complete.

Priorities:

- **P0:** decisions and contracts that unblock implementation.
- **P1:** vocabulary, OMOP core, and safe build operations.
- **P2:** all-track assessment and the required screening example.
- **P3:** selected participant examples, rehearsal, and handoff.
- **P4:** conditional consumers; not required unless explicitly selected.

Status values: `Not started`, `In progress`, `Blocked`, `Done`, or
`Not selected` for conditional work only. Record the reason for a blocked
task. `Not started` does not mean a task is ready; check its dependencies.
Local code and automated tests are being integrated; no Fabric deployment or
source generation has occurred. `In progress` includes a drafted implementation
whose live acceptance evidence or prerequisites remain outstanding.

Use the execution log at the end to record the assigned Fleet agent or
owner, branch/PR, current blocker, and evidence. Mark a task `Done` only
after its deliverable is integrated and verified, not when code is merely
written or an agent reports completion.

## P0: Resolve decisions and freeze contracts

| ID | Task | Status | Depends on | Done when | Requirements |
|---|---|---|---|---|---|
| T01 | Confirm implementation choices and target | Done | None | Approved CDM 5.4, separate schema-enabled `OMOPLakehouse`, fresh `AMC-HDAA-DE` installation/value set, same-workspace models/ontology, and pinning new Silver with a coverage-derived assessment date. Local implementation approved; live deployment requires review. | ENV-01, ENV-02, SCP-01, SCP-02 |
| T02 | Set delivery and capacity envelope | Not started | None | Record workshop timing, engineering allocation, expected concurrent activity, selected capacity, and agreed build/query performance targets. Do not invent numeric promises. This need not delay core development. | VAL-05 |
| T03 | Inventory sources and capture regression baseline | In progress | T01 | Initialize the approved fresh baseline once, then pin its Silver versions and inventory schemas, code systems, candidate evidence, and existing Gold/model/ontology contracts. Capture technical metadata and baseline aggregates for later comparison without subsequent implicit Synthea reruns. | SCP-01, SCP-05, SCP-06, VOC-04, OUT-03 |
| T04 | Configure destination and prove runtime access | In progress | T01 | Local configuration/notebook/lakehouse definitions exist. After deployment review, resolve/provision the schema-enabled destination and prove runner-token access to private Athena; stop on denial without public access, embedded credentials, or identity/network changes. | ENV-01, ENV-02, VAL-04 |
| T05 | Specify mappings, schemas, keys, and output interfaces | In progress | T03 | [Mapping contract](omop-mapping-contract.md) and local implementations exist; verify against the newly initialized live source inventory before completion. Cover column/grain, namespaces, stable numeric IDs/collisions, expansion/deduplication, validity, dates/units/unknowns, evidence/registers, reset allowlist, and unsupported domains. | MAP-01, MAP-02, MAP-03, MAP-04, MAP-05, COH-02, COH-03, TRK-01, TRK-02 |

**Initial parallel work:** T01 and T02 have no prerequisites. After T01,
T03 and T04 can proceed independently. T05 follows T03. Do not substitute
historical workspace IDs or CLI storage access for T04's runtime proof.

## P1: Build the safe OMOP foundation

| ID | Task | Status | Depends on | Done when | Requirements |
|---|---|---|---|---|---|
| T06 | Pin and validate the complete Athena package | In progress | T04 | Produce a manifest for all twelve files with hashes, sizes, version, schemas, row counts, and disposition. Check structural references, ancestor bounds, and applicable drug/pack references. Tests reject changed, missing, malformed, or incompatible input. Retain only aggregate evidence in assistant-facing summaries. | VOC-01, VOC-02, VOC-03, VAL-01 |
| T07 | Implement independent publication and validation state | In progress | T04, T05 | Record OMOP run lineage and `IN_PROGRESS`/`COMPLETE`/`FAILED`; define `PASS`/`INFO`/`FAIL`, required-output/run-ID gates, interrupted-run detection, and endpoint-lag handling. Tests prevent partial or stale outputs from appearing ready. | OPS-01, OPS-02, VAL-02 |
| T08 | Implement and run vocabulary loading | In progress | T05, T06, T07 | Load standard vocabulary tables with explicit schemas and retain/document support metadata. Required vocabulary and integrity checks pass against the pinned package; publish reproducible counts and load lineage. | VOC-01, VOC-02, VOC-03, VOC-04 |
| T09 | Implement common ID and terminology mapping helpers | In progress | T08 | Stable IDs/crosswalks, collision detection, code-system-aware mapping, standard-concept/domain routing, one-to-many accounting, and explicit unknown handling pass focused tests, including reordered inputs and repeated builds. | MAP-01, MAP-02, MAP-03, MAP-04, MAP-05 |
| T10 | Build people, visits, coverage, and care context | In progress | T09 | Populate `PERSON`, `VISIT_OCCURRENCE`, and `OBSERVATION_PERIOD`; build supported `DEATH`, `LOCATION`, `PROVIDER`, and `CARE_SITE` data/links. Unsupported optional data is documented, not invented. Coverage approximations cannot establish screening completeness. | MAP-01, MAP-04, MAP-05, MAP-06 |
| T11 | Build domain-routed clinical events | In progress | T10 | Transform conditions, medications, immunizations, procedures, and observations into their proper OMOP domains. Preserve source values, units, provenance, and event linkage; reconcile duplicates, mapping expansion, unmapped inputs, and rejected records. | MAP-02, MAP-03, MAP-04, MAP-05, MAP-06 |
| T12 | Validate and publish the OMOP core | In progress | T11 | Complete schema/key/reference/domain/date checks and per-source/code-system reconciliation. Structural failures block completion; coverage gaps remain visible and gate affected scenarios. Record a successful live core run, not only static results. | MAP-06, VOC-04, OPS-01, OPS-02, VAL-01, VAL-02 |
| T13 | Integrate build orchestration, retries, and scoped reset | In progress | T12 | An explicit OMOP path runs after ready Silver without rewriting baseline Gold or regenerating sources. Repeated builds retain IDs/results; retry/failure tests and an artifact-allowlisted reset pass. Generator sources and generated artifacts agree; baseline-disabled execution still works. | ENV-03, OPS-03, OPS-04, SCP-02, SCP-05, SCP-06 |
| T14 | Implement versioned concept sets and the candidate catalog | In progress | T05, T08 | Resolve reviewed concept sets for the full candidate catalog, dementia, and FIT; retain vocabulary/definition versions, descendants, exclusions, and domains. Create readiness-register definitions with zero-data and pending states. No vocabulary-only finding establishes live support. | COH-01, SCP-03, TRK-01, TRK-02 |
| T15 | Implement reusable cohort and evidence outputs | In progress | T12, T14 | Cohort evaluation uses pinned dates, explicit inclusion/exclusion/unknown rules, stable person/event linkage, versioned membership/evidence grains, and a completed-run gate. Tests cover overlap, no-data cases, unknown evidence, and reproducible results. | COH-02, COH-03, COH-05, OPS-02, VAL-01, VAL-02 |

**Parallel opportunities:** T06 and T07 are independent once their own
prerequisites are done. T14 can run alongside T09-T13 after vocabulary
loading and contracts are complete. T13 can run alongside T15 and subsequent
assessment work; do not delay every profile on reset integration.

## P2: Assess all candidates and implement the screening fixture

Each assessment task must use the same register schema and concept-set
definitions. Its output includes candidate-level counts, evidence/temporal
limitations, permissible demos, prohibited claims, and a status of
`pending_profile`, `supported`, `limited`, or `unavailable`. A completed
assessment cannot leave candidates `pending_profile` without identifying an
unresolved blocker; classify unsupported candidates explicitly.

These tasks assess feasibility. They do not require implementing a live
analysis for every candidate or generating additional Synthea data.

| ID | Task | Status | Depends on | Done when | Requirements |
|---|---|---|---|---|---|
| T16 | Assess track 1: cardiometabolic and kidney health | Not started | T15 | Assess hypertension, obesity, prediabetes, T2D, CKD, coronary disease, and heart failure. Profile relevant labs/units/dates, medications, and follow-up; recommend the strongest first cohort without unsupported staging or risk claims. | SCP-03, TRK-01, TRK-02, TRK-03 |
| T17 | Assess track 2: hospital utilization and transitions | Not started | T15 | Assess heart failure, COPD, pneumonia, stroke, and any explicitly added inpatient groups. Document inpatient/index/transfer/window/censoring rules and evidence. Missing follow-up is not a negative readmission result; simplified rules are not CMS measures. | SCP-03, TRK-01, TRK-02, TRK-03 |
| T18 | Assess track 3: cancer screening and diagnostic pathways | Not started | T15 | Assess breast, colorectal, lung, and prostate cancer candidates against eligibility, intent, exclusions, coverage, and alternative screening-method evidence. Register unsupported pathways honestly. Keep the required fictional FIT example distinct from Synthea coverage. | SCP-03, SCP-04, TRK-01, TRK-02, TRK-03 |
| T19 | Assess track 4: behavioral health and substance use | Not started | T15 | Assess depression, anxiety, alcohol-use disorder, and opioid-use disorder; document recorded-diagnosis, overlap, encounter, and medication support without unsupported severity/effectiveness claims. | SCP-03, TRK-01, TRK-02, TRK-03 |
| T20 | Assess track 5: pain, mobility, and musculoskeletal health | Not started | T15 | Assess osteoarthritis, low-back pain, chronic pain, and osteoporosis; distinguish supported condition/procedure/utilization exploration from unavailable functional or improvement outcomes. | SCP-03, TRK-01, TRK-02, TRK-03 |
| T21 | Assess track 6: respiratory health | Not started | T15 | Assess asthma and COPD; profile relevant medications, encounters, and direct lung-function evidence. Do not infer severity/exacerbations; identify overlap with track 2. | SCP-03, TRK-01, TRK-02, TRK-03, COH-05 |
| T22 | Assess dementia and verify cross-track counting | Not started | T15 | Add the cross-cutting recorded-diagnosis entry, explicitly excluding unsupported cognition/dependence/caregiver claims. Exercise unique-person/event union logic, including COPD in tracks 2 and 6, against reference results. | SCP-03, TRK-01, TRK-02, COH-05 |
| T23 | Build and verify the isolated fictional FIT example | In progress | T12, T14 | Load the approved ten-person fixture with its own namespace/provenance and verified concept routing. Reproduce 3 up to date, 2 potential gaps, 3 unknown, 2 not eligible, and 2/5 = 40%. Test age/lookback boundaries, diagnostic/ambiguous intent, completion, coverage, duplicates, future events, and precedence without altering the original fixture. | SCP-04, SCP-05, FIT-01, FIT-02, FIT-03, FIT-04, FIT-05, VAL-01 |
| T24 | Consolidate readiness and select live scenarios/fallbacks | Not started | T16, T17, T18, T19, T20, T21, T22 | Reconcile the complete register and document organizer selection of at least one supported Synthea cohort and its fallback. Keep FIT mandatory but independently gated by T23. Record limitations; impose no universal per-disease minimum or statistical adequacy claim. | SCP-03, COH-04, COH-05, TRK-01, TRK-02, TRK-03, TRK-04 |

**Parallel opportunities:** T16-T22 can run independently after T15.
T23 does not depend on their completion or on T15; its fixture rules are
already approved. T24 waits for all assessments, not for all candidates to
become supported. If no Synthea candidate is usable, block selection and
record the scope/input decision needed; do not silently replace the shared-data
cohort with the fictional fixture.

## P3: Deliver examples and prove workshop readiness

| ID | Task | Status | Depends on | Done when | Requirements |
|---|---|---|---|---|---|
| T25 | Deliver the selected Synthea cohort and reusable analysis | Not started | T24 | Supply a runnable participant example plus a second analysis reusing the same supported cohort. Prefer T2D/HbA1c only when supported; retain concept sets, rules, expected reference counts, unknown handling, and educational labels. | COH-01, COH-02, COH-03, COH-04, OUT-03, DOC-01 |
| T26 | Finalize additive output contracts and proven key crosswalks | Not started | T23, T25 | Catalog cohort/fixture output grains, keys, lineage, provenance, and completion gates. Verify any Synthea-to-Gold crosswalk actually provided; keep fixture IDs unlinked. Default to isolated OMOP outputs; only copy into Gold under an explicitly approved additive contract. | OUT-01, COH-03, SCP-05, SCP-06, FIT-01, OPS-02 |
| T28 | Run regression, rebuild, and performance rehearsal | Not started | T02, T13, T23, T25, T26 | Repeat the build on pinned inputs; test reset/retry/interruption/stale-state/endpoint-lag behavior. Prove baseline schemas, grains, keys, aggregates, models, and ontology unchanged. Verify exact fixture and selected-cohort results, privacy-safe evidence, and agreed timing/concurrency limits. If T27 is selected, it must also pass before this task completes. | SCP-01, SCP-02, SCP-05, SCP-06, OPS-01, OPS-02, OPS-03, OPS-04, VAL-01, VAL-02, VAL-03, VAL-04, VAL-05 |
| T29 | Complete organizer/participant handoff and sign-off | Not started | T24, T28 | Publish build order, configuration, mapping/table catalog, readiness register, starter/reference results, troubleshooting, and exact reset allowlist. A second organizer reproduces the examples. Document final selection/fallbacks and evidence for G1-G5; update tracker statuses and links. | DOC-01, DOC-02, TRK-04, OUT-03 |

T02 is a prerequisite to final performance acceptance, not a reason to block
the earlier core and assessment tasks. Draft documentation throughout the
work; T29 is its verified handoff, not the first documentation activity.

## P4: Conditional consumer integration

| ID | Task | Status | Depends on | Done when | Requirements |
|---|---|---|---|---|---|
| T27 | Integrate explicitly selected report/model/ontology/agent consumers | Not started | T26 | Record selection first. Implement only those consumers in team-controlled or separately approved artifacts; reconcile their counts, measures, provenance, relationships, and freshness gates to completed OMOP runs. Verify existing shared consumers unchanged. If none are selected, mark `Not selected` and record the decision. | OUT-02, OUT-03, OUT-01, SCP-06, VAL-01 |

**Conditional dependency:** when T27 is selected, add **T27 -> T28** as a
required completion dependency. Otherwise T27 is excluded from baseline
completion; it must not remain an ambiguous unstarted promise at sign-off.
P4 means optional scope, not "perform after final rehearsal"; selected
consumer work must finish before T28.

## Fleet work boundaries

Assign each task with its requirement IDs, dependencies, deliverable,
permitted files, and test evidence. Keep this document as the shared task
ledger; agent-local completion is not an independent release decision.

| Workstream | Tasks | Parallel boundary |
|---|---|---|
| Decisions and source contract | T01, T02, T03, T05 | Owner decisions are not delegated assumptions. Share the approved schemas/interfaces before other workers depend on them. |
| Environment and vocabulary | T04, T06, T08 | One coordinated writer for runtime configuration, destination items, and vocabulary load state. |
| Core transforms and build safety | T07, T09, T10, T11, T12, T13 | Follow the dependency chain; agree helpers and output contracts before splitting transform work. |
| Definitions and cohort engine | T14, T15 | One owner for common concept-set/register/cohort interfaces; downstream profiles consume them. |
| Independent track assessment | T16, T17, T18, T19, T20, T21, T22 | Separate per-task profile outputs/tests; reconcile into the register through T24. Do not concurrently rewrite one shared notebook or register. |
| Standalone screening fixture | T23 | Own namespace and tests; never modify shared Synthea or existing Gold patients/facts. |
| Selection, examples, and integration | T24, T25, T26, T27 | Integrate approved results rather than redefining cohort or fixture rules. |
| Rehearsal and release | T28, T29 | One coordinated runtime publication/reset writer and one evidence-backed handoff. |

Use a single integrator for shared generator files, `AMC-OMOP`,
orchestration, and index documents. If workers need changes there, have them
provide focused patches or coordinate exclusive ownership. Changes to
generated artifacts must include their generator source where applicable.
Do not run concurrent resets, destination rebuilds, or competing publications.

Across every task, preserve synthetic/authoritative provenance, existing
platform contracts, notebook navigation/decision explanations, and the
business-data privacy boundary. Run focused tests with each behavior change;
T28 is integration/rehearsal, not a substitute for task-level validation.
Only approved environments may process business-row data; agent handoffs,
Git, and assistant-facing evidence must not contain those rows or secrets.
These cross-cutting rules cover SCP-01, SCP-02, SCP-05, SCP-06, OUT-03,
OPS-04, VAL-03, VAL-04, and DOC-02 even when omitted from an individual row.

## Milestone rollup

| Requirements gate | Required completed tasks | Important distinction |
|---|---|---|
| G1: Contract and environment | T01, T03, T04, T05, T06; agreed artifact/reset allowlist from T05 | Hash/manifest and access evidence are required; the earlier CLI spot checks alone are insufficient. |
| G2: Vocabulary and OMOP core | G1, T07, T08, T09, T10, T11, T12 | A validated live core run is required. T13 completes retry/reset/orchestration integration before G5. |
| G3: Full catalog assessment | G2, T14, T15, T16, T17, T18, T19, T20, T21, T22, T24 | An unavailable candidate can be fully assessed; all six live demos are not required. |
| G4: Runnable examples | G3, T23, T25, T26 | Both a supported Synthea cohort/reusable analysis and the separate exact screening fixture must pass. |
| G5: Workshop readiness | G4, T02, T13, T28, T29; T27 if selected | Require regression, rebuild, measured performance, second-organizer reproduction, and final selection/fallback evidence. |

The main merge point is T24: the parallel candidate assessments converge
before the selected shared-data example. In parallel, T23 must pass its own
fixture checks. Both example paths converge at T26 and final rehearsal.
This is a dependency view, not a duration-based critical-path estimate;
effort and dates remain unset.

## Existing evidence, not implementation completion

The [Athena guidance](omop-athena-download.md) records the corrected package:
required vocabularies are present, 4,091,865 concept IDs are unique, and
34,435,970 relationship rows have valid concept endpoints. Those observations
can be reused as prior evidence in T06/T08, but hashes, all supporting-file
checks, Fabric access/loading, actual source-code coverage, and repeatable
validation still need to be implemented and verified.

## Execution log

Add one row per task when assigned; update it rather than creating competing
status lists. The task-table status is the authoritative current status.
Evidence should link to tests, redacted validation summaries, run metadata,
or the integrated PR/commit. Record decisions and `Not selected` outcomes too.

| Task | Owner / Fleet agent | Branch / PR | Blocker or decision | Evidence / completion date |
|---|---|---|---|---|
| T01 | Owner / integrator | Local worktree | Approved fresh whole-platform single-workspace installation; separate deployment review remains required | [Approved decisions](omop-workshop-requirements.md), October 26 |
| T02 | Owner | - | Active F8 discovered; timing, concurrency and performance targets still require agreement | No performance acceptance evidence |
| T03 | Integrator | Local worktree | Target was empty; live inventory/pin waits for reviewed initial baseline | `omop_spark.py`: snapshot/baseline |
| T04 | Artifacts agent / integrator | Local worktree | Definitions and new value set drafted; runtime access remains untested | [Deployment guide](../omop-deployment-guide.md) |
| T05 | Integrator | Local worktree | Mapping contract drafted; live source confirmation pending T03 | [Mapping contract](omop-mapping-contract.md) |
| T06-T15 | Integrator / tests agent | Local worktree | Runtime and focused local tests implemented; live prerequisites and publication/rebuild evidence outstanding | `organizer/tools/omop_workshop.py`, `omop_spark.py`, and `tests/` |
| T16-T22 | Integrator | Local worktree | All 26 track/candidate pairs have profile definitions; no live assessment results yet | No claim of supported candidates |
| T23 | Integrator / tests agent | Local worktree | Exact fixture and edge-rule tests implemented; Fabric routing/loading remains pending | `tests/test_omop_workshop.py`, `tests/test_omop_spark.py` |
| T24-T26 | Integrator | Local worktree | Proposal, example, and crosswalk code drafted; actual selection needs profiles and organizer review | No selected live scenario or reference counts |
| T27 | Owner | - | No additional OMOP consumers selected; existing baseline models/ontology remain in fresh-install scope | Confirm optional scope at sign-off |
| T28-T29 | Deployment agent / integrator | Local worktree | Local implementation validated; rehearsal, performance, and second-organizer reproduction unperformed | 62 automated tests and 163 platform checks passed; [deployment plan](omop-deployment-plan.md); G1-G5 not passed |

### Local validation snapshot

The full `organizer/tools/tests` suite passed **62 tests**, including real local
Spark context/core/cohort/fixture transformations, pure FIT rules, generator
configuration preservation, mocked deployment safety, and non-destructive
verification of the unified `fabric_workspace` layout. The existing platform
verifier passed **163 checks**; artifact drift, whitespace, local documentation
links, and the no-write full deployment plan also passed.

Local Spark 4.1.1 / Python 3.12 / Java 21 results do not establish compatibility
with the selected Fabric runtime. No live build, source generation, candidate
selection, consumer queryability, or F8 performance has been verified.
