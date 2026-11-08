# OMOP and Fabric Workshop: Coach and Participant Briefing

Coach delivery brief for the guided workshop and Open Hack.

## Recommended presentation structure

Use one participant-facing day-of deck, with a separate coach briefing or
coach-only appendix. Keep operational troubleshooting, validation gaps, and
release controls out of the participant teaching flow.

The central message:

> Build one trustworthy answer through notebook exploration, checked lakehouse
> summaries, notebook charts, and a lakehouse Data Agent. Then choose your own Open Hack
> question and tools, and explain your result, evidence, and limitations.

## 1. What everyone needs to hear

### Purpose and outcomes

- Learn by building, not by copying completed reference items.
- Practice using Copilot while checking its output against governed evidence.
- Understand what each Fabric item does and how the items connect.
- Leave with a working analytical path, reproducible checks, and a clear account
  of what the result does and does not establish.
- The goal is a defensible demonstration, not a production clinical application.

### How the day works

Four guided labs lead into a team build and short demonstrations:

| Stage | What participants build or do | Evidence of completion |
|---|---|---|
| Environment Check | Create a schema-enabled lakehouse and OMOP shortcuts in the assigned Fabric-capacity workspace | Free account with no Pro/PPU or trial; actual source reads checked separately from catalog visibility |
| Lab 1: Spark SQL notebook | Use Copilot to explore OMOP schemas, check keys, and calculate aggregates | All six key checks and reconciliation pass; checked results are saved in Markdown |
| Lab 2: Dataflow Gen2 | Prepare and refresh `lab.population_summary` and `lab.visits_by_type` with Power Query | Independent SQL readback matches source checks and saved refresh metadata |
| Lab 3: Notebook charts | Check saved summaries with `spark.sql`/Python, draw two charts, and check the explanation | **Lab 3 — Checked findings** contains the saved answer key |
| Lab 4: Lakehouse Data Agent | Select the two summaries directly; test and improve instructions | **Lab 4 — Agent checks** compares actual answers with the unchanged Lab 3 answer key |
| Open hack | Choose any evidence-backed question or useful tool; optionally see ontology context in a separate Gold-backed organizer agent | A working result, a reproducible check, and a limitation |
| Team demonstrations | Explain the question, solution, checks, and next steps | Audience can distinguish demonstrated results from proposed extensions |

Present the final clock-time agenda only after it is confirmed. The current
facilitator agenda is an eight-hour planning envelope, while lesson guidance
targets roughly 30–40 minutes per lab; allow demonstration, transition, and
recovery time rather than treating either as a performance guarantee.

### Where to work and find instructions

### HDAA26 setup slides: supplied infrastructure update

The supplied infrastructure update below is historical context, not verification
of the redesigned route. For current setup slides use **capacity-backed
assigned participant workspace with Fabric Free**, and validate its capacity/source access
separately. Present the labs as a connected notebook, lakehouse-table, chart,
and Data Agent experience grounded in checked evidence. The earlier update reports
readiness for instructor testing of **10 seats (91-100)**; remaining seats and
event-day capacity are still pending. Credentials must be distributed
privately: **no shared initial password belongs in the deck, notes, hub, or Git**.

| Setup slide | Participant-facing content | Coach notes / verification |
|---|---|---|
| Your account and seat | Account pattern `amc-fabric-lab-hdaa26-<seat>@establishedcorp.com`; privately supplied credential; mandatory password change at first sign-in | Match assigned seat 91-100. Allow license propagation; do not show credential notice on screen |
| Your Fabric workspace | **`fw-amc-fabric-lab-participant-<seat>`**, matching the workshop account's seat number; shared sources remain read-only | Confirm assigned-workspace capacity and authoring access. My workspace is not the guided-lab destination; demo workspaces remain instructor-only |
| Optional Foundry: access first | Shared project `mfproj-amc-fabric-lab-use2`; only proceed if instructor approves direct access | Account `mf-amc-fabric-lab-use2`, East US 2; supplied deployment `gpt-6.1-sol` / `2026-09-29` / Global Standard. Participants currently have resource-group Reader only |
| Rehearsal check and help | Sign in/change password -> matching workspace -> hub/source checks -> guided Fabric labs | Report missing or slow steps. Foundry testing is conditional on added access, not a core-lab prerequisite |

