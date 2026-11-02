# Participant workspaces

`tools\provision_participant_workspaces.py` reads a JSON participant list and
creates one blank Fabric workspace per person, assigned to an explicit capacity.
Each participant receives the **Admin** workspace role. The creating organizer
retains their own access; no existing access is removed. No lab items are created.

The initial five-person roster is stored locally in the Git-ignored
`.workspace\participants.first-group.json`. Keep rosters and result files out of Git.
For another group, use this structure:

```json
[
  {
    "displayName": "Participant One",
    "email": "participant@example.org"
  }
]
```

Default workspace names are `AMC-OMOP - <displayName>`. Override the common prefix
with `--prefix`, or supply `workspaceName` on individual rows. An optional
`objectId` is the user's **object ID in the workshop tenant**, not their home
tenant. Supplying it skips email lookup and does not require Microsoft Graph.

## Prerequisites

- Python 3 and Azure CLI; no additional Python packages.
- Sign in using `az login --tenant <tenant-id>`.
- The operator needs permission to create workspaces, assign Admin access, and
  use the target capacity (capacity Contributor/Admin). Fabric delegated API
  access requires `Workspace.ReadWrite.All` and capacity read access.
- Email lookup uses Microsoft Graph user reads (for example `User.ReadBasic.All`,
  subject to tenant consent policy). External users must already exist as guests
  in the workshop tenant. The script does not invite users, create accounts, or
  grant Graph permissions. Missing/ambiguous email matches stop the entire
  preflight before writes; provide a verified resource-tenant `objectId`.

## Run from the repository root

Replace the tenant and capacity placeholders with approved UUIDs.

```powershell
$script = ".\organizer\tools\provision_participant_workspaces.py"
$roster = ".\.workspace\participants.first-group.json"
$tenant = "<tenant-id>"
$capacity = "<capacity-id>"

# Local input validation only; no sign-in or network required.
python $script --participants $roster --tenant-id $tenant --capacity-id $capacity

# Read-only: resolve all identities, capacity, workspace collisions and roles.
python $script --participants $roster --tenant-id $tenant --capacity-id $capacity --check --output .\.workspace\participant-workspace-plan.json

# After reviewing the local plan, create workspaces and verify Admin assignments.
python $script --participants $roster --tenant-id $tenant --capacity-id $capacity --apply --output .\.workspace\participant-workspace-results.json
```

Default console output contains counts and technical status, not participant
identities. The local plan/results contain the workspace mapping; results include
workspace URLs for sending assignments to participants.

## Reruns and boundaries

All participants are preflighted before any writes. Matching workspaces are
reused only when their management description identifies this script, tenant,
and exact participant object ID. Unrelated or duplicate workspace names fail
closed. Existing managed workspaces on a different capacity also stop the run;
the script never moves them or deletes anything.

Rerunning skips existing Admin assignments and promotes a lower direct role to
Admin where needed. A partial failure can leave a created workspace without its
participant role; rerun after resolving the error. Writes are not automatically
retried, and the script stops at the first failure. Do not run overlapping
provisioning batches concurrently. Reused workspaces are not cleared: any items
participants have built remain intact.

Workspace Admin access does **not** grant access to the shared lab lakehouse or
learning hub, make either discoverable through OneLake Catalog, or enable
Copilot/licensing/tenant features. Prepare those separately and test the
participant journey before the dry-run.
