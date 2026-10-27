# Lab 2: Build an OMOP Teaching Semantic Model

**Goal:** Build a model whose calculations and metadata make two different
teaching populations impossible to confuse.

**Time:** 50–60 minutes.

**You build:** A new, team-owned `TEAM_<team>_OMOP_Model` with explicit DAX
measures, relationships, descriptions, and reviewed AI preparation.

**You need:** Your [Lab 1 notebook](03_lab1_omop_notebook.md), its four `lab`
tables in your schema-enabled default lakehouse, and its aggregate checks.
Use [environment checks](02_environment_check.md) for permissions/capacity.
Shared `AMC-HDAA-DE.OMOPLakehouse` is read-only and must have passed its
`COMPLETE` publication gate before Lab 1 copies approved outputs.

> **Preparation, not a deployment claim:** These instructions are for the
> organizer-approved workshop environment. Local engineering is complete, but
> deployment, SQL synchronization, capacity, and classroom access still need
> rehearsal. Never edit shared semantic models. Save team artifacts only;
> do not publish an App or deploy/publish an agent.

## Why: grain comes before AI

A relationship says how filters travel; a measure says what a number means.
Neither descriptions nor AI instructions can repair a wrong denominator.
Here, the controlled FIT exercise is **fictional**, not an observed Synthea
screening result. The separate readiness register describes **synthetic
Synthea-derived OMOP evidence**, not clinical eligibility. Athena vocabulary
is terminology reference data; real published CMS data is a different source
again. See the [OMOP reference](11_omop_data_reference.md) and
[CMS reference](12_cms_reference.md) throughout.

## 1. Create your own model

1. Open **your team lakehouse**, not the shared OMOP lakehouse.
2. Switch to its **SQL analytics endpoint** and refresh the table explorer.
   Confirm the `lab` schema contains the four tables below. SQL metadata can
   lag Spark; do not overwrite tables or rebuild the shared source to fix lag.
3. Select **New semantic model**, choose your approved team workspace, name
   it `TEAM_<team>_OMOP_Model`, and select **only** these four tables.
   The lakehouse creation path uses Direct Lake where supported.
4. Open your new semantic model in the web modeling experience and switch to
   editing. Keep the table/column names below unchanged so the DAX is
   reproducible; use descriptions and visual titles for readable language.

| Source table | Grain and check from Lab 1 |
|---|---|
| `lab.dim_person` | 10 fictional fixture people; unique non-null `person_id` (long), fixture-ID-only `person_label` (string), `year_of_birth` (int) |
| `lab.dim_classification` | Four unique `classification` strings: `up_to_date`, `potential_gap`, `unknown`, `not_eligible`; `classification_label`, integer `display_order`, Boolean `is_assessable` |
| `lab.fact_fit_assessment` | One fictional person/assessment; `person_id`, date `assessment_date`, `classification`, `reason`, `provenance`; exactly 10 rows on **2026-10-01**, with `fictional_fixture` provenance |
| `lab.candidate_readiness` | 26 unique `(track, candidate)` pairs copied from the actual aggregate register; entirely separate population, provenance, and grain |

`is_assessable` is true only for `up_to_date` and `potential_gap`.
Readiness counts/statuses are run-dependent; never substitute fixture counts
or assume type 2 diabetes is supported.

**Check:** Exactly four tables, no source patient/event tables, no Gold
readmission fact, and a model name beginning with your team prefix.

## 2. Build and inspect relationships

1. Remove any incorrectly auto-detected relationships.
2. Create these active **many-to-one**, **single-direction** relationships
   (dimension filters fact). Both `person_id` columns must be whole numbers.

   | Many side | One side |
   |---|---|
   | `fact_fit_assessment[person_id]` | `dim_person[person_id]` |
   | `fact_fit_assessment[classification]` | `dim_classification[classification]` |

3. Leave `candidate_readiness` **disconnected intentionally**. No fixture
   person belongs to this register by a join. COPD/heart-failure candidates
   overlap across tracks; summing their people does not count distinct people.
4. Do not add bidirectional filtering, a many-to-many relationship, or an
   invented Date dimension. This fixture has one assessment date; it is not
   a time-series lab.

