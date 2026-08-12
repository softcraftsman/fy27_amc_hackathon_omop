# Multi-AMC Shared Modeling Platform

This folder is synchronized with the **Multi-AMC Hack Modeling** Fabric
workspace. It contains deployable shared modeling items:

- `Multi-AMC Shared Foundation.SemanticModel`
- `Multi-AMC CMS Stars Reference.SemanticModel`
- `Multi-AMC Shared Ontology.Ontology`

The semantic models use Direct Lake against the schema-enabled
`GoldLakehouse` in the **Multi-AMC Hack** workspace. The ontology provides
common business entities and relationships that domain teams can extend.

Participant guidance and deployment instructions are maintained separately in
[`/hackathon_guidance`](../hackathon_guidance/README.md).

The checked-in definitions point to the FauxUni Gold SQL endpoint and
lakehouse IDs. When deploying to another tenant, rebind the semantic-model
connection and ontology bindings as described in the deployment guide.