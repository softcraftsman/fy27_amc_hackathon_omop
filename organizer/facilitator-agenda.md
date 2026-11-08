# Facilitator Agenda: OMOP and Fabric

An eight-hour workshop: four scaffolded build labs, then an open-ended team hack.
Timings are a rehearsal target, not a capacity/performance guarantee. Recover a
blocked lab with a tested [checkpoint](solutions-delivery.md), not by bypassing
source readiness, permissions, or provenance checks.

| Time | Block | Pages |
|---|---|---|
| 0:00-0:30 | Introduction and team/source setup | 01-02 |
| 0:30-1:20 | Lab 1: Build an OMOP notebook and checked analytical outputs | 03 |
| 1:20-2:10 | Lab 2: Prepare and save trustworthy analytical tables | 04 |
| 2:10-2:25 | Break | |
| 2:25-3:05 | Lab 3: Chart saved results in the notebook and explain limitations | 05 |
| 3:05-3:50 | Lab 4: Build and challenge a lakehouse-backed Data Agent | 06 |
| 3:50-4:25 | Lunch | |
| 4:25-4:45 | Open hack kickoff and challenge selection | 07-08 |
| 4:45-5:00 | Architecture reference and optional Foundry orientation | 09-10 |
| 5:00-7:15 | Team build and evidence checks | 08, with 11-12 as references |
| 7:15-8:00 | Team demos and close | |

Reference pages 11-12 remain available throughout. Architecture is deliberately
after the guided path in the navigation; use its link earlier only when someone
needs context. Foundry is optional and must not consume the core recovery buffer.

## Preparation gates

- Deploy and validate the actual OMOP source in the approved environment.
  The local repository and App package do not establish workshop readiness.
- Rehearse with a genuine Free account, no Pro/PPU or trials, in its actual
  assigned Fabric-capacity workspace: source OneLake read, default lakehouse,
  Spark checks, local summary writes/readback, notebook charts, SQL
  synchronization, and lakehouse Data Agent answers. Do not use shared
  Power BI report viewing as a prerequisite or recovery path.
- Record the publication run and source pins. Verify dynamic people/visit
  totals and both summary tables against the source. If using the optional
  fictional FIT exercise, separately check 10 people, 3/2/3/2 classifications,
  assessable 5, and potential-gap proportion 40%.
- Review the source map and optional idea examples, including the 26 diagnosis
  readiness entries. Do not require a track or promise data support before profiling.
- Confirm each assigned workspace's capacity, learner authoring permissions
  and schema-enabled lakehouse. Match `fw-amc-fabric-lab-participant-<seat>`
  to the account's seat; do not redirect participants to My workspace.
- Test AI-feature availability and the documented manual routes. Verify current
  capacity, tenant, region, account, and licensing requirements.
- Prepare all four checkpoints and test dependency access before release.
- Review the App publishing plan, approved content location, audiences, and
  authoring links. Viewing the App does not grant data or editing permissions.
- Rehearse the Fabric browser build paths and manual alternatives to Fabric Copilot.
- Prepare Foundry only if that stretch is selected and separately approved.

## Facilitate progressively

At each checkpoint, ask learners to explain the Fabric item, its input/output
grain, its provenance, and how they checked the result. Move forward only after
the preceding artifact is usable or an approved checkpoint is substituted.

Page order guides the learning; an unlisted URL, navigation state, or page code
is not an access-control boundary. Use real item permissions for checkpoint
release. Do not publish private vocabulary files, row extracts, or credentials.

## Close

Collect artifact names, reproducible aggregate checks, AI failure examples,
limitations, and approved next steps. Keep clinical rows and detailed diagnostics
inside Fabric. Revoke temporary access or clean up team artifacts only through
the organizer's reviewed teardown plan; never reset shared data during the event.
