# Workshop Day Deck: Content Draft for Review

Status: draft for review before any slides are built.

Conventions: slide text is customer-facing. Presenter guidance goes only in
**Notes**, and every slide's notes end with **Takeaways**. Items marked
**[CONFIRM]** need a value from the target tenant before presenting.

Visual direction: Microsoft presentation style (Segoe UI, Microsoft logo
lockup, Fluent-style layouts). Use official product icons for Microsoft
Fabric, OneLake, Power BI, Copilot, GitHub, Codespaces, and Azure AI Foundry.
The opening slide carries the customer logo and the Microsoft logo.
Layouts vary by teaching purpose; no two consecutive slides share a template.

---

## Section 1: Welcome and Context

### 1. Title
- **Title:** Multi-AMC Data and AI Workshop: Build Confidence, Then Build Freely
- **Subtitle:** One day on Microsoft Fabric, Copilot, and healthcare quality
- **Visual:** Full-bleed title; customer logo (**[CONFIRM] logo asset**) beside
  the Microsoft logo; date and venue line.
- **Notes:** Welcome, introduce facilitators, set the tone: guided in the
  morning, build in the afternoon.
- **Takeaways:** This is a hands-on day; you will leave with lots of good experience and knowledge.

### 2. Why we are here
- Healthcare quality data is large, fragmented, and slow to turn into decisions.
- Fabric and Copilot shorten the path from question to answer.
- Today you learn the tools on shared, governed data, then apply them to a
  challenge of your own.
- **Visual:** Three-step "Question → Governed data → Decision" ribbon.
- **Notes:** Keep this to two minutes; do not pitch.
- **Takeaways:** AI is only as trustworthy as the data and definitions
  beneath it.

### 3. Goals of the day
- **Learn:** Use Copilot in Fabric for notebooks, semantic models, reports,
  and Data Agents.
- **Trust:** Understand why governed definitions and provenance make AI
  answers reliable.
- **Build:** Deliver a working team solution and demo it.
- **Collaborate:** Work across domains on one shared platform.
- **Visual:** Four large goal cards, each with a product icon.
- **Notes:** Tie each goal to a block of the agenda.
- **Takeaways:** You know what success looks like by 5 pm.

### 4. Agenda
| Time | Block |
|---|---|
| 0:00 – 0:30 | Welcome and environment check |
| 0:30 – 1:00 | Architecture and the shared platform |
| 1:00 – 1:45 | Lab 1: Explore with Copilot in a notebook |
| 1:45 – 2:00 | CMS rules and break |
| 2:00 – 2:45 | Lab 2: AI-ready semantic model |
| 2:45 – 3:30 | Lab 3: Report with Copilot |
| 3:30 – 4:15 | Lab 4: Data Agent |
| 4:15 – 5:00 | Lunch and open hack kickoff |
| 5:00 – 7:15 | Open hack build |
| 7:15 – 8:00 | Team demos and close |
- **Visual:** Horizontal timeline split into "Guided labs" and "Open hack".
- **Notes:** Times are from `organizer/facilitator-agenda.md`. Adjust to the
  clock times on the day.  Location Malvern, PA and Start time: 9:00 AM EST
- **Takeaways:** Four guided labs, then a long build block, then demos.

### 5. How the day works
- Labs follow one format: goal, what you need, steps, expected result, and a
  checkpoint if you get stuck.
- All workshop pages are available from the start at one link; follow them in
  order.
- Every lab can be recovered from its checkpoint. Do not skip ahead.
- Ask for help early.
- **Visual:** Lab-anatomy diagram (five labeled boxes) and the workshop site
  link.
- **Notes:** Show the workshop site link
  (`softcraftsman.github.io/fabric-workshop/`) and ask everyone to follow the
  pages in order. Pages are not gated; facilitators set the pace.
- **Takeaways:** Falling behind is recoverable; asking early is expected.

### 6. Ground rules and data safety
- Patient-level data is **synthetic** (Synthea). CMS facility-level results
  are **real public data**.
- Never paste passwords, keys, or real patient data into Copilot.
- Keep synthetic and real data visibly separate in everything you build.
- Commit work to Git in your team workspace, not the shared workspaces.
- **Visual:** Two-column "Synthetic vs. real public" comparison with icons.
- **Notes:** This is also the answer to compliance questions; no PHI is used.
- **Takeaways:** No real patient data is used today, and provenance labels
  are mandatory.

---

