# OMOP and Fabric: Progressive Hackathon Learning

Build four Fabric items, then use them together in an OMOP-focused open hack.
The guided path uses actual Synthea-derived OMOP people and visits through
OneLake shortcuts in each participant's own lakehouse.

Each lab has a **30–40-minute Copilot-led core path** (aim for 35 minutes).
Setup comes first. Learners create a schema-enabled lakehouse and approved
OMOP shortcuts in their assigned workspace, then build a notebook, two-table
model, one-page report, and draft agent around the same visits question.
Copilot is the primary learning tool; copy/paste and manual fallbacks are included.
Full implementations and extended tests stay in expandable references rather
than the required lesson flow. The timeboxes are instructional targets,
not a completed timed participant rehearsal.

## Learning sequence

| Order | Page | Outcome |
|---|---|---|
| 01 | [Introduction](01_intro.md) | Know the skills, sources, provenance, and safety rules |
| 02 | [Setup](02_environment_check.md) | Prepare team authoring and read-only access to the published source |
| 03 | [Lab 1: Explore the data with Copilot](03_lab1_omop_notebook.md) | Explore OMOP shortcuts and verify people/visit aggregates |
| 04 | [Lab 2: Build an AI-ready semantic model](04_lab2_omop_semantic_model.md) | Model grain and relationships; define measures and prepare AI properties |
| 05 | [Lab 3: Build a report](05_lab3_omop_report.md) | Present recorded visits and understand person versus visit filters |
| 06 | [Lab 4: Build a Data Agent](06_lab4_omop_data_agent.md) | Configure, test, and challenge conversational answers from the governed model |
| 07 | [Hackathon kickoff](07_open_hack_kickoff.md) | Explore the Gold-backed ontology and choose a bounded dataset question |
| 08 | [Hack challenges](08_open_hack_challenges.md) | Investigate the six disease tracks and cross-cutting dementia |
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
chain. Lab 1 records totals and visit-type counts; Lab 2 defines four measures;
Lab 3 visualizes them; Lab 4 checks agent answers against the same values.
Shortcuts do not freeze source versions; coaches confirm and keep the approved
publication stable and verify both Spark and model access as participants.

The optional `AMC_OMOP_Lab_Reference` fixture is 10 people: 3 up to date, 2 potential gaps, 3 unknown,
and 2 not eligible. The assessable denominator is 5, so the potential-gap
proportion is **40%**. It is no longer required for the core labs.
Counts for actual Synthea-derived cohorts must come from
the completed source build; overlapping candidate populations are not additive.

## Source and publication

The reference environment in `AMC-HDAA-DE` has completed baseline/OMOP
publication, notebook 07 exploration, model/report checks, selected draft-agent
tests, and generation-two ontology graph materialization. These are facilitator
references, not completed learner exercises or evidence of access in another
tenant. Prep for AI/Verified Answers, full accessibility, and generated-agent-query
review remain explicit sign-off gates. Agents remain unpublished drafts.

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
