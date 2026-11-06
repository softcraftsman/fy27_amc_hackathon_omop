# Setup: Your Lakehouse and Shared OMOP Shortcuts

[Learning resources and help](#learning-resources)

**Goal:** Confirm data, permissions, and authoring tools before starting.

**Time:** About 15 minutes.

**You will prepare:** A schema-enabled lakehouse in your assigned workspace,
with OneLake shortcuts to approved shared OMOP tables.

## Your workshop account

Use the account and seat number supplied to you. Keep the learning hub and your
assigned workspace open in separate browser tabs.

| Setting | What to use |
|---|---|
| Workshop sign-in | `amc-fabric-lab-hdaa26-<seat>@establishedcorp.com`, with your assigned seat number |
| Your workspace | `fw-amc-fabric-lab-participant-<seat>`; match the account and workspace seat number |
| Workspace role | Create and edit items in your own workspace; shared sources stay read-only |
| First sign-in | Obtain the initial credential privately from the instructor and change it when prompted |

!!! caution "Use your workshop account"
    Use a separate browser profile/private window to avoid your usual account
    or home tenant. 

## Know your shared sources

| Reference item | Purpose and boundary |
|---|---|
| `OMOPLakehouse` | Shared synthetic clinical tables and disease-readiness evidence |
| `GoldLakehouse` and `AMC_Shared_Ontology` | Separate curated analytics and domain relationships; introduced at Open Hack kickoff |
| `AMC_OMOP_Lab_Reference` and its model/report/agent | Optional fictional FIT comparison and frozen readiness reference; not the core-lab source or a participant write target |
| `AMC Shared Foundation Reference`, `AMC CMS Stars Reference`, and `AMC Shared Reference Agent` | Separate baseline/CMS references  |

Use shared references read-only. Build your own items in your assigned workspace.

## 1. Find the learning hub and your authoring workspace

1. Open your assigned **participant workspace** separately. You need permission to
   create notebooks, a lakehouse, a semantic model, a report, and a Data Agent
   there. Viewing an app does not grant these permissions.
2. Do not use My Workspace nor the organizer's shared workspace as your team's scratch area.

## 2. Create your lakehouse and shortcuts

Open **OMOPLakehouse** in **HDAA-DataEngineering**. If you cannot find or
read it, ask your coach for help before creating shortcuts.

1. In your assigned workspace, choose **New item -> Lakehouse**, name it
   `OMOP Learning Lakehouse`, and ensure **Lakehouse schemas** is enabled.
2. Under **Tables**, create a schema named `cdm`.
3. In that schema, select **New shortcut -> Microsoft OneLake**. Browse to the
   shared workspace, `OMOPLakehouse`, and its `Tables/cdm` location.
4. Select **person** and **visit_occurrence**. Keep the source table names.
   Repeat the shortcut wizard for each table if your screen selects only one.
5. Add **condition_occurrence** to `cdm` for dataset discovery. Create a
   `workshop` schema and add **candidate_readiness** from the shared
   `Tables/workshop` location for the Open Hack.
6. Confirm the shortcut indicators and table schemas are visible. Do not load
   copies or upload source files.

| Shortcut | What one row represents | Used for |
|---|---|---|
| `cdm.person` | One synthetic exported person | Core labs |
| `cdm.visit_occurrence` | One recorded encounter | Core labs |
| `cdm.condition_occurrence` | One source condition event / mapped target | Discovering the broader OMOP dataset |
| `workshop.candidate_readiness` | One track/candidate pair; populations overlap | Selecting an Open Hack question |

!!! info "Why shortcuts?"
    Your lakehouse organizes access to data that remains in the primary lakehouse.
    Shortcuts do not grant source permissions or freeze a snapshot. Read them
    without changing their source data.

Lab 1 checks Spark access; Lab 2 checks the SQL/model route. Being Admin of your
own workspace does not make either source route work automatically.
Gold tables may be added later for a coach-approved Open Hack question; keep
their schema and source identity separate from OMOP.

## 3. Check the authoring features

Find **Notebook**, **Semantic model**, **Report**, and **Data agent** in your
workspace's authoring options. The labs guide you through creating each item.
Open your lakehouse's **SQL analytics endpoint**; Lab 2 uses it to create the
model. If an option is missing, ask your coach rather than changing settings.

Use the in-product **Copilot** pane where available. If it is unavailable,
follow the lesson's copy/paste or manual steps.

You do not need a Codespace or terminal assistant for the core labs. If you use
one, keep business rows, credentials, and row-bearing errors out of it. Use the
approved Fabric AI surface for any permitted in-environment data assistance.

## Expected result

You have your own schema-enabled lakehouse with four source shortcuts, can
explain where the data lives, and have not edited a shared item.

## If you get stuck

| Symptom | Recovery |
|---|---|
| App opens but editing is unavailable | Open the team workspace; ask for the correct authoring role, not broader app visibility |
| Shortcut cannot read the source | Ask the facilitator to check source permissions; do not copy data as a workaround |
| Model cannot see the shortcut tables | Check the participant SQL endpoint, source access, and synchronization with the facilitator |
| Copilot or AI preparation is unavailable | Follow the manual lab path and record the feature gap |

**Previous:** [01 Introduction](01_intro.md)

## Learning resources

- [Lakehouse schemas](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-schemas)
- [OneLake shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/onelake-shortcuts)
- [Notebook lab](03_lab1_omop_notebook.md) checks your Spark access;
  [semantic-model lab](04_lab2_omop_semantic_model.md) checks the model route.
- If an item or source is unavailable, give your coach the step and a redacted
  description of the problem. Do not change permissions to work around it.

**Next:** [03 Lab 1: Build an OMOP notebook](03_lab1_omop_notebook.md)
