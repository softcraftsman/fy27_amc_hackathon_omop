# OMOP Workshop Delivery Risks and Readiness

The core workshop uses Fabric-native browser authoring. Foundry is optional,
not a dependency for the four guided labs.

## Source readiness and reproducibility

- Deploy and rehearse before the event; Git/App definitions do not create data.
- Require the latest completed OMOP run and current Delta output lineage.
  A stale validation table or a lagging SQL endpoint is not a reason to rebuild.
- Retain pinned Silver versions, Athena fingerprints, and assessment dates.
- Verify fixture counts independently from Synthea support and candidate overlap.
- Review supported cohort selection and document honest unavailable/limited cases.
- Keep shared builders, resets, configuration, and vocabulary files organizer-only.

## Permissions, capacity, and features

- Separate shared-source read access, team authoring, solution sharing, Fabric App
  item access, and workshop roles. None of these substitutes for the others.
- Verify current tenant, regional, licensing, and capacity requirements for
  lakehouses, notebooks, Copilot, lakehouse-backed Data Agents, and native Fabric Apps.
- Test guest/learner accounts, not only workspace admins. An active F8 is not a
  measured concurrency envelope or a universal free-viewer/AI entitlement.
- Rehearse both Spark source reads and SQL synchronization of Lab 2's saved
  summaries. Notebook success is not proof of the agent's SQL access.
- Use a genuine Free account with no Pro/PPU or trial for the revised
  assigned-workspace rehearsal. The workspace must have Fabric capacity and
  appropriate non-Power-BI authoring access. Models/reports remain outside this
  design; switching workspace does not remove their author-license requirements.
  Existing reference models/reports
  are not recovery dependencies.
- Prior seat 101 validation in a personal workspace confirmed lakehouse/notebook creation,
  Notebook Copilot, and empty Data Agent persistence, but source reads were
  denied. It does not validate the current assigned-workspace route; the
  revised end-to-end path is not yet verified.
- Keep manual authoring and approved checkpoints available for AI/preview gaps.
- Prevent name collisions with team-owned workspaces/lakehouses and prefixes.

## AI and interpretation

- Keep unknown/excluded people out of the fictional assessable denominator.
- Do not add overlapping candidate populations or interpret fixture identities
  as actual Synthea patients.
- A lakehouse agent does not inherit reference-model DAX or relationships.
  Verify generated queries and answers, not just a fluent reply. Its two
  summary grains are independent; do not join them or multiply population totals.
- Diagnosis availability does not establish screening eligibility, complete
  follow-up, severity, clinical effectiveness, or a validated phenotype.
- Keep public CMS aggregates separate from synthetic/fictional outcomes.

## Privacy and distribution

- Keep clinical rows and detailed diagnostics within the approved Fabric surface.
  External assistants receive only approved technical metadata, redacted
  aggregates, code, and clearly fictional examples.
- Do not upload Athena files, secrets, signed URLs, or patient extracts to an App,
  Git, public website, or a Foundry extension.
- Use an approved content host if the App links to guidance. The App is not a
  generic HTML hosting service; unlisted URLs and robots rules do not secure it.
- Publishing remains a reviewed action. The legacy public website route is
  optional and must not run automatically when draft guidance is pushed.

## Readiness checklist

- [ ] Source deployed; full non-admin rehearsal passed
- [ ] Source pins and completed publication/run checks recorded
- [ ] Exact fixture and actual candidate reference results verified
- [ ] Assigned workspace/seat, capacity, authoring, schemas, OneLake reads and local writes tested
- [ ] Summary run IDs, notebook charts, SQL synchronization and agent answers reconcile
- [ ] AI features and manual alternatives tested
- [ ] Four checkpoint artifacts and downstream access verified
- [ ] Native Fabric App prerequisites, item access, workshop roles, licenses, and source permissions reviewed
- [ ] No private rows, vocabulary files, or credentials in distributable material
- [ ] Capacity/concurrency timing and delivery buffers agreed
- [ ] Foundry approvals obtained only if stretch is selected
- [ ] Reviewed teardown plan excludes shared inputs and unrelated items
