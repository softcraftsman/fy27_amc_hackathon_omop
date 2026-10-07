# Deployment and Operations

## Current workspaces

| Workspace | Git directory | Purpose |
|---|---|---|
| AMC Data Engineering | `/data_engineering` | Medallion lakehouses and notebooks |
| AMC Modeling | `/modeling` | Shared semantic models and ontology |

The participant guidance in `/hackathon_guidance` and the organizer material in
`/organizer` are repository documentation and are not synchronized as Fabric
workspaces.

## FauxUni deployment

1. Run the data-engineering notebooks in order and verify Gold validation.
2. Synchronize **AMC Modeling** from `/modeling`.
3. Confirm both semantic models are present.
4. Confirm their Direct Lake source resolves to the Gold SQL endpoint.
5. Open the models and verify tables, relationships, and measures.
6. Confirm the shared ontology entities and relationships.
7. Grant participants Build permission on the shared models.
8. Grant the required OneLake or SQL endpoint read permissions.
9. Endorse the models only after functional review.

## Established Corp deployment

The data-engineering artifacts resolve lakehouses through the
`Established Corp` Variable Library value set. The modeling items require an
additional rebinding step because semantic-model and ontology source bindings
contain workspace-specific endpoint and item references.

`MultiAMC_Config.VariableLibrary` is deployed from `/data_engineering`. Its
`Established Corp` value set must define or inherit:

- `environment_name`
- `bronze_lakehouse_name`
- `silver_lakehouse_name`
- `gold_lakehouse_name`
- `bronze_cms_root`
- `bronze_synthetic_root`
- `cms_metadata_api`
- `synthea_state`
- `synthea_patients_per_market`
- `synthea_force_reload`
- `synthetic_version`
- `gold_model_version`

Activate `Established Corp` in the target workspace before running the
data-engineering notebooks.

1. Deploy and populate the Established Corp Bronze, Silver, and Gold
   lakehouses.
2. Verify the target Gold table schemas match the source.
3. Update the semantic-model `GoldLakehouseQuery` connection to the target
   Gold SQL endpoint.
4. Update ontology bindings to the target Gold workspace and lakehouse IDs.
5. Deploy the `/modeling` definitions.
6. Validate model relationships and DAX measures.
7. Refresh or rebuild the ontology graph.
8. Apply target permissions.
9. Complete the same functional review used for FauxUni, then endorse the
   models.

The generator is located at
`organizer/tools/generate_shared_platform.py`. Update its target
constants before regenerating definitions for another environment.

## Required permissions

Platform owners need:

- Contributor or higher in the modeling workspace
- Read access to the source Gold Lakehouse and SQL endpoint
- Permission to create and update semantic models
- Permission to create and update Fabric IQ ontology items

Participants ordinarily need:

- Contributor in their team workspace
- Build permission on shared semantic models
- Read access to the Gold data required by their selected learning path

The Day 2 executive integration team needs Contributor access to its
integration workspace, Build permission on both shared models, access to
approved team outputs, and read access to the shared ontology. Platform owners
grant these permissions.

## Operational validation

Platform owners run this checklist after the initial deployment, after every
Gold rebuild that changes schema or governed calculations, and after every
shared model or ontology deployment:

- Confirm `scorecard.model_validation` contains no failed checks.
- Confirm semantic models remain in Direct Lake mode.
- Query every foundational measure at total and facility levels.
- Confirm published ratings do not change when demo-scenario filters are used.
- Confirm synthetic-data labels remain visible.
- Confirm the ontology graph refreshes and resolves entity keys.
- Confirm Git reports no unintended workspace changes.

## Regeneration

Run:

```powershell
python .\organizer\tools\generate_shared_platform.py
```

The generator deterministically recreates the semantic-model and ontology
definitions under `/modeling`.
