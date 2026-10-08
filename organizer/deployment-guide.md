# Deployment and Operations

How to deploy the platform into a new Fabric tenant (a fresh tenant, or any
tenant other than the one the checked-in definitions were authored in) and keep
it healthy.

## What is in the repo

| Workspace | Git directory | Purpose |
|---|---|---|
| AMC Data Engineering | `/data_engineering` | Medallion lakehouses, notebooks, `MultiAMC_Config` Variable Library |
| AMC Modeling | `/modeling` | Shared semantic models and ontology |

`/hackathon_guidance` and `/organizer` are documentation and are not
synchronized to Fabric.

## What is portable and what is not

| Area | Portable? | How it adapts to a tenant |
|---|---|---|
| Notebooks 01–05 | Yes | Read `MultiAMC_Config` and resolve lakehouse and workspace IDs at runtime |
| Lakehouses, Variable Library | Yes | Created by Git sync; the active value set selects settings |
| Semantic models (Direct Lake) | **No** | `expressions.tmdl` holds the Gold SQL endpoint host |
| Ontology data bindings | **No** | JSON holds the Gold workspace ID and lakehouse ID |

Fabric does not rebind the last two on Git sync, and the Variable Library cannot
parameterize them. `organizer/tools/bind_target_tenant.py` handles this: it
looks up the real IDs in the target tenant and regenerates `/modeling`.

## Prerequisites

- A Fabric capacity (F2 or larger; Copilot in Fabric needs a paid capacity) and
  two workspaces assigned to it.
- Tenant settings that allow Git integration, Variable Libraries, Fabric IQ
  ontology, Data Agents, and Copilot. Admins also need to allow notebooks to
  reach the internet (the Synthea JAR comes from GitHub and CMS data from
  `data.cms.gov`).
- Access to this repository from the tenant (a Git connection with a
  credential that can read it).
- Python 3.10+ and the Azure CLI on your machine for the rebind script.

## Step-by-step deployment

### 1. Create the workspaces and connect Git

1. Create **AMC Data Engineering** and **AMC Modeling** on the capacity.
2. Connect **AMC Data Engineering** to this repository, branch
   `host-environment`, folder `/data_engineering`. Sync.
3. Do **not** connect **AMC Modeling** yet. Its definitions still point to the
   original tenant (step 4).

### 2. Choose the Variable Library value set

Open `MultiAMC_Config` in AMC Data Engineering and activate a value set:

- `FauxUni` — the original demo configuration (North Carolina markets, 1,000
  patients per market). Use this for a FauxUni tenant.
- `Established Corp` — an alternative set for another customer.

Edit the active value set for the new tenant if needed:

| Variable | Notes |
|---|---|
| `environment_name` | Label only |
| `bronze_lakehouse_name`, `silver_lakehouse_name`, `gold_lakehouse_name` | Must match the lakehouse names in the workspace |
| `bronze_cms_root`, `bronze_synthetic_root` | Landing folders in the Bronze lakehouse |
| `cms_metadata_api` | CMS Provider Data Catalog endpoint |
| `cms_release_pin` | Set during an event so a CMS republish fails loudly; empty accepts the current release |
| `synthea_state`, `synthea_state_abbreviation`, `synthea_markets`, `synthea_health_systems` | Change together so geography and branding match |
| `synthea_release`, `synthea_jar_sha256`, `synthea_reference_date` | Pin the generator; set a reference date for a reproducible population |
| `synthea_patients_per_market`, `synthea_force_reload` | Population size and reload behavior |
| `synthetic_version`, `gold_model_version` | Provenance tags written to the data |

### 3. Build the data

Run the notebooks in order in AMC Data Engineering, attaching the default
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

Use a deployment branch so the tenant's IDs never land on `host-environment`
(the repository verifier treats unknown GUIDs as a portability error).

```powershell
az login                               # an account that can see AMC Data Engineering
git checkout -b deploy/<tenant-name>
python organizer/tools/bind_target_tenant.py --data-workspace "AMC Data Engineering" --dry-run
python organizer/tools/bind_target_tenant.py --data-workspace "AMC Data Engineering"
git add modeling
git commit -m "Bind modeling to <tenant-name>"
git push -u origin deploy/<tenant-name>
```

The dry run prints the resolved workspace ID, Gold lakehouse ID and SQL
endpoint host without changing files. Set `FABRIC_TOKEN` instead of using
`az login` if you already hold a token. If the lakehouse name differs, add
`--gold-lakehouse <name>`.

### 5. Deploy the modeling workspace

1. Connect **AMC Modeling** to branch `deploy/<tenant-name>`, folder
   `/modeling`. Sync.
2. Confirm both semantic models exist and use Direct Lake over `GoldLakehouse`.
3. If a model asks for credentials, open its settings and sign in to the Gold
   SQL endpoint.
4. Refresh or rebuild the ontology graph.

### 6. Validate

Follow [Operational validation](#operational-validation), then run through the
participant labs once as a non-admin test user.

### 7. Grant access and endorse

- Participants: Contributor in their team workspace, Build on the shared
  models, and read access to Gold.
- Endorse the models only after functional review.
- Optional: create the shared Foundry project and grant the Azure AI User role
  (see `hackathon_guidance/12_foundry_stretch.md`).

## Required permissions

Platform owners need:

- Contributor or higher in both workspaces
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
`/modeling`. By default it emits the original tenant's bindings. Normally run it
through `bind_target_tenant.py`; to supply values yourself, pass
`--source-workspace-id`, `--gold-lakehouse-id`, `--gold-sql-server` and
`--gold-database` together (or use `--target-config <json>`).

Before committing changes on `host-environment`, run
`python organizer/tools/verify_platform.py`.