## Section 2: Setup (Morning): Fabric Environment

### 7. Your environment at a glance
- **Fabric workspace:** your team workspace (Contributor)
- **Shared data:** `GoldLakehouse` in AMC Data Engineering (read)
- **Shared models:** Multi-AMC Shared Foundation and CMS Stars Reference (Build)
- **Copilot in Fabric:** available on notebooks, models, and reports
- **Visual:** Architecture-style map of the four components with Fabric icons.
- **Notes:** Preview the checklist on the next slide.
- **Takeaways:** You only need a browser and your workshop account for the
  morning labs.

### 8. Morning setup checklist (about 10 minutes)
1. Sign in at `app.fabric.microsoft.com` with the workshop account (use a
   private browser window).
2. Open your team workspace (for example `AMC Readmissions`) and confirm
   Contributor access.
3. Browse `GoldLakehouse` and see the `conformed` and `quality` schemas.
4. Create a notebook and confirm the **Copilot** button appears.
- **Visual:** Numbered step flow with screenshot placeholders **[CONFIRM]
  capture from target tenant**.
- **Notes:** Walk it live once, then let people self-serve.
- **Takeaways:** If a step fails, raise your hand now; this is the cheapest
  time to fix it.

### 9. If you get stuck
| Symptom | Try |
|---|---|
| Cannot sign in | Private window and the workshop account |
| Workspace missing | Ask a facilitator to check group membership |
| No Copilot button | Tell a facilitator; capacity or setting issue |
- **Visual:** Troubleshooting table with warning icons.
- **Notes:** Name the facilitators and the help channel. **[CONFIRM] help
  channel.**
- **Takeaways:** Most blockers are access issues and are fixed in minutes.

---

## Section 3: The Platform and the Data

### 10. End-to-end architecture
- **Bronze** (raw) → **Silver** (source-separated) → **Gold** (analysis-ready)
- Gold feeds **Multi-AMC Shared Foundation**, **CMS Stars Reference**, and the
  **Shared Ontology**.
- Six team workspaces build on those models.
- Optional shared **Foundry** project for agent work.
- **Visual:** Full-width architecture diagram with Fabric, OneLake, Power BI,
  and Foundry icons and a numbered legend. Use
  `organizer/Multi-AMC_Workspace_Overview.excalidraw` as the source.
- **Notes:** Place this before the first demo. Explain what each feature does
  for the solution, then say which parts you will touch today.
- **Takeaways:** Shared governed data and models; teams own the experience on top.

### 11. Fabric capability landscape
- Overview of Fabric capabilities (OneLake, Lakehouse, notebooks, pipelines,
  semantic models, Power BI, Data Agents, Fabric IQ ontology, Activator,
  Copilot), then highlight what this workshop uses.
- **Visual:** Capability map with used items highlighted.
- **Notes:** Explain that technology choice follows the need; the others are
  for later.
- **Takeaways:** Fabric is broader than today's labs, and we use the pieces
  that serve the goals.

### 12. The data behind the labs
| Layer | Contents |
|---|---|
| Bronze | Raw Synthea, CMS, and reference files |
| Silver | `synthea`, `cms`, `reference`, `synthetic` schemas |
| Gold | `conformed`, `quality`, `benchmark`, `scorecard` schemas |
- Synthetic patients: **[CONFIRM] count and markets** (North Carolina markets
  for FauxUni).
- Real CMS facility data: **[CONFIRM] facility count and release date.**
- **Visual:** Layered "stack" graphic with row counts.
- **Notes:** Re-count every number in the target tenant before presenting.
  The test run showed 460 facilities and 1,692 patients, but this tenant's
  data may differ.
- **Takeaways:** Three layers, one governed Gold layer you will all use.

### 13. Gold tables and grains
| Fact | One row per |
|---|---|
| Readmission | Eligible index discharge |
| Mortality | Inpatient encounter |
| HCAHPS | Synthetic survey response |
| Patient Safety | Synthetic safety event |
| Preventive Care | Synthetic care opportunity |
| Access and Effectiveness | Synthetic scheduled service or referral |
| CMS Measure Result | Facility, measure, period, release, source |
- Shared dimensions: Date, Patient, Organization, Facility, Provider,
  Service Line, Diagnosis, Payer, CMS Measure.
- **Visual:** Star-schema diagram with the facts around shared dimensions.
- **Notes:** Grain is the most common source of wrong numbers.
- **Takeaways:** Know the grain before you count anything.

