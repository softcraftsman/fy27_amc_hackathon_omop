# Workshop update checklist

## Lab 1 review

- [x] Rewrite Lab 1 for Copilot-assisted Spark SQL schema exploration, key
  checks, aggregate calculations, and reconciliation.
- [x] Validate the SQL with fictional inputs, including empty tables, invalid
  keys, null/empty source values, fractional ratios, and the category limit;
  check guidance rendering and links without publishing.
- [ ] Review Lab 1's participant instructions, SQL readability, and timing.
- [ ] Rehearse Lab 1 with an assigned participant account: shortcut access,
  `%%sql` execution, Copilot suggestions, and checked results.
  Participant 101 was confirmed in `SG - AMC Fabric Lab Participants (No
  GHCP)`. All four setup shortcuts to `OMOPLakehouse` were created and
  read-back verified. The alternate group now has `DefaultReader` Read access
  on all seven source Lakehouses; the OMOPLakehouse membership was already
  present, and the other six were added with ETag-guarded dry runs and
  read-back verification. The updated Lab 1 notebook job completed
  successfully. As participant 101, read-only SQL endpoint checks confirmed
  `cdm.person` and `cdm.visit_occurrence` key columns; all six key checks
  passed with zero failures. The aggregate was 5,672 people, 320,981 visits,
  and 5,672 distinct people with visits (56.5904 visits per person). The
  visit-type counts reconciled to 320,981 across 10 groups, with no null or
  empty source values. This independently verifies the data and results, but
  the notebook run's per-cell outputs were not exposed, and the Notebook
  Copilot suggestion interaction remains to be rehearsed.

## After Lab 1 approval

The participant rehearsals below used the earlier metadata-bearing labs.
The revised metadata-free guidance is deployed but still needs a participant
rehearsal. Participant 101's existing dataflow and fixed-schema tables have
not been migrated.

- [x] Sample the earlier Copilot prompts in a clean, metadata-free notebook
  and Dataflow. A review-only sample in the existing participant notebook
  produced the Lab 1 schema and key checks, but the aggregate suggestion
  omitted the cell that displays type counts. Lab 3's chart-input suggestion
  referenced removed metadata columns, and the Lab 4 instruction draft did
  likewise; the earlier notebook content may have influenced both. The chart
  and narrative samples were reasonable with supplied fictional context. A
  Lab 4 revision sample recommended separate reads but embedded sample totals
  in the proposed instruction. In an isolated fictional Dataflow with no
  destination, Copilot declined the population prompt; the type prompt produced
  the expected populated and empty previews, including separate null and
  empty values. The temporary Dataflow was removed without a refresh.
  These individual samples do not establish reliability; review suggestions
  and use the provided fallbacks when necessary.
  On 9 November, an admin-context retry in HDAA-Instructor used a clean,
  schema-only notebook with no lakehouse attached and a separate fictional
  Dataflow with no destinations or refresh. All eight notebook prompts and
  both Dataflow prompts returned complete responses. Lab 1's schema/key
  suggestions were substantively similar; its aggregate query calculated the
  expected totals but silently returned no type rows above 100 categories,
  rather than showing STOP. Lab 3 no longer invented metadata columns, but
  its generated validation used COUNT DISTINCT on nullable type values,
  rejecting valid null groups; MIN ignored missing counts in other rows,
  allowing invalid summaries. It also accepted visits with zero people with
  visits. Real local Spark execution reproduced these failures on fictional
  fixtures. Generated charts rendered with real matplotlib and PySpark Rows,
  preserving counts and null/empty labels; the type chart's source annotation
  overlapped its labels. The narrative was reasonable. Lab 4 no longer
  invented columns, but its instruction draft omitted reconciliation and
  integrity safeguards, and its revision again embedded sample numbers.
  Dataflow Copilot again declined the population prompt; this time its type
  transformation failed preview with a cyclic reference. Both temporary
  instructor items were deleted and absence verified. No lab prompt,
  participant data, or published guidance was changed.

