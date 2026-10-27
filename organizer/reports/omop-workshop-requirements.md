# OMOP Workshop Feature Requirements

Date: October 26, 2026

## Purpose and status

Define the remaining requirements for a disposable OMOP teaching layer,
reusable cohorts, and assessment of all six disease-burden preparation tracks.
This is a requirements specification, not a deployment record. Local
implementation is tracked in [the implementation tracker](omop-implementation-tracker.md)
and [mapping contract](omop-mapping-contract.md). No OMOP tables, cohort
results, or live-demo readiness are established by this document.

**Approved implementation decisions, October 26:** use CDM 5.4 and a separate
schema-enabled `OMOPLakehouse`. Perform a fresh whole-platform installation
in the currently empty `AMC-HDAA-DE` workspace, with data engineering, both
existing shared semantic models, and the ontology in that same workspace.
Create a new environment value set. Pin the newly initialized Silver snapshot
and choose the shared-data assessment date from its temporal coverage.
Use the runner's existing Entra storage token for private Athena reads;
make no identity/network changes. Complete local implementation/testing and
pause for the requested review **before deployment or source generation**.

The existing quality-domain challenges remain available. These six
disease-burden tracks are an additional preparation catalog, not replacements
for the six existing Gold quality facts or a promise of six runnable demos.

### Requirement basis

| Label | Meaning |
|---|---|
| Confirmed | Owner-stated scope or an explicit rule in the approved sample-track document |
| Recommended | Engineering or best-practice-derived requirement proposed for implementation; not represented as an owner-stated requirement |
| Conditional | Required only when the associated optional scenario or consumer is selected |

Recommended requirements form the proposed implementation baseline, subject
to the decisions recorded below. They do not authorize implementation,
deployment, data generation, or changes to shared artifacts.

### Source of truth

- [OMOP adoption analysis](omop-adoption-analysis.md): purpose, architecture
  recommendation, and existing-platform boundaries.
- [Sample tracks](omop-sample-tracks.md): candidate catalog, adaptive coverage,
  and the approved fictional FIT screening example. Its exact fixture rules
  take precedence over abbreviated descriptions here.
- [Athena package guidance](omop-athena-download.md): vocabulary selection,
  storage, and observed pre-load checks.
- [Shared-workspace configuration](../../fabric_workspace/Readme.md) and
  [OMOP data reference](../../hackathon_guidance/11_omop_data_reference.md):
  existing configuration, publication, grain, and consumer contracts.

## 1. Scope and boundaries

| ID | Basis | Requirement | Acceptance evidence |
|---|---|---|---|
| SCP-01 | Confirmed | Use the same organizer-provided Synthea data and baseline Gold for all participants. Multi-AMC describes participants, not separate patient populations. | Source inventory and guidance show one common baseline; no AMC performance comparison is inferred. |
| SCP-02 | Confirmed | Support an educational, non-clinically-validated, disposable workshop that can be rebuilt between events. | Every published example is labeled synthetic and educational; reset and rebuild instructions are available. |
| SCP-03 | Confirmed | Assess every candidate in all six tracks, but select live scenarios adaptively. Do not impose a universal per-disease minimum or require all candidates to be runnable. | Candidate-level readiness register covers the complete catalog, including unavailable candidates and reasons. |
| SCP-04 | Confirmed | Retain the defined fictional screening care-gap example and its evidence safeguards. | Its repeatable implementation reproduces the expected results before it is called live-ready. |
| SCP-05 | Confirmed | Do not regenerate or supplement shared Synthea without separate approval. The approved screening fixture is a standalone exception only. | Build inputs identify unchanged shared data and a separately namespaced fixture; no invented fixture-to-Gold crosswalk exists. |
| SCP-06 | Recommended | Preserve existing Silver, Gold facts, semantic models, and ontology contracts. New outputs are additive and isolated. | Before/after schemas, grains, keys, publication identifiers, and baseline aggregates show no unintended changes. |