### 14. Shared semantic models and ontology
- **Shared Foundation:** Direct Lake, relationships, descriptions, foundational
  measures.
- **CMS Stars Reference:** measure catalog, benchmarks, published ratings.
- **Shared Ontology:** 16 entities and 33 relationships; extend, do not
  redefine.
- **Visual:** Three side-by-side cards with product icons.
- **Notes:** Governance boundary: central owns grains and definitions; teams
  own domain logic.
- **Takeaways:** Start from the shared models and add your own layer.

### 15. CMS Star Rating: three labels, never mixed
| Label | Meaning |
|---|---|
| **Published Overall Star Rating** | Authoritative CMS value |
| **Demo Calculated Star Score** | Workshop demonstration only |
| **Demo Scenario Score** | Illustrative scenario only |
- Weights: Mortality 22%, Safety 22%, Readmission 22%, Patient Experience 22%,
  Timely and Effective Care 12%.
- **Visual:** Three color-coded badges plus a weight donut chart.
- **Notes:** Demo scores are not CMS reproductions and must not be called
  star ratings.
- **Takeaways:** Use the exact labels and keep real and demo values visually
  distinct.

---

## Section 4: The Guided Labs

### 16. Lab overview
| Lab | What you build | Time |
|---|---|---|
| 1 | Explore Gold with Copilot in a notebook | 30–40 min |
| 2 | AI-ready semantic model | 40–45 min |
| 3 | Report with Copilot | 30–40 min |
| 4 | Data Agent | 40–45 min |
- Each lab reuses the previous result; the labs use the Readmissions slice.
- **Visual:** Four-step staircase with product icons.
- **Notes:** Remind about checkpoints.
- **Takeaways:** Four skills, each building on the last.

### 17. Demo: Copilot in a notebook (Lab 1)
- **Slide:** Key points: ask in plain language; inspect the grain; verify counts.
- **Notes:** Detailed presenter script goes here (steps, exact prompts,
  expected result, fallback). **[CONFIRM] script after dry run.**
- **Takeaways:** Copilot speeds exploration; you still verify.

### 18. Demo: Make the model AI-ready (Lab 2)
- **Slide:** Descriptions, synonyms, and instructions make AI answers reliable.
- **Notes:** Show a before and after answer.
- **Takeaways:** Good metadata is the difference between a guess and an answer.

### 19. Demo: Report with Copilot (Lab 3)
- **Slide:** From model to a report page; Copilot drafts, you refine.
- **Takeaways:** Copilot accelerates layout; you own correctness.

### 20. Demo: Data Agent (Lab 4)
- **Slide:** Natural-language questions over your governed model.
- **Takeaways:** An agent is only as good as the model beneath it.

---

## Section 5: Setup (Afternoon): Codespaces

### 21. Why a Codespace for the hack
- A consistent cloud dev environment: Python, Azure CLI, GitHub CLI, Node,
  Fabric CLI, Copilot CLI, and Fabric and TMDL tooling.
- Fabric stays the runtime and security boundary; the Codespace is your
  control surface.
- Nothing to install locally.
- **Visual:** Diagram: Browser → Codespace → Fabric workspace, with icons.
- **Notes:** Codespaces are personal; teams collaborate through their Fabric
  workspace.
- **Takeaways:** Same tools for everyone, nothing on your laptop.

### 22. Codespace setup steps
1. Open the Codespace from the facilitator link (repo
   `softcraftsman/fabric_workshop_codespace`) and wait for setup to finish.
2. Open **Fabric Explorer** from the Activity Bar; sign in and choose the
   workshop tenant.
3. Run **Tasks: Run Task > Fabric: Sign in**; complete the device-code prompt.
4. Open a terminal with the **Copilot CLI** profile and ask it a simple
   question.
5. Confirm your team workspace appears and is the only one you can change.
- **Visual:** Step flow with screenshot placeholders **[CONFIRM]**.
- **Notes:** Prerequisites for the admins: Codespaces and Copilot enabled,
  2-core / 8 GB machines, extension marketplace and `ghcr.io` access.
- **Takeaways:** Five steps, about 10 minutes, then you are ready to build.

### 23. Working safely with AI in the Codespace
- Before any change: confirm workspace, item name, item type, and proposed
  change.
- Review the full definition, then save and validate in Fabric.
- Copilot instructions are guardrails; Fabric permissions are the real
  boundary.
