# CMS Reference: Explore Public Measures in Fabric

[Learning resources and help](#learning-resources)

**Goal:** Explore public CMS facility measures while keeping published results,
demonstration calculations, and synthetic patient-level examples separate.

This is optional reference material, not an assigned Open Hack topic. Use a
notebook, SQL analytics endpoint, or (if available) a Data Agent that selects
the approved lakehouse tables directly. Build a clear comparison, visualize
the evidence, or check a conversational answer against a reproducible query.

## What the sources represent

| Source | What it contains | Keep in mind |
|---|---|---|
| Gold `benchmark.fact_cms_measure_result` | Public facility-measure results, including `measure_id`, `score_numeric`, `score_raw`, `denominator`, estimates, `start_date`, `end_date`, `date_key`, and `source_release` | Results have measure-specific units and periods. Inspect raw values and source metadata for suppressed or unavailable evidence; do not convert it to zero. |
| Gold `conformed.dim_cms_measure` | Measure metadata such as `measure_id`, `measure_name`, `cms_domain`, `directionality`, `measure_weight`, `benchmark_method`, and `source_dataset` | A measure's direction or weight does not make different measures directly comparable. |
| Gold `scorecard.fact_star_rating_scorecard` | Facility/date scorecard values and provenance | Distinguish the published rating from demonstration and scenario fields. Preserve `source_release`, `source_release_set`, and `contributing_release_count`. |

The published scorecard fields have different meanings:

| Exact field | Meaning |
|---|---|
| `published_overall_star_score` | CMS-published overall star rating |
| `calculated_overall_star_score` | Demonstration calculation from available data; not a reproduction of CMS methodology |
| `scenario_score` | Illustrative scenario value; not an official CMS projection |

Keep these values separately named. The demo calculation and scenario are not
official results, ratings, forecasts, or evidence of clinical effect. A
multi-facility average of published ratings is not a CMS-assigned rating for
any facility. Prefer a clear facility, measure, period, and source-release
context; do not combine incompatible periods or releases.

---

## Explore a measure with SQL or a notebook

Use your approved, capacity-backed workspace and a schema-enabled lakehouse.
Add a shortcut only if you have permission to the public CMS reference, and
leave shared sources unchanged. The result depends on the data and access
available to you; no finding or fixed row count is promised.

1. Inspect the schemas of `benchmark.fact_cms_measure_result` and
   `conformed.dim_cms_measure`. Identify the measure, grain, date range,
   source release, units, and how the source represents suppressed or missing
   values before summarizing.
2. Compare results only when their measure, units, reporting period, and
   release are compatible. Preserve raw/suppressed and unavailable values;
   never average unrelated measures or treat a missing value as zero.
3. Check one aggregate against the underlying rows or a second SQL query.
   Record the filters and any caveats that affect interpretation.

For example, this read-only query shows the measure metadata beside the
published result context. Add a filter only after choosing a measure and
confirming its identifiers and periods:

```sql
SELECT
    m.measure_id,
    m.measure_name,
    m.cms_domain,
    m.directionality,
    r.start_date,
    r.end_date,
    r.source_release,
    r.score_numeric,
    r.score_raw,
    r.denominator,
    r.lower_estimate,
    r.higher_estimate
FROM benchmark.fact_cms_measure_result AS r
LEFT JOIN conformed.dim_cms_measure AS m
    ON r.measure_key = m.measure_key;
```

The listed table definition has `score_raw`, numeric values, estimates, and
source-release metadata; it does not define a separate universal suppression
flag or unit column. Consult source metadata for the exact meaning of units and
suppression for your selected measure. Do not invent a status or infer it from
a different measure.

---

## Optional lakehouse Data Agent

If a Data Agent is available to you, select the approved CMS lakehouse tables
directly, such as `benchmark.fact_cms_measure_result` and
`conformed.dim_cms_measure`. You may also select
`scorecard.fact_star_rating_scorecard` when its published and demo fields are
relevant. Verify generated answers with a notebook or SQL query over the same
source tables. Give the agent explicit instructions about measure definitions,
compatible periods, units, suppression, and the distinction between published
and demonstration values.

Data Agent use requires eligible paid capacity (F2+), tenant settings,
permissions, and source access.
Availability is not guaranteed in every workspace; if blocked, ask your coach
and use SQL or a notebook instead. Do not start a trial or attempt shared
configuration changes. See [Data Agent requirements](https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent)
and [Fabric licensing](https://learn.microsoft.com/en-us/fabric/enterprise/licenses).

---

## Keep CMS and synthetic evidence distinct

| Evidence | What it can support | What it cannot establish |
|---|---|---|
| Public CMS facility data | Published facility-level measures and ratings, with their source period, release, and methodology | Outcomes caused by synthetic people, workshop-team performance, or effects of an OMOP change |
| Synthea OMOP | Synthetic people and recorded events, with the supplied source and definition versions | Real institutional outcomes, complete care histories, eligibility, or causal explanations of CMS results |
| Synthetic Gold examples | Fictional experience, scheduling, and access examples in the Gold dataset | Actual facility performance or real patient outcomes |
| Fictional FIT fixture | Its independent ten-person exercise; the optional 2/5 = 40% assessable calculation applies only to that fixture | Synthea population results or CMS findings |

No fixture-to-Synthea/Gold patient join exists. Public CMS facility identities
are source entities, not assignments of outcomes to workshop teams. Missing
clinical evidence remains unknown; incomplete history does not mean no care or
eligibility. Do not make individual recommendations, infer causation, or
present synthetic data as real institutional evidence.

The shared Gold scorecard distinguishes published ratings from a calculated
demo value and a scenario value. Do not say that the calculation reproduces
CMS methodology. CMS Overall Hospital Quality Star Ratings use release-specific
methodology; consult the documents for the source release before interpreting
official ratings. A simple average, percentile calculation, or scenario is not
a methodology replica.

---

## A flexible demonstration check

If you choose this topic, be ready to explain what you built, which source and
measure you used, what evidence supports the result, how you checked it, and
one limitation. These are discussion prompts, not a required template or
artifact. Keep source rows and detailed diagnostics in approved Fabric
surfaces; outside Fabric, share only approved technical metadata, safe
aggregates, code, or fabricated examples.

If your source or release is unavailable, ask a coach for help finding an
approved alternative. Do not change permissions or attempt to repair a shared
resource.

## Learning resources

- [CMS Overall Hospital Quality Star Rating resources](https://qualitynet.cms.gov/inpatient/public-reporting/overall-ratings/resources)
- [CMS Provider Data Catalog: Overall hospital quality star rating](https://data.cms.gov/provider-data/topics/hospitals/overall-hospital-quality-star-rating/)
- [CMS Provider Data Catalog](https://data.cms.gov/provider-data/)
- [Create a Fabric Data Agent](https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent)
- [Lakehouse SQL analytics endpoint](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-sql-analytics-endpoint)
- [Fabric licensing](https://learn.microsoft.com/en-us/fabric/enterprise/licenses)

**Return:** [Hack Challenges](08_open_hack_challenges.md) ·
[Architecture](09_architecture.md) · [Course start](01_intro.md)
