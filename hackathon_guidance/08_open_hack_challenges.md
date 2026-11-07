# Open Hack: Optional Ideas and Tools

[Learning resources and help](#learning-resources)

Use these prompts if they help you get started. Bring your own idea, adapt an
example, or combine a few. There is no assigned challenge, disease track,
required calculation, technology, or artifact count.

## Optional ideas

| If you are curious about… | You could… | Keep in mind… |
|---|---|---|
| The OMOP source | Explore `cdm.person`, `cdm.visit_occurrence`, or the optional `cdm.condition_occurrence` shortcut in your assigned lakehouse. | Check schemas and row grain first. Recorded events are not proof of complete care or clinical outcomes. |
| The guided summaries | Use `lab.population_summary` and `lab.visits_by_type` to make a chart, answer a new question, or test a draft Data Agent. | These are independent grains: one population summary row and rows grouped by raw visit type. Do not join the grains or add population totals across types. |
| Evidence cataloged for discovery | Inspect the optional `workshop.candidate_readiness` shortcut. | A row represents a track/candidate pair; groups can overlap. It is not a required disease challenge or a unique-person count. |
| Synthetic Gold-backed examples | If your coach confirms an approved source and access, explore declared examples such as `fact_access_effectiveness` or `fact_hcahps`. | These are synthetic examples, not real institutional outcomes. Describe the grain and check what the fields support before comparing results. |
| Facility-level measures | If an approved source is available, explore `fact_cms_measure_result` or its related ontology context. | Keep measure, units, reporting period, and source release together. Preserve unavailable or suppressed values; synthetic activity does not explain published CMS results. |
| Business terms and relationships | Use the optional ontology-context preview described in the [kickoff](07_open_hack_kickoff.md). | The ontology supplies meaning and bindings; its selected underlying source executes the query. The shared ontology is not mapped to the local OMOP summary tables. |

These are possibilities, not claims that each source is available in every
learner workspace. Check the current schema, source access, and coach guidance
before choosing an idea. A source publication/version comes from your coach:
record it if supplied, otherwise write **not supplied**. An analysis run ID
labels your own summary refresh, not the source version. Missing version
metadata alone does not mean the data is unavailable.

The shared ontology's declared Gold-backed examples include the entity path
**Organization → Facility → Measure Result**. In the planned optional demo,
you can see how an aggregate question leads through ontology bindings, a
selected source, a source-native query, and an independently checked answer.
This is not a participant requirement or a connection from the Lab 4 agent to
the ontology. If the demo is unavailable, the coach may explain the metadata
without running it; treat that as **not run**. Graph/GQL is a separate source
and is not automatically queried by adding ontology context.

## Choose a Fabric tool

Use the smallest set of tools that helps you build and check your idea.

| Tool | A useful role |
|---|---|
| **Notebook + Spark SQL** | Inspect approved schemas, explore and check read-only aggregates. |
| **Fabric Notebook Copilot** | Draft notebook code and explanations in supported Fabric surfaces; review its suggestions and verify the results. |
| **Dataflow Gen2** | Prepare reusable output tables when a refreshable summary will help. |
| **Python charts** | Communicate checked aggregates with clear labels and limits. |
| **Lakehouse-backed Data Agent** | Ask questions over selected tables and compare answers with an independently checked result. |
| **Ontology context in a Data Agent (preview)** | Optionally see how governed business meaning can help select an underlying source; this is separate from the direct-table setup in Lab 4. |

Feature availability can depend on capacity, tenant settings, permissions, and
source access. See [Setup](02_environment_check.md) and ask your coach if an
option is unavailable. Do not start a trial, broaden permissions, or change
shared resources to make an idea work.

## A simple way to start

1. Say who your idea helps and what you want to learn or make easier.
2. Inspect the schemas and identify what a row represents and what evidence is
   missing.
3. Build a small result with an available tool.
4. Check it against a reproducible calculation or an independent source.
5. Explain what you learned, what remains unknown, and one next step.

For the guided OMOP summaries, use the saved output tables and refresh
metadata; do not depend on Python variables from a prior lab session. In Lab 3,
`spark.sql` reads and assertions check the saved tables before charting. Keep
raw source values, nulls, and empty values distinct where they matter.

## Keep your work trustworthy

- Build only in your assigned workspace. Keep shared sources read-only and use
  your own output tables.
- Keep synthetic OMOP, synthetic Gold examples, fictional teaching fixtures,
  and public CMS evidence distinct. Do not invent crosswalks or causal links.
- Missing evidence is unknown, not zero. State limitations instead of filling
  gaps with assumptions.
- Keep patient/business rows and detailed diagnostics in approved Fabric
  surfaces. With GitHub Copilot, use only code, schemas, fictional examples,
  and approved or redacted aggregates; never query live rows or share source
  rows.
- Use approved workshop collaboration and keep your credentials private.

An honest explanation of unavailable evidence is a useful result. If your
first idea needs data you do not have, narrow it, investigate what is missing,
or choose another direction.

## Learning resources

- [Open Hack kickoff](07_open_hack_kickoff.md)
- [Introduction and data boundaries](01_intro.md)
- [Setup and access](02_environment_check.md)
- [Lab 1: Explore OMOP with Spark SQL](03_lab1_omop_notebook.md)
- [Lab 2: Prepare analytical tables](04_lab2_omop_analytical_tables.md)
- [Lab 3: Check summaries and visualize](05_lab3_omop_notebook_charts.md)
- [Lab 4: Build and check a Data Agent](06_lab4_omop_data_agent.md)
- [Use ontology as context in a Fabric Data Agent](https://learn.microsoft.com/en-us/fabric/data-science/data-agent-ontology-sources)
- [Fabric licensing](https://learn.microsoft.com/en-us/fabric/enterprise/licenses)

**Previous:** [07 Open Hack kickoff](07_open_hack_kickoff.md)

**Next:** [09 Architecture](09_architecture.md)
