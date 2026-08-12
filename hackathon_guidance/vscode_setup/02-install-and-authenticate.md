# Install and Authenticate

## Slide: Install the Desktop Tools

### Windows

1. Install Visual Studio Code from `code.visualstudio.com`.
2. Allow the installer to add `code` to `PATH`.
3. Install Git for Windows only if the team will use Git.
4. Install Python from `python.org` or the managed enterprise software catalog
   when the team will author Python locally.

### macOS

1. Install Visual Studio Code in `/Applications`.
2. In VS Code, run **Shell Command: Install 'code' command in PATH**.
3. Install Apple Command Line Tools or Git only when the team will use Git.
4. Install Python through the approved organizational package source.

Restart the terminal after changing `PATH`.

> Speaker note: Managed devices may require Software Center, Company Portal, or
> administrator approval. Publish those organizational instructions before the
> event.

## Slide: Install the Core Extensions

| Extension | Marketplace ID | Use |
|---|---|---|
| GitHub Copilot | `GitHub.copilot` | Inline suggestions and Copilot capabilities |
| GitHub Copilot Chat | `GitHub.copilot-chat` | Chat, edit, and agent modes |
| Microsoft Fabric | `fabric.vscode-fabric` | Browse workspaces and manage supported Fabric items |
| Fabric MCP Server | `fabric.vscode-fabric-mcp-server` | Fabric tools for Copilot agent mode |
| Python | `ms-python.python` | Python language support |
| Jupyter | `ms-toolsai.jupyter` | Notebook authoring and local execution |
| TMDL | `analysis-services.TMDL` | Semantic-model definition highlighting and validation |

### Optional extensions

| Extension | Marketplace ID | Install when |
|---|---|---|
| Power BI Modeling MCP Server | `analysis-services.powerbi-modeling-mcp` | The team will modify semantic models through an AI agent |
| SQL Server | `ms-mssql.mssql` | The team will query Fabric SQL endpoints or SQL databases |
| GitHub Pull Requests | `GitHub.vscode-pull-request-github` | The team will collaborate through a team-owned repository |

Use Microsoft- or GitHub-published extensions for the core workflow. Community
extensions should receive an organizational security review before use.

> Speaker note: The Fabric extension and Fabric MCP Server are different.
> Install both: one provides workspace/item navigation, and the other provides
> agent tools.

## Slide: Install Extensions from the Terminal

Run these commands in PowerShell, Windows Terminal, or the macOS terminal:

```text
code --install-extension GitHub.copilot
code --install-extension GitHub.copilot-chat
code --install-extension fabric.vscode-fabric
code --install-extension fabric.vscode-fabric-mcp-server
code --install-extension ms-python.python
code --install-extension ms-toolsai.jupyter
code --install-extension analysis-services.TMDL
```

Optional modeling and SQL extensions:

```text
code --install-extension analysis-services.powerbi-modeling-mcp
code --install-extension ms-mssql.mssql
```

Restart VS Code after installation, then open **Extensions** and confirm that
each required extension is enabled.

> Speaker note: Terminal installation makes the Windows and macOS instructions
> nearly identical and avoids ambiguity between similarly named extensions.

## Slide: Sign In to Two Separate Services

![GitHub and Microsoft Fabric authentication paths](images/auth-and-permissions.png)
*[Interactive version](images/auth-and-permissions.html)*

### GitHub identity

1. Open the Copilot icon.
2. Select **Sign in to GitHub**.
3. Complete browser authorization.
4. Confirm Copilot Chat opens and your organization policy permits the desired
   features.

### Microsoft identity

1. Open the Command Palette with `Ctrl+Shift+P` on Windows or
   `Cmd+Shift+P` on macOS.
2. Run **Fabric: Sign in**.
3. Complete Microsoft Entra authentication and MFA.
4. Allow VS Code to use Windows Credential Manager or macOS Keychain.
5. Use **Switch tenant** if the expected Fabric workspaces do not appear.

GitHub authentication does not grant Fabric access, and Fabric authentication
does not grant GitHub Copilot access.

> Speaker note: Many setup failures are tenant or identity mismatches, not
> extension failures.

## Slide: Verify Access Before You Build

Complete this check in both VS Code and the Fabric portal:

1. Open **Fabric Explorer** in VS Code.
2. Locate your assigned team workspace.
3. Confirm that you can create an item in the team workspace.
4. Locate the shared semantic models in Fabric and confirm Build permission.
5. Confirm that shared reports or model exploration return data.
6. Confirm read access to the shared ontology and approved Gold resources.
7. Confirm that you cannot unintentionally edit the governed shared
   workspaces.

Expected access pattern:

| Resource | Expected access |
|---|---|
| Team workspace | Contributor |
| Shared semantic models | Read + Build |
| Shared ontology | Read |
| Approved Gold data | Read |
| Governed platform definitions | Read-only participant use |

> Speaker note: Resolve permissions before teams begin. Copilot and MCP cannot
> overcome Fabric RBAC and should never be used to work around it.
