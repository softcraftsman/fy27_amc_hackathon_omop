# OMOP Mapping and Publication Contract

Implementation version: `omop-workshop-v1`; CDM target: **5.4**.

## Scope and approved deployment decisions

The target is a fresh **AMC-HDAA-DE** workspace. Data engineering, both
existing shared semantic models, and the ontology will reside in that same
workspace. Existing workspaces are not source dependencies and must not be
overwritten. The fresh bootstrap will create the baseline Synthea/CMS,
Silver, and Gold before the OMOP extension.

The approved extension uses a separate schema-enabled `OMOPLakehouse`.
Authenticated Athena downloads use the notebook runner's existing Entra
storage token, never an embedded key or signed URL. No identity, connection,
or networking changes are authorized. Deployment and data generation remain
subject to the requested pre-deployment review.

## Namespaces and exact schemas

`organizer/tools/omop_workshop.py` is the executable schema/definition source.
`organizer/tools/omop_spark.py` implements transformations. Generated notebooks
embed those definitions so they do not depend on local Python files being
available in Fabric.

| Namespace | Content | Contract |
|---|---|---|
| `vocab` | All twelve supplied Athena files | Explicit types and ordered headers for standard vocabulary files; additional supplied metadata retains its header and explicitly typed concept references. |
| `cdm` | `person`, `death`, `location`, `provider`, `care_site`, `visit_occurrence`, `observation_period`, `condition_occurrence`, `drug_exposure`, `procedure_occurrence`, `measurement`, `observation` | Selected CDM 5.4 column contracts, including nullable fields. Integer identifiers are widened to Spark `long`; no workshop provenance columns are added to standard tables. This is a teaching subset, not a claim to implement the complete CDM or OHDSI tooling stack. |
| `workshop` | Crosswalks, mapping/coverage evidence, concept sets, cohort membership/evidence, readiness, proposed scenario selection, and derived analytical outputs | Explicit extensions, not standard CDM tables. |
| `fixture` | Independent fictional people, coverage periods, domain-routed FIT events, evidence, assessments, and aggregate results | Separate namespace and ID seed; no Synthea or existing Gold patient links. |
| `ops` | Run state, output inventory, source inventory, validation, reconciliation, stage timing, and build summary | Technical evidence and publication gating; not clinical data definitions. |

