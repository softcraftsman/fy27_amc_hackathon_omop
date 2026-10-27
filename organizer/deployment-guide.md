# Deployment and Operations

How to deploy the platform into a new Fabric tenant (a fresh tenant, or any
tenant other than the one the checked-in definitions were authored in) and keep
it healthy.

## What is in the repo

| Workspace | Git directory | Purpose |
|---|---|---|
| Shared platform, such as AMC-HDAA-DE | `/fabric_workspace` | Medallion lakehouses, notebooks, Variable Library, shared semantic models, and ontology |

`/hackathon_guidance` and `/organizer` are documentation and are not
synchronized to Fabric.

All deployable item directories are siblings under this one Git root. Existing
workspace connections to the former directories are not automatically changed.
Review the proposed sync changes before reconnecting an existing workspace;
retained `.platform` logical IDs are not permission to discard unsynced work.
Do not run Git synchronization and REST definition deployment concurrently.

## What is portable and what is not

| Area | Portable? | How it adapts to a tenant |
|---|---|---|
| Notebooks 01–07 | Yes | Read `AMC-OMOP` and resolve lakehouse and workspace IDs at runtime; OMOP requires its explicit enable gate |
| Lakehouses, Variable Library | Yes | Created by Git sync; the active value set selects settings |
| Semantic models (Direct Lake) | **No** | `expressions.tmdl` holds the Gold SQL endpoint host |
| Ontology data bindings | **No** | JSON holds the Gold workspace ID and lakehouse ID |

Fabric does not rebind the last two on Git sync, and the Variable Library cannot
parameterize them. `organizer/tools/bind_target_tenant.py` handles this: it
looks up the real IDs in the target tenant and regenerates only the modeling
item directories under `/fabric_workspace`. It does not replace the workspace
root, notebooks, lakehouses, or Variable Library.

## Prerequisites

- A Fabric capacity (F2 or larger; Copilot in Fabric needs a paid capacity) and
  one shared workspace assigned to it.
- Tenant settings that allow Git integration, Variable Libraries, Fabric IQ
  ontology, Data Agents, and Copilot. Admins also need to allow notebooks to
  reach the internet (the Synthea JAR comes from GitHub and CMS data from
  `data.cms.gov`).
- Access to this repository from the tenant (a Git connection with a
  credential that can read it).
- Python 3.10+ and the Azure CLI on your machine for the rebind script.

## Step-by-step deployment

### 1. Create the shared workspace and connect Git

1. Create or open the shared workspace, for example **AMC-HDAA-DE**, on the capacity.
2. Create and push a deployment branch from the reviewed source branch. Connect
   the shared workspace to that branch, folder `/fabric_workspace`, and sync
   supported item definitions.
3. Do **not** query/refresh models or the ontology yet: their checked-in bindings
   still point to the reference environment. Initialize Gold, rebind, then update
   the same workspace (steps 3–5). Use the separately reviewed REST route if
   ontology Git synchronization is not supported in the target tenant.

### 2. Choose the Variable Library value set

Open `AMC-OMOP` in the shared workspace and activate a reviewed value set:

- `FauxUni` — the original demo configuration (North Carolina markets, 1,000
  patients per market). Use this for a FauxUni tenant.
- `Established Corp` — an alternative set for another customer.
- `AMC-HDAA-DE` — the fresh single-workspace OMOP configuration; its proposed
  reference date requires review before source generation.

Edit the active value set for the new tenant if needed:

| Variable | Notes |
|---|---|
| `environment_name` | Label only |
| `bronze_lakehouse_name`, `silver_lakehouse_name`, `gold_lakehouse_name` | Must match the lakehouse names in the workspace |
| `bronze_cms_root`, `bronze_synthetic_root` | Landing folders in the Bronze lakehouse |
| `cms_metadata_api` | CMS Provider Data Catalog endpoint |
| `cms_source_mode` | `direct` (default) or explicitly approved `staged`; never silently falls back |
| `cms_staged_package` | In staged mode, immutable `Files/cms_staged/<manifest SHA256>` path in Bronze |
| `cms_release_pin` | Set during an event so a CMS republish fails loudly; empty accepts the current release |
| `synthea_state`, `synthea_state_abbreviation`, `synthea_markets`, `synthea_health_systems` | Change together so geography and branding match |
| `synthea_release`, `synthea_jar_sha256`, `synthea_reference_date` | Pin the generator; set a reference date for a reproducible population |
| `synthea_patients_per_market`, `synthea_force_reload` | Population size and reload behavior |
| `synthetic_version`, `gold_model_version` | Provenance tags written to the data |

Alternate value sets inherit defaults. Add overrides only for values that differ.

#### Approved CMS staging when direct Spark requests are unavailable

Keep the six original CMS CSVs and matching `<dataset_key>.metadata.json` files
in a local directory. Do not copy browser cookies or substitute another source.
Review the upload plan, then apply its exact fingerprint:

```powershell
python organizer\tools\stage_cms.py --source-directory C:\CMS\approved-release
python organizer\tools\stage_cms.py --source-directory C:\CMS\approved-release --apply --reviewed-plan-sha256 <fingerprint>
```