Not required: clinical certification, production operations, separate AMC
datasets, federated execution, comprehensive OMOP coverage, patient-level FHIR
ingestion, or deployment of ATLAS, Achilles, or Data Quality Dashboard.
Additional reports, agents, ontology extensions, ML, and event-driven actions
are participant or conditional extensions, not baseline delivery obligations.

## 2. Current evidence and remaining prerequisites

The private Athena container is
`https://fuusncstorage.blob.core.windows.net/athena`. Licensing for the
training-only use is owner-confirmed; further licensing review is not a
workshop prerequisite. This does not authorize committing vocabulary files
or redistributing them outside that scope.

October 26 pre-load checks established:

| Check | Observed result |
|---|---|
| Vocabulary version metadata | `v5.0 29-AUG-26`, independent of the CDM schema version |
| Package inventory | Twelve vocabulary/support files |
| Concept rows and distinct concept IDs | Both 4,091,865 |
| Requested vocabulary coverage | SNOMED, LOINC, RxNorm, RxNorm Extension, Gender, Race, Ethnicity, CVX, and UCUM present |
| Corrected relationship file | Uploaded October 26 at 18:23:02 UTC; 34,435,970 rows |
| Relationship endpoint integrity | No missing source or target concept references |
| Active `Maps to` targets in the nine checked vocabularies | All referenced active standard concepts |

These checks resolve the missing clinical vocabulary and stale relationship
file findings. They do not prove all supporting-file integrity, coverage of
the actual Silver codes, successful Fabric loading, or usable track cohorts.
The same release label alone also does not prove that files belong to the
same package selection.

| Input or decision | Current position | Consequence |
|---|---|---|
| CDM target | Owner approved 5.4 | Implement the selected schema and mapping contracts. |
| Destination | Owner approved separate schema-enabled `OMOPLakehouse` | Provision only after deployment review. |
| Target environment | Owner selected fresh single-workspace `AMC-HDAA-DE`; new value set required | Resolve actual item IDs after provisioning; deploy both existing models and ontology into this same workspace. |
| Source snapshot and assessment dates | Pin newly initialized Silver in the fresh target; assessment date selected from aggregate temporal coverage | Review proposed Synthea reference date `20261001` before first generation; fixture date remains October 1, 2026. |
| Runtime identity and networking | Existing Entra-token read route approved; runtime access not yet established | Prove read-only vocabulary access after deployment approval; stop on denial without identity/network changes. |
| Track support | No current candidate-level data profile established | Profile before promising live scenarios; vocabulary presence is not clinical-event coverage. |
| Delivery envelope | Workshop date, engineering allocation, capacity, and concurrency unspecified | Needed for a committed schedule and measurable runtime targets, not to finish this specification. |

## 3. Environment, vocabulary, and build requirements

