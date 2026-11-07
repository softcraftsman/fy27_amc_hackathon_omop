# Organizer Material

Content for workshop organizers and platform administrators. Not intended for
participants.

| Item | Purpose |
|---|---|
| [`deployment-guide.md`](deployment-guide.md) | Deploying and operating the platform in a tenant |
| [`facilitator-agenda.md`](facilitator-agenda.md) | Single-day, 8-hour agenda and pre-day checklist |
| [`coach-dry-run-email.md`](coach-dry-run-email.md) | Email invitation for coaches to rehearse the participant experience |
| [`HDAA26_Fabric_Workshop.pptx`](HDAA26_Fabric_Workshop.pptx) | Current workshop deck: AI-support rationale, source-to-answer architecture, and notebook/table/chart/Data Agent lab demonstrations |
| [`HDAA26_Open_Hack.pptx`](HDAA26_Open_Hack.pptx) | Current Open Hack deck: useful analysis, conversational answers, optional ontology exploration, and team demonstrations |
| [`participant-workspaces.md`](participant-workspaces.md) | Provision blank participant workspaces and participant Admin access from a local JSON roster |
| [`imaging-sample.md`](imaging-sample.md) | Stage synthetic DICOM in OneLake and synchronize explicitly nonclinical teaching associations |
| [`solutions-delivery.md`](solutions-delivery.md) | Plan for staged release of lab solutions |
| [`workshop-delivery-risks.md`](workshop-delivery-risks.md) | Delivery risks and pre-workshop checklist |
| [`omop-guidance-app-publishing.md`](omop-guidance-app-publishing.md) | Build/review the learning hub and prepare its native Fabric Apps/Rayfin implementation, SSO, release controls, and deployment |
| [`reports/platform-audit.md`](reports/platform-audit.md) | Audit and remediation report |
| [`reports/live-run-report.md`](reports/live-run-report.md) | Live-run report |
| [`reports/omop-workshop-requirements.md`](reports/omop-workshop-requirements.md) | OMOP feature requirements, all six track assessments, and acceptance gates |
| [`reports/omop-implementation-tracker.md`](reports/omop-implementation-tracker.md) | Prioritized OMOP tasks, dependencies, Fleet work boundaries, and completion tracking |
| [`reports/omop-mapping-contract.md`](reports/omop-mapping-contract.md) | Implemented CDM/source mappings, keys, evidence, publication, and reset contracts |
| [`omop-deployment-guide.md`](omop-deployment-guide.md) | OMOP configuration, build, exploration, and reset guide |
| [`reports/omop-deployment-plan.md`](reports/omop-deployment-plan.md) | Review-first single-workspace fresh deployment; no deployment performed |
| `tools/` | Platform generators, tenant rebind script (`bind_target_tenant.py`), verifier, learning-hub packaging, deck and diagram builders |
| `shared/` | Shared deck theme |
| `*.pptx`, `*.excalidraw` | Presenter deck and workspace architecture diagram |

Participant guidance is in [`/hackathon_guidance`](../hackathon_guidance/README.md).

Build the two current decks with `npm run build:decks` from the repository root.
Both use `tools\build_hdaa26_deck.js`, the established Microsoft styling, and
official Fabric icons. Demo steps and operational guidance are in speaker notes.
The older `Multi-AMC_*.pptx` decks are retained as historical references, not the
current participant lab sequence.
