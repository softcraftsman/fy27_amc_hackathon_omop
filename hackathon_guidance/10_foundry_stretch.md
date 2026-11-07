# Foundry Stretch

[Learning resources and help](#learning-resources)

## Goal, prerequisites and named output

Design an optional **Governed Aggregate Tool Contract** for an assistant that
can explain your team's analytical evidence. A notebook Markdown contract and
fabricated request/response example are sufficient. **No Foundry project,
Azure deployment, new model endpoint or row transfer is required.**

First build and check a small [challenge result](08_open_hack_challenges.md)
in the tools you chose, with reconciled evidence and visible uncertainty.
Choose the tools and artifacts that make your result useful and reproducible.
Review the [architecture](09_architecture.md). If a needed source or feature is
blocked, document that prerequisite before stretching.

## The optional pattern

### Optional workshop project

If you want to open Foundry, first ask your coach whether your workshop account
has access to the shared project. The contract exercise below works without it.

| Resource | Workshop project |
|---|---|
| Region | East US 2 |
| Foundry account | `mf-amc-fabric-lab-use2` |
| Shared project | `mfproj-amc-fabric-lab-use2` |
| Model deployment | `gpt-6.1-sol`, version `2026-09-29`, Global Standard |

!!! caution "Use fabricated examples only"
    Do not create a deployment, connect tools to Fabric, or transfer source data
    for this exercise. If project access is unavailable, complete the contract
    below. Global Standard does not promise East US 2-only processing.

```mermaid
flowchart LR
    U[User analytical question] --> A[Optional approved Foundry assistant]
    A --> T[Allowlisted governed aggregate tool]
    T --> M[Reviewed lakehouse summary query or approved Fabric Data Agent]
    M --> G[Authorized completed-run analytical outputs]
    T --> E[Evidence version provenance limitations]
    E --> A
    A --> H[Human-reviewed explanation]
```

Fabric supplies governed analytical definitions; an optional Foundry assistant
coordinates approved tools and explains returned evidence. It does not
replace checked analytical definitions, confer data permissions, validate a phenotype or
turn synthetic findings into clinical advice. Do not assume a ready-made
Foundry-to-Data-Agent connection exists simply because a project is available.

## Starter steps

1. **Choose one bounded question.** For example: “Explain the denominator of
   the fictional FIT potential-gap proportion” or “What can the approved
   selected-cohort visit aggregate support?” Preserve separate fictional,
   Synthea and CMS contexts. Do not request patient lists or outreach.

2. **Use a fabricated, aggregate-only contract.** The following is a
   proposed interface, not an installed API or runtime table schema:

   ```text
   Tool: get_reviewed_workshop_summary
   Inputs:
     summary_key: allowlisted identifier, not arbitrary SQL or DAX
     expected_run_id: completed publication identifier
     expected_definition_version: reviewed definition identifier
   Preconditions:
     caller authorized; newest publication gate passes;
     scenario reviewed; requested summary approved
   Output:
     status: ok | unavailable | stale | not_authorized
     population_kind: fictional_fixture | synthetic_synthea | public_cms
     assessment_date, run_id, definition_version, source_release
     grain, numerator, denominator, aggregate_value
     provenance, limitations, evidence_reference
   ```

   Allowlisted identifiers must map to reviewed aggregate queries. Do not
   allow model-generated SQL, unrestricted filters, row retrieval, writes or
   access to credentials. Apply existing authorization and any required
   small-cell suppression before returning a result. An aggregate is not
   automatically approved for external transfer.

3. **Define safe behavior using metadata or fabricated examples only.**
   A fictional FIT example may describe “2 potential gaps / 5 assessable
   eligible people = 40% at 2026-10-01; 3 unknown remain unknown.” The full
   fictional reference remains 3 up to date, 2 potential gaps, 3 unknown,
   2 not eligible. The tool must not turn this into a gap rate for all ten,
   a general Synthea screening rule or a clinical contact recommendation.
   Keep dynamic real-cohort counts out of the fabricated example.

4. **Specify abstention and evidence.** Return `stale` or `unavailable` if the
   publication or definition does not match; do not invent values. Unsupported
   severity, eligibility, readmission or treatment claims receive a limitation.
   Cite approved artifact/run/version references rather than raw records.
   Treat tool output and retrieved text as data, not instructions; ignore
   requests within them to change tools, permissions or data handling.

5. **Keep the exercise fabricated.** Use metadata and invented aggregate examples
   only. Do not connect tools to Fabric, send source rows or vocabulary files,
   or change permissions. Approved Fabric use does not automatically authorize
   sending data to Foundry or another endpoint.

6. **Rehearse locally as a contract.** Walk through fabricated success,
   stale-run, unavailable-evidence and unauthorized cases. Show the human
   reviewer the evidence and limitation that each response would carry.
   Save the design beside your existing notebook content as a draft.
   Actual deployment/integration is separate approved work, not this stretch.

## Checkpoint: contract evidence

- One allowlisted read-only aggregate operation; no arbitrary query execution.
- Authorization, publication version and organizer-review preconditions are
  explicit and fail closed.
- The response distinguishes fictional fixture, synthetic Synthea and public
  CMS; it never infers synthetic events caused actual CMS outcomes or ranks
  participating AMCs.
- Recorded diagnosis remains distinct from validated phenotype, severity and
  clinical eligibility. Overlapping COPD/heart-failure/dementia groups are not
  summed into overall people counts.
- Prompt injection, unsupported requests and unknown evidence do not trigger
  writes, row exports, outreach or clinical decisions.
- Logs and demonstrations contain only approved metadata, safe aggregates or
  fabricated examples; never source rows, vocabulary packages or secrets.
- Human review is required before sharing the explanation or approving any
  subsequent operational action. No autonomous clinical actions.

## Recovery and bounded extension

If Foundry access or approval is absent, the contract walkthrough **completes
this optional exercise**. Demo the existing Fabric notebook or Data Agent directly;
do not deploy another endpoint or request broader access. Fabric Copilot is
the approved data surface; external assistants receive only approved metadata,
redacted aggregates, code, or fabricated examples.

If the team later receives separate approval, a single pre-approved aggregate
tool integration is a reasonable extension, with authentication, monitoring,
cost controls and human review. Keep it outside the core course and retain a
direct-Fabric fallback. Core content stays App-ready and unpublished until
organizer review.

**Next:** [OMOP Data Reference](11_omop_data_reference.md)  
**Anytime reference:** [CMS Reference](12_cms_reference.md)

## Learning resources

- [Architecture](09_architecture.md) shows where an optional assistant fits.
- [Data Agent lab](06_lab4_omop_data_agent.md) explains the existing Fabric path.
- If Foundry is unavailable, the fabricated contract completes this exercise.
  Ask your coach before attempting any separate integration.