The source DDL reference is the
[OHDSI CDM 5.4 specification](https://ohdsi.github.io/CommonDataModel/cdm54.html).
Spark does not enforce relational foreign keys or the original SQL varchar
length limits: the build checks required fields, references, IDs, dates, and
mapping domains. Consumers must use the publication gate, not assume that
the existence of Delta files establishes readiness.

## Frozen inputs

The source contract requires the nine source-separated Silver
`synthea` tables listed in `SOURCE_TABLES` and the minimum columns listed in
`SOURCE_COLUMNS`. Missing columns fail before transformation. Unlisted
sources such as allergies, care plans, imaging details, payer/cost tables,
and additional OMOP domains are not silently synthesized.

On the first successful snapshot step, record each Delta version, source
lakehouse identity, schema, and row count. Use the configured assessment
date, or the maximum recorded encounter-start date when it is blank.
Subsequent runs reuse the pinned versions and date. Retain those Delta
versions for the workshop; if a source has been vacuumed or is unavailable,
stop rather than silently repinning to new data. An explicit OMOP reset
permits a new snapshot. The screening fixture always uses October 1, 2026.

Each Athena file is authenticated and streamed to temporary local storage
inside the approved Fabric runtime, hashed, staged under OMOP-controlled
`Files/omop/athena`, and loaded using a tab-separated schema. The manifest
records SHA-256 and byte size for every expected file plus the vocabulary
version. Rebuilds reject changed bytes, not just a changed release label.
Temporary download files are removed. Structural checks include concepts,
metadata references, relationships, ancestors, and applicable drug/pack
references. A failure may leave partial staged files, but cannot produce a
completed publication.

## Keys, source values, and reconciliation

IDs are SHA-256-derived positive 60-bit values plus one, using a JSON array
of a namespace and string business keys. Namespace separation distinguishes
people, visits, providers, care sites, source events, domain targets, and
fictional fixtures. The same key algorithm is implemented in Python and
Spark. Null business keys are not assigned valid IDs.

Person, visit, and source-event-to-target crosswalks are explicit companion
outputs. Target primary-key checks detect collisions; source-event checks
also detect distinct business contents sharing a generated event key.
Fixture/person namespace collisions are tested against the shared dataset.

Source events without an exported event ID use canonical JSON of their
sorted business columns, excluding ingestion timestamps and provenance
that changes on reload. Identical content is deduplicated. Two truly distinct
events with identical exported business contents cannot be distinguished by
this source export; this limitation must accompany event counts. Multiple
standard targets from one source event are legitimate mapping expansion,
not multiple independent source events.

Per-source/code-system/domain reconciliation reports raw rows, deduplicated
source rows, distinct source events, mapped rows, and unmapped rows.
Unsupported target domains are separately reported and excluded from the
selected standard-table subset, not recast into an incorrect domain.
Overall people and event totals use distinct IDs across overlapping tracks.

## Mapping conventions

| Concern | Rule |
|---|---|
| Clinical terminology | Normalize only enumerated SNOMED, LOINC, RxNorm, and CVX aliases. Missing `system` is assigned the documented Synthea table default; an unrecognized supplied system is not guessed. Join by vocabulary plus source code, never clinical descriptions. |
| Validity | Use concepts and relationships whose validity interval contains the pinned assessment date and whose invalid reason is null. A direct active standard concept and valid `Maps to` targets are unioned without duplicate targets. |
| Target domain | Use the mapped standard concept's domain, including routing procedures/observations into Condition, Drug, Procedure, Measurement, or Observation. Report other domains as unsupported. |
| Unknown concept | Use concept ID `0`, retaining source code/value and companion evidence. This is not evidence of a negative/normal clinical result, missing eligibility, or complete history. |
| Type concepts | Unknown type/provenance concept fields use `0` rather than invented IDs. Exact source-table provenance is retained in companion evidence. |
| Visits | Governed source classes map inpatient to Visit code `IP`; outpatient/ambulatory/wellness/urgentcare to `OP`; emergency to `ER`. Resolve those codes in the pinned Visit vocabulary. Other classes retain source text and use `0`; unknown class mappings are reported. |
| Demographics | Resolve active standard Gender/Race/Ethnicity codes. Explicit Synthea race/ethnicity label aliases map to exact governed target names; unmatched values use `0`, preserving source labels. This is not free-text clinical mapping. |
| Birth | Preserve year/month/day. A date-only birth record does not invent a birth time; `birth_datetime` remains null. |
| Location | Map the configured full state name to its configured abbreviation. Preserve city/ZIP/address where supplied; do not invent provider/care-site location assignments. |
| Providers and care sites | Use exported provider/organization IDs. Missing optional links stay null; invalid non-null links fail structural checks. Do not manufacture specialty concepts. |
| Dates | Normalize Spark timestamps in UTC. Date-only clinical inputs normalize to midnight when a timestamp representation is needed; this is a representation convention, not evidence of observed time precision. Preserve original schema metadata. End-before-start and event/death-before-birth violations fail. |
| Missing required end date | Visits and drug exposures use their start date when no end is supplied. This is a single-date teaching convention, not evidence of duration, adherence, discharge, or complete follow-up. Original missing end evidence remains available in the source snapshot/event companion. |
| Units/results | Resolve exact UCUM codes; preserve the unit string and original result. No unit conversions or normal-result assumptions. Numeric parsing retains zero and leaves nonnumeric values unparsed; source values remain available. |
| Observation period | First/last recorded visit bounds are an explicitly event-derived approximation. The companion marks screening coverage as unproven; these bounds never establish complete screening history. |
| Death | Preserve recorded death date without inventing cause. Cohorts are historical recorded-diagnosis sets, not a claim that every member is alive or clinically eligible on assessment day. |

## Cohort, profile, and fixture interfaces

The candidate catalog includes all specified track/candidate pairs and
dementia. Reviewed educational seed codes, vocabulary version, descendants,
and concept domains define each set. Missing seed coverage produces an
unavailable candidate, not fabricated terminology. The definitions are not
validated clinical phenotypes.

`workshop.cohort_membership` has one row per track, candidate, and person,
with first recorded matching diagnosis on/before assessment, distinct
condition-event count, assessment date, and definition version.
`workshop.cohort_evidence` preserves supporting source-event, concept, visit,
and date links. No severity, remission, diagnostic certainty, or complete
follow-up is inferred.

`workshop.candidate_readiness` records population, resolved-concept count,
unique people/events, inpatient visit count, evidence date bounds, readiness,
reason, assessment date, and definition version. Eligibility/exclusion counts
are null and explicitly marked not assessed for these recorded-diagnosis
cohorts, rather than fabricated zeros. Track 2/3 support is limited to the
documented exploration; it does not establish readmission-rate or cancer
screening eligibility. Missing evidence, permitted demonstrations, dependencies,
and reference-check version are explicit. No universal candidate numeric minimum
is imposed; concept-set outputs also record the vocabulary snapshot.

`workshop.candidate_evidence_inventory` profiles person-linked clinical
availability for each recorded-diagnosis cohort by source table, mapped domain,
concept, and unit, with distinct people/source events and date bounds. This
makes available laboratory, medication, procedure, and other recorded evidence
inspectable without declaring it disease-specific or inferring complete
follow-up, treatment effectiveness, or functional outcomes. No rows for an
unavailable cohort are evidence of availability; use its register status.

The build proposes T2D first when supported, otherwise another supported
track-1 recorded-condition cohort. Proposed selection/fallbacks remain
pending organizer review. A second analysis reuses that membership for
recorded visit counts by year/class; an additional HbA1c coverage output
reports units and availability without applying unsupported thresholds.
If no such shared-data cohort is available, stop with the missing-support
condition rather than substituting the fictional fixture.

The independent screening fixture uses the exact
[approved rules and expected classifications](omop-sample-tracks.md).
Its evidence tables retain explicit eligibility, coverage, intent, and
completion status. A verified FIT standard concept determines the standard
clinical destination. The ten-person reference and additional isolated edge
tests must pass; aggregate proportion is derived from classifications with
the assessable-eligible denominator, not all ten people.

The Synthea-to-Gold patient crosswalk joins only the exported patient ID to
the existing Gold patient ID. Verified matches are distinguished from
unresolved entries. No fixture crosswalk exists and no new data is written
to the baseline Gold tables.

## Publication, failure, concurrency, and reset

An OMOP-controlled build marker rejects an existing lock or a refused lock
write. Run only one coordinated publisher/reset operator: filesystem helper
exclusivity still requires Fabric-runtime verification and is not claimed
to provide a distributed transactional lease. A killed build may leave that
lock and an `IN_PROGRESS` state: investigate, then use the explicit reset
procedure rather than starting a competing writer.

Every standard/companion output is recorded in `ops.output_inventory` with
its row count, Delta version, and run ID. Delta commit `userMetadata` carries
run lineage even for empty tables, without changing standard CDM schemas.
`Workshop.ready()` requires the newest state to be `COMPLETE`, a current
nonempty output inventory containing exactly the required outputs without
duplicates, and matching output versions/commit metadata.
The SQL endpoint may lag; Spark Delta metadata is authoritative.

The build records validation statuses, source reconciliation, total and
major-stage timing, CDM/ETL versions, and assessment date. Failure diagnostics
returned to assistant-facing execution contain technical identifiers rather
than raw exception strings or offending source rows. Detailed diagnostics
remain in the approved Fabric environment.

`COMPLETE` means the technical build's checks passed, not that G5 workshop
readiness or statistical/clinical adequacy is established. Final scenario
selection, fresh-install rehearsal, existing-consumer regression, second-
organizer reproduction, and capacity/concurrency acceptance remain separate.

Reset requires the exact `RESET <configured OMOP lakehouse name>` string.
Its explicit table/file allowlist never deletes a workspace, lakehouse root,
shared source/Gold table, or unrelated item. Reset is a destructive operator
action, not an automatic failure-recovery step. After reset, rerun the full
OMOP build to establish a new manifest, snapshot, and publication.
