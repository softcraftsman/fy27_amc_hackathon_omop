# Architecture

[Learning resources and help](#learning-resources)

## Follow the evidence through the four labs

The core workshop builds a small, checked analysis in each learner's
capacity-backed **assigned participant workspace**
(`fw-amc-fabric-lab-participant-<seat>`). Shared source items remain read-only;
the learning hub delivers instructions and is not part of the analytical data
path. See [Setup](02_environment_check.md) for workspace, capacity, and source
access requirements.

| Stage | Item and location | Role and check |
|---|---|---|
| Approved source | Shared `OMOPLakehouse`; read through the learner's `OMOP_Learning_Lakehouse` shortcuts | `cdm.person` has one row per exported synthetic person; `cdm.visit_occurrence` has one row per recorded encounter. Shortcuts do not copy or freeze a source publication. |
| Lab 1 | `OMOP Learning Notebook` in the assigned workspace | Copilot-assisted Spark SQL explores schemas, checks keys and person references, calculates people and visit aggregates, and reconciles raw visit-source groups. |
| Lab 2 | `OMOP Learning Dataflow` in the assigned workspace | Dataflow Gen2 prepares and saves `lab.population_summary` and `lab.visits_by_type` in the learner's lakehouse. Both outputs carry the same `analysis_run_id` and `generated_at_utc`. |
| Lab 3 | The same notebook, reopened in a fresh or current Spark session | `spark.sql` independently checks the saved tables and their refresh metadata; Python assertions, charts, and narrative use only the checked aggregate results. The saved **Lab 3 — Checked findings** cell preserves the answer key. |
| Lab 4 | Draft `OMOP Learning Agent` in the assigned workspace | The Fabric Data Agent reads only the two saved lakehouse tables through the SQL analytics endpoint, generates T-SQL, and is retested against Lab 3's saved evidence. It does not depend on earlier notebook Python state. |

```mermaid
flowchart TD
    SRC[Shared OMOPLakehouse, read-only] -->|approved OneLake shortcuts| LH[Assigned workspace: schema-enabled OMOP_Learning_Lakehouse]
    LH -->|cdm.person and cdm.visit_occurrence| N1[Lab 1 notebook: Spark SQL schema, key, and aggregate checks]
    N1 -->|checked source totals and raw visit types| NOTES[Notebook Markdown: source notes and checked results]
    LH -->|same two cdm shortcuts| DF[Lab 2: Dataflow Gen2]
    DF -->|one global population row and raw-type counts| TAB[lab.population_summary and lab.visits_by_type]
    TAB -->|independent Spark SQL checks; no prior Python state| N3[Lab 3: assertions, charts, and checked findings]
    NOTES -. compare and reconcile .-> N3
    TAB -->|SQL analytics endpoint and T-SQL| AG[Lab 4: draft lakehouse Data Agent]
    N3 -. saved evidence is the answer key .-> AG
    HUB[Learning hub: instructions] -. guides .-> N1
    HUB -. guides .-> DF
    HUB -. guides .-> AG
```

### Keep the two summary grains separate

`lab.population_summary` contains exactly one global row with
`total_people`, `recorded_visits`, `people_with_visits`, `visits_per_person`,
`denominator_basis`, `analysis_run_id`, and `generated_at_utc`.
`visits_per_person` is recorded visits divided by **all** exported people,
including people without a recorded visit. It is not a percentage or an annual
rate; the ratio is null when the population is empty.

`lab.visits_by_type` contains one row per unchanged raw `visit_source_value`,
including null and empty-string groups separately, with the recorded visit
count and the same two refresh fields. Type counts reconcile to recorded
visits; they do not contain per-type population counts. Never join these
independent grains or repeat and sum the global population across types.
When there are no visits, an empty type table is valid.

The dataflow replaces two destinations separately, not as one atomic update.
After a failed, cancelled, or interrupted refresh, do not trust either table
until the complete refresh and both sets of saved-table checks pass again.
Lab 3 must stop on changed totals, mixed or missing metadata, invalid counts,
or a failed reconciliation. Lab 4 must be checked against those saved results,
not treated as its own answer key.

### Source provenance is not refresh metadata

Record a coach-supplied source publication/version in the notebook; if it was
not supplied, write **not supplied**. The learner-generated
`analysis_run_id` labels a summary refresh, not a source publication or
version. `generated_at_utc` is output-generation time, not an encounter date.
Neither summary contains encounter dates, facilities, person identifiers,
demographics, or clinical outcomes. The counts describe synthetic recorded
activity, not complete care or real-patient outcomes.

Use the [Lab 1](03_lab1_omop_notebook.md), [Lab 2](04_lab2_omop_analytical_tables.md),
[Lab 3](05_lab3_omop_notebook_charts.md), and
[Lab 4](06_lab4_omop_data_agent.md) instructions for the exact checks and
recovery steps. The core path needs no fixed population answer, report,
semantic model, or external service.

## Separate optional path: Gold-backed ontology context

The repository's shared-ontology generator declares a separate Gold-backed
ontology, including `Organization`, `Facility`, and `MeasureResult`
(`Measure Result`) entities. Its relationship declarations include
**Organization contains Facility** and **Facility has Measure Result**;
those entities bind to Gold dimensions and measure-result facts, not to
`lab.population_summary`, `lab.visits_by_type`, or the participant's OMOP
shortcuts. The shared ontology is therefore a separate organizer-led
demonstration path, not an automatic extension of Lab 4.

Fabric Data Agent's **Ontology as context** integration is a preview feature.
Ontology provides business meaning and bindings; the Data Agent selects an
underlying source and generates a source-native SQL, KQL, or DAX query, while
that source executes it under the requesting user's permissions. Ontology
context is not the execution endpoint. In the initial preview experience,
users cannot select individual entities within an ontology. A selected
ontology is not an aggregate-only security boundary: source permissions still
govern query access, and sharing an agent does not grant source access.

An organizer may rehearse a **separate demo agent** using the Gold-backed
ontology to trace an aggregate business question through
Organization → Facility → Measure Result and independently check the generated
query and result. Before presenting it, the organizer must verify current
preview availability and runtime, agent access, ontology source bindings, and
the selected source. This document does not assert that the preview or demo
agent is live or available. Do not add the ontology to the participant's
OMOP-summary agent or change shared bindings or permissions.

The ontology-owned graph is another, distinct representation for graph
exploration; it is not the Data Agent context integration or a shortcut to
the participant's summary tables. Graph query capabilities such as GQL are
distinct from the source-native SQL/KQL/DAX query in the Data Agent flow.

## Privacy and workspace boundaries

- Create and edit core-lab items only in your assigned participant workspace.
- Read approved shared sources through the shortcuts; do not write through
  shortcuts, copy shared source rows, or change sharing or permissions.
- Validate the summary tables and agent answers using approved Fabric
  surfaces. Keep patient/business rows, credentials, tokens, and row-bearing
  diagnostics out of prompts and external outputs.
- It is appropriate to use Fabric Copilot to assist with schema-level queries,
  transformations, charts, and explanations. Review generated work and check
  it against saved evidence. When using an external assistant, share only
  schemas, code, fabricated examples, or approved aggregates.

## Learning resources

- [Microsoft Fabric overview](https://learn.microsoft.com/en-us/fabric/fundamentals/microsoft-fabric-overview)
- [Lakehouse schemas](https://learn.microsoft.com/en-us/fabric/data-engineering/lakehouse-schemas)
- [OneLake shortcuts](https://learn.microsoft.com/en-us/fabric/onelake/onelake-shortcuts)
- [Use Ontology as context in a Fabric data agent (preview)](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-ontology-sources)
- [Fabric Data Agent concepts](https://learn.microsoft.com/en-us/fabric/data-science/concept-data-agent)
- [OMOP data reference](11_omop_data_reference.md)
- Ask your coach when access, refresh validation, or a demo prerequisite is unavailable.

**Next:** [Foundry Stretch](10_foundry_stretch.md)
