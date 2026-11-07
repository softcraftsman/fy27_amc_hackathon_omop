# OMOP and Fabric: Progressive Hackathon Learning

Learn four connected skills in the guided labs, then choose your own question
and tools for an open-ended hack. The Open Hack has no required artifact count.
The guided path uses actual Synthea-derived OMOP people and visits through
OneLake shortcuts in each participant's own lakehouse.

Each lab has a **30–40-minute Copilot-led core path** (aim for 35 minutes).
Setup comes first. Learners create a schema-enabled lakehouse and approved
OMOP shortcuts in their capacity-backed **assigned participant workspace**, then build a notebook,
two analytical Delta tables, notebook charts, and a lakehouse-backed draft
Data Agent around the same visits question. Labs 1-3 reuse the same notebook.
The path connects notebook analysis and visualization with trustworthy
lakehouse tables and conversational AI. Setup covers the Fabric Free account,
capacity, and access prerequisites.
Copilot is the primary learning tool; copy/paste and manual fallbacks are included.
Full implementations and extended tests stay in expandable references rather
than the required lesson flow. The timeboxes are instructional targets,
not a completed timed participant rehearsal.

## Learning sequence

| Order | Page | Outcome |
|---|---|---|
| 01 | [Introduction](01_intro.md) | Know the skills, sources, provenance, and safety rules |
| 02 | [Setup](02_environment_check.md) | Prepare assigned-workspace authoring and read-only access to the published source |
| 03 | [Lab 1: Explore the data with Copilot](03_lab1_omop_notebook.md) | Explore OMOP shortcuts and verify people/visit aggregates |
| 04 | [Lab 2: Prepare analytical tables](04_lab2_omop_analytical_tables.md) | Save reconciled summaries with explicit grain, denominators, and run metadata |
| 05 | [Lab 3: Visualize and explain](05_lab3_omop_notebook_charts.md) | Chart saved results in the notebook and preserve unknowns and limitations |
| 06 | [Lab 4: Build a lakehouse Data Agent](06_lab4_omop_data_agent.md) | Select summary tables directly, test answers, and improve instructions |
| 07 | [Hackathon kickoff](07_open_hack_kickoff.md) | Choose your own idea and tools; optionally explore the shared ontology |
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
shared OMOP source. Labs 1–4 use only people and visits for the analytical
chain. Lab 1 records totals and visit-type counts; Lab 2 writes
`lab.population_summary` and `lab.visits_by_type`; Lab 3 charts these saved
tables; Lab 4 selects them directly and checks answers against the same values.
The population table has one row; the type table has one row per raw visit
type, including null. Matching analysis run IDs prevent mixing refreshes.
They are independent summary grains, not tables to join together.
Shortcuts do not freeze source versions; coaches confirm and keep the approved
publication stable and verify both Spark and the agent's SQL access as participants.
Lesson filenames describe the current lab content. Internal lesson IDs remain
stable for protected-app bookmarks and SQL release decisions.

The optional `AMC_OMOP_Lab_Reference` fixture is 10 people: 3 up to date, 2 potential gaps, 3 unknown,
and 2 not eligible. The assessable denominator is 5, so the potential-gap
proportion is **40%**. It is no longer required for the core labs.
Counts for actual Synthea-derived cohorts must come from
the completed source build; overlapping candidate populations are not additive.

## Source and publication

The reference environment in `AMC-HDAA-DE` has completed baseline/OMOP
publication, notebook 07 exploration, model/report checks, selected draft-agent
tests, and generation-two ontology graph materialization. These legacy consumer
assets are not dependencies for the redesigned labs. These are facilitator
references, not completed learner exercises or evidence of access in another
tenant. The revised path still requires a genuine Free-account end-to-end
rehearsal, source-read verification, AI availability, accessibility, and agent
answer/query review. Local builds do not establish those checks.
Agents remain unpublished drafts.

For a new tenant, organizers use the two separately runnable setup sequences
documented in the [repository setup instructions](../README.md#portable-setup-two-independent-pipelines):
the native **AMC - Run Data Steps** pipeline runs 01-07; the local consumer
runner prepares the lab reference, models, reports, draft agents, and ontology
preview. The portable runner has offline coverage but has not been live-rehearsed
end to end. Review/apply, source access, and destination rehearsal are organizer
work, never learner prerequisites to execute themselves.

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
