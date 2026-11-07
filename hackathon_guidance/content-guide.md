
## Authority and data access

The current numbered pages **01–06** define the core-lab contract.
Derive supporting pages from those instructions, not from older supporting
pages. Verify optional source facts against current schema/binding declarations
and feature claims against current authoritative documentation.

- Participants create **`OMOP_Learning_Lakehouse` with schemas enabled in their
  capacity-backed assigned workspace** (`fw-amc-fabric-lab-participant-<seat>`),
  using the supplied Fabric Free account and workshop capacity.
- Use **OneLake shortcuts** to approved tables in the primary OMOP or Gold
  lakehouses rather than making unnecessary source copies.
- Explain that shortcuts organize access to data stored elsewhere; they do
  not grant permissions, freeze source versions, or inherently prevent writes.
- Shared tables and reference artifacts remain read-only. Learner-created
  artifacts and any derived tables belong in their assigned workspace.
- Make the difference between shared sources, local shortcuts, and local
  derived outputs clear. Never direct a learner to write through a shortcut.
- Explain Bronze as raw inputs, Silver as cleaned/typed data, and Gold as
  curated analytics. OMOP is a separate standardized clinical teaching layer,
  not an additional medallion stage.

### Current core-lab example

The current question is:
**How many people and recorded visits are there, how many distinct people have
visits, what is visits / all people, and how are visits distributed by source type?**

| Stage | Core task |
|---|---|
| Setup | Create the learner lakehouse and approved OMOP shortcuts |
| Lab 1: Copilot-assisted Spark SQL | Explore schemas; check keys; calculate and reconcile people/visit aggregates |
| Lab 2: Dataflow Gen2 | Use Copilot and Power Query to save population and visit-type summaries as learner-owned Delta tables |
| Lab 3: Copilot-assisted charts and explanation | Read/check saved summaries with Spark SQL and Python assertions, draw Python charts, and verify the narrative |
| Lab 4: Lakehouse Data Agent | Query only the two summaries, verify answers against Lab 3's saved evidence, and improve one instruction without changing the answer key |
| Open Hack | Choose your own question and tools; build and check a useful result |

Use `cdm.person` and `cdm.visit_occurrence` for the core analytical chain.
The Setup shortcuts `cdm.condition_occurrence` and `workshop.candidate_readiness`
are available for broader, optional exploration, not required Lab 1 calculations.

Labs 1-3 reuse `OMOP Learning Notebook` for exploration, verification, and charts.
Lab 2 creates `OMOP Learning Dataflow` (Dataflow Gen2), which saves only
`lab.population_summary` (one population row) and `lab.visits_by_type`
(one row per raw visit type, keeping null and empty strings distinct), sharing an `analysis_run_id`
and `generated_at_utc`. Lab 3 reads those saved outputs, not hidden notebook
variables. Lab 4 selects those lakehouse tables directly for conversational analysis.
Independent summary grains must not be joined or have population totals
summed across visit types. Keep checked results and refresh values in notebook
Markdown; no cross-lab Python memory is a prerequisite. Lab 4 uses
**Lab 3 — Checked findings** as its independent answer key, not the agent's
own generated answers. Source publication/version comes from the coach or is
recorded as **not supplied**. It is not the learner refresh ID; missing version
notes are not missing source data and do not justify switching to a fixture.

Frame the path around useful analysis: Spark SQL explores and checks evidence,
Dataflow Gen2 prepares summaries, Python charts communicate results,
lakehouse tables make checked results reusable, and Data Agents support
conversational questions grounded in that evidence. Keep essential licensing
and account prerequisites in Setup rather than repeating product exclusions.
Feature support and data permissions remain separate prerequisites. Lesson filenames
must describe their current content. Keep internal lesson IDs stable so
protected-app bookmarks and SQL release decisions survive filename changes.

The fictional FIT fixture is **optional**, not the backbone of the four labs
or a replacement for learning the shared datasets. If used, keep it separate
from synthetic OMOP/Gold people and label its known-answer purpose clearly.

## Open Hack

- Let teams choose any question or useful tool supported by approved workshop
  data. Do not assign a disease track, calculation, artifact count, or solution
  architecture.
- Present possible ideas separately from instructions. Teams may adapt an idea,
  combine ideas, or propose something else.
- Use the OMOP tables, Gold model source tables, public CMS references, and
  shared ontology as a discovery map, not mandatory ingredients.
- Explain synthetic Gold experience/access examples separately from public CMS
  measures. Existing model definitions do not guarantee live data availability.
- Recommend notebooks with charts, schema-enabled lakehouses and shortcuts,
  SQL queries, lakehouse-backed Data Agents, and available pipelines as a
  toolkit for analysis, AI-supported questions, and reproducible workflows.
- Help teams select tools supported by the supplied account, assigned capacity,
  permissions, and settings. Explain each tool's contribution to the solution
  rather than listing products they can omit.
