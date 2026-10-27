# Delivering OMOP Lab Checkpoints

Prepare and rehearse these reference items before the workshop. A recovery
instruction is not evidence that a solution item already exists.

## Required reference chain

| Lab | Reference item | Required evidence |
|---|---|---|
| 1 | `OMOP Lab 1 - Reference` notebook and solution lakehouse | Published-source gate; the four `lab` tables; fixture 10, 3/2/3/2, assessable 5, gap proportion 40%; actual 26-row candidate register |
| 2 | `OMOP Learning Model - Reference` | Correct fixture relationships, disconnected candidate reference, measures, AI preparation/manual fallback, filter-context tests |
| 3 | `OMOP Learning Report - Reference` | Fixture and candidate evidence visibly separated; numbers reconcile to notebook/model |
| 4 | `OMOP Learning Agent - Reference` | Approved sources/configuration, answer checks, and unsupported/ambiguous-question handling |

Fixture people must never be linked to Synthea/Gold people. Candidate counts may
overlap and are not additive. Do not replace missing real cohort support with
fictional evidence.

## Release using real permissions

1. Use an organizer-controlled solutions workspace and schema-enabled solution
   lakehouse. Keep its writes separate from shared OMOP and Gold.
2. Build the items in dependency order and record the completed source run.
3. Use approved item sharing and stage-specific security groups where supported.
   Do not grant workspace-wide Viewer access while claiming that only one
   checkpoint is visible.
4. Test with a learner account: item visibility, source-data access, semantic-model
   Read/Build requirements for the intended activity, and team authoring rights.
5. Release the relevant item when a lab checkpoint is reached. Viewing a solution
   is not permission to modify it.
6. Let a learner use a reference model/report in place only when downstream
   permissions support that path. Otherwise provide a tested team-owned copy or
   facilitator-assisted rebuild; do not assume every item type copies reliably.

Lab 3 and Lab 4 depend on the semantic model, not on publication of the final Org
app. App audience access and model/source permissions must be tested separately.

## If a checkpoint is unavailable

Pause the dependent exercise, use the lab's deterministic manual/reference
questions, and record the blocker. Do not guess missing counts, silently change
the population, or direct learners to run/reset the shared platform builders.

## Privacy and publication

Release source code, descriptions, approved screenshots, and aggregate checks,
not patient extracts or licensed Athena files. A public download, unlisted URL,
client-side page code, or saved browser progress is not a confidentiality control.
Publishing guidance or checkpoints outside the tenant requires separate review.
