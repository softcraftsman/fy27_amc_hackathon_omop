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
| [`data_engineering`](data_engineering/Readme.md) | AMC Data Engineering | Lakehouses, notebooks, and Variable Library |
| [`modeling`](modeling/Readme.md) | AMC Modeling | Shared semantic models and Fabric IQ ontology |
| [`hackathon_guidance`](hackathon_guidance/README.md) | Not synchronized to Fabric | Participant-facing architecture, team, and CMS guidance |
| [`organizer`](organizer/README.md) | Not synchronized to Fabric | Organizer-only deployment guide, tooling, decks, and reports |

## Prerequisites

- A Fabric capacity and permission to create or update workspace items.
- Contributor access to the data-engineering and modeling workspaces.
- Git integration configured for this repository and branch.
- Internet access from Fabric notebooks for Synthea and CMS source retrieval.

## Connect the repository to Fabric

Use two Fabric workspaces because each workspace maps to a separate repository
directory.

### 1. Connect the data-engineering workspace

1. Create or open the target Fabric workspace.
2. In **Workspace settings > Git integration**, connect this repository and
   select the desired branch.
3. Set the Git folder to `/data_engineering`.
4. Synchronize from Git.
5. Confirm the workspace contains:
   - `BronzeLakehouse`
   - `SilverLakehouse`
   - `GoldLakehouse`
   - `MultiAMC_Config`
   - Notebooks `01` through `05`
6. Confirm all three lakehouses have **Lakehouse schemas** enabled.

### 2. Select the environment configuration

Open `MultiAMC_Config` and activate the appropriate value set:

- `FauxUni` for the existing demonstration environment.
- `Established Corp` for the target tenant.

Review the selected value set before execution if lakehouse names, source
locations, Synthea volume, or model-version settings differ in the target
environment. The notebooks resolve every lakehouse by name through
`notebookutils.lakehouse.get`, so notebook source contains no tenant-specific
IDs and `bronze_lakehouse_name` is honoured rather than relying on the Git
auto-bound default lakehouse.

### 3. Connect the modeling workspace

1. Create or open a separate modeling workspace.
2. Connect it to the same repository and branch.
3. Set the Git folder to `/modeling`.
4. Synchronize only after the Gold Lakehouse has been initialized.
5. In a tenant other than FauxUni, rebind the semantic-model connection and
   ontology bindings to the target Gold SQL endpoint, workspace, and
   lakehouse.

See the complete [deployment guide](organizer/deployment-guide.md)
for target-tenant permissions, rebinding, and operational checks.

## Initialize the data

Fabric Git synchronization deploys item definitions but does **not** deploy
lakehouse tables or files. Run the notebooks in the data-engineering workspace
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
2. Synchronize or refresh the modeling workspace.
3. Confirm both semantic models use Direct Lake against the target Gold
   Lakehouse.
4. Refresh or rebuild the Fabric IQ ontology graph.
5. Validate that the ontology contains 16 entities and 33 relationships with
   no disconnected entities.

The notebooks are designed to recreate the environment in another tenant.
Initialization time and source volume depend primarily on the active Variable
Library settings.

## Shared modeling assets

- **Multi-AMC Shared Foundation** -- conformed dimensions, six domain facts,
  CMS context, and foundational measures.
- **Multi-AMC CMS Stars Reference** -- CMS measures, facility results,
  benchmarks, published ratings, and explicitly labeled demo scores.
- **MultiAMC_Shared_Ontology** -- a connected healthcare quality graph spanning
  organizations, facilities, patients, providers, service lines, CMS concepts,
  and six domain event entities.

Start with the [hackathon guidance](hackathon_guidance/README.md) for the
overall architecture, team learning paths, challenge definitions, and Day 2
integration contract.
