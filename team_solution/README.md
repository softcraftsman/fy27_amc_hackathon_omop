# Team Solution Workspace

Build team-owned hackathon artifacts here. The governed `data_engineering` and
`modeling` folders are reference assets and are not team work areas.

## Start here

1. Confirm your assigned Fabric workspace and Contributor access.
2. In VS Code, run **Fabric: Sign in** and select the correct tenant.
3. Run the **Fabric CLI: Sign in** task only when CLI automation is needed.
4. Use Fabric Explorer or Fabric CLI read-only discovery to confirm the team
   workspace and shared resources.
5. Select a starting path:
   - **Starter:** build a thin report or agent over the shared semantic model.
   - **Advanced:** build a team-owned Direct Lake semantic model and domain
     artifacts over approved Gold data.
6. Keep source and documentation in the matching folder below.

## Folders

| Folder | Team-owned work |
|---|---|
| [`notebooks`](notebooks/README.md) | Python, Spark, exploration, transformation, and validation notebooks |
| [`ml`](ml/README.md) | Features, experiments, models, evaluation, and explainability |
| [`semantic_models`](semantic_models/README.md) | TMDL and semantic-model source definitions |
| [`ontology`](ontology/README.md) | Ontology design notes and exported team-owned item definitions |
| [`reports`](reports/README.md) | Report requirements, PBIP/PBIR source, measures, and screenshots |
| [`handoff`](handoff/README.md) | Reviewed findings, provenance, limitations, and Day 2 integration contract |

## Authoring boundary

Codespaces is the primary environment for code, Git, notebooks, ML, TMDL, item
definitions, Fabric CLI, and Fabric MCP. Fabric remains the authoritative
runtime and the preferred visual editor for reports and ontology graphs.

Power BI Desktop does not run in the Linux Codespace. Use the Fabric browser
report editor for thin reports, or Power BI Desktop on Windows when a Desktop
feature is specifically required.

## Definition of done

- One report or user experience
- One reusable semantic or analytical artifact
- One reviewed set of findings
- One machine-consumable capability
- Documented assumptions, limitations, provenance, and integration instructions
- Reconciliation to the shared model or approved Gold source