| ID | Basis | Requirement | Acceptance evidence |
|---|---|---|---|
| ENV-01 | Recommended | Use a schema-enabled OMOP destination with distinct namespaces for standard CDM tables, workshop companion data, fixture data, and operational metadata. Document which tables are standard versus extensions. | Deployment inventory and table catalog show isolation and actual schema support; no extension is presented as a standard CDM table. |
| ENV-02 | Recommended | Extend the existing `AMC-OMOP` Variable Library pattern for destination, vocabulary location/version, CDM version, assessment date, and selected scenarios. Keep credentials outside source and configuration values. | Relevant value sets are consistent; runtime resolves configured item names and fails clearly on missing or ambiguous items. |
| ENV-03 | Recommended | Add an explicit OMOP build path after the required source-separated Silver tables are ready. Do not make an unchanged baseline run depend on OMOP, rerun source generation implicitly, or rewrite existing Gold to build OMOP. | Dependency diagram and a disabled-feature baseline run retain existing behavior. |
| VOC-01 | Recommended | Load the selected package with explicit schemas, delimiter/encoding handling, and required-column checks. Validate all twelve supplied files; document whether each is loaded into standard tables or retained as supporting metadata. | File inventory, row counts, schema checks, and a documented disposition for every file. |
| VOC-02 | Recommended | Pin a package manifest with file names, sizes, content hashes, vocabulary metadata, and load provenance. Reject missing, changed, truncated, or incompatible inputs rather than silently mixing snapshots. | A changed-file or missing-file test fails before publication; a matching manifest rebuild succeeds. |
| VOC-03 | Recommended | Validate unique concept IDs, vocabulary/domain/class/relationship references, ancestor endpoints and separation bounds, and drug/pack references where those files are consumed. Retain unresolved-reference counts and fail invalid structural inputs. | Aggregate checks cover the supporting files as well as concepts and relationships; structural failures block readiness. |
| VOC-04 | Recommended | Verify required vocabulary and unit coverage against actual source code systems and selected concept sets. Document active/invalid concept and relationship handling at the pinned assessment date. | Per-source-table and code-system mapping report; unsupported codes are visible and never mapped by description alone. |
| OPS-01 | Recommended | Record input fingerprints, configuration, transformation/concept-set versions, row counts, timings, and validation results under an OMOP publication run ID. Use independent `IN_PROGRESS`, `COMPLETE`, and `FAILED` publication states. | Success, failure, and interrupted-run examples are distinguishable from previous completed runs. |
| OPS-02 | Recommended | Prevent consumers from treating partial or mixed-run outputs as ready. Because multiple Delta writes are not one transaction, require a completion gate and matching run metadata for every required output. | An interrupted build cannot be accepted as current; SQL endpoint sync delay is distinguished from Spark publication failure. |
| OPS-03 | Recommended | Make retries and rebuilds idempotent for fixed inputs; bound writes and reset operations to an explicit OMOP artifact allowlist. | Two identical builds produce the same keys and analytical results without duplicates; reset preserves shared inputs and unrelated artifacts. |
| OPS-04 | Recommended | Update generator sources and generated definitions together where applicable. Extend existing verifier/deployment patterns instead of introducing an independent configuration system. | Regeneration preserves the intended artifacts, and existing static checks pass without unrelated baseline changes. |

## 4. OMOP transformation and data contracts

The implementation must publish a source-to-target mapping specification
before transformation work is accepted. It must define column types,
required fields, source values, source/type/standard concept fields,
null/zero handling, dates, record grain, and rejection rules against the
selected CDM version. Table names below use standard CDM naming; physical
schema placement remains an implementation decision.

| Source or purpose | Required coverage for the proposed baseline | Evidence constraint |
|---|---|---|
| Patients | `PERSON`; `DEATH` and `LOCATION` where supported | Preserve recorded demographics and dates without inventing precision or cause of death. |
| Encounters | `VISIT_OCCURRENCE` | Explicit visit-class mapping and time handling; do not synthesize unsupported inpatient stays. |
| Coverage | `OBSERVATION_PERIOD` | Document any event-derived approximation; it is not proof of complete screening history. Fixture periods use explicit synthetic coverage assertions. |
| Conditions | Normally `CONDITION_OCCURRENCE`, with domain-aware routing | Recorded diagnosis is not validated disease stage, severity, or diagnostic certainty. |
| Medications and immunizations | Domain-appropriate events, normally `DRUG_EXPOSURE` for Drug concepts | Preserve source status and provenance; a prescription or administration record does not prove adherence. |
| Procedures and observations | `PROCEDURE_OCCURRENCE`, `MEASUREMENT`, or `OBSERVATION` according to mapped concept domain | Handle numeric, categorical, text, unit, and date semantics explicitly; unsupported domains are reported. |
| Providers, organizations, and facilities | `PROVIDER`, `CARE_SITE`, and relevant location links where supported | Preserve source relationships; do not invent provider or care-site assignments. |
| Cohorts and extra evidence | Documented workshop companion tables | Eligibility, exclusion, intent, provenance, crosswalks, and readiness metadata are extensions unless an appropriate standard representation is verified. |

