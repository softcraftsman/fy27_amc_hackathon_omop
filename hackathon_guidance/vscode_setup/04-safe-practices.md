# Safe and Repeatable Development

## Slide: Protect Data, Credentials, and Shared Assets

### Never provide Copilot or source control

- Passwords, tokens, connection strings, or private keys.
- Patient identifiers or real protected health information.
- Confidential data copied from an unauthorized environment.
- Credentials stored in prompts, notebooks, or configuration files.

### Always preserve

- Synthetic versus authoritative data labels.
- CMS rating and demo-score terminology.
- Shared dimensional grains and keys.
- Least-privilege Fabric permissions.
- A review step before MCP create, update, or delete actions.

Fabric MCP and Power BI Modeling MCP can perform operations allowed by the
signed-in identity. Autonomous or overly broad instructions can cause
destructive changes.

> Speaker note: The hackathon uses synthetic patient-level data. The workflow
> still models the controls expected in an AMC environment governed by HIPAA,
> research policy, and institutional security requirements.

## Slide: Troubleshoot by Layer

| Symptom | Likely layer | First check |
|---|---|---|
| Copilot is unavailable | GitHub | Copilot entitlement and organization policy |
| Team workspace is missing | Fabric identity | Tenant selection and Entra account |
| Workspace is visible but creation fails | Fabric RBAC | Contributor role on team workspace |
| Shared model cannot be reused | Semantic-model permission | Build permission |
| Model opens but data is unavailable | Data permission | Underlying approved data access |
| Fabric tools do not appear in Agent mode | MCP registration | Fabric MCP extension enabled; refresh tools |
| Python notebook cannot run locally | Local runtime | Python interpreter and Jupyter kernel |
| TMDL shows errors | Model definition | Syntax, references, and extension diagnostics |
| Sign-in repeats on macOS | Credential storage | Keychain access |
| Sign-in repeats on Windows | Credential storage | Windows Credential Manager access |

Test one layer at a time. Reinstalling every extension rarely resolves a
tenant, RBAC, or entitlement problem.

> Speaker note: Capture screenshots of the exact error, active tenant, target
> workspace, and extension version before escalating.

## Slide: Ready-to-Build Checklist

- [ ] VS Code is current and the `code` command works.
- [ ] GitHub Copilot and Copilot Chat are installed and authenticated.
- [ ] Microsoft Fabric and Fabric MCP Server extensions are installed.
- [ ] Python, Jupyter, TMDL, and optional extensions match the team’s build.
- [ ] The correct Fabric tenant is active.
- [ ] The team workspace is visible and writable.
- [ ] Shared semantic models are visible with Build permission.
- [ ] Shared ontology and approved Gold data are readable.
- [ ] Agent mode shows Fabric MCP tools.
- [ ] The first MCP request is read-only.
- [ ] Every created item uses the team workspace and a descriptive name.
- [ ] Results are validated in Fabric before the demo.

Decision rule:

> Build code and definitions in VS Code. Validate behavior and communicate
> results in Fabric. Never modify the governed shared platform.

> Speaker note: End by having every participant locate their team workspace and
> run the read-only MCP workspace-list prompt.
