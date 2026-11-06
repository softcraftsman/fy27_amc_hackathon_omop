# Hack Challenges

## Goal, prerequisites and named output

Build a **Challenge Demo Slice** answering one recorded-evidence question, not
an end-to-end healthcare platform. Begin with the
[kickoff](07_open_hack_kickoff.md), four completed labs, team-owned artifacts,
the completed source-publication gate and organizer-reviewed scenario selection.
The [architecture](09_architecture.md) and
[OMOP reference](11_omop_data_reference.md) are available throughout.

Your slice reuses or builds the notebook, AI-ready model, report and Data Agent.
Start from the people/visits chain built in the labs. The isolated fictional
FIT exercise is an optional reference, while supported Synthea exploration supplies aggregate readiness and
recorded utilization/laboratory coverage. Never join the two populations.

## Exact readiness catalog

The runtime register contains **26 pairs**: 25 across six tracks, plus dementia
under track `0`. It does not contain a generic “other inpatient groups” row.
Additional groups require explicit definitions, register entries and review.
Candidate identifiers below match `workshop.candidate_readiness`. Parentheses
show the exact educational **SNOMED seed codes** in `CANDIDATES` from
`organizer/tools/omop_workshop.py`, not OMOP concept IDs or validated phenotypes.
The pinned vocabulary must resolve them; a code's presence is not a case count.

| Track | Exact candidates | Bounded starter question and evidence | Do not infer |
|---|---|---|---|
| 1 — Cardiometabolic and kidney health | `hypertension` (`38341003`), `obesity` (`414916001`), `prediabetes` (`15777000`), `t2d` (`44054006`), `ckd` (`709044004`), `coronary_disease` (`53741008`), `heart_failure` (`84114007`) | For one supported recorded-diagnosis cohort, what visits are recorded by year/class? If supported, show HbA1c availability by original unit. | CKD stage, prediabetes thresholds, glycemic control, clinical risk or treatment effectiveness |
| 2 — Hospital utilization and transitions | `heart_failure` (`84114007`), `copd` (`13645005`), `pneumonia` (`233604007`), `stroke` (`230690007`) | What recorded inpatient and other visits occur for a diagnosis cohort, with visible dates and class-mapping limitations? | A readmission rate, preventability, complete follow-up or a CMS measure |
| 3 — Cancer screening and diagnostic pathways | `breast_cancer` (`254837009`), `colorectal_cancer` (`363406005`), `lung_cancer` (`254637007`), `prostate_cancer` (`399068003`) | Explain recorded cancer evidence separately from the fictional FIT classifications; inspect evidence availability before proposing a pathway. | That diagnosis, age or a test alone proves screening eligibility, intent, stage or a screening gap |
| 4 — Behavioral health and substance use | `depression` (`35489007`), `anxiety` (`197480006`), `alcohol_use_disorder` (`7200002`), `opioid_use_disorder` (`75544000`) | What recorded diagnosis, visit and person-linked evidence is available, and what remains unknown? | Diagnostic certainty, remission, adherence, symptom severity or a treatment recommendation |
| 5 — Pain, mobility and musculoskeletal health | `osteoarthritis` (`396275006`), `low_back_pain` (`279039007`), `chronic_pain` (`82423001`), `osteoporosis` (`64859006`) | Which recorded cohorts have visit and mapped medication/procedure evidence available? | Functional status, pain score, fracture risk, disability or treatment success |
| 6 — Respiratory health | `asthma` (`195967001`), `copd` (`13645005`) | What recorded respiratory-cohort utilization and evidence coverage can the dataset support? | Severity, exacerbation, lung-function interpretation or avoidable admission |
| 0 — Cross-cutting aging/multimorbidity | `dementia` (`52448006`) | How does recorded dementia membership overlap a selected cohort, using distinct people? | Dependence, cognitive score, caregiver burden or functional outcome |

These are **recorded-diagnosis exploration sets, not validated clinical
phenotypes**. The register may mark a candidate `supported`, `limited` or
`unavailable`; those labels describe permitted educational use. Track 2/3
candidates with recorded cases remain limited because follow-up or screening
evidence is unproven. No universal per-disease minimum applies and no candidate
is promised runnable merely because its vocabulary concepts exist.

### Runnable route and missing-data fallback by track

Every route produces a notebook explanation, a separate aggregate model view,
a report limitation panel and a Data Agent answer using the same definitions.
Use **C's coverage starter below** for any reviewed non-unavailable pair; it
reads an existing aggregate rather than requiring a new clinical definition.

