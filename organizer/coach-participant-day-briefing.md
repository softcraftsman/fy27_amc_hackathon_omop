# OMOP and Fabric Workshop: Coach and Participant Briefing

Draft for review before building the day-of slide deck.

## Recommended presentation structure

Use one participant-facing day-of deck, with a separate coach briefing or
coach-only appendix. Keep operational troubleshooting, validation gaps, and
release controls out of the participant teaching flow.

The central message:

> Build one trustworthy answer from a notebook through a semantic model, a
> report, and a Data Agent. Then use that experience to build a bounded team
> solution and explain both its evidence and its limitations.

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
| Environment Check | Create a schema-enabled lakehouse and OMOP shortcuts in the assigned workspace | Can read shared data without copying it; Spark and model access checked separately |
| Lab 1: Notebook | Explore actual OMOP people and visits with Copilot | Explain the grain, counts, visits-per-person denominator, and limitations |
| Lab 2: Semantic model | Build a model over the checked outputs and prepare it for AI use | Measures reconcile to the notebook; definitions and source meaning are clear |
| Lab 3: Report | Build an understandable report | Visual totals reconcile; filters and labels behave as intended |
| Lab 4: Data Agent | Build and challenge an agent over the model | Answers have evidence; unsupported claims and unavailable values are identified |
| Open hack | Tour the Gold-backed ontology, select a supported challenge, and build a bounded solution | Working artifacts, reproducible evidence, and an honest limitations statement |
| Team demonstrations | Explain the question, solution, checks, and next steps | Audience can distinguish demonstrated results from proposed extensions |

Present the final clock-time agenda only after it is confirmed. The current
facilitator agenda is an eight-hour planning envelope, while lesson guidance
targets roughly 30–40 minutes per lab; allow demonstration, transition, and
recovery time rather than treating either as a performance guarantee.

### Where to work and find instructions

### HDAA26 setup slides: supplied infrastructure update

Use these as the setup content for the day-of deck. The update reports
readiness for instructor testing of **10 seats (91-100)**; remaining seats and
event-day capacity are still pending. Credentials must be distributed
privately: **no shared initial password belongs in the deck, notes, hub, or Git**.

| Setup slide | Participant-facing content | Coach notes / verification |
|---|---|---|
| Your account and seat | Account pattern `amc-fabric-lab-hdaa26-<seat>@establishedcorp.com`; privately supplied credential; mandatory password change at first sign-in | Match assigned seat 91-100. Allow license propagation; do not show credential notice on screen |
| Your Fabric workspace | `fw-amc-fabric-lab-participant-<seat>`; test account is Admin of its own workspace; shared sources remain read-only | Demo workspaces `fw-amc-fabric-lab-demo-01` and `fw-amc-fabric-lab-demo-02` are instructor-only destinations. Recheck data access separately |
| Your optional Codespace | EMU org `HDAA26-AMC-FabricHackOrg`; mirror `HDAA26-AMC-FabricHackOrg/fabric_workshop_codespace`; instructor-supplied enterprise sign-in route | Accounts provision from Entra; verify repo access, working prebuild, Copilot and Fabric tenant selection for each test seat |
| Optional Foundry: access first | Shared project `mfproj-amc-fabric-lab-use2`; only proceed if instructor approves direct access | Account `mf-amc-fabric-lab-use2`, East US 2; supplied deployment `gpt-6.1-sol` / `2026-09-29` / Global Standard. Participants currently have resource-group Reader only |
| Rehearsal check and help | Sign in/change password -> matching workspace -> hub/source checks -> optional Codespace/Copilot -> guided Fabric labs | Report missing or slow steps. Foundry testing is conditional on added access, not a core-lab prerequisite |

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

The supplied enterprise update supersedes the earlier public-repository /
personal-GitHub route for HDAA26 seats. Confirm the actual enterprise sign-in URL
before making a QR code; do not invent an EMU username or authentication URL.
Lab instructions carry the same setup in **Environment Check** and
**Foundry Stretch**.