- [x] Harden the Lab 1-4 prompts using those failures. Supply complete schemas,
  explicit output contracts, null-inclusive group checks, empty-input rules,
  PySpark Row access, and reusable agent instructions without sample answers.
  Split the Dataflow population transformation into three sequential prompts
  and simplify grouping against the preceding step. Checked Copilot-generated
  cells are the normal path; supplied code remains recovery material.
  In a new isolated HDAA-Instructor notebook, all eight revised prompts returned
  complete responses. Two samples of generated Lab 1 aggregate and Lab 3
  validation code each passed 26 local Spark checks on fictional fixtures,
  including invalid summaries and category overflow. Generated Dataflow M
  passed populated, zero-visits, and empty-population previews through
  `executeQuery`, using non-persisted `customMashupDocument` inputs and
  `QueryName` values `population_summary`, `visits_by_type`, and
  `cell_error_check`. Both schemas, separate null/empty groups, denominator,
  ratios, and absence of per-cell errors were checked; no refresh or destination
  write occurred. Final generated charts rendered with real matplotlib:
  counts, label collisions, zero visits, empty population, explicit display,
  and footer bounds/overlap checks passed. The agent draft included the requested
  integrity checks; a revision sample avoided hardcoded answers but used vague
  empty-table language, so that prompt was tightened again. Its final sample
  added a separate-read rule with explicit sum reconciliation and no example
  constants or weakened empty-table exception.
  Guidance validation passed 23 tests; the session-only build produced 12 lessons
  with no unresolved links, and `git diff --check` passed. The two temporary
  instructor test items were retained at the operator's request.
  These small samples do not establish guaranteed Copilot reliability or test
  Data Agent runtime enforcement. Keep review and recovery instructions, and
  rehearse the revised route with an assigned participant before treating timing
  and end-to-end behavior as verified. The prompt revision was published on
  9 November 2026 using the scoped deployments recorded below.

- [x] Adapt Lab 2's source-check and readback steps to Spark SQL Lab 1.
  Part A runs all four checked Lab 1 Part C SQL cells, using supplied recovery
  code if suggestions fail review. Part E independently
  checks source aggregates, exact raw type counts, and saved-table structure
  without Lab 1 Python variables. Fictional-input tests cover empty data,
  incorrect summaries, changed distributions, and duplicate groups.
- [x] Establish the source-version policy in guidance 01/02: ask the coach for
  the approved publication/version, record supplied values or **not supplied**,
  and distinguish missing version notes from unavailable source data.
- [ ] Review the metadata-free handoff and its tradeoff: source comparisons
  do not prove refresh lineage. Keep the source stable and require a successful
  full refresh and both checks after failure or interruption.
- [ ] Confirm Dataflow Gen2 connection access and refresh permissions using
  the assigned participant account; current Microsoft refresh guidance lists
  Member-or-higher workspace access.
  Participant 101's active Fabric principal can list the assigned workspace as
  Admin. The participant created `101-MyLakehouse` (`ShareableCloud`, OAuth2),
  and its connection is bound to `OMOP Learning Dataflow`. Live previews read
  `cdm.person` and `cdm.visit_occurrence`; the two summary outputs match the
  Lab 1 totals and ten visit-type groups. The first refresh attempt failed with
  `MissingRequiredParameter` for `AnalysisRunId`; after coach approval, a retry
  with both parameters failed with generic `EntityUserFailure`. The user
  retrieved a more specific UI error: `population_summary_WriteToDataDestination`
  reported `The value is not updatable` (10554), with an empty navigation
  table in the detail. The saved destination navigates through the `lab`
  schema to a new table. The participant reconfigured the destinations using
  the wizard, but the next Save and run failed before writing because the
  required `AnalysisRunId` was not supplied (request
  `b221cfb5-6a28-4043-bb86-95f0b2f32754`). Readback confirms the wizard
  destinations initially used automatic settings. After public parameter mode
  was disabled and both destinations were saved as manual Replace with fixed
  schema, a participant-initiated refresh completed. Read-only SQL endpoint
  checks as organizer confirmed one matching population row, 10 matching
  visit-type groups totaling 320,981 visits, no duplicate groups, and matching
  metadata. The test used locally generated preview metadata, not values from
  the Lab 2 notebook cell; the participant's Lab 2 notebook readback and
  Copilot interaction remain to be rehearsed. The original destination error's
  exact cause was not established. The earlier guidance described personal
  sign-in and leaving public parameter mode off. No permissions were changed.
- [ ] Keep Lab 2 focused on Dataflow Gen2 preparation and its two local `lab`
  summary tables; rehearse both actual Dataflow outputs against the approved
  Lab 1 answer using a participant account.
- [x] Rebuild Lab 3 with three Copilot stages: check saved evidence with Spark
  SQL and Python assertions, draw Python charts, and draft a checked explanation.
  It reads Lab 2's two saved summary tables, checks their internal consistency,
  and compares the results with Lab 2 notes. Fictional-input tests cover
  populated, empty-population, and no-visits charts, unknown values, invalid
  counts, and the category limit.
- [ ] Review revised Lab 3 with coaches and rehearse its Copilot prompts and
  timing using an assigned participant account.
  Participant 101 ran the fallback validation and chart cells successfully,
  compared all 10 raw type counts with Lab 1, and saved checked findings.
  Validation output, counts, charts, and findings persisted after reopening.
  Copilot's validation suggestion omitted the denominator-text check and
  rejected valid empty-visit data; its chart suggestion used `p.get` on a
  PySpark Row and the wrong denominator field. Neither suggestion was used.
  The narrative suggestion was broadly consistent with the checked aggregates.
  This rehearsal used preview run metadata rather than metadata generated by
  the Lab 2 notebook. Coach review and timing remain outstanding. The Lab 3
  published guidance now prints bounded raw counts.