**Capacity note for coaches:** `fcazuredayuse2f64` is reported currently F2,
despite the name; scale-up for the event is planned, not verified. It is separate
from the existing shared preparation F16. PPU group assignment does not prove
all Copilot/Data Agent requirements or concurrency readiness.

**Instructor-only operational context:** instructor group
`SG - AMC Fabric Lab Instructors`, PPU group membership, Admin on the participant
and demo workspaces, Owner on `rg-amc-fabric-lab-use2`, and Foundry User on the
account/project are reported. Keep this out of participant permission promises.
Report access gaps rather than copying instructor credentials or granting
participants elevated roles as a workaround.

Lab instructions carry the same Fabric setup in **Environment Check** and
the optional project-access guidance in **Foundry Stretch**.

- Sign in to Microsoft Fabric with the workshop-authorized account and tenant.
- Use the workshop account's **assigned Fabric-capacity workspace** and the exact
  item names in setup.
- Find `amc-omop-learning-hub` through OneLake Catalog or the approved Fabric link.
- Keep the hub and assigned workspace in separate browser tabs.
- Start with Introduction and Environment Check.
- Lessons are released by the facilitator. Select **Refresh lessons** when
  instructed; the hub does not poll or refresh automatically.
- Shared sources and facilitator references stay read-only. Create and edit
  learner artifacts only in their assigned workspace.
- Opening the hub does not itself grant source-data or authoring permissions.

### The platform in one picture

Show a simple flow, not an exhaustive product catalog:

```text
Shared preparation: Bronze -> source-separated Silver -> Gold / OMOP
                                                   |
Approved OMOP tables -> Shortcuts in participant lakehouse
                              |                   |
                       Spark SQL checks -> Dataflow Gen2 preparation
                                                   |
                                       Saved analytical summaries
                                                   |
                                       Notebook charts + Data Agent

Facilitator references: sample models/reports, Gold ontology context,
                       instructor Patient Journey and DICOM teaching sample
```

Explain the distinctions:

- **Lakehouse / OneLake:** where files and tables are stored.
- **Notebook:** Spark SQL exploration/checks, saved-table readback, Python charts,
  and checked findings.
- **Dataflow Gen2:** Power Query transformations and refresh of the two local
  summary tables; it does not rely on notebook Python variables.
- **Analytical tables:** small checked summaries with explicit grain and run metadata.
- **Notebook charts:** a visual explanation of the saved result.
- **Lakehouse Data Agent:** conversational access to selected summary tables,
  with answers checked independently; it does not inherit reference-model DAX.
- **Ontology context:** governed entities, relationships, definitions and
  bindings that help a separate organizer agent interpret terms and select
  sources. The backing source executes the query; Graph/GQL is separate.

Use the deployed names `HDAA-DataEngineering` for shared resources and
`HDAA-Instructor` for instructor resources. Confirm assigned participant
account, assigned workspace/seat, capacity and authoring access before the event.

### Data provenance and interpretation

| Evidence type | What it supports | What it does not support |
|---|---|---|
| Synthea-derived clinical data | Synthetic workflow and analytical demonstrations | Real patient outcomes or actual AMC performance |
| Controlled fictional FIT fixture | A known-answer exercise for classifications and denominators | Observed Synthea screening history or clinical recommendations |
| Public CMS facility data | Published facility-level evidence with its source and period | A claim that workshop calculations implement official CMS methods |
| Illustrative calculated/scenario scores | Teaching calculations and bounded what-if exploration | Official CMS ratings, forecasts, or causal improvement claims |
| DICOM teaching sample | File access and demonstration linkage | Verified clinical linkage to a synthetic patient |

Never blend these sources into a claim of real clinical effectiveness.
Name the source model, grain, population, reporting context, and limitations
when presenting a result.

### AI and data-safety ground rules

- Use the approved Fabric surfaces for data-bearing exploration.
- Do not paste credentials, tokens, patient rows, DICOM headers/pixels, or
  data-bearing errors into external coding assistants, repositories, or slides.
