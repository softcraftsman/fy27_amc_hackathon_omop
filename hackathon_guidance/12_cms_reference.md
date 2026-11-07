# CMS Reference: Explore Public Measures in Fabric

[Learning resources and help](#learning-resources)

CMS is an **optional organizer-approved Open Hack source**, not the source
for Labs 1–4. Those labs use synthetic OMOP and your two local summaries.
This reference describes repository ingestion and transformation contracts;
it does **not** verify live source access, the deployed release, current row
counts, or a successful refresh. Ask your coach which published sources
and release are approved before choosing a CMS question.

## What the sources represent

The repository ingests six official **CMS Provider Data Catalog**
hospital datasets. These are real public **facility-level published
aggregates**, not synthetic people or patient-level records.

| Dataset key / CMS catalog ID | Fields the ingestion contract requires for analysis |
|---|---|
| `hospital_general_information` / `xubh-q36u` | Facility identity, hospital type/ownership, `Hospital overall rating`, rating footnote |
| `hcahps_hospital` / `dgck-syfz` | HCAHPS measure/question, linear mean, answer percent, patient survey star rating, percent/star footnotes, completed surveys, start/end dates |
| `complications_deaths_hospital` / `ynj2-r877` | Measure ID/name, score, denominator, national comparison, lower/higher estimates, footnote, start/end dates |
| `unplanned_hospital_visits` / `632h-zaca` | Measure ID/name, score, denominator, national comparison, lower/higher estimates, footnote, start/end dates |
| `healthcare_associated_infections` / `77hc-ibv8` | Measure ID/name, score, national comparison, footnote, start/end dates |
| `timely_effective_care` / `yv7e-xc69` | Measure ID/name, score, sample, footnote, start/end dates |

Every input requires `Facility ID`, `Facility Name`, and `State`.
Catalog IDs describe the configured inventory, not a pinned publication.
Ingestion resolves CMS metadata/distributions or reads a reviewed immutable
staged package. Required-column, release-pin, and integrity checks are
declared in code; neither route makes a missing/suppressed score zero.

### Table and provenance map

| Location / grain | Useful columns and interpretation |
|---|---|
| Bronze CMS manifest: one ingested dataset entry | `dataset_key`, `dataset_id`, `title`, `released`, `modified`, `download_url`, `data_dictionary_url`, `sha256`, `ingestion_mode`, `staged_package`; source and file lineage |
| Silver `cms.<dataset_key>`: normalized source rows | Snake-case versions of input fields; `source_system`, `source_dataset`, `source_release`, `is_synthetic`, `generation_version`, `loaded_at` |
| Silver `cms.measure_results`: facility/measure/period/source result | `facility_id`, `facility_name`, `state`, `measure_id`, `measure_name`, `cms_domain`, `score_raw`, `score_numeric`, `denominator`, `compared_to_national`, `lower_estimate`, `higher_estimate`, `footnote`, `start_date`, `end_date`, source/provenance fields |
| Silver `reference.cms_measure_catalog`: measure/domain definition | `measure_id`, `measure_name`, `cms_domain`, `source_dataset`, `source_release`, `directionality`, `measure_weight`, `benchmark_method`, provenance |
| Gold `benchmark.fact_cms_measure_result`: published result with technical keys | `measure_result_key`, `measure_key`, nullable `facility_key`, `cms_provider_id`, `measure_id`, `cms_domain`, score/denominator/estimate/date fields, `source_release`, `source_dataset_detail`, provenance |
| Gold `benchmark.fact_cms_benchmark`: measure/domain/period/release/scope/geography distribution | `measure_id`, `cms_domain`, `benchmark_scope`, `benchmark_geography`, `start_date`, `end_date`, `source_release`, `facility_count`, `average_value`, `p25_value`, `median_value`, `p75_value`, `benchmark_target` |
| Gold `scorecard.fact_star_rating_scorecard`: facility-level blended teaching scorecard | `published_overall_star_score`, `calculated_overall_star_score`, `overall_star_score`, `overall_star_score_source`, `scenario_score`, `source_release`, `source_release_set`, `contributing_release_count`, `available_group_count` |

CMS source/result transforms declare `source_system = CMS Provider Data Catalog`
and `is_synthetic = false`. Distribution benchmarks are **CMS-derived**, not
CMS-published national statistics. The scorecard is **CMS + Derived scenario**:
it mixes published values and demo calculations and must not be labeled
an official CMS star-rating calculation.

### Scores, units, missingness, and dates

- The common result table casts a cleaned score string to numeric; it has
  **no universal unit column**. `score_numeric` is not automatically a
  percentage. Identify the measure's unit and specification using its
  approved CMS data dictionary before comparing, charting, or calculating.
- HCAHPS combines linear mean, answer percent, then patient survey star rating
  using `coalesce` in that order. These are different score kinds, not
  interchangeable units. The selection occurs on strings before numeric
  conversion; a present nonnumeric first value can still yield a null numeric
  score. Check the normalized source fields and dictionary, not just the
  generic numeric field.
- The generic `denominator` comes from completed surveys for HCAHPS,
  `Denominator` for complications/unplanned visits, or `Sample` for
  timely/effective care. It is null for general information and HAI in this
  common transform. It is **not all OMOP people** and is not a universal
  rate denominator.
- Silver trims strings and normalizes empty/“Not Available”/“Not Applicable”/
  “N/A”/null tokens to null. `score_raw` is therefore a **normalized** value,
  not a byte-for-byte original. Consult original approved source metadata
  and footnotes for suppression or unavailable results; never impute zero.
  This differs from the core OMOP labs, which preserve raw null and empty
  `visit_source_value` groups separately.
- `source_release` is publication metadata, while `start_date`/`end_date`
  normally describe the reported measure period. For the transformed hospital
  overall rating, `end_date` is assigned from its release and `start_date` is
  null: do not call that an encounter window.
- `loaded_at` is ingestion/transform time. Core-lab `generated_at_utc` is
  learner output-generation time. Neither is a date of care.
- Domain and `directionality` are repository classifications, not a substitute
  for the CMS specification. The current catalog transform has explicit
  lower/not-directional cases and defaults other measures to higher-is-better;
  independently confirm direction before calling a result better or worse.

## Explore a measure with SQL or a notebook

Choose a bounded question such as **“For one approved measure, period, and
release, how many facility results have a numeric score, and how many do not?”**
This is a completeness question, not a patient outcome or national patient rate.
Use only a coach-approved source in an approved Fabric surface; this page
does not instruct you to add shortcuts or create additional items.

1. Describe the approved table schema before querying. In Spark, for example,
   `DESCRIBE TABLE cms.measure_results` is valid only when that is the approved
   table in your current lakehouse. Do not assume it exists in your learner
   lakehouse.
2. Confirm the measure ID, dataset, release, dates, score kind/unit, footnotes,
   and source provenance with your coach. If publication/version was not
   supplied, record **not supplied**; do not guess or switch to fictional data.
3. Check result grain using facility ID, measure ID, period, and source dataset.
   Compare only the same measure/unit/period/release. Do not count result rows
   across multiple measures as unique facilities.
4. Compute only bounded approved aggregates. Include missing-score counts
   and retained-source counts; exclusion of nonnumeric values changes coverage.
   Keep data-bearing diagnostics and detailed results inside Fabric.
5. Save the checked expected result and limitations in notebook Markdown
   before asking an agent. No counts are hardcoded in this reference.

For Gold distributions, `facility_count` is the count of retained numeric
result rows in the group, not a patient count or survey-response denominator.
The code computes unweighted facility-row means and approximate quartiles
for national and configured-state scopes. These do not reproduce a
patient-weighted CMS national rate. `benchmark_target` uses p25 for
lower-is-better and p75 for higher-is-better, otherwise null; it is a
repository demo target, not a CMS recommendation.

## Optional lakehouse Data Agent

The core [Lab 4 agent](06_lab4_omop_data_agent.md) must remain scoped to
`lab.population_summary` and `lab.visits_by_type`; do not add CMS to it to
answer an unsupported facility question.

For a separate organizer-approved Open Hack route, use the approved CMS
table selection and permissions. Explain table grains, release/period,
score units, suppression, and calculated-versus-published provenance in
instructions. A lakehouse-backed agent uses the SQL analytics endpoint;
Spark notebook checks do not establish its SQL synchronization or access.
Verify answers against independently checked aggregates. If execution or
source access is unavailable, label it **not tested**, never passed.

Useful checks include:

- “What measure, period, release, and unit support this comparison?”
- “How many results lack numeric scores, and how does that affect coverage?”
- “Is this benchmark CMS-published or calculated from facility results?”
- “Does this prove that synthetic patients caused the facility result?”
  Expected boundary: **no**.

## Keep CMS and synthetic evidence distinct

The repository's facility crosswalk supports technical reference linkage.
Gold public results can retain `cms_provider_id` while `facility_key` is
null when there is no synthetic facility match. A match does not connect
real patients to synthetic people, establish equivalent populations, or
validate causal analysis.

Synthetic Gold facts such as `quality.fact_readmission`,
`quality.fact_hcahps`, or access examples are teaching outputs, not
the CMS source datasets. Fictional FIT assessments are a third, separate
population. Never join fixture people to Synthea/Gold people, blend synthetic
event counts into public denominators, or claim synthetic events caused
published CMS performance.

In the scorecard, distinguish `overall_star_score_source` values
**CMS published** and **Demo calculated**. The blend prefers the published
score when present. `scenario_score` adds a capped teaching adjustment; it
is not a forecast, an intervention effect, or an official rating.
`source_release_set` and `contributing_release_count` expose potentially
mixed dataset releases; a single maximum release is not proof that all
contributing measures share a publication or reporting period.

## A flexible demonstration check

Before a CMS demo, confirm:

- The coach approved the source/access and supplied release notes, or your
  notes explicitly say **not supplied**.
- Your question uses a verified measure, unit, period, result grain, and
  appropriate coverage/denominator, with missing/suppressed results explained.
- The numeric answer is independently checked; an agent did not invent its
  own answer key.
- Public results, derived facility distributions, synthetic Gold facts, and
  fictional FIT evidence are labeled separately.
- The explanation avoids clinical advice, patient identity linkage,
  unsupported rates, and causal claims.

Do not change source resources, permissions, capacity, or shared tables to
recover a failed read. Ask your coach. Source rows, private vocabulary,
credentials, and row-bearing diagnostics stay out of Git and external assistants.

## Learning resources

- [CMS Provider Data Catalog](https://data.cms.gov/provider-data/)
- [OMOP data reference](11_omop_data_reference.md)
- [Open Hack kickoff](07_open_hack_kickoff.md) and [Architecture](09_architecture.md)
- Repository evidence: `fabric_workspace\03 - Ingest CMS Data to Bronze.Notebook\notebook-content.py`
  (`CMS_DATASETS`, `REQUIRED_COLUMNS`, manifest);
  `04 - Build Source-Separated Silver.Notebook\notebook-content.py`
  (`clean_strings`, `common_result`, source-specific projections, catalog);
  `05 - Build Gold Dimensional Model.Notebook\notebook-content.py`
  (CMS result, distribution benchmark, and scorecard transforms).
  `organizer\tools\stage_cms.py` declares reviewed-package integrity checks.

**Previous reference:** [11 OMOP data reference](11_omop_data_reference.md)
