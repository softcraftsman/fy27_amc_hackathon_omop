# Lab 3: Build an Evidence-Aware OMOP Report

**Goal:** Explain the fictional FIT result without disguising missing
evidence, then explore actual synthetic OMOP readiness separately.

**Time:** 35–45 minutes.

**You build:** A new, team-owned `TEAM_<team>_OMOP_Report` with two pages.

**You need:** Your [Lab 2 model](04_lab2_omop_semantic_model.md), its validated
measures, report authoring permission and Build permission on that model.
Workspace authoring and Power BI licensing still apply; Fabric App access
does not grant these permissions. Use the
[environment checks](02_environment_check.md).

## Why: a visual can tell the wrong story with correct numbers

A chart showing “2 out of 10” is not the defined FIT gap proportion. The
denominator is the **5 assessable** fictional assessments: **2/5 = 40%**.
Likewise, a sum of overlapping cohort sizes is not a hospital population.
Separate pages, explicit labels, and visible limitations make these mistakes
easier to detect. Keep the [OMOP reference](11_omop_data_reference.md) and
[CMS reference](12_cms_reference.md) available while designing.

## 1. Create a new report, not a copy of a shared report

1. In your approved team workspace, open `TEAM_<team>_OMOP_Model` and choose
   **New report** / **Create report**. Alternatively create a report and
   select this exact existing semantic model.
2. Start with a blank canvas. Save as `TEAM_<team>_OMOP_Report` in your team
   workspace. Confirm the model connection before adding visuals.
3. Rename the first page **Fictional FIT exercise**.

**Check:** You own a new report connected to your model, not to a shared
foundation or a shared report. This lab saves a working team report;
it does not publish an App, deploy content, or use “Publish to web.”

## 2. Build the fixture summary manually

1. Add cards using the **explicit measures**, not dragged numeric columns:

   | Measure | Plain-language title | No-filter result |
   |---|---|---:|
   | `FIT Population` | Fictional assessments, all statuses | 10 |
   | `FIT Assessable` | Assessable fictional assessments | 5 |
   | `FIT Potential Gaps` | Potential gaps among assessable | 2 |
   | `FIT Gap Proportion` | Fictional gap share of assessable | 40.0% |
   | `FIT Unknown` | Unknown: evidence insufficient | 3 |
   | `FIT Not Eligible` | Not eligible under fixture rules | 2 |

2. Add a horizontal bar chart with
   `dim_classification[classification_label]` on the category axis and
   **`FIT Assessment Count`** as the value. Sort by the model's classification
   order. With no filters it shows **3 up-to-date, 2 potential gap, 3 unknown,
   2 not eligible**. A bar chart makes category counts easier to compare than
   slices of a pie.
3. Add a compact table with classification label and `FIT Assessment Count`.
   Its total is 10. Do **not** put the status-invariant proportion or
   `FIT Potential Gaps` on the status bars: repeated values are not status
   counts.
4. Add an assessment-date slicer using the fact's **date field**, not an
   auto-generated hierarchy. Select **2026-10-01**. There is only one fixture
   assessment date; do not invent a trend.
5. Add a classification-label slicer for exploring the status chart.
   Add a text caption: **“Status filters change the breakdown; headline FIT
   population, assessable count, and gap share deliberately ignore status
   filters. Person/date filters still apply.”**
6. Add a tooltip or adjacent explanation for the rate:
   **“Potential gap / (up-to-date + potential gap), excluding unknown and
   not eligible. Blank means no assessable denominator; not 0%.”**

Add a visible provenance text box:

> **Fictional controlled FIT teaching exercise — assessment 2026-10-01.**
> Ten fictional fixture people, not observed Synthea screening history.
> Unknown is insufficient evidence, not a negative test or a proven gap.
> This is not a clinical recommendation, real screening rate, readmission
> measure, or official CMS result.

**Check:** The headline is **40.0%**, not 20% or a sum/average of percentages.
All status labels remain understandable without color.

## 3. Add the separate OMOP readiness/reference page

1. Create a second blank page named **Synthetic OMOP evidence readiness**.
2. Add a **table**, using only `candidate_readiness` fields:
   - `track`, `candidate`, `readiness`, `person_count`, `event_count`
   - `reason`, `permissible_demo`, `missing_evidence`, `prohibited_claims`
   - `assessment_date`, `definition_version`
3. Set counts and `track` to **Don't summarize** in the visual. Turn off
   totals/grand totals. Each row represents a unique `(track, candidate)`
   pair, not a unique population. Enable wrapping or use an adjacent detail
   table/tooltips so limitations are actually readable.
4. With filters cleared, confirm **all 26 pairs** are accessible by scrolling,
   including dementia and the COPD/heart-failure appearances across tracks.
   Use a taller table or split the same page into aligned detail visuals if
   needed; do not silently keep only “top 10.”
5. Add optional readiness/track slicers **on this page only**. Do not sync
   fixture slicers here. Clear them before saving the baseline view.
6. If showing `eligibility_count`, `exclusion_count`, or
   `unknown_eligibility_count`, explain their nulls as **not assessed**.
   Do not fill blanks with zero. Do not build an eligibility-rate card.

Add a visible text box:

