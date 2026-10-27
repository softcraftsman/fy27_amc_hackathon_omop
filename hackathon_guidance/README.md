# OMOP and Fabric: Progressive Hackathon Learning

Build four Fabric items, then use them together in an OMOP-focused open hack.
The guided path combines exact fictional FIT reference checks with exploration
of the organizer's supported Synthea-derived OMOP cohorts.

## Learning sequence

| Order | Page | Outcome |
|---|---|---|
| 01 | [Introduction](01_intro.md) | Know the skills, sources, provenance, and safety rules |
| 02 | [Setup](02_environment_check.md) | Prepare team authoring and read-only access to the published source |
| 03 | [Lab 1: Build an OMOP notebook](03_lab1_omop_notebook.md) | Inspect source families and create checked team-owned analytical tables |
| 04 | [Lab 2: Build an AI-ready semantic model](04_lab2_omop_semantic_model.md) | Model grain and relationships; define measures and prepare AI properties |
| 05 | [Lab 3: Build a report](05_lab3_omop_report.md) | Present the fixture and real cohort-readiness evidence without mixing populations |
| 06 | [Lab 4: Build a Data Agent](06_lab4_omop_data_agent.md) | Configure, test, and challenge conversational answers from the governed model |
| 07 | [Hackathon kickoff](07_open_hack_kickoff.md) | Choose a bounded question and agree evidence and delivery contracts |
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

## Independent pages and workshop roles

The local review package at `app/index.html` is a navigation-only index. Each
numbered lesson has its own matching `.html` document, which opens directly and
contains only that lesson's body. Separation does not remove inter-lab data
dependencies or enforce access restrictions.
The **Course menu** can expand/collapse and starts collapsed on smaller screens.
Architecture and Foundry flowcharts render as offline embedded graphics with a
collapsible source equivalent; no Mermaid/CDN download is needed by participants.

The next application will use Microsoft Entra sign-in and assigned roles:
**Admin** sees every page and can modify release controls; **Coach** sees every
page and controls read-only; **Participant** sees only Admin-released pages.
These are workshop application roles, not Fabric workspace permissions.
Authentication and release enforcement are **not implemented in the static review
package**; all its pages are accessible. The
[publishing guide's role/release contract](../organizer/omop-guidance-app-publishing.md#future-entra-role-and-page-release-contract)
defines the server-enforced boundary and runtime acceptance checks for that next step.

## Inter-lab contract

Lab 1 writes four small tables into the team lakehouse's `lab` schema:
`dim_person`, `dim_classification`, `fact_fit_assessment`, and
`candidate_readiness`. The first three describe only the controlled fictional
fixture. The fourth is a separate aggregate reference from the shared OMOP
build, intentionally disconnected in the model. Labs 2-4 reuse these outputs
and reconcile to the notebook rather than inventing new reference numbers.

The fixture reference is 10 people: 3 up to date, 2 potential gaps, 3 unknown,
and 2 not eligible. The assessable denominator is 5, so the potential-gap
proportion is **40%**. Counts for actual Synthea-derived cohorts must come from
the completed source build; overlapping candidate populations are not additive.

## Source and publication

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
