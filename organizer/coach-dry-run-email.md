**Subject:** Coach dry-run: experience the OMOP workshop as a participant

Hi coaches,

Please help us rehearse the Microsoft Fabric OMOP workshop by working through it **as a participant**, not as a facilitator. We want to test the complete experience: finding the instructions, starting with a blank workspace, and building the lab items using the guidance provided.

## Your starting point

You will receive your workshop credentials, an assigned workspace name, and an item-naming prefix separately. Your workspace will start blank. Please use that account and workspace, even if you already have access to the organizer environment.

You do not need to deploy the platform, run setup scripts, or prepare source data. The shared lab data will be provided read-only. You will build your own notebook, semantic model, report, and Data Agent as the lessons guide you.

## Getting started

1. Sign in to [Microsoft Fabric](https://app.fabric.microsoft.com) with your supplied workshop account. A separate browser profile can help avoid accidentally using your usual account.
2. Open **Workspaces** and locate your assigned workspace. Confirm it is blank and that you have permission to create items. Do not create a replacement workspace if yours is missing; let me know.
3. Open **OneLake Catalog** and search for **`amc-omop-learning-hub`**. Open the Fabric App named **OMOP Learning Hub**. Keep it open as your instruction reference, with your assigned workspace in a separate tab.
4. Start with **Introduction**, then complete **Environment Check**. Create your own schema-enabled lakehouse and shortcuts to the approved shared OMOP tables. Confirm source access before starting Lab 1.
5. Continue through the labs as they become available in the course navigation. Introduction and Environment Check are enabled by default; I will release the remaining modules for the dry-run. If the next module is missing, refresh the app and check with me rather than looking for an alternate copy.

If you cannot find or open the learning hub through OneLake Catalog, please report the search you tried and where you got stuck. Discovering the instructions is part of this test.

## Codespace setup: a separate GitHub sign-in

**HDAA26 test-seat update:** seats 91-100 now use the enterprise-managed
organization **HDAA26-AMC-FabricHackOrg** and
[its workshop mirror](https://github.com/HDAA26-AMC-FabricHackOrg/fabric_workshop_codespace).
GitHub identities are reported provisioned from the workshop Entra accounts;
use the instructor-provided enterprise sign-in route. Organization Copilot,
Codespaces and the prebuild are reported enabled; verify your seat's access.
For these seats, this replaces the personal-account/public-repository creation
route below. Do not create another GitHub account or purchase access.
Follow the current learning-hub Environment Check for seat/workspace matching.
Foundry testing is conditional on additional project access: participant
resource-group Reader alone is not sufficient.

The core labs run in Fabric and do not require a Codespace. Please also test the optional Codespace setup so we can identify account or tooling issues before the event.

You need your own approved **GitHub account** with Codespaces available. Being a guest in the workshop's Microsoft Entra tenant does not provide a GitHub account or Codespaces entitlement. The [workshop Codespaces repository](https://github.com/softcraftsman/fabric_workshop_codespace) is public, so you do not need a repository invitation or write access.

1. Sign in to GitHub and open the repository above. Select the **main** branch.
2. Select **Code > Codespaces > New with options**. Use the workshop devcontainer and a **2-core** machine where available. Review who will pay before selecting **Create codespace**. Personal GitHub accounts include limited monthly usage; do not assume the workshop sponsors charges or enable paid usage without approval.
3. Wait for setup to finish and VS Code to open in your browser. From the Command Palette, run **Tasks: Run Task > Codespace: Verify environment**, then **Codespace: Verify required extensions**. Report any failed checks.
4. Open **Fabric Explorer** using the Fabric icon in the Activity Bar. Sign in with your workshop-authorized Microsoft account and select the organizer-designated **workshop tenant**. Confirm that your assigned workspace is visible.
5. Run **Tasks: Run Task > Fabric: Sign in**. At the email/domain prompt, enter the **workshop tenant domain supplied by the organizer**. If you are an external guest, do not enter your usual work email here: that can select your home tenant instead. Complete the device-code sign-in with the account invited to the workshop tenant. Confirm the authenticated shell reports a successful sign-in; reopen any terminals that were already open.
6. If you have approved GitHub Copilot access, confirm that Copilot Chat responds to a simple, non-data prompt. To try the terminal tool, run **Terminal: Create New Terminal (With Profile) > Copilot CLI** and complete any GitHub sign-in requested. Installing these tools does not grant Copilot entitlement; report unavailable features rather than purchasing a subscription.
7. Return to the learning hub for the current course instructions. The Codespace is a tool, not a replacement instruction source. Do not run deployment scripts or change shared items. When finished, stop the Codespace at [github.com/codespaces](https://github.com/codespaces); after saving any needed work, delete it when no longer needed, since stopped Codespaces still consume storage.

GitHub and Fabric use separate sign-ins; the GitHub account does not have to use the same email address as your Fabric account. Employer policy and enterprise-managed account restrictions may still apply. Keep row-level business data, credentials, tokens, and data-bearing errors out of GitHub Copilot and Codespace files or terminals. Use the approved Fabric surface for permitted data exploration.

If GitHub access, quota, network policy, or guest sign-in prevents setup, record the blocker and continue the Fabric-only labs.

## Please stay in participant mode

Start each lab with the blank item described in the instructions. Use the in-product Copilot prompts and the supplied snippets or manual alternatives. Do not copy completed facilitator items, use organizer scripts, or repair shared resources with elevated permissions.

Create and edit items only in your assigned workspace. Treat the shared data and reference items as read-only. If a step requires permissions, prior knowledge, or code that the instructions have not supplied, record that as a blocker rather than silently working around it.

Allow about **15 minutes for Environment Check** and **30–40 minutes per lab**. Please record your actual times; we are testing the pacing as well as the technical steps.

The revised core path uses `cdm.person` and `cdm.visit_occurrence`: notebook
checks -> two-table model -> one-page report -> draft Data Agent. The fictional
FIT reference is optional and is not a matching recovery model for this path.
Verify shortcut access through Spark **and** the SQL/model route under the
participant identity. Keep the approved shared source stable throughout the
rehearsal; shortcuts do not pin versions. At Open Hack kickoff, demonstrate one
verified Gold-backed ontology relationship read-only, using a screen-share if
participant graph access is unavailable. Do not imply the learner agent uses
that graph.

## What to send back

Please reply with:

- Whether you found the learning hub through OneLake Catalog and could use your assigned workspace.
- The last step completed and the time spent on each lab.
- Any blocked or unclear step: lesson title, step number, expected result, and what happened.
- Copilot or feature availability issues, including whether the documented manual path worked.
- Whether Codespace creation, verification tasks, workshop-tenant sign-in, and any approved GitHub Copilot features worked.
- Suggested changes that would help a first-time Fabric user succeed.

Screenshots are useful, but exclude credentials, tokens, and row-level data. Keep detailed data-bearing errors inside the approved Fabric environment.

The goal is not to finish at any cost; it is to identify where a participant needs clearer guidance or better preparation. Please flag friction even if you know how to solve it.

Thanks for helping us make this a smooth first Fabric experience!
