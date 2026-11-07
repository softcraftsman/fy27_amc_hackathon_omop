# Open Hack: Choose What You Want to Build

[Learning resources and help](#learning-resources)

**Goal:** Use the available data and Fabric skills to build something useful
around a question or problem that interests your team.

**You build:** A working result of your choice. A notebook with charts, a
data-quality exploration, or a lakehouse-backed Data Agent can be enough.
There is no required topic, track, formula, technology, or number of artifacts.

## Why this matters

Real projects do not arrive with every table, calculation, and tool already
chosen. This is your chance to decide what is useful, explore the evidence,
and explain why your solution fits the problem.

---

## 1. Start with your own idea

Talk with your team about something you want to understand or make easier.
You can extend the guided labs or take a different direction. The
[optional ideas](08_open_hack_challenges.md#optional-ideas-from-the-available-data)
are inspiration, not assignments.

Capture a short starting statement, for example in notebook Markdown:

> We want to help ___ understand or do ___ using ___.

You can change it as you learn. Ask a coach for help finding data or keeping
the first version small; you do not need to choose a disease track.

---

## 2. Explore the data you need

Use the [data map and ideas](08_open_hack_challenges.md) to find promising
sources. OMOP contains synthetic people and recorded events. Gold includes
curated synthetic experience/access examples. Public CMS tables are separate
facility-level references. You do not need to use all of them.

If you explore in a notebook, ask **Fabric Notebook Copilot**:

!!! copilot "Notebook Copilot: explore my idea"
    Help me explore the question I describe. Start by inspecting the schemas
    of the approved tables attached to this notebook. Suggest useful fields,
    explain what one row represents, and identify missing evidence. Generate
    read-only exploration and aggregate checks, not patient listings.
    Do not invent columns or assume that unrelated populations can be joined.

Review the suggested code before running it. Without Copilot, inspect the
table schemas in your lakehouse and reuse the read-only counting and key-check
patterns from [Lab 1](03_lab1_omop_notebook.md).

Add only approved shortcuts you need to your own schema-enabled lakehouse.
Preserve source schemas. If you choose a recorded-diagnosis question,
`workshop.candidate_readiness` and the cohort/evidence tables can help you
understand its support and limitations. They are not required for other ideas.

!!! caution "Keep the evidence honest"
    Shared sources stay read-only. Missing evidence is unknown, not zero.
    Do not join fictional people to OMOP/Gold or use synthetic events to explain
    real CMS outcomes. Ask a coach about unfamiliar joins or source access.

---

## 3. Your guided-lab path

The guided labs give you a working starting point. Use a schema-enabled
lakehouse with approved shortcuts in your capacity-backed **assigned workspace**.
Build a connected analytical experience: explore a question in a notebook,
prepare reusable evidence, visualize findings, and check conversational answers
from a Data Agent.

| Lab | What you do |
|---|---|
| **Lab 1: Notebook exploration** | Explore approved OMOP sources, inspect schemas and grain, and check recorded people and visits. |
| **Lab 2: Your Delta outputs** | In your lakehouse's `lab` schema, create learner-owned `lab.population_summary` and `lab.visits_by_type` Delta tables. |
| **Lab 3: Charts and narrative** | In the same notebook, chart the checked outputs and explain what they show and do not establish. |
| **Lab 4: Data Agent** | Create an agent that selects `lab.population_summary` and `lab.visits_by_type` directly from your lakehouse, then check its answers against those tables. |

Use these skills to build useful analysis and AI-supported experiences with
the tools enabled in your assigned workspace. Check the
[setup prerequisites](02_environment_check.md) and ask a coach if an item is
unavailable; do not start a trial or try to repair shared resources.

Use Fabric Notebook Copilot when available. Keep workshop data inside approved
Fabric surfaces, not external assistants or coding environments.

For Open Hack, choose only the tools and data your idea needs; use the
[Fabric toolkit](08_open_hack_challenges.md#choose-your-fabric-tools) for
options. A notebook investigation, a SQL-checked result, a conversational
Data Agent, or an automated analytical workflow can each be a useful solution.

Keep your own sign-in and use only the workspace access supplied to you.
Compare results and demonstrate through approved collaboration or screen-sharing
rather than exchanging passwords or assuming access to another seat's items.

---

## Optional: Meet the shared ontology

A **5-10-minute coach-led exploration** can introduce the shared ontology.
An ontology describes domain entities and their relationships; a graph lets
you explore those connections.

1. Inspect an entity in `AMC_Shared_Ontology` in **HDAA-DataEngineering**.
2. Identify its backing Gold table and follow one demonstrated relationship.
3. Suggest a question that relationship might help explore, and name the
   source table you would check before trusting an answer.

The shared ontology is Gold-backed, not a complete OMOP map. This tour does
not connect your Lab 4 agent to the graph, and an agent does not automatically
gain access to the ontology's relationships. Explore read-only;
do not change bindings, refresh the shared graph, or change permissions.
If access is unavailable, follow the coach's screen-share. Ontology authoring
is optional and only appropriate where it is already enabled.

---

## 4. Build, check, and demonstrate

Build the smallest version that makes your idea useful. If you calculate a
metric, explain its definition, units, filters, and any denominator. If you
build an agent, compare an answer with a reproducible source query and try a
question its sources cannot answer. If you make a visualization, check that
the labels match the data and calculation.

For a flexible demo, be ready to say:

- What you built and which source you used.
- What evidence supports the result and how you checked it.
- One limitation, unknown, or next step.

These are conversation prompts, not a required template or artifact count.
You do not need four linked artifacts or a particular calculation. Keep source
rows and detailed diagnostics in approved Fabric surfaces. Outside Fabric,
share only approved technical metadata, redacted aggregates, code, or fabricated
examples. Do not publish, deploy, or modify shared resources as part of the demo.

## Learning resources

- [Open Hack ideas and tools](08_open_hack_challenges.md)
- [Architecture](09_architecture.md)
- [OMOP data reference](11_omop_data_reference.md)
- [CMS reference](12_cms_reference.md)

**Previous:** [06 Lab 4: Data Agent](06_lab4_omop_data_agent.md)

**Next:** [08 Open Hack ideas and tools](08_open_hack_challenges.md)
