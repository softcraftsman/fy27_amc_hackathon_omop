# Optional Microsoft Foundry Stretch

[Learning resources and help](#learning-resources)

## Purpose and boundary

This is an optional Open Hack extension for thinking about how an assistant
might explain **already checked** Fabric evidence. It is not part of Labs 1–4,
and does not require a Foundry project, model deployment, agent, tool, endpoint,
or transfer of data. This page does not assert that any Foundry resource or
integration is provisioned or available to participants. Ask your coach
whether an approved project and access are available before considering any
live work.

The deliverable can be a short, fabricated **evidence handoff contract** in
your notebook. Use only schemas, code, fabricated examples, or approved
aggregates. Do not deploy resources, connect an agent to Fabric, change
permissions, or send source rows or credentials for this exercise.

## Ground the design in the current lab evidence

The only core-lab outputs to build on are the two checked tables in your
assigned workspace's `OMOP_Learning_Lakehouse`, created in
[Lab 2](04_lab2_omop_analytical_tables.md) and verified in
[Lab 3](05_lab3_omop_notebook_charts.md):

| Existing table | Available grain and fields | What an answer can use |
|---|---|---|
| `lab.population_summary` | Exactly one global row: `total_people`, `recorded_visits`, `people_with_visits`, `visits_per_person`, `denominator_basis` | Global totals and visits per person, using all exported people as the denominator. |
| `lab.visits_by_type` | One row per unchanged raw `visit_source_value`, including null and empty-string groups separately; `recorded_visits` | Recorded-visit counts by raw source type and reconciliation to the global visit total. It has no per-type people denominator. |

These are separate grains. Do not join them, repeat or sum the global
population across type rows, or derive distinct people from type counts.
When there are no visits, an empty type table is valid. Check that the type
counts reconcile to `recorded_visits` and both tables match the checked
Lab 2 source aggregates before explaining them.

The source publication/version is not a column in either table. Use the
coach-supplied source note from the notebook, or say **not supplied**. These
summaries do not support monthly or facility breakdowns, clinical eligibility,
severity, readmission, causation, or claims about complete care or outcomes.

## Sketch a bounded evidence handoff

The diagram is a **conceptual design only**. The validation gate is a
responsibility to define and test, not an installed API, deployed service,
Foundry tool, or pre-existing endpoint.

```mermaid
flowchart LR
    LAB[Lab 2 saved summary tables] --> CHECK[Lab 3 checked totals, grains, and refresh]
    CHECK -->|approved aggregate only, if separately authorized| HANDOFF[Conceptual read-only evidence handoff]
    HANDOFF -->|only if a project and integration are confirmed| F[Optional Foundry assistant]
    F -->|explanation with evidence and limitations| REVIEW[Human review against saved findings]
```

For a design exercise, specify one allowlisted question, such as explaining
the all-people denominator or summarizing recorded visits by raw type. Define
the handoff in plain language:

- **Input:** a bounded question or allowlisted metric request, not arbitrary
  SQL, table names, filters, or a request for row-level data.
- **Before answering:** confirm the saved population row is unique; counts
  are valid; ratio uses all people; type counts reconcile; and both tables
  match the checked source aggregates. If a check fails or evidence is
  unavailable, stop with a clear limitation instead of guessing.
- **Evidence returned:** only the approved aggregate needed for the question,
  its grain and denominator where relevant, and the separately recorded
  source-version note if supplied. Preserve unknown (null) and empty-string
  type values as distinct.
- **Answer:** describe synthetic recorded activity, state relevant units and
  limitations, and never turn missing evidence into proof of no care or a
  clinical conclusion.
- **Access and review:** existing source permissions still apply. A table
  selection, prompt, or agent does not grant access or create an
  aggregate-only security boundary. External use requires separate approval
  for the destination, identity, data handling, and any integration. A human
  checks the explanation against the Lab 3 — Checked findings.

Use fabricated input and output to walk through a valid answer, an incorrect
summary, unavailable evidence, and an unsupported monthly/facility question.
The fabricated cases demonstrate behavior, not live service responses. Do
not copy actual workshop counts into an external assistant unless they are
explicitly approved for that use.

## If a live extension is separately approved

Do not assume a Foundry project, model, deployed agent, Fabric connector, or
tool endpoint exists. Before implementation, the organizer must confirm the
target resource and participant access, select an approved integration
approach, and review source authorization and data-handling requirements.
Follow current Microsoft Foundry and Fabric documentation for that specific
approach. Keep the Fabric notebook and lakehouse Data Agent as the direct
checked path; a future assistant must not replace their saved evidence or
bypass source permissions.

If access or approval is absent, the fabricated contract completes this
optional stretch. Continue the core labs without Foundry.

## Learning resources

- [Microsoft Foundry hosted agents](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/hosted-agents)
- [Fabric Data Agent concepts](https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent)
- [Use Ontology as context in a Fabric data agent (preview)](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-ontology-sources)
- [Lab 4: Build and Check a Lakehouse Data Agent](06_lab4_omop_data_agent.md)
- [Architecture](09_architecture.md)
- [Open Hack kickoff](07_open_hack_kickoff.md)

**Previous:** [Architecture](09_architecture.md)