| Track | First bounded output | Evidence check | Missing-data fallback |
|---|---|---|---|
| 1 | B: selected-cohort visits by year/class; C: HbA1c availability by original unit | Match the reviewed selection and distinct visit/person counts; retain unknown units | If HbA1c is absent, use visits only; if T2D is unavailable, review the proposed supported track-1 fallback |
| 2 | C: recorded visit/evidence coverage for one reviewed limited diagnosis cohort | Show its limited status, available inpatient counts and missing follow-up | Show the register reason; choose another reviewed candidate or stop, never substitute a readmission rate |
| 3 | A: exact fictional FIT explanation plus C: separate recorded-cancer coverage | Reproduce 3/2/3/2 and 40%; cancer counts do not establish screening eligibility | Keep the fixture labeled fictional; show unavailable cancer evidence without claiming a real screening pathway |
| 4 | C: person-linked evidence availability for one recorded behavioral-health cohort | Preserve domain/unit grain and distinguish exposure from adherence | Retain diagnosis/readiness evidence only when medication or symptom evidence is absent |
| 5 | C: recorded medication/procedure availability for one musculoskeletal cohort | Show mapped domains; do not infer pain or functional improvement | Narrow to recorded-condition coverage when procedures or direct functional observations are absent |
| 6 | C: respiratory evidence coverage; optionally D: COPD overlap across tracks 2/6 | Check distinct people/events, not summed cross-track counts | Use the reviewed asthma/COPD alternative or register-only explanation; missing lung-function data stays unknown |
| 0 | D: dementia intersection with one reviewed selected cohort | Reconcile distinct people and versioned membership | If either membership is unavailable, show its reason without inferring caregiver needs |

## Choose a challenge

### A. Explain evidence and uncertainty

**Dependencies:** the optional organizer-provided fictional FIT reference, actual
aggregate readiness, and an organizer-approved selected Synthea exploration.

**Output:** use the separate `AMC_OMOP_Lab_Reference` tables:
`lab.fact_fit_assessment`, `lab.dim_person`, `lab.dim_classification`, and
disconnected `lab.candidate_readiness`. Build a separate model from the
core people/visits model; add a
notebook explanation, model measures, report and agent answers.

Show **3 up to date / 2 potential gaps / 3 unknown / 2 not eligible** at
**2026-10-01**. Explain why 2 of 5 assessable people gives **40%**. Eligibility,
coverage, screening intent and completion are explicit fictional evidence;
age alone is insufficient. Pair this with a separately labeled view of real
candidate readiness and selected-cohort visit/lab coverage.

**Evidence:** agreement across all four artifacts, unknowns retained, no
fixture-to-Synthea/Gold relationship, and no implication that the FIT-only
rule applies to general Synthea patients.

### B. Recorded utilization, not readmission

**Dependencies:** a completed run, reviewed cohort definition and candidate
support for the selected recorded-utilization question.

**Output:** a notebook aggregation at calendar-year/recorded-visit-class grain,
a separate team aggregate table and explicit model measures, a report and a
Data Agent answer using the same definitions. For the selected track-1 cohort,
reuse `workshop.selected_cohort_utilization` with `calendar_year`,
`visit_source_value`, `people_with_recorded_visit` and `recorded_visits`.
Other candidates require reviewed team derivation, not a relabeling of this
selected-cohort output.

**Evidence:** reconciliation to distinct `visit_occurrence_id` and `person_id`
within each group. People may appear in multiple year/class groups, so summing
those counts does not yield unique people overall. Missing visit end dates may
use a start-date convention; this does not prove a discharge or follow-up.

**Bounded stretch:** propose, but do not claim to implement, a subsequent-visit
window. Only implement after review of index/discharge evidence, transfers,
overlap, denominator, censoring, deaths, time boundaries and complete follow-up.
It remains an educational rule, not a validated CMS readmission measure.

### C. Evidence coverage before clinical conclusions

**Dependencies:** `workshop.candidate_evidence_inventory`, a reviewed candidate
and known source/domain/unit semantics.

**Output:** a notebook and team-owned aggregate, AI-ready model, coverage report
and agent that explain availability by `source_table`, `domain_id`,
`concept_id` and `unit_source_value`. The inventory exposes
`people_with_recorded_evidence`, `recorded_source_events`, `first_evidence`
and `last_evidence`. These are person-linked availability, not necessarily
disease-specific evidence or complete history.

For the selected cohort, `workshop.selected_cohort_lab_coverage` contains
`unit_source_value`, `people_with_recorded_hba1c`, `recorded_hba1c_events`
and `numeric_result_rows`. Numeric result rows are not unique people or a
normal-result count. No automatic unit conversion or threshold is implied.

**Evidence:** distinguish missing measurements, unparsed values, unknown units,
mapping limitations and missing eligibility. Medication exposure does not
prove adherence. Empty coverage is not clinical absence.

**Bounded stretch:** one source-specific trend only when dates, units and a
reviewed rule support it. Do not invent severity, screening pathways or payer,
imaging, caregiver or functional-status facts from unimplemented sources.

#### Coverage starter in the existing Lab 1 notebook

Run only in approved Fabric after completing Lab 1's publication/destination
guards. Reuse its `source`, `assert_source_unchanged`, `publication` and `F`;
do not import the organizer runtime. Record organizer approval of the exact
pair and coverage-only question before setting the confirmation flag.

