# Disease-burden priorities and challenge preparation

**Workshop amendment, 2026-10-25:** These are educational scenarios, not
production clinical measures. Use simple documented assumptions for unspecified
details; do not require clinical certification to teach Fabric. Explicit
eligibility/evidence/unknown safeguards below still apply until a conflicting
rule is resolved with the owner. In particular, a demographic proxy must not
silently become proven screening eligibility or diagnostic intent.

## Six preparation tracks

Track numbers are preparation priorities, not a ranking of clinical importance.
The catalog remains broader than the live scenarios promised to teams.

**Owner decision:** Use adaptive coverage: profile every candidate and select
the strongest supported live scenarios. No universal per-disease numeric minimum
or all-catalog live-scenario requirement is imposed. Retain candidate-specific
eligibility/event counts, limitations and reference checks. A small usable demo
does not establish statistical adequacy; unsupported tracks remain unavailable.
Targeted generation/supplements still need separate approval, except for the
standalone fictional screening example approved below. That example does not
authorize changing shared Synthea or existing Gold records.

| Track | Preparation depth | Candidate groups |  |
| --- | --- | --- | --- |
| 1. Cardiometabolic and kidney health | Deep preparation first | Hypertension, obesity, prediabetes, T2D, CKD, coronary disease, heart failure |  |
| 2. Hospital utilization and transitions | Deep preparation first | Heart failure, COPD, pneumonia, stroke and other supported inpatient groups |  |
| 3. Cancer screening and diagnostic pathways | Deep preparation first; one defined screening care-gap required | Breast, colorectal, lung and prostate cancer | |
| 4. Behavioral health and substance use | Cohort/exploration first | Depression, anxiety, alcohol-use and opioid-use disorders |  |
| 5. Pain, mobility and musculoskeletal health | Cohort/exploration first | Osteoarthritis, low-back pain, chronic pain, osteoporosis |  |
| 6. Respiratory health | Cohort/exploration first | Asthma, COPD |  |

Dementia is a cross-cutting aging/multimorbidity cohort initially, not a
standalone caregiver/functional-status challenge. Its recorded diagnosis does
not establish dependence, cognitive score or caregiver burden.

Membership in multiple tracks is intentional. One event/person/group must not
be counted multiple times in overall totals merely because COPD, for example,
appears in both hospital and respiratory tracks.

## Track 3 worked example: Who might be due for a screening?

**Educational synthetic scenario, approved October 26, 2026.** A fictional
clinic wants to identify patients who might be due for a colorectal screening
and distinguish actionable gaps from records needing review. Participants
can build a cohort, a Power BI summary, or an agent that explains each
classification using the same evidence.

This example supplies a defined screening care-gap for workshop preparation.
The patients and assessments below are entirely invented, not extracted from
Synthea or real records. It is not a clinical guideline, validated quality
measure, or instruction to contact patients. A runnable live scenario still
requires loading the fixture and reproducing its expected results.

### Simple workshop rules

Use a fixed assessment date of **October 1, 2026** so rebuilds produce the
same answers.

| Rule | Workshop definition |
|---|---|
| Population | The ten fictional patients below; all are alive on the assessment date |
| Age | Age in completed years on the assessment date; include ages 45 through 75 |
| Eligibility evidence | An explicit synthetic assessment of `eligible`, `excluded`, or `unknown`; age alone never establishes eligibility |
| Screening used | A completed fecal immunochemical test (FIT), explicitly identified as screening rather than diagnostic testing |
| Lookback | Screening date is after October 1, 2025 and on or before October 1, 2026; the lower boundary is excluded |
| Record coverage | A synthetic coverage assertion spanning October 1, 2025 through October 1, 2026 is required to classify an eligible patient; do not infer coverage merely from first and last events |
| Deliberate simplification | Other screening methods and their intervals are outside this fictional fixture; do not apply this FIT-only rule to general Synthea patients without accounting for other qualifying methods |

Classify each patient once, in this order:

1. `not_eligible`: outside the age range or explicitly excluded.
2. `unknown`: eligibility is unknown or required record coverage is missing.
3. `up_to_date`: at least one completed, explicitly screening FIT is in the
   lookback window.
4. `unknown`: no qualifying FIT is established, but an in-window FIT has
   unresolved screening intent or completion status.
5. `potential_gap`: eligible with sufficient coverage and no qualifying
   screening recorded in the window.

An explicitly diagnostic FIT does not qualify as screening. A known qualifying
screening takes precedence over a separate ambiguous event. Ignore future
events and count each person only once, even if their test appears twice.

### Fictional input and expected classifications

`Full` means the complete coverage interval defined above. The eligibility
column is an explicit fictional assessment, not an inference from age.
Unless noted, recorded tests are completed FITs with screening intent.

| Fictional patient | Age | Eligibility | Coverage | Test evidence | Expected classification |
|---|---|---|---|---|---|
| DEMO-001 | 52 | eligible | Full | September 1, 2026 screening, present twice with the same event identifier | `up_to_date` |
| DEMO-002 | 61 | eligible | Full | No FIT recorded | `potential_gap` |
| DEMO-003 | 57 | eligible | Full | October 1, 2025 screening, exactly at the excluded lower boundary | `potential_gap` |
| DEMO-004 | 45 | eligible | Full | October 2, 2025 screening, just inside the window | `up_to_date` |
| DEMO-005 | 75 | eligible | Full | October 1, 2026 screening, exactly at the included upper boundary | `up_to_date` |
| DEMO-006 | 63 | eligible | April 1 through October 1, 2026 only | No FIT recorded | `unknown` |
| DEMO-007 | 54 | unknown | Full | No FIT recorded | `unknown` |
| DEMO-008 | 68 | eligible | Full | August 10, 2026 completed FIT; screening versus diagnostic intent unknown | `unknown` |
| DEMO-009 | 44 | eligible | Full | No FIT recorded | `not_eligible` |
| DEMO-010 | 60 | excluded | Full | No FIT recorded; explicit synthetic exclusion assessment | `not_eligible` |

The intentionally conflicting age/eligibility inputs for DEMO-009 demonstrate
that an eligibility flag does not override the workshop age rule.

### What participants should see

| Result card | Expected value |
|---|---|
| Total fictional patients | 10 |
| Up to date | 3 |
| Potential gaps | 2 |
| Needs evidence review (`unknown`) | 3 |
| Not eligible | 2 |
| Assessable eligible patients (`up_to_date` + `potential_gap`) | 5 |
| Potential-gap proportion among assessable eligible patients | 2 / 5 = 40% |

Show the denominator beside the percentage. Do not label this as the gap
rate for all ten patients or a comparison of AMC performance.

Suggested challenge: **"Explain the two potential gaps and the three records
that need evidence review."** A good solution cites the applicable rule,
test date where present, and coverage or eligibility evidence. It must not
turn an unknown classification into a recommendation for clinical action.

### OMOP and shared-Gold boundaries

Use `PERSON` for patient demographics and `OBSERVATION_PERIOD` for the
explicitly modeled coverage interval. Resolve FIT codes through the pinned
Athena vocabulary and route records to the appropriate OMOP domain; do not
invent OMOP concept IDs or assume every test belongs in `PROCEDURE_OCCURRENCE`.
Keep explicit synthetic eligibility, exclusion, and screening-intent evidence
in a separately documented workshop companion table unless a verified OMOP
representation is selected.

Keep fixture identifiers in a dedicated namespace and mark every fixture
record/output with synthetic provenance. Do not attach these invented tests
to existing Synthea patients, claim a crosswalk to existing Gold patient keys,
or mix the ten patients into existing Gold quality facts. A fixture-specific
output can contain patient identifier, assessment date, classification,
reason, qualifying event identifier/date, and provenance.

The preparation example is complete when its rules and expected results are
available. The live demo is ready only when a repeatable fixture load and
classification run reproduce the ten-person totals, boundary behavior,
unknown handling, and duplicate-event handling above. This remains a small
educational example, not evidence of statistical or clinical adequacy.