- Sign in to Microsoft Fabric with the workshop-authorized account and tenant.
- Use the assigned participant/team workspace and item-naming prefix.
- Find `amc-omop-learning-hub` through OneLake Catalog or the approved Fabric link.
- Keep the hub and assigned workspace in separate browser tabs.
- Start with Introduction and Environment Check.
- Lessons are released by the facilitator. Select **Refresh lessons** when
  instructed; the hub does not poll or refresh automatically.
- Shared sources and facilitator references stay read-only. Create and edit
  learner artifacts only in the assigned workspace.
- Opening the hub does not itself grant source-data or authoring permissions.

### The platform in one picture

Show a simple flow, not an exhaustive product catalog:

```text
Shared preparation: Bronze -> source-separated Silver -> Gold / OMOP
                                                   |
Approved OMOP tables -> Shortcuts in participant lakehouse
                              |                   |
                       Notebook checks ------> Semantic model
                                                   |
                                          Report + Data Agent

Facilitator references: sample models/reports, ontology graph,
                       instructor Patient Journey and DICOM teaching sample
```

Explain the distinctions:

- **Lakehouse / OneLake:** where files and tables are stored.
- **Notebook:** where transformations, exploration, and checks are performed.
- **Semantic model:** reusable relationships, measures, and business meaning.
- **Report:** a visual explanation of the checked result.
- **Data Agent:** a conversational interface whose answers still need evidence.
- **Ontology graph:** a separate way to explore entity relationships, not a
  prerequisite for completing every core lab.

Use the deployed names `HDAA-DataEngineering` for shared resources and
`HDAA-Instructor` for instructor resources. Confirm assigned participant
workspace names before putting them on slides.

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
- Treat generated code, DAX, and prose as proposals to inspect, not proof.
- Prefer existing measures; inspect generated filters and denominator logic.
- BLANK means unavailable when evidence or a denominator is missing. It is not
  automatically zero, and a blank denominator must not become a 0% rate.
- Do not infer the latest publication by taking the maximum UUID/run identifier.
- Do not invent CMS methodology, reporting periods, eligibility, or benchmarks.

### Core-lab reconciliation

Carry one question through all four labs: **How many people and visits are
recorded, and how are visits distributed by type?** Check Total People,
Recorded Visits, People with Visits, and Visits per Person against the notebook.
The last measure divides visits by all people in the current person filter
context; it is not a percentage, annual rate, or readmission metric.
Counts come from the approved source rather than fixed lesson values.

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

### Open Hack slide: Explore the Ontology

**Title:** See How Domain Entities Connect

**On-slide content:** Ontology = entities and relationships; graph = exploring
those connections; semantic model = analytical measures and filter behavior.
Follow one Gold-backed relationship, identify its source, and suggest one
question it could help answer.

**Visual:** Two recognizable entity cards joined by the actual verified
relationship label, alongside the backing Gold tables.

**Presenter notes:** Allow 5–10 minutes during kickoff. Rehearse one relationship
path before the session. Use read-only exploration or a coach screen-share
if participant access is unavailable. The shared ontology reads Gold, not
the learner OMOP model; the Lab 4 agent does not automatically use this graph.
Ontology authoring is an optional stretch, not a fifth required lab.

**Learning hub reference:** Open Hack kickoff -> Meet the ontology; Architecture.

### Open Hack slide: Launch your Codespace

**Title:** Open Hack: Launch Your Team's Coding Environment

**On-slide steps:**

1. Sign in through the workshop's enterprise GitHub route.
2. Open **HDAA26-AMC-FabricHackOrg/fabric_workshop_codespace**.
3. Select **Code -> Codespaces -> New with options**; use the coach-approved
   branch and workshop devcontainer/machine size, then **Create codespace**.
4. Wait for browser VS Code to open; run **Codespace: Verify environment** and
   **Codespace: Verify required extensions** from **Tasks: Run Task**.
5. Confirm Copilot works with a non-data prompt; sign Fabric Explorer and the
   Fabric terminal tools into the workshop tenant and verify your assigned
   `fw-amc-fabric-lab-participant-<seat>` workspace.

