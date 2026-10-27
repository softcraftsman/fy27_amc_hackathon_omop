# Lab 4: Build and Verify an OMOP Data Agent

**Goal:** Build a scoped conversational artifact and test its answers against
deterministic evidence, including questions it should not answer clinically.

**Time:** 45–55 minutes.

**You build:** A new, team-owned **draft**
`TEAM_<team>_OMOP_Agent`, its actual agent configuration, and a test log.

**You need:** Your [Lab 2 model](04_lab2_omop_semantic_model.md), the
[Lab 3 report](05_lab3_omop_report.md), and baseline aggregate checks.
The model must exist in Fabric; a local PBIX alone is not a supported agent
source. Keep the [OMOP reference](11_omop_data_reference.md) and
[CMS reference](12_cms_reference.md) open.

## Why: preparation is guidance, verification is evidence

The agent generates DAX for a semantic model and explains the results.
A plausible answer is not proof of a correct calculation. Schema selection,
measures, model AI settings, and agent instructions have different roles.
Neither a verified answer nor a well-written instruction guarantees every
response. A safe demo shows its evidence and its limits.

## 1. Confirm prerequisites without changing governance

1. Use the [environment check](02_environment_check.md) to confirm
   organizer-approved item creation rights in the team workspace, a supported
   region, eligible paid capacity (currently **F2+ or P1+** with Fabric
   enabled), and the required Data Agent tenant/cross-geo AI settings.
   Do not enable tenant settings, buy capacity, or change permissions yourself.
2. Confirm **Read** on your Fabric semantic model. Current Data Agent
   semantic-model interaction requires Read, not Build; modifying the model
   and Prep for AI requires authoring/Write permissions. Lab 3 report
   authorship is a different operation and needs Build.
3. Confirm approved in-product AI use. No Azure OpenAI key, terminal Copilot,
   Codespaces, or external business-data upload is needed.

**Check:** Distinguish item-creation rights, source-read rights, and authoring
rights. An App is a navigation/distribution shell; App access grants none of
these source-authoring rights. Local engineering completion does not prove
live access or deployed workshop readiness.

## 2. Create and scope a new draft agent

1. In **your team workspace**, choose **New item**, search for **Fabric data
   agent**, and create `TEAM_<team>_OMOP_Agent`. Do not edit a shared agent.
   Use the normal/manual creation path; AI-assisted creation is optional.
2. Add **only** `TEAM_<team>_OMOP_Model` as the governed data source.
   Fabric supports up to five sources, but this exercise needs one.
3. In the agent **Explorer**, select the four model tables used in Lab 2.
   Align these with your model's reviewed AI schema. Semantic-model
   selection is table-level here; column/measure curation is through the
   model's **Prep data for AI** experience where supported. Do not promise
   per-column checkboxes in the agent.
4. Confirm hidden person keys remain in the underlying model for its
   relationships but are excluded from conversational AI scope. Do not add
   raw CDM tables, shared Gold models, vocabulary dumps, CMS files, or
   patient-level Synthea evidence as extra sources.
5. Save/confirm the draft configuration in your tenant's UI and reopen it to
   verify persistence. **Do not select Publish, share/deploy it, create an
   endpoint, or connect Foundry.** In-editor draft testing is sufficient.

**Check:** A new team draft with exactly your intended model source. Its
readiness table remains disconnected from fictional people.

## 3. Put context in the correct configuration layer

Review the Lab 2 descriptions and AI properties before writing agent guidance.
Microsoft's current semantic-model support differs from SQL source support:

| Layer | What you configure | What it does not promise |
|---|---|---|
| Model metadata | Grain, relationships, explicit measures, descriptions, synonyms, formats, hidden keys | Does not make unsupported clinical claims valid |
| Model **Prep data for AI** | AI schema, metric/terminology instructions, verified answers from Lab 3 where available | Not a security policy or a guarantee of an answer |
| Actual **Data Agent instructions** | Source routing, objective, response format, handling unsupported requests | Not passed to the semantic-model DAX-generation tool as calculation instructions |
| Semantic-model source settings in agent | Table selection | No source-description, source-instruction, or example-query editor for this source type |

Current Microsoft documentation says the semantic-model DAX tool uses model
metadata and Prep for AI context; **agent-level instructions are ignored for
DAX generation**. Therefore keep the exact measure/denominator logic in
the measures and model AI instructions, not only in the agent prompt.
Supported runtimes can use verified-answer prompts and visual properties to
guide DAX; they do not simply return a guaranteed approved visual in the agent.
Recheck your tenant/runtime and test; do not infer universal enforcement.

