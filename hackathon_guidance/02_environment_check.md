# Setup: Your Lakehouse and Shared OMOP Shortcuts

[Learning resources and help](#learning-resources)

**Goal:** Prepare your own Fabric items and confirm access to the shared source.

**Time:** About 15 minutes.

**You will prepare:** A schema-enabled `OMOP_Learning_Lakehouse` in
your **assigned participant workspace**, with four OneLake shortcuts.

## Why this matters

Your lakehouse organizes approved sources without copying them. The notebook,
analytical tables, charts, and Data Agent you build will belong to you; shared
OMOP and Gold sources remain read-only.

The workshop uses **Fabric Free plus Fabric capacity**.
Your assigned workspace must already be backed by the workshop's Fabric
capacity. A Free license alone does not provide compute, source permissions,
or enabled AI features. Ask your coach if a prerequisite is missing; do not
activate a trial or change licenses, capacity, or tenant settings.

---

## 1. Open your workshop account and assigned workspace

Use the account and seat number supplied privately to you.

| Setting | What to use |
|---|---|
| Workshop sign-in | `amc-fabric-lab-hdaa26-<seat>@establishedcorp.com`, with your assigned seat number |
| Authoring location | **`fw-amc-fabric-lab-participant-<seat>`**, matching your assigned account's seat number |
| Authoring permission | Contributor or equivalent permission to create and edit your lakehouse, notebook, and Data Agent; shared sources stay read-only |
| First sign-in | Obtain the initial credential privately and change it when prompted |
| Instructions | Open the learning hub separately and keep both tabs available |

Use a separate browser profile/private window to avoid your usual account or
home tenant. Open **Workspaces** and select
**`fw-amc-fabric-lab-participant-<seat>`**, replacing `<seat>` with your assigned
number. Confirm the account and workspace seat numbers match. Do not use
**My workspace**, an instructor demo workspace, or the shared source workspace
for the guided labs.

Find **Lakehouse**, **Notebook**, and **Fabric data agent** under **New item**.
These are your starting tools for preparing data, exploring results, and
building a conversational analysis experience. If authoring is unavailable,
ask your coach to confirm your
assigned workspace's capacity and authoring permissions.

!!! info "Your workspace and teamwork"
    Build in your assigned workspace and use your own sign-in. Do not assume
    teammates have access to another seat's workspace. Use approved collaboration
    or screen-sharing; never exchange passwords or grant access yourself.
    Your assigned Fabric-capacity workspace is where you create and keep
    the analytical work you build during the workshop.

---

## 2. Create your schema-enabled lakehouse

1. In **your assigned participant workspace**, choose **New item -> Lakehouse**.
2. Name it **`OMOP_Learning_Lakehouse`** and ensure **Lakehouse schemas** is enabled.
3. Under **Tables**, create schemas named **`cdm`** and **`workshop`**.
   Lab 2 later creates a separate **`lab`** schema for your own outputs.

The shared source is **`OMOPLakehouse`** in **`HDAA-DataEngineering`**.
Confirm that you can locate it using your workshop identity before proceeding.
Catalog visibility alone does not establish that you can read its tables.

---

## 3. Add approved read-only source shortcuts

1. In your lakehouse's **`cdm`** schema, select
   **New shortcut -> Microsoft OneLake**.
2. Browse to **HDAA-DataEngineering -> OMOPLakehouse -> Tables -> cdm**.
   Select **person** and **visit_occurrence**, keeping their source table names.
   Repeat for each table if your screen selects only one.
3. Add **condition_occurrence** to `cdm` for dataset discovery.
4. In your **`workshop`** schema, add **candidate_readiness** from the source
   **Tables -> workshop** location.
5. If an identity choice is shown, use your own identity/passthrough access,
   not delegated organizer credentials.
6. Confirm the shortcut indicators and table schemas. Lab 1 checks actual Spark
   reads; seeing an item or shortcut is not a successful data-read check.

| Shortcut | What one row represents | Used for |
|---|---|---|
| `cdm.person` | One synthetic exported person | Core labs |
| `cdm.visit_occurrence` | One recorded encounter | Core labs |
| `cdm.condition_occurrence` | One source condition event / mapped target | Broader dataset discovery |
| `workshop.candidate_readiness` | One track/candidate pair; populations overlap | Optional diagnosis-cohort exploration |

!!! caution "A shortcut is not a permission grant"
    Shortcuts do not freeze source versions or inherently prevent writes.
    Read shared tables only. Never write through a shortcut, upload source
    files, or change sharing to work around a failed read.

Gold tables may be added later for a coach-approved Open Hack idea. Keep their
schema and provenance distinct from OMOP. Use approved lakehouse sources to
extend your notebook analysis or ground a Data Agent in additional evidence.

---

## 4. Check notebook and agent readiness

Use **Fabric notebook Copilot** for in-environment code assistance where
available. Every notebook task also has supplied code or manual steps.
Data Agent creation and configuration use the Fabric interface; notebook
Copilot does not create that item for you.

Lab 4 requires an eligible paid capacity, enabled Fabric AI settings, and
access to your lakehouse data. If Data Agent is unavailable, ask your coach;
you can prepare its instructions and expected answers in your notebook, but
that does not count as a completed agent lab.

The SQL analytics endpoint is provisioned with the lakehouse. Lab 4's lakehouse
query route needs synchronized tables and permissions independently of Spark.
Use notebook checks to establish expected answers before testing the agent.
Keep source rows and data-bearing diagnostics inside approved Fabric surfaces.

## Expected result

You have `OMOP_Learning_Lakehouse` in your assigned capacity-backed participant
workspace, four source shortcuts, and no changes to shared items.
Continue to Lab 1 to verify actual reads and record checked aggregates.

## If you get stuck

| Symptom | Recovery |
|---|---|
| Assigned workspace is missing or item creation is unavailable | Confirm the account/seat and ask your coach to check workspace access, capacity, and authoring permissions; do not create a replacement |
| Source appears in the catalog but its folders/tables are denied | Report the failed source-read step; do not copy data or request an unrelated permission as a substitute |
| Notebook cannot see a table | Check its default lakehouse, schema, shortcut names, and source access |
| Copilot is unavailable | Use the lesson's supplied code |
| Agent is unavailable or cannot query saved tables | Ask your coach to check feature eligibility, source access, and SQL synchronization |

## Learning resources

- [Fabric Free and capacity licensing](https://learn.microsoft.com/en-us/fabric/enterprise/licenses#per-user-or-individual-licenses)
- [Lakehouse schemas](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-schemas)
- [OneLake shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/onelake-shortcuts)
- [Data Agent prerequisites](https://learn.microsoft.com/en-us/fabric/data-science/how-to-create-data-agent#prerequisites)
- [Lab 1](03_lab1_omop_notebook.md) checks source access through Spark.
  Share the step and a redacted technical description with your coach if blocked.

**Previous:** [01 Introduction](01_intro.md)

**Next:** [03 Lab 1: Explore OMOP in a notebook](03_lab1_omop_notebook.md)