**Footer:** Build only in your assigned workspace. Keep credentials and
data-bearing rows/errors out of GitHub/Copilot. Stop your Codespace when done.

**Visual:** Five-step launch strip with GitHub/Code menu, browser VS Code,
verification tasks, Copilot, and Fabric workspace icons. Use a repository
link/QR only after its access and approved branch are verified.

**Presenter notes:** The EMU identity is provisioned from the workshop Entra
account, but GitHub and Fabric still have separate sessions. The prebuild is
reported working, not a guarantee of startup time or individual entitlement.
Do not assume a personal GitHub account, buy services, or bypass enterprise
settings. If a Codespace already exists, resume the intended one instead of
creating duplicate environments. Ask a coach if the branch, devcontainer,
machine size, usage policy, or sign-in route is unclear. Core Fabric labs remain
usable without Codespaces; Foundry access is a separate approval.

**Learning hub reference:** Environment Check -> Optional HDAA26 GitHub EMU /
Codespaces check. Return to Open Hack challenges after setup.

**Takeaway:** Your Codespace is a coding tool; the learning hub is the instruction
source, and Fabric remains the approved environment for data-bearing work.

- Choose a question supported by the candidate-readiness evidence.
- Define the population, grain, required evidence, and success check first.
- Keep scope small enough to demonstrate within the remaining build time.
- Do not assume clinical eligibility, complete follow-up, laboratory coverage,
  or causal effects just because a candidate has a readiness label.
- Use optional Foundry or Codespaces work only after the core path works and
  access/cost approvals are clear.

Recommended team demonstration sequence:

1. The question and intended user.
2. The data source and evidence type.
3. The working notebook/model/report/agent path.
4. A reproducible check and an AI failure or limitation encountered.
5. What is demonstrated, what remains uncertain, and the next responsible step.

Confirm the demo duration and any judging criteria before presenting them.

## 2. What coaches need in addition

### Infrastructure and instructor testing: coach-only

Keep these operational details out of participant lesson pages:

- The supplied infrastructure update covers rehearsal seats **91–100**, ten
  accounts; remaining event seats are pending. Participant pages use the
  assigned seat number rather than restricting instructions to rehearsal seats.
- PPU group assignment, automatic EMU provisioning, enabled Copilot/Codespaces,
  and the working prebuild are reported configuration, not per-seat verification.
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
| Participant permissions | Hub access; source read without edit; shortcut creation; Spark and SQL/model reads under the intended identity |
| End-to-end participant build | Notebook -> semantic model -> report -> agent under participant identity |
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

- Core labs require Fabric, not a Codespace or a separate GitHub Copilot license.
- GitHub and Fabric sign-ins are separate.
- Codespaces availability, billing, employer policies, and Copilot entitlement
  require explicit confirmation.
- Stop optional Codespaces when finished; handle saving/deletion through the
  approved instructions.
- Foundry is a stretch, not a required dependency or an assumed deployment.

## 3. Suggested slide sequence

| Audience | Slides / topics |
|---|---|
| Everyone: opening | Welcome; outcomes; agenda; how the day works; safety and provenance |
| Participants: setup | Account/tenant; workspace/source map; hub discovery and manual refresh; help route |
| Everyone: teaching | Simple architecture; OMOP shortcuts; four-artifact people/visits path; checking Copilot |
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
| 2. What the built Fabric items do | Lakehouses store; notebooks prepare/check; pipelines coordinate; models define meaning; reports show; agents answer; ontology graphs connect. Preparation is organizer-owned, not a learner task. | Capability cards arranged as storage -> preparation -> meaning -> experiences; graph branches directly from Gold | Architecture: “Workshop architecture at a glance” |
| 3. What you build, and what stays shared | Shared OMOP tables -> shortcuts in your lakehouse -> notebook checks and model -> report and agent. Shared resources stay read-only; your assigned workspace contains your own artifacts. | Two swimlanes: shared read-only evidence and learner-owned artifacts, with a reconciliation link | Environment Check; Labs 1-4; Architecture: “Core lab path” |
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
- Whether Codespaces and Foundry appear as optional appendices or are omitted.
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
