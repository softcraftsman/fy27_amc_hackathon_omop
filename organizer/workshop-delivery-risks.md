# Workshop Delivery Risks and Readiness Checklist

Planned approach:

1. Deploy and run the content in a new tenant.
2. Build a GitHub Codespace from `softcraftsman/fabric_workshop_codespace`.
3. Participants build their solutions in Fabric using Copilot CLI and Copilot in Fabric.

## Tenant and identity

- **Fabric capacity:** Provision a Fabric capacity (F-SKU or trial) sized for all participants running concurrently. Trials are per user and limited.
- **Admin settings:** Enable Fabric for the tenant and the Copilot tenant switch. Copilot in Fabric requires a paid F2+ capacity (not a trial). Enable the Azure OpenAI cross-geo processing setting if the region is not supported.
- **Participant accounts:** Pre-create users, handle MFA and guest/B2B access, assign workspace roles (Contributor or Member), and use a security group.
- **Workspaces:** Decide between per-participant and shared workspaces. Shared workspaces risk name collisions and capacity contention.

## Codespaces

- **Account type:** Participants need GitHub accounts. Codespaces billing and quota fall on the repo owner/org or each user's free tier. Enterprise-managed accounts may block Codespaces.
- **Startup time:** Use prebuilds so 20+ simultaneous launches are not slow.
- **Authentication:** Fabric sign-in typically uses device code (`az login --use-device-code`). Conditional Access in the new tenant may block device code flow or unmanaged devices. Test early.
- **Dependencies:** Pin versions of the Fabric CLI and Python packages (`requirements.txt`) for reproducibility.
- **Secrets:** Do not commit credentials or tenant IDs. Use Codespaces secrets or participant input.

## Copilot CLI

- **Licenses:** Each participant needs a Copilot seat; confirm org/enterprise policy allows the CLI and required models.
- **Rate limits:** Many concurrent users can hit premium-request throttling.
- **Non-determinism:** Generated solutions vary. Provide a reference solution and checkpoints for recovery.
- **Data privacy:** Use synthetic data if real data is regulated.

## Copilot in Fabric

- **Availability:** Support varies by region, capacity SKU, and workload (notebooks, Data Factory, Power BI, warehouse). Verify GA versus preview; the UI changes often.
- **Prerequisites:** Data must already be in lakehouses or semantic models, and semantic models need clean metadata for good Copilot results.

## Logistics

- **Cleanup:** Plan capacity pause/delete and workspace teardown to avoid ongoing cost.
- **Dry run:** Rehearse end-to-end in the new tenant with a test account several days ahead.
- **Fallbacks:** Keep a pre-built workspace or solution ready in case of tenant or licensing issues.

## Pre-workshop checklist

- [ ] Tenant created; Fabric and Copilot admin settings enabled
- [ ] Capacity provisioned (F2+) and sized for participants
- [ ] Participant accounts, security group, and workspace roles set
- [ ] Conditional Access verified for device code sign-in
- [ ] Codespace prebuild configured; dependencies pinned
- [ ] Copilot seats and CLI/model policies confirmed
- [ ] Synthetic data loaded; reference solution and checkpoints ready
- [ ] Full dry run completed
- [ ] Teardown plan documented
