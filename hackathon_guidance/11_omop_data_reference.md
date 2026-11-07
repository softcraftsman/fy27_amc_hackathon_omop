# OMOP data reference

[Learning resources and help](#learning-resources)

Use this map beside the labs, not as an additional setup checklist.
Table and column names below are checked against the current lessons and
repository declarations. They do **not** establish live publication, access,
row counts, or clinical validity.

## 1. Follow the source boundary

The core route is **shared synthetic OMOP → your read-only shortcuts →
your Dataflow Gen2 summaries → checked charts → a draft lakehouse Data Agent**.
Build only in your assigned `fw-amc-fabric-lab-participant-<seat>` workspace.
Your schema-enabled `OMOP_Learning_Lakehouse` is a learner analysis location,
not another Bronze, Silver, or Gold preparation stage.

| Source | Meaning and boundary |
|---|---|
| `HDAA-DataEngineering` / `OMOPLakehouse` | Synthea-derived synthetic recorded events, standardized to the repository's OMOP CDM 5.4 contract; not real patient outcomes |
| `vocab` | Private Athena terminology package; schema metadata may be discussed, but package files and vocabulary contents stay in approved Fabric surfaces |
| `workshop` | Derived evidence, cohort definitions, and readiness metadata; not standard CDM tables or validated clinical measures |
| `fixture` / optional `AMC_OMOP_Lab_Reference` | Separate fictional FIT teaching evidence; never a replacement for the core population |
| Synthetic Gold examples | Synthea-derived or generated analytics for optional exploration; names such as mortality or patient experience do not make them validated public measures |
| Public CMS references | Real published facility-level aggregates, separate from synthetic people; see [CMS reference](12_cms_reference.md) |
| `ops` | Technical source/build/output lineage and checks, not proof of complete care or statistical adequacy |

[Setup](02_environment_check.md) requires only `cdm.person`,
`cdm.visit_occurrence`, `cdm.condition_occurrence`, and
`workshop.candidate_readiness` shortcuts. Broader sources are
**organizer-approved Open Hack choices**, not extra core-lab shortcuts or items.
Keep shared sources read-only; shortcuts do not grant permissions or freeze versions.

Ask your coach for the approved source publication identifier/version.
Record the supplied values or **not supplied** in notebook Markdown.
Missing version notes do not mean source data is unavailable and do not direct
you to fictional data. If the source tables cannot be read, stop and ask your coach.

## 2. Know what each namespace contains

### `vocab`: terminology, not patient events

| Table | Useful schema fields | What it answers |
|---|---|---|
| `vocab.concept` | `concept_id`, `domain_id`, `vocabulary_id`, `standard_concept`, `valid_start_date`, `valid_end_date`, `invalid_reason` | What a concept represents and whether it is current/standard |
| `vocab.concept_relationship` | `concept_id_1`, `concept_id_2`, `relationship_id`, validity dates, `invalid_reason` | Declared concept mappings/relationships |
| `vocab.concept_ancestor` | `ancestor_concept_id`, `descendant_concept_id`, separation levels | Hierarchical expansion of a concept set |
| `vocab.vocabulary` | `vocabulary_id`, `vocabulary_version` | Terminology version metadata |

The transform uses active standard concepts and “Maps to” relationships.
One source event can map to multiple targets. Unmapped target concepts may
use `0`; neither a mapping nor a zero concept establishes a clinical finding.
Do not export private vocabulary rows or ask an external assistant to inspect them.

### `cdm`: standard fields, distinct grains

The first three tables are already approved in Setup. The remaining tables
are a schema map for optional organizer-approved exploration.
Identifiers describe linkage roles; never display or export person-level values.

| Table / row grain | Key columns for questions and checks |
|---|---|
| `cdm.person`: one exported synthetic person | `person_id`; birth components and demographic concept fields exist, but core summaries do not retain them |
| `cdm.visit_occurrence`: one recorded encounter | `visit_occurrence_id`, `person_id`, `visit_source_value`, `visit_concept_id`, `visit_start_date`, `visit_end_date`, `care_site_id` |
| `cdm.condition_occurrence`: source event / mapped condition target | `condition_occurrence_id`, `person_id`, `condition_concept_id`, `condition_start_date`, `condition_end_date`, `visit_occurrence_id`, `condition_source_value` |
| `cdm.drug_exposure`: source event / mapped drug target | `drug_exposure_id`, `person_id`, `drug_concept_id`, exposure start/end dates, `quantity`, `days_supply`, `dose_unit_source_value` |
| `cdm.procedure_occurrence`: source event / mapped procedure target | `procedure_occurrence_id`, `person_id`, `procedure_concept_id`, `procedure_date`, `visit_occurrence_id` |
| `cdm.measurement`: source event / mapped measurement target | `measurement_id`, `person_id`, `measurement_concept_id`, `measurement_date`, `value_as_number`, `value_source_value`, `unit_concept_id`, `unit_source_value` |
| `cdm.observation`: source event / mapped observation target | `observation_id`, `person_id`, `observation_concept_id`, `observation_date`, numeric/string/concept value fields, `unit_source_value` |
| `cdm.observation_period`: event-derived person bounds | `observation_period_id`, `person_id`, start/end dates; not proof of continuous enrollment or complete history |
| `cdm.death`: recorded death per person | `person_id`, `death_date`, `cause_concept_id`; absence does not establish survival |
| `cdm.location`, `cdm.care_site`, `cdm.provider`: context entities | Their respective ID columns; `care_site.location_id`, `provider.care_site_id`; not a validated CMS identity bridge |

Standard fields can be unpopulated by this teaching transform. Inspect schemas
and checked evidence before designing an optional question; do not assume
every declared clinical field has usable values.

### `workshop`: evidence and analysis, not new standard CDM tables

| Table | Selected columns / purpose |
|---|---|
| `workshop.terminology_map` | `vocabulary_id`, `concept_code`, `source_concept_id`, `target_concept_id`, `target_domain`; mapping grain can be one-to-many |
| `workshop.event_evidence` | `source_table`, `source_event_id`, `person_id`, `visit_occurrence_id`, `event_date`, `concept_id`, `domain_id`, `unit_source_value`; source-to-target evidence |
| `workshop.event_target_crosswalk` | `source_event_id`, `source_table`, `person_id`, `target_table`, `target_event_id`, `concept_id`; traces mapped outputs |
| `workshop.coverage_assertion` | `person_id`, `coverage_basis`, `screening_coverage_proven`; event-derived bounds do not prove screening coverage |
| `workshop.concept_set` | `track`, `candidate`, `concept_id`, `domain_id`, `definition_version`, `vocabulary_version` |
| `workshop.cohort_membership` | `track`, `candidate`, `person_id`, `index_date`, `recorded_condition_events`, `assessment_date`, `definition_version`; one candidate/person membership |
| `workshop.candidate_evidence_inventory` | Candidate, source/domain/concept/unit groups with `people_with_recorded_evidence`, `recorded_source_events`, evidence dates; availability, not disease-specific completeness |

Count **distinct source events** when asking about source-event volume; target
row counts can expand after mapping. The transform also quarantines reversed
event intervals and records reconciliation counts. Do not repair shared data.
Optional crosswalks are technical lineage, not permission to join fictional
people, infer real patient identity, or attribute CMS performance to synthetic events.

### Candidate readiness register

`workshop.candidate_readiness` has one row per **track/candidate pair**.

| Columns | Interpretation |
|---|---|
| `track`, `candidate`, `population`, `concept_count`, `person_count` | Candidate and recorded-diagnosis coverage; `population` repeats the shared population, not a candidate denominator to sum |
| `event_count`, `inpatient_visit_count`, `first_evidence`, `last_evidence`, `assessment_date` | Recorded evidence scope and assessment cutoff |
| `readiness`, `reason`, `count_basis` | `supported`, `limited`, or `unavailable` for the declared exploration, not clinical validation |
| `eligibility_count`, `exclusion_count`, `unknown_eligibility_count` | Declared but null in this transform: clinical eligibility/exclusions are not assessed |
| `permissible_demo`, `missing_evidence`, `prohibited_claims`, `dependency` | Boundaries and organizer-review needs |
| `definition_version`, `reference_check_version` | Definition/check versions, not the learner's analysis refresh ID |

Candidate populations overlap. Never sum `person_count` across candidates
and call the result unique people, or use null eligibility counts as zeros.
An unavailable candidate is not a reason to replace core-lab data with FIT.

### `fixture`: the exact controlled FIT example

Optional fictional outputs include `fixture.screening_assessment`
(`person_id`, `assessment_date`, `classification`, `reason`, `provenance`),
`fixture.screening_summary` (`classification`, `count`), and
`fixture.screening_gap_proportion`
(`numerator`, `denominator`, `proportion`, `denominator_basis`, `provenance`).

The declared teaching answer is **2 potential gaps / 5 assessable people = 40%**.
The denominator includes up-to-date and potential-gap classifications, not
unknown or not-eligible classifications. This is a fixture assertion, not
screening eligibility inferred for Synthea. The optional
`AMC_OMOP_Lab_Reference` is not required in Labs 1–4.
Never join fixture people to Synthea or Gold people.

### `ops`: technical publication evidence

Organizers can review `ops.publication_state` for completed publication,
`ops.source_inventory` for source `table_name`, `delta_version`, `row_count`,
`schema_json`, and `assessment_date`, and `ops.output_inventory` for
`schema_name`, `table_name`, `row_count`, `delta_version`, and `run_id`.
`ops.validation` records `check_name`, `invalid_count`, and `status`;
`ops.build_summary` records the build `run_id`, ETL/CDM versions, assessment
date, timing, and check count. These are organizer technical checks, not
additional participant setup requirements or a live-status claim here.

## 3. Interpret dates, units, and counts before making a claim

- Core ratio: **recorded visits / all exported people**, including people
  without visits. Units are visits per person, not percent or an annual rate.
- Empty population: ratio is **null/undefined**. People present with no visits:
  ratio is **zero**, people with visits is zero, and the type table is empty.
- `visit_source_value` is raw source grouping, not a clinical phenotype.
  Keep **null and empty string distinct**; null means unknown, not a new
  inferred clinical category.
- Encounter dates, cohort `assessment_date`, source publication/version,
  and learner `generated_at_utc` mean different things. Generation time is
  **not encounter time**.
- Measurement comparisons need matching concepts, units, and evidence
  windows. Do not pool values with unknown or incompatible units.
- Missing events do not prove no care; diagnoses do not prove severity,
  screening eligibility, complete follow-up, causation, or readmission rates.

## 4. Carry evidence through the build chain

`lab` is your local output schema, not a shared source namespace.

| Saved table / grain | Exact columns |
|---|---|
| `lab.population_summary`: exactly one global row per replacement refresh | `total_people`, `recorded_visits`, `people_with_visits`, `visits_per_person`, `denominator_basis`, `analysis_run_id`, `generated_at_utc` |
| `lab.visits_by_type`: one row per raw `visit_source_value` | `visit_source_value`, `recorded_visits`, `analysis_run_id`, `generated_at_utc` |

Counts are Whole Number; the nullable ratio is Decimal Number; denominator
and run ID are Text; generation time is Date/Time interpreted as UTC.
Both tables share refresh metadata but have **independent grains**.
Do not join them, repeat/sum population across types, or derive distinct
people from type counts. Source publication/version is in notebook notes,
not a column in these summaries. The two replacements are not atomic:
an interrupted refresh needs the complete Lab 2 recovery and new checks.

## Checks and checkpoint

| Lab | Question/check supported by this map |
|---|---|
| [Lab 1](03_lab1_omop_notebook.md) | Copilot-assisted Spark SQL describes person/visit schemas; six checks cover null/duplicate person IDs, null/duplicate visit IDs, null visit person IDs, and unmatched visit people; reconcile all-people aggregates and raw type counts before displaying them |
| [Lab 2](04_lab2_omop_analytical_tables.md) | Dataflow Gen2 saves the two local summaries; compare to independently recalculated source totals and both directions of raw type counts, with matching run/time labels |
| [Lab 3](05_lab3_omop_notebook_charts.md) | Read saved summaries only through `spark.sql`; Python assertions check grain, ratio, metadata, categories, and reconciliation before bounded charts and saved Markdown findings |
| [Lab 4](06_lab4_omop_data_agent.md) | Select only those two saved tables; lakehouse SQL endpoint/T-SQL answers must match the independently checked notebook answer key; refuse unsupported time/facility/outcome questions |

All six Lab 1 key checks must pass. Stop failed checks; do not deduplicate,
change source permissions, or invent replacement data. Keep business rows,
identifiers, private vocabulary, credentials, and row-bearing diagnostics
out of Git and external assistants. Share only code/schema summaries and
approved aggregates.

## Learning resources

- [Setup and approved shortcuts](02_environment_check.md)
- [Open Hack kickoff](07_open_hack_kickoff.md), [Architecture](09_architecture.md),
  and [CMS reference](12_cms_reference.md)
- [OMOP CDM 5.4 documentation](https://ohdsi.github.io/CommonDataModel/cdm54.html)
- [Lakehouse schemas](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-schemas)
- Repository evidence: `organizer\tools\omop_workshop.py` (`SCHEMAS`,
  `VOCAB_SCHEMAS`); `organizer\tools\omop_spark.py` (`terminology_map`,
  `clinical_events`, `scenarios`, `fixture`, `ready`, `build`).
  Core output contracts and checks come from current Labs 1–4.

**Next reference:** [12 CMS reference](12_cms_reference.md)
