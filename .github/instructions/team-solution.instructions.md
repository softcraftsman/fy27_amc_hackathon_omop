---
applyTo: "team_solution/**"
---

# Multi-AMC team development boundaries

- Create and modify only team-owned artifacts under `team_solution`.
- Treat `data_engineering` and `modeling` as governed reference assets.
- Never create, update, or delete an item until the assigned team workspace is
  named and confirmed.
- Start Fabric MCP and Fabric CLI interactions with read-only discovery.
- Preserve shared grains, keys, measure definitions, provenance, and CMS labels.
- Do not place credentials, tokens, connection strings, PHI, or sensitive
  customer data in source, prompts, notebook output, or logs.
- Label Synthea and supplemental events as synthetic.
- Label calculated star results as demonstrations, not official CMS ratings or
  forecasts.
- Run and validate Fabric-specific behavior in Fabric; local Spark is only a
  development compatibility check.
- Before handoff, document assumptions, limitations, provenance, and
  integration instructions.