- Use aggregate checks and technical metadata for troubleshooting outside Fabric.
- Treat generated code, SQL, and prose as proposals to inspect, not proof.
- Reuse checked summary definitions; inspect queries, joins and denominator logic.
- BLANK means unavailable when evidence or a denominator is missing. It is not
  automatically zero, and a blank denominator must not become a 0% rate.
- Do not infer the latest publication by taking the maximum UUID/run identifier.
- Do not invent CMS methodology, reporting periods, eligibility, or benchmarks.

### Core-lab reconciliation

Carry one question through all four labs: **How many people and visits are
recorded, and how are visits distributed by type?** Check Total People,
Recorded Visits, People with Visits, and Visits per Person against the notebook.
The last calculation divides visits by all source people, including those
without visits; it is not a percentage, annual rate, or readmission metric.
The population summary is one row, and visit-type counts are a separate grain;
do not join them or multiply population totals across types.
Counts come from the approved source rather than fixed lesson values.

### Guided demonstration cues

Use the current lesson instructions for exact prompts and complete fallbacks.
Show the end-to-end architecture before these demonstrations.

| Lab | Presenter sequence and recovery |
|---|---|
| 1 | Three Notebook Copilot stages: schemas, checked aggregates, explanation. Review Spark SQL before applying it. The fallback is two schema cells plus four Part C cells, not PySpark. Stop on failed keys/reconciliation or more than 100 raw types. Save checked totals/raw types and supplied source version or **not supplied** in Markdown. |
| 2 | Confirm **Member or higher** workspace access and connection access. Rerun all four Lab 1 Part C cells. Generate/save refresh ID and UTC timestamp, create `OMOP Learning Dataflow`, connect the same two shortcuts with full hierarchy, and add two required Text parameters. Use the two Dataflow Copilot prompts or complete Power Query fallbacks. Only summaries receive local `lab` destinations: Replace, Fixed schema, SQL metadata sync. **Save and run**, then run all three independent SQL readback cells using saved literals. Separate replacements are not atomic; reject mixed refreshes and rerun a full checked refresh. |
| 3 | Use the three Copilot stages: check saved evidence, draw two charts, explain. The first Python fallback uses `spark.sql` and assertions and defines its own variables; no earlier session state is required. Check the group limit before collecting types. Preserve unknown-null versus empty labels, empty-data semantics, units and denominator. Save **Lab 3 — Checked findings** as the Lab 4 answer key. |
| 4 | Rerun Lab 3 Part A and compare Lab 2 notes. Create the agent manually and select only the two summary tables. Notebook Copilot drafts instructions for manual application. Save **Lab 4 — Agent checks**; test numeric answers, metadata and unsupported questions against the unchanged answer key. Inspect source-native T-SQL, not notebook Spark SQL. Improve one instruction and retest without refreshing data. Keep the agent draft. |

The summary refresh ID/time is not source publication/version. If the coach
has not supplied the source version, record **not supplied**. The Data Agent
cannot read notebook Markdown, charts or variables, and source version is not
a column in its two selected summaries. Do not invent it.

Use the fictional FIT fixture only as an **optional** known-answer example:

| Classification / measure | Expected result |
|---|---|
| Up to date | 3 |
| Potential gap | 2 |
| Unknown / needs evidence review | 3 |
| Not eligible | 2 |
| Total fictional assessments | 10 |
| Assessable denominator | 5: up to date plus potential gap |
| FIT Gap Proportion | 2 / 5 = 40% |

Explain why unknown and not-eligible cases are excluded from the assessable
denominator. These are controlled teaching results, not real screening rates.

As a separate Shared Foundation illustration, previously verified synthetic
readmission totals were 6,161 eligible discharges, 864 readmissions, and about
14.0%. Label this as a separate population and recheck the current report
context before a live demonstration.

### How to ask for help

Give participants a named coach/help channel and a simple reporting format:

> Lesson and step -> expected result -> actual result -> last successful check.

- Ask early; do not repair shared resources or create a replacement workspace.
- Try the documented manual alternative if Copilot is unavailable.
- A coach may provide an approved checkpoint when recovery is needed.
- A useful failure report is progress; finishing by bypassing controls is not.