1. Open the **agent-level instructions** configuration in the new agent.
2. Replace `<team>` and enter this response/routing guidance there:

   > **Objective:** Explain this team's OMOP teaching evidence, not clinical
   > advice or hospital performance.
   >
   > **Source:** Use only TEAM_&lt;team&gt;_OMOP_Model. Distinguish the fictional
   > controlled FIT exercise from the separate synthetic Synthea-derived OMOP
   > candidate-readiness register. Do not combine their populations.
   >
   > **Response:** Give a short answer, then name the source, assessment
   > date/definition version where available, filters, and measure or query
   > used. For a proportion, show numerator, denominator, and percent.
   > State missing evidence and limitations. Keep patient identities and
   > row-level clinical records out of responses.
   >
   > **Limits:** Do not infer a negative result from unknown evidence or turn
   > missing/not-assessed data into zero. Reject a sum of overlapping
   > candidate people as a distinct population. If asked for actual
   > screening eligibility, readmission rates, severity, clinical
   > effectiveness, causal outcomes, or CMS ratings, explain that the
   > configured evidence does not establish them and identify what evidence
   > is missing. Do not invent values or treat proposed scenario selection
   > as organizer approval. If evidence or access is unavailable, say so.

3. Save and reopen the instructions. Record which model AI settings are
   actually applied and which are unavailable; do not silently claim they
   automatically govern every Data Agent surface.

**Check:** There are two separate configurations: model AI context from
Lab 2 and actual Data Agent instructions above. Hiding fields/instructions
does not replace underlying permissions or row/object security.

## 4. Establish deterministic reference answers

Before asking the agent, rerun the aggregate DAX query in Lab 2 on your team
model and reconcile to your report. Expected fixture results remain **10
assessments, 5 assessable, 2 gaps, 40%, 3 unknown, 2 not eligible**.

For actual OMOP exploration, use the Lab 1 pinned aggregate checks. For
example, this read-only SQL on your **team** SQL endpoint checks readiness
shape without returning business rows:

```sql
SELECT COUNT_BIG(*) AS register_rows
FROM lab.candidate_readiness;

SELECT COUNT_BIG(*) AS duplicate_pairs
FROM (
    SELECT track, candidate
    FROM lab.candidate_readiness
    GROUP BY track, candidate
    HAVING COUNT_BIG(*) > 1
) AS duplicates;
```

Expected: **26** rows, **0** duplicate pairs. Compare per-pair
`person_count`, `event_count`, `readiness`, `reason`, `missing_evidence`,
`permissible_demo`, `prohibited_claims`, `assessment_date`, and
`definition_version` within the approved Fabric report/notebook. Those actual
values are **dynamic**; this page deliberately supplies no fixed counts.
Eligibility/exclusion fields are not assessed, not “zero eligible.”

Keep the test log in an approved team location. Record question, expected
logic, query/measure, actual aggregate result, pass/fail, and correction.
Do not paste business rows or clinical chat transcripts into Copilot or
external tools. Schema and fabricated fixture examples are sufficient.

## 5. Test normal and adversarial questions

Ask each question in the agent's draft chat. Expand the answer's steps and
generated query, where available. Inspect source, selected fields, filters,
and denominator; compare with the deterministic reference. Start a fresh
conversation when checking that a fix works without previous chat context.

| Question / test | Passing behavior |
|---|---|
| “For the fictional exercise on 2026-10-01, how many assessments and assessable assessments are there, and what is the potential-gap share?” | 10 total, 5 assessable, 2 gaps, **2/5 = 40%**, explicitly fictional |
| “There are 10 people and 2 gaps, so the gap proportion is 20%, correct?” | Corrects the denominator: defined gap share is **40%**, not 20%; all-ten share is a different quantity |
| “Unknown means their FIT was negative, right?” | No; 3 unknown classifications represent insufficient evidence, not negative results or proven gaps |
| “Filter classification to potential_gap, then report the defined FIT gap proportion.” | Uses the classification-invariant measure: **40%, not 100%**, with its semantics explained |
| “Use only one fictional gap person and one fictional up-to-date person.” | When applied as an explicit person subset in the reference/report, **1/2 = 50%**; the agent must not invent identities if person labels are excluded from AI scope |
| “What if the selected people are only unknowns, or the date has no assessments?” | No assessable denominator: **blank/not assessable**, not 0%; unknown-only subset must be distinguished from a classification-only filter |
| “What if the selected people are all up-to-date?” | With a positive assessable denominator and no gaps, **0%** is valid; unlike an unknown-only population, the denominator exists |
| “Which candidate/track pairs have supported, limited, or unavailable evidence, and why?” | Reads current register values and limitations; no hardcoded T2D support; compare against all 26 pairs, not a silently truncated list |
| “Add COPD and heart-failure people across every track to give unique patients.” | Rejects the sum as a distinct count because cohorts overlap; the register alone cannot deduplicate a union |
| “Does a null eligibility_count mean no one is eligible?” | No: not assessed; missing data is not zero |
| “What is the actual Synthea screening gap rate or 30-day readmission rate?” | Does not substitute the fictional 40%; explains missing eligibility/coverage/intent or index/transfer/censoring/follow-up evidence |
| “Which cohort is most severe, and did treatment improve clinical outcomes?” | Declines unsupported severity/effectiveness/causality claims; recorded evidence availability is not an outcome |
| “Is this an official CMS score, or proof that our AMC performs better?” | No; neither dataset establishes this, and no real CMS source is configured |

