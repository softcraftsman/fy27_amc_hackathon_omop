# Setup: Your Team Workspace and Published OMOP Source

**Goal:** Confirm data, permissions, and authoring tools before starting.

**Time:** About 15 minutes.

**You will prepare:** Your own blank workspace and read access to the lab data.

## Before the session

The organizer must first deploy and validate the workshop source. Repository
definitions alone do not create data. If the source, reference checks, or team
authoring permissions have not been prepared, stop here; do not initialize the
platform or generate replacement patients yourself.

The reference environment has been deployed and rehearsed; a new tenant or
team account must still pass these checks. Organizer automation and reference
completion do not grant participant access or complete your labs.

### Recognize the facilitator references

| Reference item | Purpose and boundary |
|---|---|
| `08 - Prepare OMOP Lab Reference` and `AMC_OMOP_Lab_Reference` | Organizer-only, write-once preparation of the four `lab` tables; do not rerun or use as your team's write target |
| `AMC OMOP Lab Reference` model/report | Comparison for the FIT measures and separate readiness page; create your own team model/report |
| `AMC OMOP Lab Reference Agent` | Unpublished draft with the lab model's four-table scope; not a published participant endpoint |
| `AMC Shared Foundation Reference`, `AMC CMS Stars Reference`, and `AMC Shared Reference Agent` | Separate baseline/CMS references; not additional sources for your Lab 4 agent |

Ask the facilitator which reference items are approved and accessible for this
session. Shared references are read-only to learners. A recovery artifact must
match the pinned source contract; an existing reference is not permission to
overwrite, publish, or assume a team copy has been supplied.

## 1. Find the learning hub and your authoring workspace

1. Sign in to [Microsoft Fabric](https://app.fabric.microsoft.com) with the
   workshop account.
2. Open the organizer-provided learning hub (the planned native Fabric App).
3. Open your assigned **team workspace** separately. You need permission to
   create notebooks, a lakehouse, a semantic model, a report, and a Data Agent
   there. Viewing an app does not grant these permissions.
4. Record the team prefix supplied by the facilitator. Use it in item names,
   for example `Team A - OMOP Lab 1` and `Team A - OMOP Learning Model`.

Do not use the organizer's shared workspace as your team's scratch area.

## 2. Find the lab data

The facilitator has already prepared four small tables in the lab lakehouse
`AMC_OMOP_Lab_Reference`. You attach it to your notebook in Lab 1; you do not
build or copy the tables.

1. Ask the facilitator for the workspace that holds `AMC_OMOP_Lab_Reference`.
2. Open it and confirm you can see the `lab` schema with `dim_person`,
   `dim_classification`, `fact_fit_assessment`, and `candidate_readiness`.
3. This data is read-only. Do not edit it, and do not create replacement data.

A visible lakehouse icon is not proof that the notebook and the semantic-model
routes both work. Lab 1 and Lab 2 confirm them.

## 3. Check the authoring features

Confirm these with the facilitator before spending lab time troubleshooting:

- Notebook editing and Spark execution work in your team workspace.
- The team lakehouse SQL analytics endpoint is provisioned.
- You can create and edit a semantic model and author a Power BI report.
- Your account and capacity support the Data Agent path used in the workshop.
- Copilot and model AI-preparation features are available where expected, or
  you know which manual alternative to follow.

Capacity assignment, licensing, tenant switches, and preview availability are
organizer checks. An F8 assignment or access to the app alone is not a promise
that every account can use every feature.

You do not need a Codespace or terminal assistant for the core labs. If you use
one, keep business rows, credentials, and row-bearing errors out of it. Use the
approved Fabric AI surface for any permitted in-environment data assistance.

## Expected result

You can author in your team workspace, identify the shared source, and explain
which lab tables you will use. You have not edited a shared item.

## If you get stuck

| Symptom | Recovery |
|---|---|
| App opens but editing is unavailable | Open the team workspace; ask for the correct authoring role, not broader app visibility |
| Cannot read the lab lakehouse | Ask the facilitator to check your permissions |
| Model cannot see the lab tables | Ask the facilitator to check access and SQL synchronization |
| Copilot or AI preparation is unavailable | Follow the manual lab path and record the feature gap |

**Previous:** [01 Introduction](01_intro.md)

**Next:** [03 Lab 1: Build an OMOP notebook](03_lab1_omop_notebook.md)