```python
track, candidate = 1, "t2d"  # replace with the reviewed exact catalog pair
coverage_question_approved = False
assert coverage_question_approved, "Record organizer review before proceeding"
assert_source_unchanged()
approved = source("workshop", "candidate_readiness").filter(
    (F.col("track") == track) & (F.col("candidate") == candidate)
    & (F.col("readiness") != "unavailable")
)
assert approved.count() == 1, "No available reviewed pair; use the fallback"
challenge_evidence_coverage = (
    source("workshop", "candidate_evidence_inventory")
    .filter((F.col("track") == track) & (F.col("candidate") == candidate))
    .join(approved.select("track", "candidate", "assessment_date"),
          ["track", "candidate"], "inner")
    .withColumn("publication_run_id", F.lit(publication["run_id"]))
)
assert_source_unchanged()
```

The output preserves the inventory's full aggregate grain, definition version
and `evidence_scope`; it contains no person/event identifiers. An empty result
means **no inventory rows**, not zero clinical need. Do not sum people or events
across concept/unit groups: one person or source event may occur in several.
Use the readiness register's distinct candidate totals for denominators, not
the sum of this inventory.

If retaining `lab.challenge_evidence_coverage`, follow Lab 1's guarded,
no-overwrite write-and-readback procedure in the confirmed team lakehouse.
Do not replace any of the four core lab outputs. Keep this table disconnected
from the fictional star schema; its measures, report and agent must state
the selected pair, aggregate grain, run/date/version and coverage-only scope.
For alternative tracks the same code needs only an approved catalog pair;
it does not relabel `selected_cohort` or establish a new clinical rule.

### D. Overlap-aware cohort navigation

**Dependencies:** reviewed versioned `workshop.cohort_membership` and
`workshop.cohort_evidence`, plus approved aggregate derivation.

**Output:** a notebook union/intersection aggregate, a model with explicit
distinct-count semantics, report and agent explaining one overlap, for example
COPD in tracks 2/6 or dementia intersecting the selected cohort.

**Evidence:** membership grain is `(track, candidate, person_id)` with
`index_date`, `recorded_condition_events`, `assessment_date` and
`definition_version`. Count distinct people for a union and distinct
`source_event_id` for overall source-event totals; never sum overlapping
candidate counts. `workshop.overall_cohort_totals` provides `unique_people`
and `unique_source_events` for reconciliation over the complete catalog.
One source event can map to multiple standard concepts without becoming
multiple independent events.

**Bounded stretch:** an evidence-driven ontology sketch in team-owned content,
not an edit to the shared ontology or a claim that dementia proves care needs.

## Numbered starter path for any challenge

1. With the organizer, check that the **newest publication run is `COMPLETE`**
   and its inventory/lineage matches before reading shared source tables. Confirm the snapshot,
   assessment date, definition and vocabulary versions.
2. Read every register pair, including unavailable candidates and reasons.
   Review `workshop.scenario_selection`; its proposed choice is not approval.
3. Select one question and one permitted fallback. Default to the reviewed
   `workshop.selected_cohort`, not whichever disease name sounds interesting.
4. In your team notebook, define grain, keys, time window, denominator, unknown
   handling and provenance. Perform approved data work inside Fabric; keep
   business rows out of GitHub Copilot, Git and external AI.
5. Reuse the four lab artifacts. Add only the small reviewed aggregate needed;
   preserve separate fixture, readiness and actual-cohort grains. Describe the
   model for AI, build the report, and test the agent against the same measures.
6. Reconcile results, save drafts and prepare an App-ready demo for review.
   No publishing, deployment, source regeneration or shared-item modification.

## Checkpoint: demo evidence and recovery

Show the question, four artifact links, source/run/definition provenance,
aggregate reconciliation, one unknown/unsupported answer and one limitation.
The agent should answer about recorded evidence and its limits, not prescribe
care or rank participating AMCs. Do not assert fixed real cohort counts.
The exact fixed counts belong only to the fictional FIT reference.

When a candidate lacks evidence, keep its register row and explain the reason.
Use another supported **organizer-reviewed** candidate or narrow the question
to coverage. If no shared-data cohort is supported, stop that part and flag
the prerequisite; a fictional fixture is not a substitute for shared-data
readiness. Use the approved fixture alone as a clearly labeled teaching
fallback, without calling the full slice live-ready. Capacity/access failures
go to the facilitator; do not provision resources or change permissions.

The older Gold Readmissions, Mortality, Patient Experience, Safety, Preventive
Care, and Access and Effectiveness domains are separate contextual resources.
Deep extensions require their own source/rule review. Keep
[public CMS learning](12_cms_reference.md) separate; synthetic events neither
cause published CMS outcomes nor establish participant AMC performance.

**Next:** [Architecture](09_architecture.md)