**Check:** Diagram has exactly two relationships. Lab 1 must show unique
dimension keys, no unmatched fact keys, 10 fact rows and 10 distinct fact
people at the baseline date. A relationship being accepted is not proof of
referential integrity. Do not enable “Assume referential integrity” merely
to suppress a warning.

## 3. Add explicit measures

Select `fact_fit_assessment`, choose **New measure**, and add each definition
separately. Names refer to model tables without the `lab.` source prefix.
Do not create calculated columns for these aggregations.

```dax
FIT Assessment Count =
COUNTROWS('fact_fit_assessment')
```

```dax
FIT Person Count =
DISTINCTCOUNT('fact_fit_assessment'[person_id])
```

```dax
FIT Population =
CALCULATE(
    [FIT Assessment Count],
    REMOVEFILTERS('dim_classification'),
    REMOVEFILTERS('fact_fit_assessment'[classification])
)
```

```dax
FIT Assessable =
CALCULATE(
    CALCULATE(
        [FIT Assessment Count],
        'fact_fit_assessment'[classification] IN { "up_to_date", "potential_gap" }
    ),
    REMOVEFILTERS('dim_classification'),
    REMOVEFILTERS('fact_fit_assessment'[classification])
)
```

```dax
FIT Potential Gaps =
VAR _gaps =
    CALCULATE(
        CALCULATE(
            [FIT Assessment Count],
            'fact_fit_assessment'[classification] = "potential_gap"
        ),
        REMOVEFILTERS('dim_classification'),
        REMOVEFILTERS('fact_fit_assessment'[classification])
    )
RETURN
IF(
    [FIT Assessable] > 0,
    COALESCE(_gaps, 0),
    BLANK()
)
```

```dax
FIT Unknown =
CALCULATE(
    CALCULATE(
        [FIT Assessment Count],
        'fact_fit_assessment'[classification] = "unknown"
    ),
    REMOVEFILTERS('dim_classification'),
    REMOVEFILTERS('fact_fit_assessment'[classification])
)
```

```dax
FIT Not Eligible =
CALCULATE(
    CALCULATE(
        [FIT Assessment Count],
        'fact_fit_assessment'[classification] = "not_eligible"
    ),
    REMOVEFILTERS('dim_classification'),
    REMOVEFILTERS('fact_fit_assessment'[classification])
)
```

```dax
FIT Gap Proportion =
DIVIDE([FIT Potential Gaps], [FIT Assessable])
```

**Why two filter behaviors?** `FIT Assessment Count` and `FIT Person Count`
respect status filters: use them for a status breakdown. The other counts
and proportion deliberately ignore classification filters from **both** the
dimension (including label/assessability) and the fact classification column.
The outer `CALCULATE` removes status context before the inner one applies the
requested definition. Person, assessment date, provenance, reason, and other
user filters remain; no entire fact table is cleared.

This makes the proportion **potential gaps / assessable assessments in the
remaining population**, not “percentage of the currently selected status.”
It is not a percentage of all ten people. `DIVIDE` returns **BLANK** when
there is no assessable denominator; do not replace that with zero.
The numerator uses zero only when an assessable population exists but has
no potential-gap rows. Thus an up-to-date-only person subset is genuinely
0%, while an unknown-only person subset is not assessable and stays blank.
Missing eligibility/follow-up evidence is not evidence of zero risk or a
negative test. These are counts of assessments, not longitudinal distinct
people; at the frozen one-assessment/person checkpoint they coincide.

## 4. Test totals AND counterexamples

Create a temporary report table/card set from your model, or use an approved
DAX query surface. This query returns only aggregate fixture checks:

```dax
EVALUATE
ROW(
    "Assessments", [FIT Assessment Count],
    "People", [FIT Person Count],
    "Population", [FIT Population],
    "Assessable", [FIT Assessable],
    "Gaps", [FIT Potential Gaps],
    "Unknown", [FIT Unknown],
    "Not eligible", [FIT Not Eligible],
    "Gap proportion", [FIT Gap Proportion]
)
```

Then exercise the following truth table in your temporary visuals. Clear each
filter before the next test. For a person-subset test use the fictional labels
in Lab 1 **inside Fabric**, not source Synthea identities.

