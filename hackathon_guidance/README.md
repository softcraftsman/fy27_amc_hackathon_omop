# OMOP and Fabric: Progressive Hackathon Learning

Learn four connected skills in the guided labs, then choose your own question
and tools for an open-ended hack. The Open Hack has no required artifact count.
The guided path uses actual Synthea-derived OMOP people and visits through
OneLake shortcuts in each participant's own lakehouse.

Each lab has a **30–40-minute Copilot-assisted core path**, plus refresh time
in Lab 2.
Setup comes first. Learners create a schema-enabled lakehouse and approved
OMOP shortcuts in their capacity-backed **assigned participant workspace**, then build
`OMOP Learning Notebook`, `OMOP Learning Dataflow`, two analytical Delta tables,
notebook charts, and a lakehouse-backed draft Data Agent around the same visits
question. Labs 1-3 reuse the same notebook.
The path connects notebook analysis and visualization with trustworthy
lakehouse tables and conversational AI. Setup covers the Fabric Free account,
capacity, and access prerequisites.
Copilot is the primary learning tool; copy/paste and manual fallbacks are included.
Complete fallback cells accompany the prompts; Lab 2's Power Query fallbacks
are expandable. The timeboxes are instructional targets,
not a completed timed participant rehearsal.

## Learning sequence

| Order | Page | Outcome |
|---|---|---|
| 01 | [Introduction](01_intro.md) | Know the skills, sources, provenance, and safety rules |
| 02 | [Setup](02_environment_check.md) | Prepare assigned-workspace authoring and read-only access to the published source |
| 03 | [Lab 1: Copilot-assisted Spark SQL](03_lab1_omop_notebook.md) | Explore schemas, check keys, and calculate and reconcile people/visit aggregates |
| 04 | [Lab 2: Prepare analytical tables with Dataflow Gen2](04_lab2_omop_analytical_tables.md) | Use Copilot and Power Query to save reconciled lakehouse summaries |
| 05 | [Lab 3: Copilot-assisted charts and explanation](05_lab3_omop_notebook_charts.md) | Check saved summaries with Spark SQL and Python assertions, draw Python charts, and verify the explanation |
| 06 | [Lab 4: Build a lakehouse Data Agent](06_lab4_omop_data_agent.md) | Select summary tables directly, test answers, and improve instructions |
| 07 | [Hackathon kickoff](07_open_hack_kickoff.md) | Choose your own idea and tools; follow the organizer-led ontology-context demonstration when available |
| 08 | [Open Hack ideas and tools](08_open_hack_challenges.md) | Find inspiration from OMOP, Gold, and public CMS data; choose tools for checked analysis and AI-supported solutions |
| 09 | [Architecture](09_architecture.md) | Connect sources, OMOP, learner artifacts, governance, and consumption |
| 10 | [Foundry stretch](10_foundry_stretch.md) | Explore an optional governed agent extension |

## References available throughout

| Reference | Use it to |
|---|---|
| [11 OMOP data reference](11_omop_data_reference.md) | Navigate `cdm`, `vocab`, `workshop`, `fixture`, `ops`, and the upstream sources |
| [12 CMS reference](12_cms_reference.md) | Distinguish authoritative public facility aggregates from synthetic clinical events and fictional examples |

Follow the sequence with the facilitator. Pages are not protected by a secret
unlock code; navigation and application roles are not substitutes for data
permissions or publication checks.

## Independent pages and lesson releases

The local review package at `app/index.html` is a navigation-only index. Each
numbered lesson has its own matching `.html` document, which opens directly and
contains only that lesson's body. Separation does not remove inter-lab data
dependencies or enforce access restrictions.
The **Course menu** can expand/collapse and starts collapsed on smaller screens.
Architecture and Foundry flowcharts render as offline embedded graphics with a
collapsible source equivalent; no Mermaid/CDN download is needed by participants.

The deployed learning App uses Fabric item access and server-enforced SQL
lesson releases, not separate Admin/Coach/Participant app roles. Participants
select **Refresh lessons** when instructed. Source-data and authoring access
remain separate permission checks. Authentication and release enforcement
are **not implemented in the static review package**; all its pages are accessible.

## Inter-lab contract

Participants shortcut `cdm.person`, `cdm.visit_occurrence`,
`cdm.condition_occurrence`, and `workshop.candidate_readiness` from the approved
shared OMOP source. Lab 1 uses Spark SQL to check people and visits and records
totals and raw visit-type counts. Lab 2 uses Dataflow Gen2 to save
`lab.population_summary` and `lab.visits_by_type`; Lab 3 charts these saved
tables using `spark.sql` and Python assertions before creating charts and a
checked explanation. Lab 4 selects only the two tables and checks answers
against **Lab 3 — Checked findings** before improving an instruction.
The population table has one row; the type table has one row per raw visit
type, keeping null and empty strings distinct. Matching analysis run IDs and
UTC generation timestamps identify the same learner refresh.
They are independent summary grains, not tables to join together.
Shortcuts do not freeze source versions; coaches confirm and keep the approved
publication stable and verify both Spark and the agent's SQL access as participants.
Save checked totals, type counts, and refresh metadata in notebook Markdown;
later labs do not require an earlier lab's Python variables. Lab 4's lakehouse
queries use T-SQL, not notebook `%%sql` cell magic.
Source publication/version is supplied by the coach or recorded as **not supplied**.
It is separate from learner-generated refresh metadata. Missing version notes
do not establish that source data is unavailable or authorize a replacement source.
Lesson filenames describe the current lab content. Internal lesson IDs remain
stable for protected-app bookmarks and SQL release decisions.

The optional fictional FIT example illustrates 2 potential gaps among 5
assessable people (**40%**). It is not a core-lab source or an OMOP population
answer. Counts for Synthea-derived populations come from approved source reads;
overlapping candidate populations are not additive.

The shared Gold-backed ontology is separate from the core OMOP chain.
The organizer-led kickoff demonstration uses ontology context in a separate
demo Data Agent; it does not expand the participant agent's two-table scope.
Preview availability, bindings, source access, and the demonstration's answers
require rehearsal. Ontology context is not a query execution endpoint or a
permission grant.

## Source and publication

The core source is `HDAA-DataEngineering` / `OMOPLakehouse`, accessed through
the shortcuts prepared in Setup. Organizers must validate source reads,
Dataflow Gen2 connections and refresh permissions, SQL endpoint synchronization,
AI availability, and agent answers with the assigned participant account.
The workshop uses Fabric Free accounts in eligible capacity-backed assigned
workspaces; a license or local build does not prove those live checks.
Core-lab agents remain unpublished drafts.

For a new tenant, use the [repository setup instructions](../README.md#portable-setup-two-independent-pipelines)
to prepare and validate shared sources separately from the learning app.
Deployment, source access, and destination rehearsal are organizer work,
not participant prerequisites to execute themselves.

All deployable shared platform definitions are under
[`fabric_workspace`](../fabric_workspace/Readme.md). The source is not workshop-ready
until the organizer has deployed and validated it. The App-ready learning
package does not deploy data or grant team authoring permissions.

Organizer deployment and preparation material is under
[`organizer`](../organizer/README.md). Publishing the learning hub remains a
separate reviewed action.

The [Fabric App deployment guide](../organizer/omop-guidance-app-publishing.md)
describes the local package and the native Fabric Apps/Rayfin implementation,
Fabric SSO, and reviewed deployment steps. No Org app is planned.
The legacy public website workflow is manual
and requires explicit public-publication approval; pushing course drafts does
not publish them.
