# Delivering OMOP Lab Checkpoints

Prepare and rehearse the revised checkpoints before the workshop. A recovery
instruction is not evidence that an item exists or that a learner can use it.
No checkpoint may introduce a Power BI model/report or Pro/PPU dependency.

## Required reference chain

| Lab | Reference | Required evidence |
|---|---|---|
| 1 | Notebook source-check cells | Approved OMOP shortcuts; non-null unique keys; orphan checks; dynamic people/visit totals; visit types including unknowns |
| 2 | Learner-owned analytical summaries | `lab.population_summary` has one row; `lab.visits_by_type` has one row per raw visit type; matching run IDs/timestamps; saved values reconcile to the source checks |
| 3 | Notebook charts and explanation | Saved summaries reconcile; labels, denominator, unknowns, empty results, source and limitations are explained |
| 4 | Lakehouse-backed Data Agent | Only the intended summary tables selected; checked answers; unsupported/ambiguous-question handling; one improvement and recheck |

Labs 1-3 reuse the same notebook. Lab 4 does not inherit measures or
relationships from the existing reference models. Population and visit-type
summaries are independent grains, not join partners.

The fictional FIT fixture remains an independent optional exercise. It is not
a replacement for the source-backed people/visits checkpoints.

## Recovery using real permissions

1. Keep organizer reference writes separate from shared OMOP/Gold. Use
   schema-enabled storage and record the source publication used.
2. Prepare reviewed code cells and instructions that a learner can execute in
   their assigned Fabric-capacity workspace. Do not distribute source rows.
3. Rehearse with a genuine Fabric Free identity without Pro/PPU or a trial.
   Test source reads, learner-owned writes, saved readback, SQL synchronization,
   and direct lakehouse agent answers separately.
4. If sharing an organizer reference, grant only the reviewed access and test
   it as the learner. Visibility does not grant source data access, edit rights,
   or the ability to copy an item. Never use organizer credentials.
5. Release only the relevant checkpoint. Use the existing SQL lesson-release
   controls separately; navigation visibility is not data security.

The learning hub is a native Fabric App, not a Power BI Org app. Opening it does
not authorize linked source data or learner item creation.

## If a checkpoint is unavailable

Pause dependent execution and capture the blocker. Learners can review code or
prepare agent instructions, but those are not successful source reads or a
completed working agent. Do not guess missing counts, silently change the
population, activate a trial, or rerun/reset the shared platform.

## Privacy and publication

Release reviewed code, descriptions, approved screenshots, and safe aggregate
checks, not patient extracts, credentials, or licensed Athena files. Aggregates
still need any applicable disclosure review. Publishing guidance or checkpoints
outside the tenant requires separate approval.