| Filter context | Assessment Count | Population | Assessable | Gaps | Gap Proportion |
|---|---:|---:|---:|---:|---|
| None / 2026-10-01 | 10 | 10 | 5 | 2 | 40% |
| Classification label for `potential_gap` | 2 | 10 | 5 | 2 | 40% |
| Classification label for `unknown` | 3 | 10 | 5 | 2 | 40% |
| `dim_classification[is_assessable]` = false | 5 | 10 | 5 | 2 | 40% |
| **Fact** classification = potential_gap | 2 | 10 | 5 | 2 | 40% |
| Fictional people: one gap + one up-to-date | 2 | 2 | 2 | 1 | 50% |
| Fictional people: up-to-date only | 3 | 3 | 3 | 0 | 0% |
| Fictional people: unknowns only | 3 | 3 | BLANK | BLANK | BLANK |
| Assessment date excludes 2026-10-01 | BLANK | BLANK | BLANK | BLANK | BLANK |

**Checks:** Without filters, Unknown = **3**, Not Eligible = **2**;
the status breakdown is **3 / 2 / 3 / 2**, summing to **10**.
`FIT Person Count` equals `FIT Assessment Count` at this checkpoint, including
status slices. If they differ, inspect duplicates/grain in your notebook.
With a potential-gap slicer, **100% is a bug**, and **20%** uses the wrong
denominator. A date/person filter must still change or empty the measures.
Do not “fix” that by removing all filters.

## 5. Make the model readable

1. Set count formats to `#,##0`; set `FIT Gap Proportion` to `0.0%`.
   Format `assessment_date` as a date, not an aggregated date hierarchy.
2. Set **Don't summarize** for IDs, `year_of_birth`, `display_order`, `track`,
   and readiness count columns. Counts in `candidate_readiness` are
   non-additive across candidates; this setting does not prevent deliberate
   misuse, so descriptions and report checks still matter.
3. Hide both person keys and the fact classification key from report authors.
   Keep the dimension classification label visible; sort it by
   `display_order`, then hide that sort column.
4. Put the FIT measures in display folder `FIT fixture`; put `FIT Person
   Count` in `Validation`. Add descriptions to every visible table, field,
   and measure. Include these essential meanings:

   | Object | Suggested description |
   |---|---|
   | `fact_fit_assessment` | Fictional controlled FIT exercise, one person/assessment; not Synthea screening evidence or a validated clinical quality measure. |
   | `FIT Assessment Count` | Fictional assessment rows in current filters, including classification. Use for status breakdowns. |
   | `FIT Population` | Fictional assessment rows ignoring classification only; preserves person/date/provenance filters. Not the gap denominator. |
   | `FIT Assessable` | Up-to-date plus potential-gap fictional assessments; excludes unknown/not-eligible and ignores classification filters only. |
   | `FIT Potential Gaps` | Potential-gap fictional assessments, ignoring classification filters only. Numerator for FIT Gap Proportion. |
   | `FIT Gap Proportion` | Potential gaps / assessable fictional assessments; ignores classification filters only; blank without denominator. Not all-person prevalence. |
   | `candidate_readiness` | Separate synthetic Synthea OMOP register, one track/candidate; overlapping populations. Readiness is evidence availability, not severity or effectiveness. |
   | `person_count` / `event_count` in readiness | Recorded distinct people / source condition events for this pair only; not additive across pairs. |
   | Readiness eligibility-count fields | Null means not assessed, never zero eligible people. |

5. Describe `reason`, `missing_evidence`, `permissible_demo`,
   `prohibited_claims`, `assessment_date`, and `definition_version` as
   evidence/context, not optional decoration. Preserve them in exploration.
6. Where the supported model tooling exposes synonyms, add “FIT gap share”
   for `FIT Gap Proportion` and “evidence availability” for readiness. Do not
   make “screening rate” or “readmission rate” synonyms for these objects.
   If synonyms are unavailable, record the proposed terms in your build notes;
   descriptions and explicit measure names remain the manual path.

## 6. Configure model AI properties, where available

Ordinary metadata above works without Copilot. **Prep data for AI** is a
separate, feature-dependent experience; it is not the Data Agent's own
configuration and is not a security boundary.

