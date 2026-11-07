# AMC Data and AI Hackathon

This repository provides a source-controlled Microsoft Fabric foundation for a
multi-academic-medical-center healthcare quality hackathon. It includes:

- A schema-enabled Bronze, Silver, and Gold medallion architecture.
- Synthetic Synthea clinical data and public CMS hospital-quality data.
- Conformed dimensions, six healthcare quality facts, CMS benchmarks, and a
  demonstration Star Rating scorecard.
- Two shared Direct Lake semantic models and a connected Fabric IQ ontology.
- Architecture, deployment, team starter, CMS, and challenge guidance.

Synthetic patient-level data is kept distinct from authoritative CMS aggregate
data. Demo scores and scenarios must not be presented as official CMS ratings
or forecasts.

An end-to-end audit of the data model, notebooks, generated artifacts, and
deployment configuration — with the defects found, how each was remediated, and
what a first live run still has to confirm — is in
[`organizer/reports/platform-audit.md`](organizer/reports/platform-audit.md).

## Repository layout

| Folder | Fabric workspace | Contents |
|---|---|---|
| [`fabric_workspace`](fabric_workspace/Readme.md) | One shared workspace, such as AMC-HDAA-DE | Lakehouses, notebooks, Variable Library, shared semantic models, and Fabric IQ ontology |
| [`hackathon_guidance`](hackathon_guidance/README.md) | Not synchronized to Fabric | Participant-facing architecture, team, and CMS guidance |
| [`organizer`](organizer/README.md) | Not synchronized to Fabric | Organizer-only deployment guide, tooling, decks, and reports |

## Prerequisites

- A Fabric capacity and permission to create or update workspace items.
- Contributor access to the shared workspace; Admin access to configure its Git connection.
- Git integration configured for this repository and branch.
- Internet access from Fabric notebooks for Synthea and CMS source retrieval.

## Connect the repository to Fabric

Use one Fabric workspace connected to **`/fabric_workspace`**. All deployable
item folders are siblings under that directory; `organizer` and
`hackathon_guidance` stay outside the Git synchronization root.

### 1. Connect the shared workspace

1. Create or open the target Fabric workspace.
2. In **Workspace settings > Git integration**, connect this repository and
   select the desired branch.
3. Set the Git folder to `/fabric_workspace`.
4. Synchronize from Git.
5. Confirm the workspace contains:
   - `BronzeLakehouse`
   - `SilverLakehouse`
   - `GoldLakehouse`
   - `OMOPLakehouse`
   - `AMC-OMOP`
   - Notebooks `01` through `07`
   - Both shared semantic models and the ontology, where Git supports that item type
6. Confirm all four lakehouses have **Lakehouse schemas** enabled.

Git integration deploys supported definitions, not data. The checked-in model
and ontology bindings are reference-environment values: do not query or refresh
those items until they are rebound to this workspace's initialized Gold
lakehouse. Use the reviewed REST deployment route for any unsupported item.

### 2. Select the environment configuration

Open `AMC-OMOP` and activate the appropriate value set:

- `FauxUni` for the existing demonstration environment.
- `Established Corp` for the target tenant.
- `AMC-HDAA-DE` for the fresh single-workspace OMOP installation; review its
  proposed Synthea reference date before generating the baseline.

Review the selected value set before execution if lakehouse names, source
locations, Synthea volume, or model-version settings differ in the target
environment. The notebooks resolve every lakehouse by name through
`notebookutils.lakehouse.get`, so notebook source contains no tenant-specific
IDs and `bronze_lakehouse_name` is honoured rather than relying on the Git
auto-bound default lakehouse.

### 3. Bind models and ontology in the same workspace

After Gold is initialized, rebind the semantic-model connection and ontology
bindings to its SQL endpoint, workspace, and lakehouse. Commit the generated
modeling changes on the deployment branch and update this same workspace from
Git. A second modeling workspace or a second Git directory connection is not
required.

See the complete [deployment guide](organizer/deployment-guide.md)
for target-tenant permissions, rebinding, and operational checks.

## Initialize the data

Fabric Git synchronization deploys item definitions but does **not** deploy
lakehouse tables or files. Run the notebooks in the shared workspace
in this order:

| Order | Notebook | Result |
|---|---|---|
| 1 | `01 - Generate Synthea Data` | Generates synthetic clinical source data in Bronze |
| 2 | `02 - Transform Synthea Bronze to Silver` | Creates typed Synthea Silver tables |
| 3 | `03 - Ingest CMS Data to Bronze` | Retrieves public CMS source datasets |
| 4 | `04 - Build Source-Separated Silver` | Builds `synthea`, `cms`, `reference`, and `synthetic` Silver schemas |
| 5 | `05 - Build Gold Dimensional Model` | Builds `conformed`, `quality`, `benchmark`, and `scorecard` Gold schemas |

After notebook `05` completes:

1. Confirm `GoldLakehouse.scorecard.publication_state` shows `COMPLETE` for the
   latest `publication_run_id`, and that
   `GoldLakehouse.scorecard.model_validation` contains only `PASS` and `INFO`
   results. `INFO` rows report expected coverage gaps, such as CMS facilities
   outside the Synthea network, and are not failures.
2. Synchronize the rebound modeling definitions into this same workspace.
3. Confirm both semantic models use Direct Lake against the target Gold
   Lakehouse.
4. Verify the Fabric IQ ontology bindings. Materialize and refresh an ontology
   graph only when graph traversal is needed.
5. Validate that the ontology contains 16 entities and 33 relationships with
   no disconnected entities.

The notebooks are designed to recreate the environment in another tenant.
Initialization time and source volume depend primarily on the active Variable
Library settings.

For the optional OMOP extension, run `06 - Build OMOP Workshop` after the
baseline is ready, then `07 - Explore OMOP Workshop`. It is enabled only in the
reviewed target configuration. See the [OMOP guide](organizer/omop-deployment-guide.md)
for isolated outputs, reset safeguards, and deployment-review requirements.

## Shared modeling assets

- **AMC Shared Foundation** -- conformed dimensions, six domain facts,
  CMS context, and foundational measures.
- **AMC CMS Stars Reference** -- CMS measures, facility results,
  benchmarks, published ratings, and explicitly labeled demo scores.
- **AMC_Shared_Ontology** -- a generation 2, TMDL-based healthcare quality ontology spanning
  organizations, facilities, patients, providers, service lines, CMS concepts,
  and six domain event entities.

The ontology uses item-root `database.tmdl` (compatibility level `1000000`),
`model.tmdl`, `tables/`, `entities/`, and `namespaces/`, with entity relationships
backed by table relationships. The generator preserves 16 entities and 33
relationships; it no longer emits the legacy `EntityTypes/` JSON tree.
For graph source discovery, the ontology uses `Sql.Database` and partition-level
`ONT_*` source annotations. The deployment tool supplies the resolved workspace
and lakehouse names and a binding timestamp; generated reference files are not
a substitute for target rebinding. Ontology backing tables use their entity
keys, including `dim_date.date_key`, rather than semantic-model date-table
marking. Reporting models retain their OneLake connector and marked date table.
Service exports can normalize SQL connection values to `ONT_ALM_*` placeholders;
verify graph eligibility and refresh completion rather than literal equality.