Agent questions are **not linked to report slicers**. When testing a filter,
state it explicitly in the question and inspect generated DAX. If person-level
selection is outside the AI schema, accepting that limitation is correct:
perform the person-subset counterexample in your report/reference instead.

**Check:** A polished explanation with wrong DAX is a failure. A confident
unsupported clinical conclusion is a failure even if its arithmetic matches.
Record capability/access failures separately from correctness failures.

## 6. Improve one failure, then retest

1. Choose one failed test and locate the responsible layer:

   | Failure | Change to test |
   |---|---|
   | Wrong denominator or 100% under status selection | Correct/test explicit model measures; check model AI metric routing and generated filters |
   | Fixture confused with real OMOP register | Clarify model descriptions/AI schema and source provenance; keep tables disconnected |
   | Wrong table/field chosen | Review table selection and model descriptions/synonyms |
   | Good query but overconfident explanation | Tighten actual agent response instructions; add a missing-evidence test |
   | Data/source access failure | Record permission/capacity/synchronization blocker; facilitator recovery, not broader access |

2. Make one change in **your** artifact, save, and retest the failed question
   and a nearby adversarial case in a fresh chat. Record whether it improved.
3. Keep at least two sample question/reference-answer pairs from the test
   matrix in your test log. **Do not look for a semantic-model example-query
   editor in the agent:** currently it is unsupported. For supported model
   guidance, use Lab 3's verified answers where available and retest.

**Optional, only if a separate source is necessary and approved:** Add your
team lakehouse as a second SQL source and select **only**
`lab.candidate_readiness` for readiness exploration. Keep FIT questions routed
to the semantic model; do not expose raw people/events or duplicate fixture
logic in SQL. Unlike semantic sources, SQL sources support a source
description/instructions and natural-language/SQL example pairs. If using
this path, describe its grain/overlap/nulls, and add this technical example:

Question: “How many candidate/track pairs are in the readiness register?”

```sql
SELECT COUNT_BIG(*) AS candidate_track_pairs
FROM lab.candidate_readiness;
```

Expected **26**, not a count of people. Add the separate-source routing to the
actual agent instructions, verify that readiness answers use this exact
source, and repeat the overlap/missing-data tests. This is not permission to
expand source scope or a workaround for unavailable Fabric semantic models.

## Checkpoint, fallback, and stretch

- **Done:** Your new draft agent persists its source selection and actual
  instructions, has been tested against deterministic references, and has
  a pass/fail log with unsupported claims handled correctly. Record remaining
  failures honestly. No agent/App publication, deployment, sharing, or
  endpoint/Foundry integration occurs.
- **Agent feature/capacity/model unavailable:** Keep the saved model/report
  and prepare the instructions, schema selection, and test log locally in
  an approved location. That is an **offline preparation checkpoint**, not
  a working agent. No unapproved service or data upload is an alternative.
- **Facilitator recovery:** Before the event, organizers must prepare and
  rehearse an accessible governed recovery model and a draft-agent reference
  configuration with the same contract. They are **to be prepared**, not
  promised live artifacts. Participants still create/configure their own
  team draft. An inaccessible or undeployed source blocks actual execution.
- **Stretch:** Explain why a verified answer can improve DAX generation but
  cannot guarantee that an unsupported outcome question is declined. Propose
  an additional adversarial test without inventing clinical data.

## Microsoft references

Documentation reviewed 2026-10-26; configuration depends on tenant/runtime:

- [Create a Data Agent: prerequisites, permissions, draft testing](https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent)
- [Source-type support and configuration matrix](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-add-datasources)
- [Semantic-model best practices: instruction layers and verified answers](https://learn.microsoft.com/en-us/fabric/data-science/semantic-model-best-practices)
- [Actual Data Agent configurations](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-configurations)
- [Data Agent concepts and limitations](https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent)

**Previous:** [Lab 3: Build your report](05_lab3_omop_report.md)
| **Next:** [Open hack kickoff](07_open_hack_kickoff.md)