### Open-hack expectations and demonstration format

### Open Hack demonstration: Ontology context for a Data Agent

**Title:** Trace an Everyday Question Through Governed Context

**On-slide content:** Organization → Facility → Measure Result. Ontology
bindings connect business vocabulary to source data; the Data Agent selects
a backing source and generates a source-native query. Independently check
"How many facilities in this organization have measure results?"

**Visual:** Three entity cards with the declared Gold bindings and two
relationship labels. Precede the demonstration with the ontology-context,
Data Agent, and source-check key-points slide.

**Presenter notes:** Allow 5–10 minutes at kickoff. Before delivery, confirm
preview availability/runtime, deployed bindings, organizer source permissions
and an independently checked aggregate answer. Use a **separate organizer
demo Data Agent** with **Sources → Add sources → Add an ontology** and
`AMC_Shared_Ontology`. Inspect Organization contains Facility and Facility has
Measure Result; trace the chosen source and native query. Count distinct
facilities, not measure-result rows, using the same organization scope in the
independent check. Keep shared definitions read-only and show no patient rows.
Ontology supplies context; SQL/KQL/DAX runs against the underlying source with
the requesting user's permissions. Graph/GQL is a separate capability.

The preview cannot select individual entities within an ontology; do not
describe it as an aggregate-only security boundary. Sharing an agent does not
grant source access. The shared ontology is Gold-backed, not mapped to the
participant summaries. Do not expand the Lab 4 agent. If execution is
unavailable, show verified metadata and explicitly label execution **not run**;
do not invent counts. Live demonstration preparation/rehearsal remains an
organizer prerequisite. Ontology authoring is optional, not a fifth lab.

**Learning hub reference:** Open Hack kickoff -> Optional: See ontology context
in a Data Agent; Architecture; Lab 4's ontology explanation.

- Let teams choose any question or useful tool supported by approved sources.
- Offer ideas from OMOP, synthetic Gold experience/access examples, separate
  public CMS measures, and the shared ontology; these are not assignments.
- Recommend notebooks/charts, lakehouses/shortcuts, SQL, and lakehouse-backed
  Data Agents as tools for analysis and AI-supported solutions. Confirm capacity, source access,
  authoring location, and AI settings rather than treating Free as no prerequisites.
- Let teams choose a question, suitable tools, and a demonstrable result;
  keep disease tracks, formulas, and artifact counts open-ended.
- Define the grain, relevant evidence, and a suitable success check first.
- Keep scope small enough to demonstrate within the remaining build time.
- Do not assume clinical eligibility, complete follow-up, laboratory coverage,
  or causal effects just because a candidate has a readiness label.
- Use optional Foundry work only after the core path works and
  access/cost approvals are clear.

Recommended team demonstration sequence:

1. The question and intended user.
2. The data source and evidence type.
3. The working result in whichever tools the team chose.
4. A reproducible check and an AI failure or limitation encountered.
5. What is demonstrated, what remains uncertain, and the next responsible step.

Confirm the demo duration and any judging criteria before presenting them.

## 2. What coaches need in addition

### Infrastructure and instructor testing: coach-only

Keep these operational details out of participant lesson pages:

- The supplied infrastructure update covers rehearsal seats **91–100**, ten
  accounts; remaining event seats are pending. Participant pages use the
  assigned seat number rather than restricting instructions to rehearsal seats.
- PPU group assignment and enabled Fabric Copilot are reported configuration,
  not per-seat verification.
- Participant capacity `fcazuredayuse2f64` is reported **F2** for light testing;
  event scale-up is planned. Confirm actual capacity, AI feature availability,
  and concurrency before the event; the shared preparation capacity is separate.
- Instructor demo workspaces are `fw-amc-fabric-lab-demo-01` and
  `fw-amc-fabric-lab-demo-02`; instructors have reported Admin access to those
  and participant workspaces. Do not use that elevation to pass participant checks.
- Foundry participants currently have resource-group Reader only. Direct project
  use needs approved additional access. Instructors with newly assigned access
  can sign out/back in and allow propagation; that is not a participant role fix.