Allergies, care plans, imaging details, payer/cost tables, and other unlisted
CDM domains are not mandatory baseline transformations. Inventory relevant
evidence for candidate assessments and mark a candidate limited/unavailable
if it needs an unimplemented source or domain. Add that transformation only
through an explicit scope decision.

| ID | Basis | Requirement | Acceptance evidence |
|---|---|---|---|
| MAP-01 | Recommended | Assign stable numeric OMOP IDs and maintain explicit source-to-target crosswalks. Distinguish source systems, entity types, and fixture namespaces; detect collisions. | Repeated builds and reordered source inputs retain IDs; duplicate/colliding keys fail validation. |
| MAP-02 | Recommended | Resolve codes using source system plus source code and governed vocabulary mappings. A SNOMED code is not an OMOP concept ID. Apply valid standard concepts and target domains, preserving original values and mapping provenance. | Known, invalid, unmapped, and wrong-domain cases have documented outcomes; no invented concept IDs or silent description-based substitutions. |
| MAP-03 | Recommended | Document one-to-many mapping behavior and source-event deduplication separately. Account for legitimate mapping expansion without double-counting patients or source events. | Reconciliation separates input rows, unique events, duplicates, mapped targets, unmapped records, and rejected records. |
| MAP-04 | Recommended | Preserve units and original values; convert only with a documented supported conversion. Define timezone, date-only, open-ended, and impossible-date handling. | Tests cover supported and unsupported units, missing results, end-before-start dates, and assessment-date boundaries. |
| MAP-05 | Recommended | Use the selected CDM's conventions for unknown concepts and required fields. Distinguish an unmapped concept from missing eligibility, absent coverage, or a missing event. | Unknown concepts remain traceable; missing evidence never silently becomes a negative result or a normal result. |
| MAP-06 | Recommended | Validate target schema, required fields, primary/foreign keys, concept domains, plausible date relationships, and source-to-target accounting. Report mapping coverage by domain and code system, not just overall. | Structural violations block publication. Coverage limitations are explicit and gate only affected scenarios; no arbitrary universal coverage percentage is introduced. |

## 5. Reusable cohorts and participant outputs

| ID | Basis | Requirement | Acceptance evidence |
|---|---|---|---|
| COH-01 | Recommended | Version reusable concept sets with seed concepts, inclusion/exclusion rules, descendant expansion, vocabulary snapshot, and domain. Review the resolved set rather than relying on free-text disease labels. | Each selected cohort links to a reproducible concept-set definition and resolved counts. |
| COH-02 | Recommended | Define each cohort's population, index event/date, temporal window, evidence requirements, exclusions, unknown handling, grain, and deduplication. Pin all assessment dates. | Two executions over fixed inputs return identical memberships and explainable counts. |
| COH-03 | Recommended | Publish cohort membership and event evidence with definition/version, person ID, relevant dates, source-event linkage, synthetic provenance, and run lineage. Keep standard CDM tables and extension metadata distinguishable. | Catalog documents keys and grains; explanations can trace to evidence without treating unknown as a clinical conclusion. |
| COH-04 | Recommended | Provide at least one supported Synthea cohort and a second reusable analysis of that same cohort, alongside the standalone screening fixture. Prefer T2D with HbA1c only when supported. | Runnable examples reproduce reference counts; a documented alternative is chosen if T2D/laboratory coverage is inadequate. |
| COH-05 | Confirmed | Count unique people/events in overall totals despite overlapping groups, including COPD across tracks 2 and 6 and dementia as a cross-cutting cohort. | Union totals reconcile with distinct underlying keys rather than sums of overlapping cohort counts. |
| OUT-01 | Recommended | Publish selected outputs additively, with Synthea-to-existing-Gold key crosswalks only where proven. Default to isolated OMOP outputs; copying selected outputs into Gold requires an explicit contract. | Existing facts and consumers remain unchanged; unresolved Gold keys are reported, not guessed. |
| OUT-02 | Conditional | For any selected semantic-model, report, ontology, or agent extension, define its input grain, relationships, measures, provenance, freshness gate, and evidence-aware explanations. Use team-controlled artifacts unless shared promotion is approved. | Consumer counts reconcile to the completed OMOP run; original shared models/ontology still function unchanged. |
| OUT-03 | Confirmed | Never imply synthetic patient events caused real CMS performance or that the shared dataset measures differences between participating AMCs. | Participant examples and any selected consumer labels retain the distinction between synthetic events, fictional fixtures, and authoritative CMS aggregates. |