- Keep artifact-location and Copilot support claims tied to participant
  validation. Feature licensing is not proof of access in the assigned workspace.
- Ask for a working result, a reproducible check, and an explanation of what
  the data can and cannot establish. Do not mandate a rate or denominator when
  the chosen question does not use one.
- Teamwork does not require shared credentials or unapproved access to another
  seat's workspace. Use existing collaboration permissions or approved
  screen-sharing; do not instruct learners to grant access themselves.

## Ontology introduction

End Lab 4 with a short bridge, then introduce the ontology through a
**5-10-minute guided exploration at Open Hack kickoff**.

- Explain ontology as governed entity/relationship/definition/mapping context,
  and analytical tables as checked evidence with explicit grains.
- Use a separate organizer demo Data Agent with the existing
  `AMC_Shared_Ontology`. Show **Organization → Facility → Measure Result**,
  the backing sources, an aggregate business question, and a generated query.
- Explain that ontology context integration is in preview; its underlying
  source executes SQL, KQL, or DAX with the requesting user's permissions.
  A Graph/GQL source is a separate capability, not automatic ontology execution.
- Independently check the demo answer and identify the selected source.
  Confirm preview/runtime availability, bindings, and permissions in rehearsal.
- State that the existing shared ontology is **Gold-backed**, not a complete
  representation of OMOP or every disease track.
- Do not imply that the Lab 4 Data Agent automatically uses the ontology or graph.
- The initial ontology-context preview does not support individual entity
  selection. Do not describe it as an aggregate-only security boundary.
- If live execution is unavailable, use the metadata explanation and label
  execution **not run**. Do not claim the demonstration has been rehearsed.
- Keep ontology authoring an optional Open Hack extension, not a fifth required lab.


## Evidence and safety

Teach interpretation through the task rather than adding a clinical-methodology
course to every page.

- Identify synthetic Synthea, fictional fixtures, public CMS aggregates,
  vocabulary, and operational metadata distinctly.
- Explain table grain, keys, relevant relationships, numerator/denominator,
  and important missing evidence.
- Use measured source counts for the core labs, not hardcoded fixture answers.
- Preserve unknown values. Do not equate missing evidence with a negative
  result, no care, or zero.
- Do not sum overlapping disease populations into a unique-person total.
- Do not infer clinical eligibility, severity, complete follow-up, causation,
  or validated outcomes from recorded events alone.
- Keep public CMS facility aggregates separate from synthetic patient-level
  conclusions and fictional examples.
- Keep source rows and detailed diagnostics in approved Fabric surfaces.
  External assistants and repositories receive only approved technical metadata, redacted
  aggregates, code, or fabricated examples.
- Never include credentials, tokens, private vocabulary files, or patient
  extracts in instructions, screenshots, repositories, or external assistants.

## Presentation and navigation

- Use clear headings, short steps, compact tables, and readable code blocks.
- Give code cells meaningful Markdown section headings for notebook navigation.
- Format long notebook lists/arrays with one element per line.
- Use diagrams only when they clarify a relationship or flow; label the arrows.
- Use recognizable product/feature icons where useful and available.
- Maintain strong text/background contrast and visibly distinct visual panels.
- Keep course navigation compact, use the available window height, and avoid
  a nested scrollbar when the lesson list fits.
- Preserve a collapsible menu and readable content on smaller screens.
- Explain lesson refresh as a participant action when needed, not the backend
  release mechanism or application-role implementation.

## Applying edits and rebuilding

This guide is the editorial specification for revising the Markdown lessons.
The build scripts render those lessons; they do **not** automatically rewrite
them from this guide.

After edits to this guide are approved:

1. Revise the affected source pages in `hackathon_guidance` against this guide.
   Preserve manual edits and identify substantive conflicts before replacing them.
2. Keep directly dependent lesson steps, references, item names, and the
   coach/participant briefing consistent. Keep operational detail coach-only.
3. Build the guidance and learning hub; run link, lesson-gate, static-isolation,
   and compilation checks. Test changed code examples and UI behavior where relevant.
4. Publish revised content only when requested. A rebuild alone is not deployment.
   Do not change lesson release decisions or shared source data.

### Review checklist

- Is every required instruction aimed at a participant?
- Does the page teach a Fabric capability while exploring the sample dataset?
- Is the next action obvious, with an appropriate Copilot prompt and fallback?
- Does the guided lab reuse earlier work and contribute to the checked
  notebook, analytical-table, visualization, and lakehouse-agent path?
- Can an Open Hack team choose its own question and demonstrate useful,
  reproducible analysis with tools available to its workshop account?
- Can the participant check the answer without assuming a fixed synthetic count?
- Are optional material and coach-only operations outside the core path?
- Are shared-source boundaries, data interpretation, and privacy preserved?
- Are links and dependent steps consistent with the revised content?
