# AMC Shared Modeling Platform

These modeling items share `/fabric_workspace` with the lakehouses, notebooks,
and Variable Library. Synchronize that single directory into the same shared
Fabric workspace:

- `AMC Shared Foundation.SemanticModel`
- `AMC CMS Stars Reference.SemanticModel`
- `AMC_Shared_Ontology.Ontology`

The semantic models use Direct Lake against the schema-enabled
`GoldLakehouse` in that **same workspace** after target rebinding. The ontology provides
common business entities and relationships that domain teams can extend.

Participant guidance is maintained in
[`/hackathon_guidance`](../hackathon_guidance/README.md); deployment
instructions are in [`/organizer`](../organizer/README.md).

The checked-in definitions point to the FauxUni Gold SQL endpoint and
lakehouse IDs; folder consolidation does not change those bindings. When
deploying to another environment, rebind the semantic-model
connection and ontology bindings by running
`python organizer/tools/bind_target_tenant.py` as described in the
[deployment guide](../organizer/deployment-guide.md).

The generator replaces only its three managed item directories, not the
workspace root or neighboring lakehouse/notebook/configuration items. Preserve
each `.platform` logical ID when relocating or regenerating items. Git moves
definitions, not data, credentials, or query-readiness guarantees; validate
Gold SQL visibility and consumers before use. If ontology Git synchronization
is unavailable in the target tenant, use its separately reviewed REST deployment.