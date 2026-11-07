# OMOP data reference

[Learning resources and help](#learning-resources)

**Goal:** Choose the right evidence, grain, and provenance for an OMOP
notebook, analytical table, chart, or lakehouse-backed data agent.

**Time:** 10–15 minutes initially; return whenever you need a definition.

**You build:** A defensible evidence checklist, not another shared platform.

**You need:** [Environment check](02_environment_check.md) for runtime
access; otherwise this page can be read independently at any time.

## 1. Follow the source boundary

The primary teaching source is the schema-enabled `OMOPLakehouse` in
the facilitator-designated shared workspace (**HDAA-DataEngineering** in this
deployment). Its implementation targets **OMOP CDM 5.4**, version
`omop-workshop-v1`. It is a selected CDM teaching subset, not the complete
CDM or an installed OHDSI analysis stack.

The sample uses the pinned Athena vocabulary release **v5.0 29-AUG-26**;
CDM and vocabulary versions are independent. Record the source/version
information supplied for your session. Synthea population and cohort counts
come from your notebook checks, not fixed totals in this reference.

Participants read approved shared tables through **OneLake shortcuts in their
own schema-enabled lakehouse**, which is their notebook's default. Core labs
read people/visits without creating copied tables; optional team-derived
outputs belong in a separate local `lab` schema. Never write through shortcuts or to `OMOPLakehouse`
or shared Gold, change permissions/networking, generate more source data,
or run a shared build/reset as a lab repair.

| Source family | What it is | Boundary |
|---|---|---|
| Original Synthea / Silver `synthea` | Synthetic exported people, visits, and recorded clinical events | Upstream context; the workshop pins Delta versions rather than silently following new data. No claim to real patients or AMC performance. |
| Athena vocabulary / `vocab` | Governed terminology and mapping relationships | Technical schemas and mapping concepts may be discussed; do not copy private package files into team storage or send row samples to external AI. |
| OMOP `cdm` | Standard-column representations of the pinned Synthea export | Recorded evidence, not complete history or clinical eligibility. |
| OMOP `workshop` | Explicit nonstandard companion evidence and analyses | Carries lineage, definition versions, limitations, and proposed selection. |
| OMOP `fixture` | Independently invented FIT example | Ten fictional people; never joined to Synthea or existing Gold. |
| OMOP `ops` | Publication, inventory, and validation metadata | Technical readiness evidence; COMPLETE is not clinical/scenario approval. |
| Existing Gold / CMS | Separate conformed analytics and authoritative published facility reference | Context only in this learning path. Do not invent causal patient-to-CMS comparisons or import old readmission formulas as the OMOP baseline. See [CMS reference](12_cms_reference.md). |

## 2. Know what each namespace contains

### `vocab`: terminology, not patient events

All twelve supplied Athena files have corresponding lowercase tables:

- `concept`: `concept_id`, `concept_name`, `domain_id`, `vocabulary_id`,
  `concept_class_id`, `standard_concept`, `concept_code`,
  `valid_start_date`, `valid_end_date`, `invalid_reason`.
- `concept_relationship`: `concept_id_1`, `concept_id_2`, `relationship_id`,
  validity dates, invalid reason. Valid `Maps to` links resolve source codes.
- `concept_ancestor`: ancestor/descendant IDs and min/max separation levels.
- `concept_class`, `concept_synonym`, `domain`, `relationship`, `vocabulary`:
  terminology structure, labels, and release context.
- `drug_strength`, `pack_content`: drug/pack terminology attributes.
- `concept_metadata`, `concept_relationship_metadata`: supplied metadata;
  headers are retained and concept references explicitly typed. Do not
  assume an invented common payload schema for these two tables.

Match a source by **vocabulary plus code**, never by a plausible description.
The build unions direct active standard concepts and valid `Maps to` targets,
deduplicates targets, and routes by the **standard concept's domain**.
One source event can produce multiple standard targets. Unsupported domains
are reported, not forced into a convenient table.

`*_source_value` preserves exported text/code; `*_source_concept_id` identifies
the source concept when resolved; `*_concept_id` is the standard target.
Concept ID `0` is unknown/unmapped—not a negative test or absent diagnosis.
The pinned assessment date controls concept validity.

### `cdm`: standard fields, distinct grains

| Table | Grain / key | Fields useful for learning |
|---|---|---|
| `person` | One exported person; `person_id` | `year_of_birth`, `month_of_birth`, `day_of_birth`, demographic concept/source fields, `person_source_value`. Date-only birth does not invent a birth time. |
| `death` | One recorded death per person; `person_id` | `death_date`; no invented cause. |
| `location` | One generated location ID per source patient location record; `location_id` | City/state/ZIP/address when supplied; not a unique-facility dimension. |
| `provider` | One exported provider; `provider_id` | `care_site_id`, `provider_source_value`; no invented specialty concept. |
| `care_site` | One exported organization; `care_site_id` | `care_site_name`, `care_site_source_value`. |
| `visit_occurrence` | One exported encounter; `visit_occurrence_id` | `person_id`, `visit_concept_id`, `visit_source_value`, start/end dates, nullable provider/care-site links. |
| `observation_period` | One event-derived period per person with recorded visits; `observation_period_id` | `person_id`, `observation_period_start_date`, `observation_period_end_date`; not proof of complete history. |
| `condition_occurrence` | One source event/standard target; `condition_occurrence_id` | `person_id`, `condition_concept_id`, `condition_start_date`, `condition_source_value`, `visit_occurrence_id`. |
| `drug_exposure` | One source event/standard target; `drug_exposure_id` | `drug_concept_id`, start/end dates, `drug_source_value`; includes mapped medication/immunization evidence, not adherence. |
| `procedure_occurrence` | One source event/standard target; `procedure_occurrence_id` | `procedure_concept_id`, `procedure_date`, `procedure_source_value`. |
| `measurement` | One source event/standard target; `measurement_id` | `measurement_concept_id`, `measurement_date`, `value_as_number`, `value_source_value`, `unit_source_value`, `unit_concept_id`. |
| `observation` | One source event/standard target; `observation_id` | `observation_concept_id`, `observation_date`, `value_as_number`, `value_as_string`, source value/unit fields. |

Integer identifiers are widened to Spark `long`; dates are Spark `date`.
Nullable CDM fields remain nullable. Standard tables do not carry invented
workshop provenance columns; use companion evidence for lineage.

### `workshop`: evidence and analysis, not new standard CDM tables

| Tables | Purpose / grain |
|---|---|
| `terminology_map` | Vocabulary/code to source concept, standard target concept, and target domain; mapping expansion is possible. |
| `person_crosswalk`, `visit_crosswalk` | Explicit Synthea person/encounter identifiers to OMOP IDs. No fixture links. |
| `event_evidence` | Source event/mapped-target evidence: `source_event_id`, `source_table`, `person_id`, nullable `visit_occurrence_id`, `event_date`, `event_datetime`, `end_datetime`, `source_code`, `vocabulary_id`, `source_value`, `unit_source_value`, `fallback_domain`, `source_concept_id`, `concept_id`, `domain_id`, `unit_concept_id`. |
| `event_target_crosswalk` | Source event to target table/event ID; several targets need not mean several independent source events. |
| `coverage_assertion` | Per-person `coverage_basis=event_derived_not_complete_history`, `screening_coverage_proven=false`. |
| `candidate_catalog`, `concept_set` | Candidate seed vocabulary/codes and resolved standard concepts/descendants. Concept-set rows include `definition_version` and `vocabulary_version`; educational definitions are not validated phenotypes. |
| `cohort_membership` | Unique `(track, candidate, person_id)`; `index_date`, `recorded_condition_events`, `assessment_date`, `definition_version`. Historical recorded diagnosis, not alive/eligible/severe/current disease. |
| `cohort_evidence` | Supporting track/candidate, person, source event/table, event date, concept/domain, and visit links. |
| `candidate_readiness` | One `(track, candidate)` aggregate register; full schema below. |
| `candidate_evidence_inventory` | Track/candidate × source table × mapped domain × concept × unit availability. |
| `overall_cohort_totals` | Distinct `unique_people`, `unique_source_events` across overlapping candidate evidence; not the sum of register counts. |
| `selected_cohort`, `scenario_selection` | Membership reused for the proposed supported track-1 selection; review status is explicit. |
| `selected_cohort_utilization`, `selected_cohort_lab_coverage` | Recorded visits by year/class and HbA1c evidence availability by unit; no clinical outcome thresholds. |
| `gold_patient_crosswalk` | Synthea-only source-identifier link to existing Gold patient keys, with verified/unresolved status. Not authorization to join fictional people or claim comparable outcomes. |

The candidate evidence inventory columns are `track`, `candidate`,
`source_table`, `domain_id`, `concept_id`, `unit_source_value`,
`people_with_recorded_evidence`, `recorded_source_events`, `first_evidence`,
`last_evidence`, `evidence_scope`, `definition_version`. Its scope is
person-linked availability, not disease-specific or complete history.
Do not sum counts across overlapping concepts, units, sources, or tracks.

### Candidate readiness register

The core setup shortcuts `workshop.candidate_readiness` without copying it.
The optional frozen reference also contains an unchanged copy at
`AMC_OMOP_Lab_Reference.lab.candidate_readiness`:

| Column | Spark type | Interpretation |
|---|---|---|
| `track` | int | Preparation track; dementia is track 0. |
| `candidate` | string | Candidate code, unique with track. |
| `population` | long | Overall Synthea OMOP population, repeated across register rows. |
| `concept_count` | long | Resolved condition concept-set count. |
| `person_count` | long | Distinct people with recorded matching conditions. |
| `event_count` | long | Distinct matching condition source events. |
| `inpatient_visit_count` | long | Distinct recorded inpatient visits linked to cohort people; not a readmission denominator. |
| `first_evidence` | date | Earliest matching condition evidence. |
| `last_evidence` | date | Latest matching condition evidence. |
| `readiness` | string | `supported`, `limited`, or `unavailable`. |
| `reason` | string | Explanation of support/limits. |
| `assessment_date` | date | Pinned Synthea assessment date; do not assume the fixture date. |
| `eligibility_count` | long, nullable | Not assessed; null, not zero. |
| `exclusion_count` | long, nullable | Not assessed; null, not zero. |
| `unknown_eligibility_count` | long, nullable | Not assessed; null, not zero. |
| `count_basis` | string | Recorded diagnosis; eligibility/exclusions not assessed. |
| `prohibited_claims` | string | Explicit claim boundaries. |
| `definition_version` | string | Definition lineage. |
| `reference_check_version` | string | Reference-check lineage. |
| `permissible_demo` | string | Allowed recorded-evidence exploration. |
| `missing_evidence` | string | Missing support that must not be inferred. |
| `dependency` | string | Organizer review of recorded evidence and selected rules. |

There are **26 catalog pairs**, not 26 mutually exclusive populations:

| Track | Candidates |
|---|---|
| 1 — cardiometabolic/kidney | hypertension, obesity, prediabetes, t2d, ckd, coronary_disease, heart_failure |
| 2 — hospital utilization | heart_failure, copd, pneumonia, stroke |
| 3 — cancer pathways | breast_cancer, colorectal_cancer, lung_cancer, prostate_cancer |
| 4 — behavioral health | depression, anxiety, alcohol_use_disorder, opioid_use_disorder |
| 5 — musculoskeletal | osteoarthritis, low_back_pain, chronic_pain, osteoporosis |
| 6 — respiratory | asthma, copd |
| 0 — cross-cutting | dementia |

No universal numeric minimum is imposed. Missing resolved concepts or
recorded cases makes a candidate unavailable; tracks 2/3 are limited to
documented recorded-diagnosis/utilization exploration even when cases exist.
Other supported statuses still do not establish clinical adequacy.

The register and the fictional FIT fixture have different populations,
provenance, and grains. Do not join them on dates, classification, person,
track, or candidate. Do not sum overlapping population/people/event counts.

### `fixture`: the exact controlled FIT example

| Tables | Meaning |
|---|---|
| `person`, `observation_period` | Ten fictional people and explicitly asserted coverage, independent of Synthea. |
| `screening_evidence` | `person_id`, `eligibility`, `coverage_start`, `coverage_end`, `expected_classification`, `provenance`. |
| `screening_events` | `person_id`, `source_event_id`, `event_date`, `intent`, `status`, `concept_id`, `domain_id`, `provenance`; preserves the duplicate teaching input. |
| `measurement`, `observation`, `procedure_occurrence` | Deduplicated clinical representation routed to the verified FIT standard domain. Other fixture destinations are empty but inventoried. |
| `screening_assessment` | One person/date; `person_id`, `assessment_date`, `classification`, `reason`, `provenance`. |
| `screening_summary` | `classification`, `count`. |
| `screening_gap_proportion` | `numerator`, `denominator`, `proportion`, `denominator_basis`, `provenance`. |

The fictional rule assesses **2026-10-01**, ages 45–75 inclusive, explicit
eligibility, and coverage of **2025-10-01 through 2026-10-01**. A qualifying
completed screening FIT is **after** 2025-10-01 and **on/before** 2026-10-01.
Age alone is insufficient. Apply rules in this order:

1. Outside age range or explicitly excluded → `not_eligible`.
2. Unknown eligibility or incomplete coverage → `unknown`.
3. Completed screening FIT in-window → `up_to_date`.
4. Otherwise, in-window FIT with unresolved intent/completion → `unknown`.
5. Otherwise → `potential_gap`.

Explicitly diagnostic testing does not qualify as screening. Known qualifying
screening takes precedence over separate ambiguous evidence; future events
are ignored. Identical event IDs/content are deduplicated; conflicting
duplicates fail rather than being guessed away.

| Exact fictional reference | Value |
|---|---|
| People / assessment rows | 10 / 10 |
| `up_to_date` | 3 |
| `potential_gap` | 2 |
| `unknown` | 3 |
| `not_eligible` | 2 |
| Assessable eligible | 5 (`up_to_date` + `potential_gap`) |
| Potential-gap proportion | 2 / 5 = **40%**, not 2 / 10 |
| Assessment provenance | `fictional_fit_v1` |

This is an optional known-answer exercise, not a required Lab 1-4 output.
If you explore it, retain `fictional_fit_v1` as the source definition version
and keep the fixture separate from the core people/visits summaries.

Boundary examples: DEMO-003's test on the excluded lower boundary does not
qualify; DEMO-004's test the next day and DEMO-005's test on assessment day
qualify. DEMO-006 lacks full coverage, DEMO-007 has unknown eligibility, and
DEMO-008 has unknown test intent. DEMO-009 is too young despite its eligibility
flag; DEMO-010 is explicitly excluded. DEMO-001's duplicated test does not
create a second person or assessment.

These are fabricated fixture definitions, not clinical/general screening
claims. Other screening methods and intervals are out of scope. Never apply
the FIT-only rule to Synthea or treat `unknown` as a negative result.

### `ops`: technical publication evidence

| Table | Key fields / use |
|---|---|
| `publication_state` | `run_id`, `sequence`, `state`, `etl_version`; newest sequence must be COMPLETE, not an older successful run. |
| `output_inventory` | `schema_name`, `table_name`, `row_count`, `delta_version`, `run_id`; exact required outputs, no missing/duplicate/extra entries, all current run. |
| `source_inventory` | `table_name`, `delta_version`, `row_count`, `schema_json`, `assessment_date`; pinned upstream versions and schemas. |
| `validation` | `check_name`, `invalid_count`, `status`; structural failures block publication; INFO is not automatically a failure. |
| `build_summary` | `run_id`, `etl_version`, `cdm_version`, `assessment_date`, `elapsed_seconds`, `validation_checks`. |
| `stage_timings` | `stage_name`, `elapsed_seconds`; major build stages. |
| `conditions_reconciliation`, `medications_reconciliation`, `immunizations_reconciliation`, `procedures_reconciliation`, `observations_reconciliation` | Source/vocabulary/domain counts: raw, deduplicated, distinct source events, mapped rows, unmapped rows. Raw/deduplicated counts are repeated across grouped rows; do not sum them blindly. |

The organizer's publication gate (used to prepare the lab tables)
checks required outputs, Delta versions, and commit `userMetadata` run lineage,
including empty tables. It pins reads and rechecks the source before/after
derivation and writes. This is more than checking that a table exists.
Participants do not run it; they read approved source shortcuts. Lab 2's
learner-owned summaries are separate outputs, not the organizer's frozen fixture.

## 3. Interpret dates, units, and counts before making a claim

- Timestamps are normalized to UTC. Date-only inputs may be represented at
  midnight; that does not establish observed time precision.
- Missing visit/drug end dates can use the start date as a teaching
  representation. That is not proven duration, discharge, or adherence.
- Measurement units use exact UCUM matching; source units/results are
  retained. There are **no unit conversions**. Numeric parsing preserves
  zero; nonnumeric values remain unparsed, not normal.
- Condition membership is historical recorded evidence on/before assessment.
  It does not establish remission, severity, certainty, survival, complete
  follow-up, or screening eligibility.
- Distinct people, distinct source events, standard target rows, and grouped
  availability counts have different grains. Overlapping tracks are not
  additive. Identical exported business content is deduplicated; truly
  different events with identical export contents cannot be distinguished.
- Dementia evidence does not establish cognitive score, dependence, or
  caregiver burden. Recorded utilization does not establish a validated
  readmission metric. Cancer diagnosis does not establish screening intent.

## 4. Carry evidence through the build chain

| Stage | What learners construct | Validation to preserve |
|---|---|---|
| [Lab 1 notebook](03_lab1_omop_notebook.md) | Read-only exploration of OMOP shortcuts | Unique/matching people and visit keys; aggregate counts; source publication recorded. |
| [Lab 2 analytical tables](04_lab2_omop_analytical_tables.md) | One population summary and a visit-type summary in the local `lab` schema | Visits / all people; unknown types retained; checked totals and matching analysis run IDs. |
| [Lab 3 notebook charts](05_lab3_omop_notebook_charts.md) | Visuals and explanation from saved summaries | Totals reconcile; empty data and unknowns are explicit; source/denominator notes remain visible. |
| [Lab 4 lakehouse data agent](06_lab4_omop_data_agent.md) | Grounded answers over the two summary tables | Same checked definitions; no joins between independent grains, fabricated evidence, or clinical action. |

## Checks and checkpoint

Before handing off, can you state the source publication, population, grain,
assessment date, numerator/denominator, units, missing evidence, and prohibited
claim for every visual or agent answer? Can another learner reproduce the
people/visit checks and distinguish them from optional fictional examples?

**Fallback:** If a publication is unavailable, use the fabricated reference
for a rule walkthrough and mark runtime validation **not run**. If a Synthea
candidate lacks support, keep it unavailable and seek organizer review; do not
invent counts, generate replacements, or substitute the FIT fixture.

**Return to:** [Lab 1](03_lab1_omop_notebook.md) ·
[Open-hack kickoff](07_open_hack_kickoff.md) ·
[Challenges](08_open_hack_challenges.md) ·
[Architecture](09_architecture.md) · [Foundry stretch](10_foundry_stretch.md)  
**Previous reference:** [10 Foundry stretch](10_foundry_stretch.md)  
**Next reference:** [12 CMS reference](12_cms_reference.md)  
**Start:** [01 Introduction](01_intro.md)

## Learning resources

- [Lab 1](03_lab1_omop_notebook.md) demonstrates aggregate checks over the shortcuts.
- [Architecture](09_architecture.md) locates OMOP in the broader Fabric solution.
- [Challenges](08_open_hack_challenges.md) connects tables to bounded questions.
- Ask your coach when a column, mapping, or missing value does not support the
  interpretation you need. Do not invent clinical meaning from a field name.