- Confirm the newest OMOP publication is `COMPLETE`, with matching
  `ops.output_inventory` versions and run lineage. Keep the source stable during
  the labs because shortcuts do not pin snapshots. Supply technical lineage to
  learners; do not ask them to execute organizer runtime checks.
- Ontology definition deployment and graph materialization are separate steps.
  Rehearse one read-only Gold-backed path before the kickoff and provide
  screen-share if participant graph access is unavailable.
- Before any future Fabric-to-Foundry connection, review authorization, service
  coverage, data classification, region/residency, logging, egress, and cost.
  The participant stretch remains fabricated and does not authorize an integration.

### Coach responsibilities

- Rehearse as a participant with the intended account, not with admin privileges.
- Guide the learner through the current instructions before supplying a fix.
- Keep learners in their assigned workspace; preserve shared foundations.
- At every checkpoint, ask the learner to explain the artifact, input/output
  grain, provenance, and reconciliation.
- Record actual timings, missing instructions, feature availability, and
  successful manual fallbacks.
- Escalate shared-source, tenant, permission, or capacity issues to the organizer.
- Never rerun baseline preparation, reset shared data, or change sharing to
  recover a participant lab without organizer approval.

### Coach validation handoff

These checks remain assigned to coaches; do not present them as completed:

| Check | Evidence to capture |
|---|---|
| Participant permissions | Hub access; source read without edit; shortcut creation; Spark and agent SQL reads under the intended identity |
| Free-only assigned-workspace route | Prior seat 101 checks in a personal workspace confirmed Free identity, lakehouse/notebook creation, Notebook Copilot and empty agent persistence, but source reads were denied. They do not validate the current assigned-workspace route. Rehearse all revised steps without Pro/PPU or trials; organizer/local builds are not proof |
| End-to-end participant build | Notebook source checks -> two saved analytical summaries -> notebook charts -> direct lakehouse agent, including empty results and matching run IDs |
| Instructor Patient Journey | Successful intended-identity run, sample access, and demonstration linkage |
| Graph traversal | Representative entities and relationships display correctly after refresh |
| Automated agent evaluation | Diagnose Cell 3; inspect existing SDK results before retrying; verify four outcomes |

User-confirmed checks: updated report readability/behavior, lesson gates, live
lesson display, and graph refresh. Technical checks also passed for source/model
aggregates, corrected provenance, imaging sync, SQL initialization, and deployed
definition readback. These do not replace non-admin rehearsal.

### Recovery and operational playbook

- Check account/tenant, item permissions, and source selection before changing code.
- If a feature is unavailable, use its documented manual route.
- If a source or SQL endpoint is not ready, escalate rather than rerun producers.
- If a notebook/evaluation job fails, inspect the preserved run and partial
  outputs before submitting again.
- Avoid simultaneous heavy Spark workloads on the shared F16 capacity; coordinate
  startup and recovery with the organizer.
- Keep detailed diagnostics in Fabric and share only redacted technical evidence.
- Checkpoint substitution must preserve provenance, dependencies, and the
  learner's ability to explain the result.

### Lesson release and pacing

- Intro/setup are open; the ten remaining lessons start withheld.
- The SQL release table controls availability; there is no participant browser
  write path.
- Release the next module at the agreed checkpoint and tell participants to
  select **Refresh lessons**.
- Withdrawal blocks subsequent access checks; it cannot erase content already
  read or currently displayed before the next check.
- Do not release all content or change existing decisions accidentally by
  reinitializing/resetting the backend.

### Optional tools

- Core labs use Fabric's browser tools and in-product Fabric Copilot, with
  manual alternatives where Copilot is unavailable.
- Foundry is a stretch, not a required dependency or an assumed deployment.

## 3. Suggested slide sequence

| Audience | Slides / topics |
|---|---|
| Everyone: opening | Welcome; outcomes; agenda; how the day works; safety and provenance |
| Participants: setup | Account/tenant; workspace/source map; hub discovery and manual refresh; help route |
| Everyone: teaching | Simple architecture; OMOP shortcuts; four connected people/visits labs; checking Copilot |
| Participants: lab transitions | Goal, input, expected output, reconciliation check, recovery path for each lab |
| Everyone: afternoon | Gold-backed ontology tour; broader dataset discovery; challenge selection; team demo format |
| Coaches only | Validation handoff; checkpoint/recovery playbook; release controls; operational escalation |

