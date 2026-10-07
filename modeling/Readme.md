# AMC Shared Modeling Platform

This folder is synchronized with the **AMC Modeling** Fabric
workspace. It contains deployable shared modeling items:

- `Multi-AMC Shared Foundation.SemanticModel`
- `Multi-AMC CMS Stars Reference.SemanticModel`
- `MultiAMC_Shared_Ontology.Ontology`

The semantic models use Direct Lake against the schema-enabled
`GoldLakehouse` in the **AMC Data Engineering** workspace. The ontology provides
common business entities and relationships that domain teams can extend.

Participant guidance is maintained in
[`/hackathon_guidance`](../hackathon_guidance/README.md); deployment
instructions are in [`/organizer`](../organizer/README.md).

The checked-in definitions point to the FauxUni Gold SQL endpoint and
lakehouse IDs. When deploying to another tenant, rebind the semantic-model
connection and ontology bindings by running
`python organizer/tools/bind_target_tenant.py` as described in the
[deployment guide](../organizer/deployment-guide.md).