- [x] Align Lab 4 with the two Lab 2 summary tables and Lab 3's saved
  **Checked findings** answer key. Preserve the denominator, null/empty handling,
  refresh checks, unsupported-question tests, and unchanged numeric answer key
  during instruction improvement. Explain ontology context without expanding
  the core lab agent's sources.
- [ ] Rehearse Lab 4 creation, source selection, Copilot instruction drafting,
  answer checks, and retesting using an assigned participant account.
  Participant 101 created a draft agent in the assigned workspace, selected
  only the two `lab` summaries, and recorded expected and observed results in
  the notebook. The agent's totals, ratio, type counts, and unsupported-answer
  responses matched the checked snapshot. Its initial population query used
  `TOP 1`, and its comparison query joined the independent grains and omitted
  the timestamp check. After a reviewed instruction revision, a retest used
  separate unfiltered reads and matched the snapshot; denominator and
  unsupported-trend retests also passed. The Copilot revision draft mishandled
  empty type data, so it was corrected before use. The draft's source selection,
  instructions, and notebook log persisted after reopening. Agent instructions
  do not reliably enforce integrity checks: invalid or mixed refreshes remain
  untested, and the independent Lab 3 checks are still required. This rehearsal
  used preview metadata rather than metadata generated in Lab 2. Guidance flags
  duplicate Lakehouse names and `TOP 1`.
- [x] Update 01 Introduction and 02 Setup for the Spark SQL/Dataflow/Copilot
  progression, Dataflow refresh permissions, and supplied-or-not-supplied
  source-version notes.
- [x] Align navigation labels, architecture, Open Hack guidance, reference
  material, README, and content guide with the final labs. Supporting pages
  07–12 are based on current 01–06 and verified schema/binding declarations.
- [ ] **Organizers: prepare a 5–10-minute ontology-context demonstration for
  Open Hack kickoff.** Use the existing Gold-backed `AMC_Shared_Ontology` and
  a separate demo Data Agent, not the participants' two-summary agent.
  Confirm preview availability, the preview runtime, ontology bindings, and
  organizer access to the underlying sources before the session. Show
  **Organization → Facility → Measure Result** and an aggregate question such
  as "How many facilities in this organization have measure results?"
  Trace the context to the chosen source and generated SQL, then verify the
  answer with an independently checked query. Keep shared ontology definitions
  read-only and do not expose patient rows. The preview does not support
  selecting individual entities within an ontology; do not present this as
  an aggregate-only security boundary. If live execution is unavailable,
  demonstrate verified metadata and label execution **not run**.
  Add the prepared segment to kickoff guidance, coach notes, and the Open Hack
  deck; keep participant ontology authoring optional.
- [ ] Extend integration tests to exercise the approved handoff into Lab 4,
  rather than relying on test-only notebook-state adapters.
- [x] Regenerate and validate offline and protected learning-hub content:
  course links, diagram rendering, responsive navigation, release isolation,
  static-content separation, and frontend/Functions builds.
- [x] Regenerate the coach lab PDF: current introduction/setup and four-lab
  instructions, all 12 revised Copilot prompts, 13 complete code blocks,
  internal links, and page boundaries verified in the 34-page organizer copy.
  Regenerated and visually reviewed on 9 November 2026.
- [x] Update workshop/Open Hack deck demonstrations and speaker notes; render
  and visually review the changed slides. The 31-slide workshop and 12-slide
  Open Hack decks and matching PDFs include the current lab handoffs and
  separate ontology-context segment.
- [ ] Rehearse the complete route with participant and coach accounts,
  including fallback paths and concurrent refresh timing.
- [ ] Prepare and test the shared instructor answer key and Lab 2 table
  checkpoint so participants who miss a lab can continue.
- [x] Publish the revised guidance to the existing HDAA-Instructor native
  Fabric App. On 9 November 2026 the scoped static shell and Functions
  deployments succeeded with the hardened prompts. Frontend and Functions
  builds, three release-isolation tests, and static isolation passed; offline
  guidance was also rebuilt with no unresolved links. Post-deployment management
  health returned 200 and anonymous hosting access returned 401.
  No authentication or lesson-release changes were made. Live release-state
  and authenticated lesson-content readback remain unverified.
- [ ] Verify lesson content in an authenticated live-hub session.
  A token exchange returned `EXCHANGE_NOT_ENABLED`; deployment success and local
  tests are not authenticated content readback.

## Later changes

- [ ] For each approved change, identify source, output-schema, notebook-state,
  and permission dependencies before updating the affected labs.
- [ ] Repeat the relevant tests and participant rehearsal, then update the
  coach PDF, decks, and published guidance together.
