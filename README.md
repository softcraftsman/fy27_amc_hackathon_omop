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
4. Refresh or rebuild the Fabric IQ ontology graph.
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
- **AMC_Shared_Ontology** -- a connected healthcare quality graph spanning
  organizations, facilities, patients, providers, service lines, CMS concepts,
  and six domain event entities.

Start with the [hackathon guidance](hackathon_guidance/README.md) for the
overall architecture, team learning paths, challenge definitions, and demo
integration contract.

The OMOP learning path builds a notebook, an AI-ready semantic model, a report,
and a Data Agent before the disease-track open hack. The exact fictional FIT
exercise provides reference checks; actual Synthea OMOP evidence is explored
separately. See the [learning-hub publishing guide](organizer/omop-guidance-app-publishing.md)
for the local package and native Fabric Apps/Rayfin deployment requirements;
no Org app is planned, and nothing is published by a Git push.
