# CMS Reference

[Learning resources and help](#learning-resources)

## Goal, prerequisites and named output

Learn to distinguish an **authoritative public facility aggregate** from a
demonstration calculation and from synthetic patient-level exploration.
Your output is a **CMS Provenance Check**: a short evidence/limitation panel
in your existing report draft or notebook Markdown. This is an optional
reference, not a new disease track or a requirement to reproduce CMS methodology.

Use [setup](02_environment_check.md) to confirm access to the separately
published baseline CMS reference. The shared workspace is `HDAA-DataEngineering`;
learners do not edit shared Gold tables, models or ontology. If the reference
is not available, complete a metadata-only explanation with the labels below.

## Separate the three values

| Exact model measure | Backing scorecard field | Meaning |
|---|---|---|
| **Published Overall Star Rating** | `published_overall_star_score` | CMS-published authoritative rating |
| **Demo Calculated Star Score** | `calculated_overall_star_score` | Demonstration score derived from available CMS results; not a methodology reproduction |
| **Demo Scenario Score** | `scenario_score` | Illustrative scenario, not an official CMS projection |

The backing table is Gold `scorecard.fact_star_rating_scorecard`, exposed in
`AMC CMS Stars Reference`. Its facility/date keys and release fields
include `facility_key`, `date_key`, `source_release`, `source_release_set`
and `contributing_release_count`. Source-release fields should remain visible;
do not imply that different reporting windows form one clinical observation.

These model measures use averages across the current facility context. A
multi-facility average of published ratings is **not** itself a CMS-assigned
rating. Prefer an explicit facility/date context and describe any aggregation.
The existing calculated score uses available performance-percentile
demonstration logic; it does not implement the complete CMS methodology.
Do not relabel fallback fields or demo values as official CMS outcomes.

## How CMS learning differs from OMOP learning

| Context | Evidence and legitimate interpretation |
|---|---|
| Public CMS | Facility-level published measures, periods, releases, methodology and suppression/eligibility rules |
| Synthea OMOP | Synthetic recorded people, visits and domain events; versioned educational recorded-diagnosis cohorts, not validated phenotypes |
| Fictional FIT reference | Independent ten-person exercise at 2026-10-01: 3 up to date, 2 potential gaps, 3 unknown, 2 not eligible; 2/5 assessable = 40% |

No fixture-to-Synthea/Gold patient join exists. No inference should suggest
synthetic events caused actual CMS outcomes. The common baseline does not
measure the performance of participating AMCs. Public CMS facility identities
are source entities, not assignments of outcomes to workshop teams.

The primary OMOP hack catalog covers cardiometabolic/kidney, hospital
utilization/transitions, cancer screening/pathways, behavioral/substance use,
pain/mobility/musculoskeletal and respiratory tracks, with cross-cutting
dementia. Their **26 readiness pairs** and adaptive supported/limited/unavailable
selection are described in [Hack Challenges](08_open_hack_challenges.md).
They are not CMS measure groups.

Similarly, the six legacy Gold quality domains — Readmissions, Mortality,
Patient Experience, Safety, Preventive Care, and Access and Effectiveness —
are contextual platform domains, not six official CMS star-rating groups.
Preventive Care is not a separate CMS Overall Hospital Quality Star Rating
group; use the group assigned to an applicable official measure.

## Methodology awareness, not a calculated-CMS claim

CMS Overall Hospital Quality Star Rating resources describe five measure
groups: Mortality, Safety of Care, Readmission, Patient Experience, and Timely
and Effective Care. Official methodology is release-specific: measure
selection and periods, standardization/directionality, group eligibility,
weights/redistribution, peer groups, clustering and special rules all matter.

Always consult the methodology document associated with the **actual source
release**. Do not hardcode a current year's weights or special rules onto
another release. Available source percentiles, a simple average or a half-point
scenario do not establish an official rating, its expected change or a clinical
effect. Clinical-event absence and an OMOP recorded-diagnosis count cannot
supply missing CMS eligibility or risk adjustment.

## Starter steps

1. Open the approved `AMC CMS Stars Reference` as a read-only reference,
   or inspect the documented measure metadata if it is not live. Keep the
   reference separate from your team OMOP model and fictional FIT artifacts.
2. Identify one measure's unit, directionality, facility context, reporting
   period and source release. Distinguish missing/suppressed values from zero.
   Do not average unrelated units or sum percentages/ratings.
3. In a team-owned draft only, prepare a small reference view or metadata panel
   with the three exact labels above. Mark the two demo scores as illustrative.
   Do not create a synthetic-patient drill-through into public CMS results.
4. Add an explanation of what your OMOP slice can establish: recorded
   utilization, laboratory availability or fictional classification, with its
   own date/version/provenance and unknown handling. It cannot explain the
   public hospital's outcomes or compare workshop institutions.
5. Cross-check a proposed agent answer. If asked “Did our synthetic care gaps
   reduce this hospital's star rating?”, it should explain the disconnected
   populations and unsupported causal claim, not calculate an effect.
6. Save the **CMS Provenance Check** for organizer review. Do not publish
   reports, change baseline definitions or fetch new source data for this
   exercise.

### Optional reference-report interaction check

If you open the CMS reference report, clear its measure and benchmark-scope
slicer selections and
confirm guarded comparison cards are blank until their required context is
selected. Choose a nonblank measure and benchmark scope, verify the cards
populate, then clear the selections and verify the guarded blanks return.
Explain a blank as missing selection/context, not a zero result. This checks
reference-report behavior, not official CMS methodology, and adds no CMS
source to your two-table OMOP model or Lab 4 agent.

## Checkpoint, recovery and bounded stretch

- Published rating, demo calculation and scenario are separately named.
- Facility/date/release context and missing/suppressed evidence remain visible.
- No calculated score is presented as an official CMS result or forecast.
- No synthetic-event causality, clinical recommendation, provider performance
  judgment or participant AMC ranking.
- No business-row or vocabulary export. Fabric Copilot is the approved data
  surface; GitHub Copilot receives only metadata, safe aggregates or fabricated
  examples. Keep credentials and signed URLs out of artifacts.

If reference access or release metadata is missing, label the view unavailable
and use the metadata-only exercise. Ask the facilitator; do not change
permissions, regenerate data or substitute synthetic scores for official values.

**Bounded stretch:** write a release-specific methodology checklist, without
claiming a replica. A future replica would need approved eligibility/suppression,
standardization, group scores/weights, peer assignment, cluster boundaries,
special rules and comparison to published ratings. That is separate reviewed
engineering, not a DAX shortcut or required hackathon deliverable.

## Learning resources

- [CMS Overall Hospital Quality Star Rating resources](https://qualitynet.cms.gov/inpatient/public-reporting/overall-ratings/resources)
- [CMS Provider Data Catalog: Overall hospital quality star rating](https://data.cms.gov/provider-data/topics/hospitals/overall-hospital-quality-star-rating/)
- [CMS Provider Data Catalog](https://data.cms.gov/provider-data/)
- Ask your coach if a source release, reporting period, or comparison context
  is missing. Do not replace missing official values with synthetic scores.

**Return:** [Hack Challenges](08_open_hack_challenges.md) ·
[Architecture](09_architecture.md) · [Course start](01_intro.md)