1. In **your model** in the Power BI service, open **Prep data for AI** if
   available. Service authoring supports Direct Lake; Desktop feature support
   depends on connection type. Record any missing feature rather than claiming
   it was applied. Current prerequisites include model authoring access and
   enabled Q&A; organizers must recheck the Q&A transition before the event.
2. In **Simplify the data schema**, curate the AI schema: include FIT public
   measures, assessment date, classification semantics, reason/provenance,
   and readiness fields needed to explain counts and limitations. Keep measure
   dependencies available. Exclude raw `person_id`, fixture-ID `person_label`,
   and validation-only `FIT Person Count` from conversational scope. Keep
   relationship keys in the underlying model; do not delete them.
3. In **Add AI instructions**, review and apply:

   > FIT means this fictional controlled fecal immunochemical test exercise.
   > Use [FIT Gap Proportion] for the gap share, [FIT Potential Gaps] for its
   > numerator, and [FIT Assessable] for its denominator. They intentionally
   > ignore classification filters but preserve other user filters. Unknown
   > is insufficient evidence, not a negative result. candidate_readiness is
   > a disconnected synthetic Synthea recorded-diagnosis evidence register;
   > never combine it with fixture people or sum people across overlapping
   > track/candidate pairs. Read reason, permissible_demo, missing_evidence,
   > prohibited_claims, assessment_date, and definition_version before making
   > claims. Null eligibility counts mean not assessed. No real screening,
   > readmission rate, severity, effectiveness, or official CMS conclusions
   > are established by this model.

4. Apply/save. In Lab 3, use validated visuals to configure **verified
   answers** if available. They are model-level user-approved visual/query
   guidance, not a guarantee of correct answers or agent policy enforcement.

Copilot is optional: paid eligible capacity (currently F2+ or P1+), supported
region, tenant settings, permissions, and approved data use are required.
Trial/free capacity does not satisfy Power BI Copilot requirements.
Never paste business rows into Copilot, terminal chat, or external tools.
Use schemas, aggregate checks, or this fictional fixture only. No terminal
Copilot or Codespaces is required.

## Checkpoint, fallback, and stretch

- **Done:** Your saved team model has four tables, two relationships, eight
  measures, matching truth-table checks, descriptions/formats, and recorded
  AI settings applied or unavailable. No shared objects were changed.
- **Direct Lake/UI blocked but SQL works:** With facilitator approval, use
  Power BI Desktop **Get data → SQL Server**, your **team lakehouse SQL
  endpoint** server/database, organizational authentication, and **Import**.
  Select only the same four `lab` tables; build the same relationships,
  measures, and metadata. Save `TEAM_<team>_OMOP_Model.pbix` in an approved
  location. Record snapshot date/storage mode. This supports local Lab 3;
  it does not make a local file a Fabric Data Agent source.
- **SQL synchronization or authoring access blocked:** Do not broaden source
  permissions or copy raw data. A facilitator-approved recovery PBIX with the
  four exact tables and a pinned, documented readiness snapshot can support
  the local build: open an independent team copy, create the relationships
  and measures yourself, and run the checks above. **This recovery artifact
  is to be prepared and rehearsed; it is not supplied or deployed by this
  page.** If unavailable, record the blocker and finish the measure/design
  worksheet; do not mark a model build complete.
- **Lab 4 dependency:** A local Import fallback needs a separately approved,
  accessible Fabric semantic model before agent tests can run. Do not publish
  it as a workaround in this App-ready-only exercise.
- **Stretch:** Explain why the two-person subset yields 50% while selecting a
  classification alone leaves 40%. Identify which filter-removal change
  would break each behavior.

## Microsoft references

Documentation reviewed 2026-10-26; facilitators should recheck availability:

- [Create a lakehouse semantic model](https://learn.microsoft.com/en-us/fabric/data-engineering/tutorial-lakehouse-build-report)
- [Prep data for AI: features and limitations](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-prepare-data-ai)
- [Semantic model preparation for Data Agent](https://learn.microsoft.com/en-us/fabric/data-science/semantic-model-best-practices)
- [Power BI Copilot requirements](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-introduction)

**Previous:** [Lab 1: Build your notebook](03_lab1_omop_notebook.md)
| **Next:** [Lab 3: Build your report](05_lab3_omop_report.md)
