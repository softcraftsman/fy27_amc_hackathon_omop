# Setup: Your Team Workspace and Published OMOP Source

**Goal:** Confirm data, permissions, and authoring tools before starting.

**Time:** About 15 minutes.

**You will prepare:** A team-owned schema-enabled lakehouse and a new notebook,
with a read-only route to the organizer's published OMOP source.

## Before the session

The organizer must first deploy and validate the workshop source. Repository
definitions alone do not create data. If the source, reference checks, or team
authoring permissions have not been prepared, stop here; do not initialize the
platform or generate replacement patients yourself.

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

## 2. Establish the source and destination

| Role | Location | Your action |
|---|---|---|
| Shared source | `OMOPLakehouse` in `AMC-HDAA-DE`, or the organizer's confirmed equivalent | Read only |
| Team destination | Your assigned schema-enabled team lakehouse | Create the small `lab` outputs from Lab 1 |
| Baseline context | Shared Silver/Gold and public CMS outputs | Browse only when an exercise explicitly calls for them |

1. Open the shared OMOP source and confirm you can see `cdm`, `vocab`,
   `workshop`, `fixture`, and `ops`.
2. Ask the facilitator for its **Tables ABFSS URI**, copied from the source
   properties. This is technical metadata, not a storage credential.
   Do not guess workspace or lakehouse IDs, and do not request a storage key.
3. Create or open your assigned team lakehouse with **Lakehouse schemas enabled**.
4. Create a notebook in your team workspace. Set the **team lakehouse** as its
   default; the shared OMOP source must not be the default write target.
5. Follow Lab 1's source binding, publication checks, and destination guard
   before any read or write.

The notebook needs approved OneLake/Spark read access to the shared source.
SQL/model access to your team outputs is a separate permission and synchronization
check; a visible lakehouse icon is not proof that either route works.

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

## 4. Start your evidence notebook

Add a Markdown cell with:

- Your team item names and source/destination locations.
- A reminder that the shared source is read-only.
- The build/run identifier verified in Lab 1.
- Separate sections for fictional fixture checks and shared Synthea exploration.
- A place to record the counts that the model, report, and agent must reproduce.

You do not need a Codespace or terminal assistant for the core labs. If you use
one, keep business rows, credentials, and row-bearing errors out of it. Use the
approved Fabric AI surface for any permitted in-environment data assistance.

## Expected result

You can author in your team workspace, identify the shared source, and explain
where Lab 1 may write. You have not edited a shared item, downloaded vocabulary
files, or assumed that a table's existence means it is ready.

## If you get stuck

| Symptom | Recovery |
|---|---|
| App opens but editing is unavailable | Open the team workspace; ask for the correct authoring role, not broader app visibility |
| Cannot read the source | Ask the facilitator to check OneLake permissions and the supplied URI |
| Source not complete or lineage check fails | Stop and ask the organizer to investigate; do not rerun or reset shared builders |
| Team tables exist but model cannot see them | Check SQL synchronization and access; do not repeatedly rebuild a successful notebook |
| Copilot or AI preparation is unavailable | Follow the manual lab path and record the feature gap |
| No approved checkpoint artifact | Ask the facilitator to prepare one; do not treat a promised checkpoint as already deployed |

**Previous:** [01 Introduction](01_intro.md)

**Next:** [03 Lab 1: Build an OMOP notebook](03_lab1_omop_notebook.md)
