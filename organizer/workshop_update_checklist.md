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

## After Lab 1 approval

- [x] Adapt Lab 2's source-check and readback steps to Spark SQL Lab 1.
  Part A now runs all four Lab 1 Part C SQL fallback cells.
  Part E uses independently rerunnable SQL to check source aggregates,
  exact raw type counts, saved-table structure, and refresh metadata, without
  Lab 1 Python variables. Expected refresh values are pasted from saved notes.
  Fictional-input tests cover restart-style readback, empty data, and rejection
  of stale/missing metadata, missing/duplicate summaries, incorrect ratios,
  and merged or duplicate visit-type groups.
- [x] Establish the source-version policy in guidance 01/02: ask the coach for
  the approved publication/version, record supplied values or **not supplied**,
  and distinguish missing version notes from unavailable source data.
- [ ] Review whether Lab 2 needs learner-managed `AnalysisRunId` and
  `GeneratedAtUtc` parameters. If simplified, preserve a reliable way to
  detect mixed or incomplete summary refreshes.
- [ ] Confirm Dataflow Gen2 connection access and refresh permissions using
  the assigned participant account; current Microsoft refresh guidance lists
  Member-or-higher workspace access.
- [ ] Keep Lab 2 focused on Dataflow Gen2 preparation and its two local `lab`
  summary tables; rehearse both actual Dataflow outputs against the approved
  Lab 1 answer using a participant account.
- [x] Rebuild Lab 3 with three Copilot stages: check saved evidence with Spark
  SQL and Python assertions, draw Python charts, and draft a checked explanation.
  It reads only Lab 2's two saved summary tables and creates its own notebook
  variables. Fictional-input tests validate the Lab 1–3 handoff, empty cases,
  null/empty labels, ratios, invalid metadata/counts, duplicates, and the
  category limit. Populated, empty-population, and no-visits charts were rendered
  and visually checked.
- [ ] Review revised Lab 3 with coaches and rehearse its Copilot prompts and
  timing using an assigned participant account.
- [x] Align Lab 4 with the two Lab 2 summary tables and Lab 3's saved
  **Checked findings** answer key. Preserve the denominator, null/empty handling,
  refresh checks, unsupported-question tests, and unchanged numeric answer key
  during instruction improvement. Explain ontology context without expanding
  the core lab agent's sources.
- [ ] Rehearse Lab 4 creation, source selection, Copilot instruction drafting,
  answer checks, and retesting using an assigned participant account.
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
- [x] Regenerate the coach lab PDF: all current introduction/setup and four-lab
  instructions, 14 complete code blocks, internal links, and page boundaries
  verified in the 33-page organizer copy.
- [x] Update workshop/Open Hack deck demonstrations and speaker notes; render
  and visually review the changed slides. The 31-slide workshop and 12-slide
  Open Hack decks and matching PDFs include the current lab handoffs and
  separate ontology-context segment.
- [ ] Rehearse the complete route with participant and coach accounts,
  including fallback paths and concurrent refresh timing.
- [x] Publish the approved guidance to the existing HDAA-Instructor native
  Fabric App; static content and all twelve server-only lessons deployed.
  Existing authentication and lesson-release settings were preserved.
- [ ] Verify lesson content in an authenticated live-hub session.
  Deferred by request; deployment success and local tests are not this check.

## Later changes

- [ ] For each approved change, identify source, output-schema, notebook-state,
  and permission dependencies before updating the affected labs.
- [ ] Repeat the relevant tests and participant rehearsal, then update the
  coach PDF, decks, and published guidance together.
