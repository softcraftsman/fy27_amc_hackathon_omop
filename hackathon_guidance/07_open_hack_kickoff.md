# Open Hack: Choose What You Want to Build

[Learning resources and help](#learning-resources)

**Goal:** Explore a question or make something useful with your team, using
the data and Fabric tools available to you.

**You build:** A result of your choice. There is no required topic, disease
track, formula, technology, or number of artifacts.

## Why this matters

The guided labs show one way to move from a question to checked evidence and
a useful explanation. Open Hack is your chance to choose what matters to you,
try a small idea, and explain what the evidence can and cannot tell you.

## Start with your own idea

Talk with your team about something you want to understand or make easier.
You can extend the guided labs or take another direction. The [optional
ideas and tools](08_open_hack_challenges.md) are starting points, not
assignments.

Try a sentence such as:

> We want to help ___ understand or do ___ using ___.

You can revise it as you learn. Ask your coach if you want help finding an
approved source or narrowing the first version. You do not need to choose a
disease track or create a clinical metric.

## Use the guided labs as a launchpad

The four labs form one optional learning path in your **assigned participant
workspace**:

| Step | What you practice |
|---|---|
| [Lab 1](03_lab1_omop_notebook.md) | Ask Fabric Notebook Copilot for Spark SQL exploration; inspect schemas, check keys, and calculate people and recorded-visit aggregates from approved `cdm.person` and `cdm.visit_occurrence` shortcuts. |
| [Lab 2](04_lab2_omop_analytical_tables.md) | Use Dataflow Gen2 to save `lab.population_summary` and `lab.visits_by_type`, then check the saved tables against Lab 1. |
| [Lab 3](05_lab3_omop_notebook_charts.md) | Use `spark.sql` and Python assertions to check the saved summaries, make Python charts, and write a checked explanation. |
| [Lab 4](06_lab4_omop_data_agent.md) | Create a draft lakehouse-backed Data Agent over those two summaries and check its answers against your saved results. |

The analysis run ID and UTC generation time label the Lab 2 summary refresh;
they are not the source publication or version. Ask your coach for that source
information. Record it if supplied, or write **not supplied**. Missing version
notes do not mean the source is unavailable; if you cannot read the approved
source, ask your coach.

Each lab can be reopened and checked from saved tables and notes. Lab 3 uses
`spark.sql` and Python assertions; it does not depend on Python variables left
in an earlier lab session. For Open Hack, use only the tools and data your
idea needs. A checked notebook result, a useful chart, or a tested
conversational answer can stand on its own.

Use the [setup guidance](02_environment_check.md) for your workspace and
feature prerequisites. If a capability is unavailable, ask your coach and
choose an available path; do not start a trial or change permissions.

## Optional: See ontology context in a Data Agent

A **5–10-minute coach-led demonstration is planned** as an optional preview.
You will see a separate organizer Data Agent use an ontology as context. The
coach will show **Sources → Add sources → Add an ontology**, then follow
**Organization → Facility → Measure Result**. They will trace an aggregate
business question through the ontology's bindings, the underlying source
selected by the agent, its source-native query, and an independently checked
answer.

This shows why ontology context can help: it supplies governed entity,
relationship, definition, synonym, mapping, and binding context so an agent
can interpret business terms and select a relevant source. The ontology is
not the query execution endpoint. The selected underlying source executes
the SQL, KQL, or DAX query under the requesting user's permissions.

The shared `AMC_Shared_Ontology` is Gold-backed; it is **not mapped to your
local `lab.population_summary` or `lab.visits_by_type` tables**. This optional
walkthrough does not connect your Lab 4 agent to that ontology. A Graph/GQL
source is a separate source, not something the ontology context automatically
queries. The ontology integration is in preview; Microsoft recommends the
preview runtime, and the initial preview does not let you select individual
entities within an ontology.

You do not need to add an ontology, create an agent for the demonstration, or
author ontology content. If the planned demonstration is unavailable, follow
the coach's metadata-only explanation and treat the demonstration as **not
run**; do not infer a live result from the explanation.

## Build, check, and share your result

Start with the smallest version that helps answer your question. Before you
trust or present it:

- Say which approved source you used and what one row represents.
- Check important calculations against reproducible source results.
- Explain the denominator, units, filters, and unknowns if your result uses a
  measure.
- For an agent, test its answer against source evidence and try one question
  the source cannot answer.
- Share one limitation or next step along with what worked.

These are useful conversation prompts, not a required template or artifact
count. Keep shared sources read-only and build in your assigned workspace.
Never join fictional, OMOP, Gold, and public CMS populations without verified
support. Keep patient/business rows and detailed diagnostics in approved
Fabric surfaces. Share only code, schemas, fictional examples, and approved
or redacted aggregates with GitHub Copilot; never query live rows or share
source rows with it.

Discuss and screen-share through approved workshop channels. Do not exchange
passwords or assume teammates can open another seat's workspace.

## Learning resources

- [Open Hack ideas and tools](08_open_hack_challenges.md)
- [Introduction and data boundaries](01_intro.md)
- [Setup and access](02_environment_check.md)
- [Use ontology as context in a Fabric Data Agent](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-ontology-sources)

**Previous:** [06 Lab 4: Data Agent](06_lab4_omop_data_agent.md)

**Next:** [08 Open Hack ideas and tools](08_open_hack_challenges.md)