- **Visual:** Five-step "confirm before you change" loop.
- **Notes:** Link to the safety-and-recovery guidance in the codespace repo.
- **Takeaways:** Check twice, change once.

### 24. Codespace troubleshooting
| Symptom | Try |
|---|---|
| Sign-in loop | Private window, workshop account |
| Terminal not authenticated | Reopen the terminal after sign in |
| Copilot CLI silent | Re-run its sign-in |
| Extension missing | Reload the window; tell a facilitator |
- **Visual:** Troubleshooting table.
- **Takeaways:** Most fixes are a re-login or terminal reopen.

---

## Section 6: Open Hack

### 25. Hack format and your team workspace
- Six teams, one challenge each (page 11).
- Each team gets a Contributor workspace with Git integration, Build on the
  shared models, and read access to Gold.
- **Starter path:** thin report or Data Agent on Shared Foundation.
- **Advanced path:** team-owned Direct Lake model over your fact and shared
  dimensions.
- **Visual:** Two-path fork diagram.
- **Takeaways:** Pick the path that matches what you want to learn.

### 26. The six challenges
| Team | Primary data | Example question |
|---|---|---|
| Readmissions | `quality.fact_readmission` | What drives readmissions? |
| Mortality | `quality.fact_mortality` | What drives observed-to-expected mortality? |
| Patient Experience | `quality.fact_hcahps` | Which experience dimensions decline? |
| Safety | `quality.fact_patient_safety` | Which safety events are emerging? |
| Preventive Care | `quality.fact_preventive_care` | Synthetic care opportunity |
| Access and Effectiveness | `quality.fact_access_effectiveness` | Synthetic scheduled service or referral |
- **Visual:** Six cards in a grid, each with a domain icon.
- **Takeaways:** Every team has a clear question and data.

### 27. Suggested build sequence
1. Inspect your fact and its grain.
2. Connect to the shared model, or build a domain model.
3. Reconcile baseline counts.
4. Define your question and success metric.
5. Build one trustworthy view before adding AI.
6. Add one new Fabric capability.
7. Document assumptions and provenance.
8. Prepare a repeatable demo.
- **Visual:** Vertical roadmap.
- **Takeaways:** Trust first, AI second, demo last.

### 28. What good looks like
- Counts reconcile with Gold; rates show numerator and denominator.
- Real and synthetic values are labeled and visually distinct.
- CMS labels are exact.
- Provider analysis is not individual performance evaluation.
- The demo works from a clean browser session; work is committed to Git.
- **Visual:** Checklist with check icons.
- **Takeaways:** These are also the judging criteria.

### 29. Optional: Foundry and agent stretch
- One shared Foundry project and model deployment.
- Call it from notebooks or build an agent over a Data Agent.
- **[CONFIRM] endpoint, deployment name, and role assignment.**
- **Visual:** Foundry icon with a simple call flow.
- **Takeaways:** Foundry is a stretch goal after you have a working base.

### 30. Demo format and close
- About 5 minutes per team: problem, Fabric items, data and measures, insight
  enabled, provenance and limitations, next steps.
- Judging and prizes: **[CONFIRM]**.
- **Visual:** Timer and six-question card.
- **Notes:** Keep demos to time; leave 10 minutes for the close.
- **Takeaways:** Show it working and say what you would do next.

---

## Section 7: Appendix

### A1. Support and contacts: facilitators, help channel, Wi-Fi **[CONFIRM]**
### A2. Workspace and item names
### A3. Measure metadata template (name, description, grain, numerator,
denominator, exclusions, directionality, provenance, owner, status)
### A4. Links: workshop site, codespace repo, CMS Star Rating resources,
Fabric documentation

---

## Open questions

1. **Codespace timing.** `organizer/facilitator-agenda.md` has participants
   open the Codespace at 0:00 as part of the environment check, while you
   asked for Codespace setup in the afternoon. This draft puts it before the
   hack kickoff (slide 21). Confirm, or I can move it to the morning.
2. **Demos.** Slides 17 to 20 assume you will run live demos. Confirm, or
   replace them with recorded or facilitator-only walkthroughs.
3. **Branding.** Provide the customer logo asset and event date and venue.
4. **Lab data counts.** Slide 12 needs counts from the FauxUni tenant after
   the Gold build.
5. **Preventive Care and Access table names** (slide 26) need to be checked
   against Gold.
6. **Anything missing?** Consider judging criteria, team formation, and who
   the Foundry contact is.
