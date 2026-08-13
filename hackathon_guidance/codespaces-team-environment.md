# GitHub Codespaces Team Environment

The repository includes a development container for team-owned Fabric work.
It standardizes tools without replacing Fabric as the execution, governance,
and visual-authoring platform.

## What is included

| Capability | Codespaces support |
|---|---|
| Git and GitHub Copilot | Source control, chat, review, and agent workflows |
| Fabric extension | Workspace discovery and supported Fabric item definitions |
| Fabric MCP Server | Fabric API specifications, item schemas, and implementation guidance |
| Fabric CLI (`fab`) | Workspace discovery, item automation, and workload execution |
| Python and Jupyter | Local notebooks and small analytical tests |
| PySpark and Delta Lake | Local compatibility checks |
| MLflow and scikit-learn | ML development and experiment preparation |
| TMDL extension | Semantic-model source authoring and diagnostics |
| SQL extension | SQL endpoint exploration when access is granted |

## What still uses Fabric or Windows

- Fabric is the authoritative notebook, Spark, Data Science, and item runtime.
- Report visual design uses the Fabric browser editor or Power BI Desktop.
- Power BI Desktop requires Windows and is not installed in Codespaces.
- Fabric IQ ontology graph design and binding use the Fabric portal.
- Fabric capacity, identity, workspace permissions, and data access are not
  emulated locally.

## Create the Codespace

1. Give the team a repository created from the approved starter branch or
   template.
2. Open the repository on GitHub.
3. Select **Code > Codespaces > Create codespace**.
4. Use at least the recommended 4-core, 16-GB machine.
5. Wait for `postCreateCommand` to install and verify the environment.
6. Open [`team_solution/README.md`](../team_solution/README.md).

Each team should work in its own repository or protected branch. Do not connect
team source control to the governed `Multi-AMC Hack` or
`Multi-AMC Hack Modeling` workspaces.

## Prepare for the event

The Python, Spark, ML, and extension setup is intentionally substantial. Enable
a Codespaces prebuild for the participant branch or template before the event
so teams do not all install the environment at the same time. Rebuild the
prebuild after changing `.devcontainer` or its requirements.

Set an inactivity timeout and retention policy appropriate for the event, and
remind participants that only committed and pushed work survives Codespace
deletion.

## Authenticate

Three identities are deliberately separate:

1. GitHub authenticates the Codespace and Copilot.
2. Microsoft Entra authenticates the Fabric extension.
3. Fabric CLI uses an interactive Entra sign-in when CLI access is needed.

Run **Fabric: Sign in** from the command palette, select the correct tenant,
and confirm the assigned team workspace in Fabric Explorer. For CLI
automation, run the **Fabric CLI: Sign in** task. The interactive command
provides a browser-based sign-in flow; if the browser does not open
automatically, open the URL displayed in the terminal.

Do not place access tokens, client secrets, connection strings, or downloaded
credentials in the repository. Interactive delegated-user authentication is
the default for participants.

## First safe test

Use Fabric Explorer and then run the
**Fabric CLI: List accessible workspaces** task. Confirm that both resolve the
same assigned team workspace before creating anything.

In Copilot Agent mode, refresh the Fabric MCP tools and ask:

```text
Show the supported definition structure for a Fabric Notebook. Explain which
files are safe to edit and do not create or update an item.
```

Fabric MCP provides schemas and implementation guidance. Use Fabric Explorer
or Fabric CLI—not MCP schema guidance—as the source of truth for live
workspace discovery.

## Team workflow

1. Develop source under `team_solution`.
2. Use local notebooks and ML only with small synthetic or approved samples.
3. Create team-owned Fabric items in the assigned workspace.
4. Open or export supported item definitions into the matching source folder.
5. Execute and validate platform behavior in Fabric.
6. Commit reviewed source and complete the Day 2 handoff.

Destroying a Codespace deletes uncommitted work. Commit and push team source
before stopping or deleting the environment.

## Organizer validation

Before distributing the starter:

- Create a clean test Codespace.
- Confirm every recommended extension installs.
- Run the **Environment: Verify** task.
- Authenticate as a participant-equivalent user.
- Confirm shared resources are readable but not writable.
- Confirm a small Notebook can be created only in the team workspace.
- Confirm TMDL opens without diagnostics for a valid team model definition.
- Confirm a thin report and ontology can be completed through Fabric.
- Delete the test item and record any tenant-specific instructions.