## 6. Assessment of all six tracks

Every candidate named below must receive a readiness-register entry. These
are design assessments, not findings from the current dataset.

| Track and complete candidate catalog | Proposed workshop use | Evidence to profile | Limit or skip |
|---|---|---|---|
| 1. Cardiometabolic and kidney health: hypertension, obesity, prediabetes, T2D, CKD, coronary disease, heart failure | Preferred initial recorded-condition cohort; add laboratory trends, medication exposure, or utilization when supported. | Condition concepts, person/event counts, HbA1c and other candidate-specific measurements, units, dates, medications, follow-up. | No CKD stage, prediabetes threshold, risk score, or disease severity inferred without a documented rule and supporting evidence. |
| 2. Hospital utilization and transitions: heart failure, COPD, pneumonia, stroke, and other supported inpatient groups | Index-discharge and subsequent-utilization exploration with a fixed educational rule. | Inpatient classification, discharge dates, transfer/overlap handling, repeat admissions, death and follow-up evidence. | Publish window, eligibility, denominator, censoring, and boundary rules first. Missing follow-up is not proof of no readmission. Do not call a simplified rule a CMS measure. Additional groups require explicit register entries. |
| 3. Cancer screening and diagnostic pathways: breast, colorectal, lung, prostate cancer | Required fictional colorectal FIT care-gap; other cancer cohorts/pathways only if supported. | For Synthea candidates: site-specific concepts, event timing, screening intent, eligibility, exclusions, coverage, and alternative screening modalities. For the fixture: approved assertions and expected results. | Do not infer screening eligibility from demographics or test intent from a procedure name. Do not extend FIT-only fixture rules to general patients. Skip unsupported cancer pathways. |
| 4. Behavioral health and substance use: depression, anxiety, alcohol-use disorder, opioid-use disorder | Recorded-diagnosis cohorts, overlap, and encounter exploration. | Recorded concepts, unique people, temporal overlap, encounters, and relevant medication evidence. | No symptom severity, treatment effectiveness, remission, or outcome claim without direct supporting evidence. |
| 5. Pain, mobility and musculoskeletal health: osteoarthritis, low-back pain, chronic pain, osteoporosis | Recorded-condition, procedure, and utilization cohorts. | Condition/procedure concepts, temporal windows, direct pain/functional observations when available. | No pain improvement, mobility gain, fracture risk, or functional status inferred from diagnoses alone. |
| 6. Respiratory health: asthma, COPD | Recorded-condition cohorts and supported medication/encounter exploration. | Condition concepts, encounter classes, medication exposure, and dated lung-function observations where available. | No severity, exacerbation, or lung-function interpretation without a supported definition and evidence; reconcile overlap with track 2. |

Dementia must also receive a cross-cutting readiness entry. A recorded
diagnosis does not establish dependence, a cognitive score, or caregiver
burden.

### Readiness register contract