> **Synthetic Synthea-derived OMOP evidence register; not the fictional FIT
> population.** Counts and readiness depend on the pinned build. Candidates
> overlap within/across tracks: no sum of candidate people is a distinct
> population. Readiness indicates available recorded evidence, not clinical
> severity, eligibility, treatment effectiveness, or complete follow-up.
> Proposed `selected_cohort` remains subject to organizer review.

**Check:** Compare every pair's displayed counts/status/context to your
Lab 1 aggregate register **inside Fabric**. No fixed Synthea count or
unconditional T2D support is expected. Do not join this page's population
to fictional fixture people or present either as real AMC outcomes.

## 4. Make it accessible and test interactions

1. Use descriptive page/visual titles, readable text, high contrast, and a
   consistent layout. Never encode “unknown” versus “gap” only by red/green.
   Add meaningful alt text and a sensible keyboard tab order.
2. Keep the assessment date/provenance visible. Explain any filter that changes
   the analytic population. Avoid tooltips as the only location for critical
   limitations.
3. Select the potential-gap bar or slicer: status counts should reduce to 2,
   but the headline must stay **2 / 5 = 40%**, with its caption visible.
   Unknown selection must not turn into 0% or “negative.”
4. Temporarily use fictional `dim_person[person_label]` to select one gap and
   one up-to-date person from Lab 1. The headline becomes **1 / 2 = 50%**.
   Up-to-date-only people produce 0%; unknown-only people produce a blank
   rate, not zero. Remove this test
   slicer before saving if it is not part of your intended report.
5. Exclude the assessment date: blanks should not be narrated as zero gaps or
   perfect screening. Clear all temporary filters and save.

**Reconciliation checklist**

- [ ] Lab 1, Lab 2, and the unfiltered FIT visuals agree: 10 / 5 / 2 / 40%;
      unknown 3; not eligible 2; status bars sum to 10.
- [ ] Classification and person/date counterexamples behave differently as
      documented; rates are never implicitly summed.
- [ ] Readiness table contains all 26 unique pairs with filters cleared;
      actual counts/definitions match the pinned register.
- [ ] No grand total across overlapping candidates; no combined clinical rate.
- [ ] Both pages carry the correct and different provenance labels.
- [ ] Save, close, and reopen using your authorized workshop account; check
      the connection, saved filters, readable limitations, and keyboard use.

## 5. Optional Copilot and verified-answer preparation

The manual steps above are the complete report-building path. If your tenant,
capacity, region, licensing, and permissions allow **in-product** Copilot,
ask it for layout suggestions using schemas and fictional aggregate facts:

> Suggest a two-page layout for my model. Page one is the fictional FIT
> exercise: explicit FIT measures, 2 potential gaps / 5 assessable = 40%,
> plus status counts and an assessment-date slicer. Explain that classification
> does not filter the headline rate. Page two is a separate candidate-readiness
> table with no totals across overlapping cohorts. Do not invent trends,
> eligibility, outcomes, or clinical recommendations.

Review and correct suggestions using the same checklist. Do not upload
business rows/screenshots to Copilot or external tools. Copilot is optional;
report permissions and the model's measures are still required.

Where **Set up a verified answer** is available, select a validated visual
in report edit mode and configure two question/visual pairs:

| Trigger question | Validated visual |
|---|---|
| “What is the fictional FIT gap share among assessable assessments?” | Card using `FIT Gap Proportion`, baseline fixture context and visible denominator explanation |
| “How are the fictional assessments classified?” | Classification count chart using `FIT Assessment Count` |

Review filters and save through the supported Power BI experience. Verified
answers are stored on your **semantic model**. They guide supported Copilot
and Data Agent experiences; they do not enforce every response or transfer
agent-level policy. The Data Agent may use the visual's query structure
without returning the visual. Record **unavailable** if your environment
does not expose this feature; do not pretend it was configured.

## Checkpoint, fallback, and stretch

- **Done:** A saved, reopenable team report with both pages and completed
  reconciliation. Record the model name, snapshot date, and any unavailable
  AI features. It is App-ready content, not a published App.
- **Copilot unavailable:** Follow the manual steps; nothing in the report
  design depends on Copilot.
- **Service authoring blocked:** If Lab 2 used an approved local Import PBIX,
  build these pages in that team-owned Desktop file and save it locally in
  the approved location. Do not publish it to bypass the restriction.
- **Recovery:** An organizer-approved, pinned recovery model/PBIX must be
  prepared and tested before the workshop; none is promised by this guide.
  Build your own report pages on a team copy. If it is unavailable, record
  the dependency blocker rather than claiming a completed report.
- **Stretch:** Ask a peer to explain why an unknown-only person selection is
  blank while an unknown classification slicer leaves the headline at 40%.
  Improve the captions until they can explain the distinction.

## Microsoft references

- [Create reports on Fabric semantic models](https://learn.microsoft.com/en-us/fabric/data-warehouse/create-reports)
- [Power BI accessibility](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-accessibility-creating-reports)
- [Configure verified answers](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-prepare-data-ai-verified-answers)
- [Copilot requirements and limitations](https://learn.microsoft.com/en-us/power-bi/create-reports/copilot-introduction)

**Previous:** [Lab 2: Build your semantic model](04_lab2_omop_semantic_model.md)
| **Next:** [Lab 4: Build your Data Agent](06_lab4_omop_data_agent.md)
