# Local VS Code Development for Microsoft Fabric

## Slide: Build Fabric from a Local AI-Assisted Workspace

Prepare Visual Studio Code on Windows or macOS to use GitHub Copilot, Fabric
workspace tools, and Fabric MCP while building only in your assigned team
workspace.

> Speaker note: This setup is a development cockpit, not a replacement for the
> Fabric portal. Participants consume the governed shared platform and create
> their own Fabric items in separate team workspaces.

## Slide: What This Environment Enables

The local environment combines four responsibilities:

| Component | Responsibility |
|---|---|
| Visual Studio Code | Local editor, terminal, source files, and item definitions |
| GitHub Copilot | Planning, explanation, code generation, review, and agent mode |
| Microsoft Fabric extension | Browse workspaces and create, open, or edit supported Fabric items |
| Fabric MCP Server | Give Copilot tools for Fabric APIs, item schemas, OneLake operations, and workspace actions |

The Fabric portal remains the preferred place to inspect item behavior,
configure visual experiences, run workloads, and validate published results.

> Speaker note: The important idea is separation of concerns. VS Code improves
> authoring; Fabric remains the runtime and governance boundary.

## Slide: Know Where You Can Read and Write

![Local development and Fabric workspace boundaries](images/local-development-flow.png)
*[Interactive version](images/local-development-flow.html)*

Participants receive:

- Contributor access to their own team workspace.
- Build permission on the shared semantic models.
- Read access to approved Gold data and the shared ontology.
- No responsibility to modify the two governed platform workspaces.

Git is optional for team-owned source. A team repository does not connect to or
control the shared data-engineering and modeling workspaces.

> Speaker note: Ask participants to say their team workspace name aloud before
> they create anything. The shared workspaces are reference resources.

## Slide: Prerequisites Before the Session

### Accounts and access

- GitHub account with GitHub Copilot access.
- Microsoft Entra account with access to Fabric.
- Contributor access to the assigned team workspace.
- Build permission on shared semantic models.
- Read access to any shared Gold tables required by the selected learning path.

### Local workstation

- Current Visual Studio Code release.
- Current browser for GitHub and Microsoft sign-in.
- Git only if the team plans to version its own code.
- Python 3.11 or later for local Python work.
- Node.js 20 LTS or later only when using the npm installation of Fabric MCP.

The recommended Fabric MCP VS Code extension does not require Node.js.

> Speaker note: Do not spend hackathon time installing every possible runtime.
> Install only what the team’s chosen Fabric item requires.
