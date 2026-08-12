# Build Fabric Items from VS Code

## Slide: Create Your First Team-Owned Item

Use the Microsoft Fabric extension:

1. In **Fabric Explorer**, select the assigned team workspace.
2. Select **+** next to the workspace.
3. Choose a supported item type, such as Notebook, Lakehouse, or Data Pipeline.
4. Use a team prefix and descriptive item name.
5. Select **Open in Explorer** when a source definition is available.
6. Inspect the generated files before editing.
7. Publish or save changes, then open the item in Fabric to validate behavior.

Creating Fabric items inside workspace folders from VS Code may not be
supported; organize the item in the Fabric portal when needed.

> Speaker note: Demonstrate with a small notebook or lakehouse. Do not begin
> with a complex semantic model or agent.

## Slide: Use Copilot as a Controlled Build Partner

Use a staged prompt sequence instead of one broad request:

1. **Understand** -- “Explain this Fabric notebook definition and identify its
   inputs, outputs, and runtime assumptions.”
2. **Plan** -- “Propose the smallest change that adds a facility-level quality
   summary without modifying shared resources.”
3. **Implement** -- “Make the approved change only in this team-owned item.”
4. **Review** -- “Review the diff for incorrect grains, destructive actions,
   secrets, or unsupported Fabric properties.”
5. **Validate** -- “Give me a validation checklist and commands, but do not
   claim success until results are observed.”

Always include:

- Target team workspace.
- Item name and type.
- Data provenance.
- Required grain and keys.
- Explicit non-goals and protected resources.

> Speaker note: Copilot quality depends on context and boundaries. A precise
> prompt is also a lightweight design review.

## Slide: Add Fabric MCP Tools to Agent Mode

The Fabric MCP Server extension automatically registers its local MCP server.

1. Open GitHub Copilot Chat.
2. Select **Agent** mode.
3. Open the tools list and select refresh.
4. Confirm Fabric MCP tools are available.
5. Begin with a read-only prompt:

```text
List the Fabric workspaces I can access and identify my assigned team
workspace. Do not create, update, or delete anything.
```

Then inspect item schemas:

```text
Show the supported definition structure for a Fabric Notebook and explain
which files are safe to edit locally.
```

Only after confirming the target:

```text
Create a notebook named Team_Readmission_Profile in the Multi-AMC
Readmissions workspace. Do not modify any shared workspace.
```

MCP tools act with the signed-in user’s Fabric permissions. Review every
proposed mutation and keep least-privilege access.

> Speaker note: The first MCP demonstration should be read-only. Show the tools
> list and the target workspace before any create operation.

## Slide: Choose the Right Authoring Surface

| Build activity | Best starting surface |
|---|---|
| Python or Spark notebook source | VS Code + Python/Jupyter |
| Fabric item definition or REST automation | VS Code + Fabric extension + Fabric MCP |
| Semantic model TMDL | VS Code + TMDL; optionally Power BI Modeling MCP |
| Thin report over shared semantic model | Fabric or Power BI report authoring experience |
| Fabric IQ ontology configuration | Fabric portal, with source definitions reviewed in VS Code |
| Data Agent or Activator configuration | Fabric portal |
| Runtime execution and monitoring | Fabric portal |

Use VS Code when the work is naturally file- or code-oriented. Use Fabric when
the work is visual, runtime-oriented, or requires a native configuration
experience.

> Speaker note: “Can VS Code do it?” is not the same as “Is VS Code the best
> learning surface for it?”

## Slide: Semantic Model Development Path

For an advanced team-owned Direct Lake model:

1. Create the semantic model in the team workspace.
2. Connect only to approved Gold tables or team-owned derived tables.
3. Preserve the shared dimensions, keys, grains, and provenance.
4. Open the model definition in VS Code.
5. Use the TMDL extension for syntax, formatting, and diagnostics.
6. Optionally connect the Power BI Modeling MCP Server.
7. Add domain-specific measures and descriptions.
8. Validate relationships and DAX before publishing.
9. Reconcile totals to the shared foundation model.

Do not copy or modify the governed shared model merely to rename fields or
change foundational definitions. Create a team-owned extension or model.

> Speaker note: The advanced path is for teams intentionally learning semantic
> modeling. Starter teams should build thin reports or agents over the shared
> model.