Keep detailed schema lists, exact prompts, troubleshooting procedures, resource
IDs, and SQL scripts in the hub or coach appendix rather than on main slides.
Use one verified screenshot or live demonstration per major build stage.

## 4. Decisions needed before slide production

### Architecture slides to include before Lab 1

These four slides summarize the architecture; the hub carries the detail.
Do not put the complete item inventory or technical deployment steps on slides.

| Slide | Main message and visible content | Suggested visual | Learning hub reference |
|---|---|---|---|
| 1. From sources to trustworthy evidence | Synthea synthetic inputs and public CMS follow separate paths through Bronze/Silver. Gold supports quality analytics; OMOP adds standardized clinical teaching structures and vocabulary. | Two source lanes branching into Gold and OMOP; label evidence types, not just product icons | Architecture: “Workshop architecture at a glance” and “Data flow and boundaries”; OMOP Data Reference: “Follow the source boundary” |
| 2. What the built Fabric items do | Lakehouses store; notebooks prepare/check/chart; pipelines coordinate; agents answer; ontology graphs connect. Preparation is organizer-owned, not a learner task. | Capability cards arranged as storage -> preparation -> experiences; graph branches directly from Gold | Architecture: “Workshop architecture at a glance” |
| 3. What you build, and what stays shared | Shared OMOP tables -> shortcuts in your lakehouse -> notebook checks -> saved summaries -> notebook charts and direct lakehouse agent. Shared sources stay read-only; your assigned Fabric-capacity workspace contains your artifacts. | Two swimlanes: shared read-only evidence and learner-owned artifacts, with a reconciliation link | Environment Check; Labs 1-4; Architecture: “Core lab path” |
| 4. Supporting experiences are separate | The learning hub delivers released instructions; its SQL database stores release decisions. The instructor Patient Journey/DICOM sample and ontology graph are supporting demonstrations, not mandatory core-lab dependencies. | Three side-by-side panels: learning delivery, instructor demonstration, graph exploration | Architecture quick-reference table; OMOP Data Reference; CMS Reference for source interpretation |

**Presenter notes:** Explain each arrow as a read, transformation, query, or
instruction relationship. A report does not feed the learning hub; the ontology
does not read through a semantic model; the fictional FIT fixture is not joined
to Synthea or DICOM. Keep these boundaries visible in all slide diagrams.

**Hub links for the deck:** Use the approved Fabric App link with lesson
selection for `09_architecture`, `11_omop_data_reference`, and
`12_cms_reference`. Verify links in the actual host before embedding them or
generating QR codes. These pages are gated: the facilitator must release them
before participants can follow the references and ask users to select
**Refresh lessons**. Do not promise unrestricted access or change release
decisions as part of deck creation.

- Event title, date, venue, final start/end times, breaks, and lunch.
- Participant experience level, team count, and assigned workspace/prefix list.
- Presenter/coach names, responsibilities, and help/escalation channel.
- Confirmed tenant sign-in instructions and participant-facing hub link/QR.
- Coach validation outcomes and the recovery checkpoints approved for the day.
- Open-hack challenge choices, demo duration, and any evaluation/judging criteria.
- Whether Foundry appears as an optional appendix or is omitted.
- Approved logos/template, screenshot permissions, and distribution location.

## Source references

- `facilitator-agenda.md`: preparation gates and eight-hour planning envelope.
- `coach-dry-run-email.md`: participant-mode rehearsal and optional tooling.
- `solutions-delivery.md`: recovery/checkpoint guidance.
- `omop-lab-reference-preparation.md`: controlled lab fixture and preparation.
- `../learning_hub/README.md`: deployed hub behavior and release controls.
- Current workshop validation handoff: report and gate checks confirmed; remaining
  participant, journey, graph traversal, and evaluation checks assigned to coaches.

The older `workshop-day-deck-content.md` is not the current operational truth:
its ungated-site instructions and earlier timings/source assumptions need
reconciliation before reuse.