| ID | Basis | Requirement | Acceptance evidence |
|---|---|---|---|
| TRK-01 | Confirmed | Retain candidate-specific population, eligibility, event, exclusion, unknown, and temporal-coverage counts, with concept-set and reference-check versions. Mark inapplicable counts explicitly. | All catalog candidates and dementia have entries, including zero-data candidates; denominator definitions accompany proportions. |
| TRK-02 | Recommended | Assign `pending_profile`, `supported`, `limited`, or `unavailable`, with reason, missing evidence, permissible demo, prohibited claims, and any dependency. | No candidate is called supported using vocabulary counts alone; `limited` entries specify exactly what can be shown. |
| TRK-03 | Confirmed | Select the strongest supported live scenarios rather than enforcing numerical minima. A small demo is not evidence of statistical adequacy. | Final live-scenario list has reference results and recorded limitations; unavailable candidates are not advertised as runnable. |
| TRK-04 | Recommended | Record the organizer's final selection and fallback before the workshop. Keep catalog assessment completion separate from live-demo acceptance. | All tracks can be assessed even if only a subset supports live work; the required screening example and a supported shared-data cohort are independently gated. |

## 7. Required screening fixture

The exact ten-person inputs, rule precedence, and expected classifications
are in [the approved worked example](omop-sample-tracks.md#track-3-worked-example-who-might-be-due-for-a-screening).
Do not redefine them in implementation.

| ID | Basis | Requirement | Acceptance evidence |
|---|---|---|---|
| FIT-01 | Confirmed | Build a repeatable, isolated fixture with dedicated identifiers and synthetic provenance. Do not attach invented events to Synthea people or existing Gold facts. | Repeat loads retain ten unique people and unchanged baseline Synthea/Gold counts. |
| FIT-02 | Confirmed | Use October 1, 2026; completed age 45-75 inclusive; explicit eligibility/exclusion; explicit coverage of October 1, 2025 through October 1, 2026; and completed, explicitly screening FIT evidence. | Age, eligibility, coverage, completion, and intent checks reproduce each fixture classification. |
| FIT-03 | Confirmed | Apply the approved precedence, with lookback `(2025-10-01, 2026-10-01]`. Ignore future events, deduplicate event IDs, and let known qualifying screening take precedence over a separate ambiguous event. | Boundary, duplicate, diagnostic-intent, ambiguous-status/intent, and qualifying-plus-ambiguous cases produce the documented outcomes. |
| FIT-04 | Confirmed | Produce 3 `up_to_date`, 2 `potential_gap`, 3 `unknown`, and 2 `not_eligible`; display the 2/5 = 40% potential-gap proportion among assessable eligible patients. | Counts sum to ten; the denominator is five, never all ten; repeated execution is identical. |
| FIT-05 | Confirmed | Resolve FIT concepts through the pinned vocabulary and route to their actual domain. Store extra eligibility, exclusion, coverage assertions, and intent evidence in documented companion data unless a verified standard representation is selected. | No invented concept IDs; explanations identify the rule and supporting or missing evidence; unknowns do not become clinical-action recommendations. |

## 8. Validation, privacy, and operational acceptance

| ID | Basis | Requirement | Acceptance evidence |
|---|---|---|---|
| VAL-01 | Recommended | Test transformation, vocabulary, cohort, and fixture behavior with focused automated checks and a repeatable live Fabric validation run before delivery. Static notebook checks alone do not establish data correctness. | Static results plus completed-run aggregate reconciliation, mapping coverage, fixture totals, and selected-cohort reference results. |
| VAL-02 | Recommended | Define `PASS`, `INFO`, and `FAIL` outcomes. Structural corruption fails the build; documented expected coverage gaps remain visible and disable or limit affected scenarios. | An unavailable candidate is not hidden by an overall pass, and its absence need not fail unrelated supported tracks. |
| VAL-03 | Confirmed | Keep business-row data out of GitHub Copilot context and outputs. Process it locally or in the approved Fabric environment; expose only schemas, technical metadata, and redacted aggregates in assistant-facing evidence. | Validation summaries contain no business-row samples; data files and credentials are not committed. Fictional fixture provenance remains explicit. |
| VAL-04 | Recommended | Use least-privilege authenticated access for the private vocabulary location. Keep tokens, SAS credentials, and signed URLs out of notebooks, logs, Git, and participant guidance. | Fabric identity can read the package without public access or embedded secrets; failure diagnostics remain redacted. |
| VAL-05 | Recommended | Measure full build time, major-stage runtime, input/output volume, and representative participant-query behavior on the selected capacity. Agree numeric targets after concurrency and schedule are known. | Recorded rehearsal results and owner-agreed limits; no unmeasured capacity/runtime promise. |
| DOC-01 | Recommended | Supply build order, configuration, table/grain/key catalog, mapping rules, scenario register, troubleshooting, reset allowlist, and a participant starter example with reference results. | A second organizer can rebuild and reproduce selected examples from the documented inputs. |
| DOC-02 | Confirmed | Document notebooks with navigable Markdown sections explaining why decisions were made and viable alternatives. Group trivial definitions and format long collections readably. | Multi-cell notebooks expose useful table-of-contents sections and explain material mapping/coverage choices. |

### Minimum behavioral test matrix

| Area | Required cases |
|---|---|
| Input package | Missing file/column, changed hash, malformed row, duplicate concept ID, missing reference, required vocabulary absent, valid corrected package. |
| Mapping | Known standard code, source-to-standard mapping, unmapped/invalid code, wrong target domain, one-to-many expansion, duplicate source event, unknown unit, missing versus zero numeric value. |
| IDs and relationships | Reordered sources, repeated build, key collision, orphan person/visit/provider reference, legitimate absent optional linkage. |
| Dates and coverage | End before start, missing end, date-only/timezone handling, future event, explicit versus event-derived coverage, incomplete follow-up. |
| Cohorts | Overlapping concept sets/tracks, inclusion and exclusion precedence, unknown evidence, fixed assessment date, no-data candidate, repeated reference result. |
| Screening | All ten approved expected classifications; exact age and lookback boundaries; partial coverage; exclusion; diagnostic versus unknown intent; ambiguous completion; qualifying plus ambiguous event; duplicate and future event. Additional edge cases are separate test fixtures, not modifications of the ten-person baseline. |
| Publication and reset | Failure midway through writes, interrupted run, stale prior validation, SQL endpoint lag, matching run IDs, retry without duplicates, allowlisted reset preserving baseline artifacts. |
| Regression | Existing baseline build and consumers unchanged; existing Gold schema/grain/key/aggregate contracts preserved; fixture never contributes to baseline quality facts. |

## 9. Proposed delivery sequence and completion gates

| Gate | Dependencies | Exit criteria |
|---|---|---|
| G1: Contract and environment | Confirm CDM/destination and target configuration | Mapping specification, input manifest, source inventory, identity/network checks, and artifact/reset allowlist agreed. |
| G2: Vocabulary and OMOP core | G1 | Required vocabularies and supporting-file integrity pass; typed mappings, crosswalks, reconciliation, and independent publication checks complete. |
| G3: Full catalog assessment | G2 | Every candidate in all six tracks plus dementia has a readiness entry and evidence-based recommendation. Not every candidate needs a runnable scenario. |
| G4: Runnable workshop examples | G2; G3 for the selected Synthea scenario | Supported Synthea cohort and reusable analysis pass reference checks; isolated screening fixture reproduces its exact expected results and safeguards. |
| G5: Workshop readiness | G3 and G4 | Regression and rebuild rehearsal pass; selected consumer integrations, if any, reconcile; documentation and final scenario/fallback selection complete; performance envelope agreed. |

The specification is complete when scope, requirement basis, acceptance
criteria, all-track assessment obligations, and unresolved implementation
decisions are documented. Implementation is complete only when G1-G5 have
evidence. Current Athena pre-load checks satisfy part of G1/G2, not those
gates in their entirety.
