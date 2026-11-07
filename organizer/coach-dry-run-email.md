**Subject:** Coach dry-run: experience the OMOP workshop as a participant

Hi coaches,

Please help us rehearse the Microsoft Fabric OMOP workshop by working through it **as a participant**, not as a facilitator. We want to test the complete experience: finding the instructions, starting with a blank workspace, and building the lab items using the guidance provided.

## Your starting point

You will receive your workshop credentials and assigned workspace separately. Use **`fw-amc-fabric-lab-participant-<seat>`**, matching your workshop account's seat number, even if you already have access to the organizer environment. Confirm that the account has Fabric Free without Pro, PPU, or an active trial; do not activate a trial for the rehearsal.

You do not need to deploy the platform, run setup scripts, or prepare source data. The shared lab data will be provided read-only. You will build your own schema-enabled lakehouse, use one notebook for exploration, analytical tables and charts, and create a Data Agent that reads those tables directly. Use your notebook's checked results to evaluate the agent's answers.

## Getting started

1. Sign in to [Microsoft Fabric](https://app.fabric.microsoft.com) with your supplied workshop account. A separate browser profile can help avoid accidentally using your usual account.
2. Open **Workspaces** and select your assigned participant workspace. Confirm the seat number and that you can create Fabric lakehouse/notebook items. If missing or unavailable, report it so access and capacity can be checked; do not use My workspace or create a replacement.
3. Open **OneLake Catalog** and search for **`amc-omop-learning-hub`**. Open the Fabric App named **OMOP Learning Hub**. Keep it open as your instruction reference, with your assigned workspace in a separate tab.
4. Start with **Introduction**, then complete **Environment Check**. Create your own schema-enabled lakehouse and shortcuts to the approved shared OMOP tables. Confirm source access before starting Lab 1.
5. Continue through the labs as they become available in the course navigation. Introduction and Environment Check are enabled by default; I will release the remaining modules for the dry-run. If the next module is missing, refresh the app and check with me rather than looking for an alternate copy.

If you cannot find or open the learning hub through OneLake Catalog, please report the search you tried and where you got stuck. Discovering the instructions is part of this test.

Use Fabric's browser tools throughout the rehearsal. Keep row-level business
data, credentials, tokens, and data-bearing errors inside approved Fabric
surfaces. Foundry testing is optional and conditional on additional project
access; participant resource-group Reader alone is not sufficient.

## Please stay in participant mode

Start each lab with the blank item described in the instructions. Use the in-product Copilot prompts and the supplied snippets or manual alternatives. Do not copy completed facilitator items, use organizer scripts, or repair shared resources with elevated permissions.

Create and edit items only in your assigned workspace. Treat the shared data and reference items as read-only. If a step requires permissions, prior knowledge, or code that the instructions have not supplied, record that as a blocker rather than silently working around it.

Allow about **15 minutes for Environment Check** and **30–40 minutes per lab**. Please record your actual times; we are testing the pacing as well as the technical steps.

The revised core path uses `cdm.person` and `cdm.visit_occurrence`: notebook
checks -> `lab.population_summary` and `lab.visits_by_type` -> notebook
charts -> direct lakehouse Data Agent. The fictional FIT reference is optional
and is not a matching recovery dataset for this path.
Verify shortcut access through Spark **and** the agent's SQL route under the
participant identity. Keep the approved shared source stable throughout the
rehearsal; shortcuts do not pin versions. At Open Hack kickoff, demonstrate one
verified Gold-backed ontology relationship read-only, using a screen-share if
participant graph access is unavailable. Do not imply the learner agent uses
that graph.

## What to send back

Please reply with:

- Whether you found the learning hub and could create the lab items in your assigned Fabric-capacity workspace using only Fabric Free.
- The last step completed and the time spent on each lab.
- Any blocked or unclear step: lesson title, step number, expected result, and what happened.
- Copilot or feature availability issues, including whether the documented manual path worked.
- Suggested changes that would help a first-time Fabric user succeed.

Screenshots are useful, but exclude credentials, tokens, and row-level data. Keep detailed data-bearing errors inside the approved Fabric environment.

The goal is not to finish at any cost; it is to identify where a participant needs clearer guidance or better preparation. Please flag friction even if you know how to solve it.

Thanks for helping us make this a smooth first Fabric experience!
