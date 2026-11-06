
## Data access and learner ownership

- Participants create a **schema-enabled lakehouse in their own assigned workspace**.
- Use **OneLake shortcuts** to approved tables in the primary OMOP or Gold
  lakehouses rather than making unnecessary source copies.
- Explain that shortcuts organize access to data stored elsewhere; they do
  not grant permissions, freeze source versions, or inherently prevent writes.
- Shared tables and reference artifacts remain read-only. Learner-created
  artifacts and any derived tables belong in the assigned workspace.
- Make the difference between shared sources, local shortcuts, and local
  derived outputs clear. Never direct a learner to write through a shortcut.
- Explain Bronze as raw inputs, Silver as cleaned/typed data, and Gold as
  curated analytics. OMOP is a separate standardized clinical teaching layer,
  not an additional medallion stage.

### Current core-lab example

The current question is:
**How many people and visits are recorded, and how are visits distributed by type?**

| Stage | Core task |
|---|---|
| Setup | Create the learner lakehouse and approved OMOP shortcuts |
| Lab 1: Notebook | Explore people and visits; check keys, grain, and aggregate counts |
| Lab 2: Semantic model | Connect people to visits and define reusable, described measures |
| Lab 3: Report | Visualize the checked measures and understand filter behavior |
| Lab 4: Data Agent | Ask questions over the same model, verify answers, and improve one answer |
| Open Hack | Explore broader evidence and extend the same solution-building pattern |

Use `cdm.person` and `cdm.visit_occurrence` for the core analytical chain.
Introduce `cdm.condition_occurrence` and `workshop.candidate_readiness` to help
learners discover the broader dataset.

The fictional FIT fixture is **optional**, not the backbone of the four labs
or a replacement for learning the shared datasets. If used, keep it separate
from synthetic OMOP/Gold people and label its known-answer purpose clearly.

## Ontology introduction

End Lab 4 with a short bridge, then introduce the ontology through a
**5-10-minute guided exploration at Open Hack kickoff**.

- Explain ontology as domain entities and relationships, graph as relationship
  exploration, and semantic model as analytical relationships and measures.
- Inspect an entity, its backing table, and one demonstrated relationship.
- Connect the relationship to a possible question and explain how to verify
  an analytical answer using its source tables or model.
- State that the existing shared ontology is **Gold-backed**, not a complete
  representation of OMOP or every disease track.
- Do not imply that the Lab 4 Data Agent automatically uses the ontology or graph.
- Offer following the coach's demonstration if direct graph access is unavailable.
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
  GitHub Copilot and Git receive only approved technical metadata, redacted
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
- Does the lab reuse earlier work and contribute to the four-piece solution?
- Can the participant check the answer without assuming a fixed synthetic count?
- Are optional material and coach-only operations outside the core path?
- Are shared-source boundaries, data interpretation, and privacy preserved?
- Are links and dependent steps consistent with the revised content?
