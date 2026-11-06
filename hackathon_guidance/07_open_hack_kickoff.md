# Open Hack Kickoff

[Learning resources and help](#learning-resources)

**Goal:** Use your four Fabric skills to answer one new question about the
sample dataset. Keep the solution small and explain its limitations.

**You build:** A **Team Demo Slice**: notebook, semantic model, report, and
Data Agent answering the same question. Reuse your lab work.

## 1. Start from what you have built

Your participant lakehouse has read-only OMOP shortcuts. Your notebook checks
the data; your model defines measures; your report and agent use those measures.
Agree with the coach which assigned workspace will hold the team demo.
Do not move to the shared workspace or change sharing as a workaround.

If source access or a feature is blocked, ask your coach for help and
label the gap. Do not rerun preparation notebooks or regenerate data.

## 2. Meet the ontology (5–10 minutes)

An **ontology** describes domain entities and their relationships. Its
materialized **graph** lets you follow those relationships. A **semantic model**
defines analytical relationships and measures for reports and agents.
These are complementary tools, not interchangeable names for the same item.

With the coach:

1. Open the shared `AMC_Shared_Ontology` in **HDAA-DataEngineering**.
2. Inspect one entity type: its name, properties, and backing Gold table.
3. Open the graph exploration experience and follow one coach-verified
   relationship to another entity. Explain what the relationship means.
4. Ask: **What question could this connection help us explore, and which
   source table or measure would we check before trusting an answer?**

!!! info "Ontology, graph, and model are different tools"
    The ontology is **Gold-backed**, not a complete map of OMOP disease tracks.
    Its graph is materialized separately from model/report refresh. Your Lab 4
    agent still reads your semantic model; this tour does not connect it to the graph.

!!! caution "Explore the shared graph read-only"
    Do not change shared bindings, refresh the shared graph, or change permissions.

If participant graph access is unavailable, follow the coach's screen-share
and trace the backing tables in [Architecture](09_architecture.md).
Building a learner-owned ontology is an optional stretch, not a fifth required lab.

## 3. Discover a question in the broader dataset

Open your `workshop.candidate_readiness` shortcut. Ask **Fabric Copilot**:

!!! copilot "Notebook Copilot: choose an evidence-backed question"
    Show track, candidate, readiness, reason, missing_evidence and permissible_demo
    from workshop.candidate_readiness. Suggest one small recorded-evidence
    question supported by these rows. Do not invent eligibility or clinical outcomes.

Review the suggested query and the evidence it returns. If Copilot is unavailable,
run this in your notebook:

```python
display(
    spark.table("workshop.candidate_readiness").select(
        "track",
        "candidate",
        "readiness",
        "reason",
        "missing_evidence",
        "permissible_demo",
    ).orderBy("track", "candidate")
)
```

There are **26 track/candidate pairs**, including cross-cutting dementia.
People overlap across candidates; do not sum their counts into unique people.
Readiness describes evidence available for teaching, not clinical eligibility.

Choose one question with the coach. Examples:

- What visits are recorded for one supported diagnosis cohort?
- Which recorded measurements or procedures are available for that cohort?
- What evidence is missing, and what questions therefore cannot be answered?
- For an approved Gold question, how do its entities and relationships help
  explain the source? Keep public CMS and synthetic patient evidence separate.

Use [Hack Challenges](08_open_hack_challenges.md) as a menu, not a list of
requirements. Add only the OMOP/Gold shortcuts needed for your chosen question;
preserve source schemas and use coach-reviewed joins and definitions.
Do not guess disease membership from a free-text label.

## 4. Build one small chain with Copilot

1. Write one sentence stating the question, population, source, and limitation.
2. Ask Copilot for a read-only notebook exploration and an aggregate check.
   For disease work, start with coach-approved `workshop` cohort/evidence
   tables rather than inventing clinical rules.
3. If a new analytical output is needed, write it only to your own lakehouse's
   `lab` schema, never to a shortcut or shared table.
4. Extend your model with only the necessary tables, relationships, and measures.
5. Update the report and ask the agent the same question. Check all four agree.

No requirement to preserve the fictional FIT tables or its 40% measure.
The separate FIT reference remains available as an optional known-answer exercise;
never join its fictional people to OMOP or Gold.

## 5. Demonstrate the result

Show the question, the four linked artifacts, one reconciled aggregate, and
one limitation or unsupported question. Explain where the data lives and why
your denominator is appropriate. If you used the ontology, show the relationship
you explored and its backing source; do not claim an unbuilt agent integration.

Keep source rows and detailed diagnostics in approved Fabric surfaces.
GitHub Copilot and Git receive only approved technical metadata, redacted
aggregates, code, or fabricated examples. Use the optional Codespace only when
access is confirmed; browser Fabric is sufficient for the core solution.

**Optional stretch:** an overlap-aware comparison, a learner-owned ontology
sketch, or [Foundry](10_foundry_stretch.md). No clinical action, shared-platform
changes, or new deployment is required.


## Optional: Launch your Open Hack Codespace

Core Fabric labs do not require Codespaces. For the Open Hack, use the
organization **HDAA26-AMC-FabricHackOrg** and its workshop mirror:
[HDAA26-AMC-FabricHackOrg/fabric_workshop_codespace](https://github.com/HDAA26-AMC-FabricHackOrg/fabric_workshop_codespace).

1. Use the instructor-supplied **enterprise GitHub sign-in route** with your
   workshop account. GitHub may still require a separate session; do not create
   a personal account or use the public upstream repository as a workaround.
2. Open the organization mirror, launch a Codespace using the approved
   configuration, and run **Codespace: Verify environment** and
   **Codespace: Verify required extensions**.
3. Open Copilot Chat and try the non-data prompt below.
4. Sign Fabric Explorer and the terminal tooling into the designated workshop
   tenant; confirm your matching participant workspace is visible.
5. Report EMU sign-in, repository, prebuild, Copilot, or Fabric-tenant blockers.
   Continue browser-only labs if blocked; do not purchase services or change
   enterprise settings. Stop the Codespace when finished.

Keep credentials and data-bearing rows/errors out of Codespaces and GitHub
Copilot. Shared source access remains a separate Fabric permission check.

!!! copilot "Copilot Chat: try a non-data question"
    Explain what a OneLake shortcut does and how it differs from copying a table.

For the optional assistant exercise, see [Foundry Stretch](10_foundry_stretch.md).


**Previous:** [06 Lab 4: Data Agent](06_lab4_omop_data_agent.md)

## Learning resources

- [Architecture](09_architecture.md) explains the Gold-backed ontology and the
  OMOP shortcuts used in the core labs.
- [Challenge catalog](08_open_hack_challenges.md) and
  [OMOP data reference](11_omop_data_reference.md) help you choose source tables.
- Ask your coach to review your one-question scope before extending the solution.

**Next:** [08 Hack Challenges](08_open_hack_challenges.md)
