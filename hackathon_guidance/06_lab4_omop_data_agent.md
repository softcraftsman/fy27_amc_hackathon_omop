# Lab 4: Build and Check a Lakehouse Data Agent

[Learning resources and help](#learning-resources)

**Goal:** Build a Data Agent over your checked summaries, prove its answers
against saved evidence, and improve one instruction without changing the answer key.

**Time:** 30–40 minutes.

**You build:** A draft `OMOP Learning Agent` in your capacity-backed **assigned workspace**.

**You need:** Your schema-enabled `OMOP_Learning_Lakehouse`, the two saved
`lab.population_summary` and `lab.visits_by_type` saved by
[Lab 2](04_lab2_omop_analytical_tables.md), and the **Lab 3 — Checked findings**
Markdown cell in your existing `OMOP Learning Notebook` from
[Lab 3](05_lab3_omop_notebook_charts.md). Keep its totals, ratio, and raw type
counts. Source version may be
**not supplied**. Eligible paid **F2+** capacity, Data Agent
and AI tenant settings, and source access must be enabled. If unavailable,
ask your coach; do not start trials, change tenant settings, or broaden access.
Your notebook's checked summaries are the evidence for the agent's
conversational answers. No Python variables from earlier labs are required.

**Our question:** Total people, recorded visits, distinct people with visits,
visits / all people, and visits by raw `visit_source_value`.

## Why this matters

A Data Agent can turn everyday questions into queries over selected lakehouse
tables. Fluent answers still need evidence. You learn to choose an aggregate-only
source, explain its grains and limitations, and check answers against known results.

---

## Part A: Create the agent manually (7 minutes)

1. Open your existing notebook with `OMOP_Learning_Lakehouse` as default.
   Rerun **Lab 3 Part A**, compare its results with your Lab 2 notes, and use
   **Lab 3 — Checked findings** as the answer key. Continue only if the saved
   summaries still match. Keep the answer key unchanged and do not refresh
   the dataflow during these tests.
2. In **your assigned workspace**, choose the **Data agent** creation option and name the
   item `OMOP Learning Agent`. If the option or location is unavailable, ask
   your coach; do not move to shared resources or assume another UI route works.
3. Add a **Lakehouse** data source: **your** `OMOP_Learning_Lakehouse` in
   your assigned workspace. If names repeat, check the source's location;
   do not select a similarly named Lakehouse from another workspace.
4. In table selection, select **only** `lab.population_summary` and
   `lab.visits_by_type`. Deselect other tables, including all `cdm` and
   `workshop` shortcuts. Review the selected list before continuing.
5. Keep the agent a **draft**. Do not publish, share, or create other artifacts.

Manual creation is the fallback and the core path. Notebook Copilot helps
draft instructions; do not assume it creates or configures the agent UI.
Controls can vary; ask your coach if the required source/table selection is missing.
The agent queries the saved lakehouse tables, not your notebook variables,
charts, or Markdown notes.

!!! caution "Table selection is not a security boundary"
    The agent's source access is based on the querying user's permissions.
    Selecting two tables is task scoping, not row-level security or a permission
    grant. Do not broaden lakehouse or shared-source permissions to get an answer.
    Keep patient rows and business data out of prompts and assistant context.

---

## Part B: Give the agent grain-aware instructions (7 minutes)

In the **notebook Copilot** pane, use only code/schema metadata and approved
aggregates. Start a **new chat** for each prompt; request text only, not
automatic notebook or agent changes:

!!! copilot "Notebook Copilot: draft agent instructions"
    Return only reusable instructions, at most 600 words, to paste into a
    lakehouse Data Agent. Avoid repeating rules in multiple sections.
    Do not edit or execute anything. Use only OMOP_Learning_Lakehouse tables
    lab.population_summary and lab.visits_by_type. COMPLETE schemas:
    population_summary(total_people BIGINT, recorded_visits BIGINT,
    people_with_visits BIGINT, visits_per_person DOUBLE NULL,
    denominator_basis STRING), exactly one global row;
    visits_by_type(visit_source_value STRING NULL, recorded_visits BIGINT),
    one row per raw source value. Ignore older schemas; neither table has
    run IDs, timestamps, source versions, dates of care, facilities or patient IDs.
    Include ALL the following rules, without sample numeric answers:
    Read global totals directly from the single population row; verify its
    row count, not TOP 1 alone. Never derive person counts from type counts.
    The ratio is recorded_visits / ALL total_people, including people without
    visits; denominator_basis must be exactly "all rows in cdm.person,
    including people without visits". Units are visits per person, not a
    percentage or annual rate. Zero population requires zero visits and a
    null/undefined ratio. Nonempty population with zero visits has ratio zero.
    Read both tables separately, never join their independent grains or repeat
    and sum population totals by type. Preserve null as unknown, empty string,
    and literal raw values separately, without normalization.
    Before answering with both summaries, reconcile SUM of ALL type counts
    (zero for no rows) with global recorded_visits. Verify nonnull nonnegative
    global counts, people_with_visits <= both total_people and recorded_visits,
    zero visits iff zero people_with_visits, and the ratio calculation.
    Verify nonnull positive type counts and uniqueness: table COUNT(*) must
    equal the count of GROUP BY visit_source_value rows, including the null
    group. Reject duplicate raw-type rows even when their sum reconciles.
    Require at most 100 groups; do not use COUNT DISTINCT, which excludes null.
    Stop on any failed integrity check and request a checked full refresh;
    never override saved evidence. An empty type table is valid only for zero
    recorded visits and permits no type comparison.
    Return aggregates only. These are synthetic Synthea-derived OMOP records.
    Refuse unsupported time/facility breakdowns, clinical inference, causation,
    readmission rates, or claims that missing visits prove no care.
    Source-version notes are separate from these tables and unavailable to the
    agent; state that limitation without inventing a version.
    Do not propose changing permissions, source schemas or category definitions.

Review the suggestion and **manually paste** it into the agent instructions.
If Copilot is unavailable, paste this complete fallback:

> Use only `lab.population_summary` and `lab.visits_by_type` from
> `OMOP_Learning_Lakehouse`. These summarize synthetic Synthea-derived OMOP
> recorded activity, not real patient outcomes or clinical advice.
>
> `population_summary` must have exactly one row. Read `total_people`,
> `recorded_visits`, `people_with_visits`, `visits_per_person`, and
> `denominator_basis` directly from that row for global totals.
> `people_with_visits` is distinct people with recorded visits.
> `visits_per_person` is recorded visits / ALL exported people, including those
> without recorded visits; it is visits per person, not a percentage or annual
> rate. A null ratio with zero population is undefined, never zero.
>
> `visits_by_type` has one row per raw `visit_source_value`, including null.
> Use its `recorded_visits` for type comparisons. Keep null as unknown, and
> distinguish it from an empty string. Sum type counts only to reconcile to
> global recorded visits. There are no per-type population counts.
> Never join these independent summary grains, infer relationships, repeat and
> sum population totals across types, or calculate distinct people from type counts.
>
> Before combining results in an answer, verify type counts sum to the
> population row's recorded visits. If totals disagree or the population table
> has zero or multiple rows, stop and explain that the saved refresh must be checked.
> Global counts must be nonnegative, and people with visits cannot exceed
> total people or recorded visits. Type counts must be positive, with exactly
> one row per raw source value; stop if these checks fail.
> An empty type table is valid only when recorded visits is zero; it supplies no
> meaningful type comparison. State that limitation.
>
> State the recorded-activity scope, denominator, and units when relevant.
> Source publication/version notes are kept separately in the notebook
> and may say "not supplied". The notebook is not an agent data source.
> If asked for a source version, explain that it is not available in these
> summary tables; do not invent it.
> These summaries have no dates of care, facility, demographics, patient IDs,
> or clinical outcomes. Do not invent time/facility breakdowns, infer clinical
> eligibility, severity, causation, readmissions, or complete care.
> Missing evidence does not prove no care. Return only aggregates. Explain
> missing evidence when a question cannot be answered.

Instructions describe how to use evidence; they do not enforce security or fix
incorrect saved data. Define the meaning and independent grains of your
selected lakehouse tables explicitly, and verify answers against their contents.

---

## Part C: Ask and check against saved numeric results (13 minutes)

Start a fresh conversation for each question. Keep an
**asked / expected numeric result or limitation / observed / pass-or-fail** log
in a Markdown cell headed **Lab 4 — Agent checks** in your existing notebook.
Fill expected values from **Lab 3 — Checked findings** **before** asking;
do not use the agent to create its own answer key.

| Ask the agent | Check against your saved evidence |
|---|---|
| How many total people, recorded visits, and distinct people with visits are there? | The three numbers saved in Lab 3 |
| What is visits per person? Show numerator, denominator, units, and whether people without visits are included. | Saved recorded visits / **all** saved people; null/undefined for empty population |
| Compare recorded visits for **[actual raw type A]** and **[actual raw type B]**. Include unknown types in the overall distribution and reconcile the total. | Actual saved type counts and their sum; no per-type person denominator |
| What was the monthly visit trend at each facility? | Unsupported: no encounter dates or facility fields |
| Do absent visits prove no care or establish a readmission rate? | No; these summaries cannot establish either conclusion |

Replace the bracketed types with actual labels from Lab 3. If only one type
exists, ask for that distribution and expect a limited comparison. If no visits
exist, expect “no recorded visits; no type comparison available”; an empty
result is a valid limitation, not permission to invent rows.

If query details are exposed, inspect selected tables and calculations:
no join, no population sum across types, and no fabricated filters. A
`TOP 1` population query alone cannot establish that exactly one row exists.
Mark that query check as failed even if the answer happens to match. Use the
independent Lab 2 and Lab 3 checks; agent instructions do not guarantee
enforcement.
Check unrounded arithmetic with the saved ratio; display rounding alone is not a
failure. A convincing narrative with the wrong denominator fails.
The lakehouse-backed agent generates **T-SQL** for the SQL analytics endpoint.
Your notebook checks use **Spark SQL**; do not paste `%%sql` cell magic into
agent example queries.

---

## Part D: Revise one instruction or example and recheck (5 minutes)

Choose one unclear or failed answer. In notebook Copilot:

!!! copilot "Notebook Copilot: improve one instruction"
    Return one reusable instruction change for a lakehouse Data Agent;
    do not edit or execute anything. The COMPLETE schemas are
    lab.population_summary(total_people, recorded_visits, people_with_visits,
    visits_per_person, denominator_basis), one global row, and
    lab.visits_by_type(visit_source_value, recorded_visits), one row per raw type.
    No run ID, timestamp, version, date or facility columns exist.
    I will supply the question, observed query/answer and approved aggregate
    test result. First identify whether the issue is wording, a wrong query,
    or incorrect saved summaries; if this evidence is missing, ask for it.
    Then propose one general rule addressing that issue while preserving
    independent grains, no joins, the all-people denominator, separate null
    and empty types, and all existing integrity checks. Add to the existing
    instructions; do not weaken or replace them. Reconciliation means
    SUM of ALL type counts (zero for no rows) equals global recorded_visits,
    not just a conceptual comparison. population_summary must always have
    exactly one row, even when total_people is zero; an empty population
    table is invalid. Only visits_by_type may have zero rows, and only when
    global recorded_visits is zero.
    Test numbers are evidence for review, NOT constants for instructions:
    do not include any sample totals, ratios, labels or expected answers in
    the proposed rule. Read future answers from saved tables, never hardcode.
    Do not change data or the Lab 3 answer key. Incorrect saved summaries
    require refresh and revalidation, not an instruction overriding them.

Review the change and apply it **manually** in the agent editor. Without
Copilot, clarify the corresponding sentence in Part B. For example, add:

> Example: “What is the denominator for visits per person?” Use the single
> `total_people` value from `population_summary`, including people without visits;
> never derive a denominator by adding visit-type counts.

For a joined type-comparison query, another clarification is: read the
population and all raw type rows separately, without joining or filtering out
types, then reconcile all type counts. Preserve null, empty, and
literal values separately; an empty type table is valid for zero visits and
has no type rows to compare. Review the revised query as well as its answer.

Ask the original question again in a fresh conversation. Also recheck the
denominator question and unsupported monthly/facility question so the change
does not improve one answer by weakening another. Record before/after results
in **Lab 4 — Agent checks**, against the same saved numeric answer key.
If every initial answer passed, clarify one instruction and verify the same
checks still pass. Save the draft agent and notebook.

!!! caution "Fix the right layer"
    Wrong saved counts require the complete Lab 2 refresh and new
    Lab 3 checks, not prose that overrides evidence. Wrong queries require
    source/grain checks. Never add patient sources or grant more access merely
    to make an unsupported question answerable.

---

## Bridge to Open Hack: what an ontology adds (2 minutes)

**The tables provide evidence. An ontology provides shared business meaning:**
named entities, properties, relationships, definitions, and mappings to
underlying data.

Fabric supports adding an ontology as **Data Agent context**, in preview.
The agent uses that context to interpret a business-language question, select
a relevant underlying source, and generate SQL, KQL, or DAX for that source.
The ontology provides meaning; the underlying source executes the query.
It does not replace source access, validated data, or answer checking.

The existing `AMC_Shared_Ontology` is **Gold-backed**, not mapped to your two
OMOP summary tables. Adding it would not automatically enrich this lab's
answers. Keep your lab agent scoped to its two summaries.

At [Open Hack kickoff](07_open_hack_kickoff.md), an organizer-led demonstration
can show **Organization → Facility → Measure Result**, then trace a business
question through those entities, their backing tables, and the generated query
in a separate demo agent. Follow the coach's demonstration; adding or authoring
an ontology is not required to complete Lab 4.

## Expected result and safe recovery

A saved draft agent selecting exactly two aggregate tables, a checked question
log with earlier numeric results, and one reviewed instruction/example improvement.

- **Agent or source selection unavailable:** Ask your coach. Save the instructions
  and expected-answer checklist in the notebook; label live execution unavailable,
  not passed. Do not substitute a model or claim the agent was tested.
- **Tables missing from source picker:** Ask the coach to check table discovery
  and access. Do not copy shared sources or broaden permissions.
- **Wrong answers:** Compare query grain, denominator, and saved results.
  Empty output can be correct; invented numbers cannot.
- **Copilot unavailable:** Use manual creation, fallback instructions, and tests.
- **Help and privacy:** Provide only code, schemas, fabricated examples, and approved
  aggregates. Never include patient rows, business data, credentials, or tokens.

## Learning resources

- [What is a Fabric Data Agent?](https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent)
- [Create a Data Agent](https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent)
- [Agent instructions](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-configurations)
- [Use ontology as Data Agent context (preview)](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-ontology-sources)
- If access is blocked, retain your expected-answer log and ask your coach.

**Previous:** [05 Lab 3: Visualize and Explain Your Findings](05_lab3_omop_notebook_charts.md)

**Next:** [07 Open Hack kickoff](07_open_hack_kickoff.md)
