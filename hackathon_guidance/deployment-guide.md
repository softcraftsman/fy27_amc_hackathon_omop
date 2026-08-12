# Deployment and Operations

## Current workspaces

| Workspace | Git directory | Purpose |
|---|---|---|
| Multi-AMC Hack | `/data_engineering` | Medallion lakehouses and notebooks |
| Multi-AMC Hack Modeling | `/modeling` | Shared semantic models and ontology |

The participant guidance in `/hackathon_guidance` is repository documentation
and is not synchronized as a Fabric workspace.

## FauxUni deployment

1. Run the data-engineering notebooks in order and verify Gold validation.
2. Synchronize **Multi-AMC Hack Modeling** from `/modeling`.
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

1. Deploy and populate the Established Corp Bronze, Silver, and Gold
   lakehouses.
2. Verify the target Gold table schemas match the source.
3. Update the semantic-model `GoldLakehouseQuery` connection to the target
   Gold SQL endpoint.
4. Update ontology bindings to the target Gold workspace and lakehouse IDs.
5. Deploy the `/modeling` definitions.
6. Validate model relationships and DAX measures.
7. Refresh or rebuild the ontology graph.
8. Apply target permissions and endorsement.

The generator is located at
`hackathon_guidance/tools/generate_shared_platform.py`. Update its target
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

## Operational validation

After a data rebuild or model deployment:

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
python .\hackathon_guidance\tools\generate_shared_platform.py
```

The generator deterministically recreates the semantic-model and ontology
definitions under `/modeling`.