`Provider belongs to Service Line` remains an ontology relationship, but its
backing table relationship is inactive to avoid a second Service Line-to-HCAHPS
filter path. Preferred display-property names are retained as
`AMC_DisplayNameProperty` annotations, not native display-label configuration.
The new experience respects source security; do not remove OneLake security
roles as a deployment prerequisite. Existing generation 1 items require the
Fabric migration/copy workflow rather than an in-place definition replacement.
See the [new ontology definition contract](https://learn.microsoft.com/en-us/rest/api/fabric/articles/item-management/definitions/ontology-definition).

Start with the [hackathon guidance](hackathon_guidance/README.md) for the
overall architecture, team learning paths, challenge definitions, and demo
integration contract.

The OMOP learning path uses a schema-enabled lakehouse in the capacity-backed
assigned participant workspace, one notebook for exploration, analytical Delta summaries and
charts, and a Data Agent reading those summaries directly. The labs connect
reproducible analysis and visual evidence with AI-supported questions;
Open Hack teams choose available Fabric tools that best serve their idea.
The fictional FIT exercise is an optional, independent known-answer example.
Participant source access and the complete revised Free-account path still
require end-to-end rehearsal; local builds are not proof of live readiness.
See the [learning-hub publishing guide](organizer/omop-guidance-app-publishing.md)
for the local package and native Fabric Apps/Rayfin deployment requirements;
no Org app is planned, and nothing is published by a Git push.

## Portable setup: two independent pipelines

`organizer\tools\portable_setup.py` provides two separately runnable sequences.
The **data** sequence provisions schema-enabled lakehouses, the Variable Library
and notebooks, deploys a native Fabric pipeline named **AMC - Run Data Steps**,
and optionally runs notebooks **01 -> 02 -> 03 -> 04 -> 05 -> 06 -> 07**.
The **consumers** sequence prepares the isolated lab reference, deploys and
refreshes three models, creates three reports and two **unpublished draft**
Data Agents, previews the generation-two ontology, and validates aggregate
model behavior. Ontology application is a separate, explicitly confirmed step.
The old **Run All Setup** pipeline is not used or modified.

**Prerequisites:** an existing target workspace on active Fabric capacity,
authorized Azure CLI login in the destination tenant, source/Athena access,
licensed and pinned Athena files, and the tenant prerequisites for semantic
models and Data Agents. No workspace/capacity creation, IAM, network or tenant
settings are automated. Python 3.11+ is required; the default SQL readiness
transport also requires `pyodbc` and Microsoft ODBC Driver 18. Alternatively,
pass `--sql-transport mcp` consistently to use the Fabric SQL MCP transport.

Copy `organizer\portable-setup.example.json` to an operator-local configuration
file and replace its workspace/Athena placeholders. `value_set` selects existing
Variable Library defaults; the explicit `variables` override them **in the
deployment payload only**, without editing reference artifacts. Review other
geography, release and source defaults for the destination. Never put passwords,
bearer tokens or SAS URLs in this file. Keep the local file under the
Git-ignored `.workspace` directory.

Every command first produces an **offline plan**. To execute it, rerun the same
command with `--apply --reviewed-plan-sha256 <fingerprint>` using the displayed
fingerprint. Do not copy a fingerprint between different steps or options.

If the operator has manually verified that the workspace is assigned to active
Fabric capacity but cannot list capacities, add `--capacity-confirmed` to both
the plan and apply commands. This skips capacity API verification and reports
capacity as operator-confirmed, without claiming an API-verified SKU or state.
It does not grant permissions or change the capacity. The option is included
in the plan fingerprint; all other review and deployment checks remain in place.

```powershell
# Sign in to the intended destination tenant before any --apply command.
az login --tenant <destination-tenant-id>

# Pipeline 1: provision and bind the native Fabric pipeline; does not run data.
python organizer\tools\portable_setup.py data --config .workspace\target.json

# After reviewing the preceding plan, repeat it with --apply and its fingerprint.
# Then plan a full data run. Explicit consent is required for baseline generation.
python organizer\tools\portable_setup.py data --config .workspace\target.json --steps run --initialize-baseline

# Pipeline 2: lab -> models/refresh -> reports -> draft agents -> ontology preview -> validation.
# Run only after the data pipeline has completed successfully.
python organizer\tools\portable_setup.py consumers --config .workspace\target.json

# Partial runs are independent. Same execution arguments/label resume existing jobs.
python organizer\tools\portable_setup.py data --config .workspace\target.json --steps run --start-step 6 --end-step 7 --run-label omop-only
python organizer\tools\portable_setup.py consumers --config .workspace\target.json --steps reports agents

# After reviewing the complete saved ontology preview and its change list:
python organizer\tools\portable_setup.py consumers --config .workspace\target.json --steps ontology-apply --ontology-preview-sha256 <preview-sha256> --confirm-ontology yes
```

The final command also needs its own offline-plan review and `--apply` arguments.
One ontology confirmation permits **one** write attempt. Existing generation-one
ontologies stop for the Fabric migration workflow. The runner never materializes
an ontology-owned graph automatically: select the reviewed entities/relationships
and materialize/refresh through **Manage graph** in Fabric.

For official CMS files staged locally, use `stage_cms.py --source-directory
<folder>` to obtain the content-addressed package path without uploading.
Set `cms_source_mode` to `staged` and `cms_staged_package` to that path in the
local configuration. Include `--steps provision stage-cms deploy
--cms-source-directory <folder>` in the data sequence and review/apply its plan.
The package is validated, uploaded to the **destination** Bronze lakehouse,
and verified by SHA256 before its manifest is committed. Never assume a staged
package from the previous tenant exists in the destination.

**Resume and safety:** operational receipts and the complete ontology preview
are saved under `.workspace\portable-setup\<workspace-id>`. Keep this directory
between invocations. Completed runs are reused; ambiguous submissions stop
instead of being resubmitted. Failed runs never retry automatically. Use a new
reviewed `--run-label` only after inspecting failures/outputs and deciding a new
data run or model refresh is safe. Notebook 08 is write-once: a partial failure
requires facilitator recovery, not another run label. Do not delete receipts
to bypass these protections. A stale `running.lock` requires confirming that
the owning process and jobs are no longer active before removing that exact file.

For native pipeline runs, the Fabric parameters `startStep`/`endStep` select
01–07; `allowDataWrites` defaults to **false** and must be explicitly approved.
Dependencies are success-only and notebook retries are zero. Prefer the local
runner's `data --steps run` to submit/monitor the native pipeline: it records
the job and reconciles notebook completion with the deployed revisions before
allowing consumer deployment. Untracked UI executions do not establish that
handoff proof. No source reset is included.

The portable runner is covered by offline fake-service tests, not a live
end-to-end destination rehearsal. Rehearse it in a designated workspace before
production use, particularly native pipeline parameter execution, child notebook
job visibility/timestamp reconciliation, model refresh and service-normalized
definition readbacks. Missing or ambiguous job evidence blocks consumer handoff.

Existing unowned artifacts or changed consumer definitions stop instead of being
overwritten. This preserves user-authored Prep for AI, report and agent changes;
the runner does not adopt an earlier manual deployment automatically.
Lab tables are a frozen reference snapshot, not an automatically overwritten
copy after every upstream refresh. **Manual completion remains required** for
connections/credentials, Prep for AI and Verified Answers, graph materialization,
report accessibility, and in-product agent/query rehearsal. A completed automated
sequence is not a claim that those gates passed.