The uploader validates release metadata and CSV schemas, discovers the managed
Bronze lakehouse in AMC-HDAA-DE, refuses staging while managed notebooks run,
and verifies every uploaded file by full SHA256 readback. It commits
`package.json` last into a content-addressed package directory, without changing
published Bronze data. Existing committed packages are verified, not overwritten.
No permissions or network policies are changed.

Set `cms_source_mode` to `staged` and `cms_staged_package` to the exact returned
path in the target value set, then deploy the reviewed definitions. Notebook 03
revalidates package identity, checksums, release pin and schemas before publishing
the normal Bronze files and manifest. Other environments retain direct mode.

### 3. Build the data

Run the notebooks in order in the shared workspace, attaching the default
lakehouse each notebook declares:

1. `01 - Generate Synthea Data`
2. `02 - Transform Synthea Bronze to Silver`
3. `03 - Ingest CMS Data to Bronze`
4. `04 - Build Source-Separated Silver`
5. `05 - Build Gold Dimensional Model`

Confirm Gold validation passes (`scorecard.model_validation` has no failed
checks). Then open `GoldLakehouse` once and wait for its SQL analytics endpoint
to finish provisioning.

### 4. Rebind the modeling definitions to this tenant

Use the deployment branch selected in step 1 so the tenant's bindings never
land on the reference source branch.

```powershell
az login                               # an account that can see the shared workspace
python organizer\tools\bind_target_tenant.py --data-workspace "AMC-HDAA-DE" --dry-run
python organizer\tools\bind_target_tenant.py --data-workspace "AMC-HDAA-DE"
git add -- "fabric_workspace/*.SemanticModel/**" "fabric_workspace/*.Ontology/**"
git commit -m "Bind modeling to <tenant-name>"
git push -u origin deploy/<tenant-name>
```

The dry run prints the resolved workspace ID, Gold lakehouse ID and SQL
endpoint host without changing files. Set `FABRIC_TOKEN` instead of using
`az login` if you already hold a token. If the lakehouse name differs, add
`--gold-lakehouse <name>`.

### 5. Update and validate the modeling items in the same workspace

1. Update the shared workspace from its deployment branch and
   `/fabric_workspace` directory. Do not create a second workspace or second
   Git folder connection.
2. Confirm both semantic models exist and use Direct Lake over `GoldLakehouse`.
3. If a model asks for credentials, open its settings and sign in to the Gold
   SQL endpoint.
4. Refresh or rebuild the ontology graph after its bindings are verified.

### 6. Validate

Follow [Operational validation](#operational-validation), then run through the
participant labs once as a non-admin test user.

For the optional OMOP extension, follow the
[OMOP deployment guide](omop-deployment-guide.md) after the baseline is ready.
Run `06` explicitly, then the gated read-only `07`; Git synchronization alone
does not create its tables or establish readiness.

### 7. Grant access and endorse

- Participants: Contributor in their team workspace, Build on the shared
  models, and read access to Gold.
- Endorse the models only after functional review.
- Optional: create the shared Foundry project and grant the Azure AI User role
  (see `hackathon_guidance/10_foundry_stretch.md`).

## Required permissions

Platform owners need:

- Contributor or higher in the shared workspace; Admin to configure its Git connection
- Read access to the Gold lakehouse and SQL endpoint
- Permission to create semantic models and Fabric IQ ontology items

Participants ordinarily need:

- Contributor in their team workspace
- Build permission on shared semantic models
- Read access to the Gold data for their learning path
- Azure AI User on the shared Foundry project, if they use it

## Operational validation

Run after the first deployment, after any Gold rebuild that changes schema or
governed calculations, and after any model or ontology deployment:

- `scorecard.model_validation` contains no failed checks.
- Semantic models remain in Direct Lake mode.
- Every foundational measure returns values at total and facility levels.
- Published ratings do not change when demo-scenario filters are used.
- Synthetic-data labels remain visible.
- The ontology graph refreshes and resolves entity keys.
- Git reports no unintended workspace changes.

Facts quoted in the deck (patients, facilities, CMS rows) come from the
original environment. Re-count them in the new tenant before presenting.

## Maintaining the definitions

Fabric writes some files with CRLF line endings when it commits to Git, while
this repo stores LF (`.gitattributes`). After pulling a Fabric commit, run
`git add --renormalize .` to remove the line-ending noise before committing.
Fabric also normalizes some content on its own: it empties
`default_lakehouse_name` in notebooks (lakehouse auto-binding supplies it),
drops the `description` field from value sets, and writes data-pipeline
references as logical IDs, which Git sync remaps per workspace.

`organizer/tools/generate_shared_platform.py` deterministically recreates
the modeling item directories under `/fabric_workspace`. By default it emits
the original tenant's bindings. Normally run it
through `bind_target_tenant.py`; to supply values yourself, pass
`--source-workspace-id`, `--gold-lakehouse-id`, `--gold-sql-server` and
`--gold-database` together (or use `--target-config <json>`).

Before committing changes on `host-environment`, run
`python organizer/tools/verify_platform.py`.
