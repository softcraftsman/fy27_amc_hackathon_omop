# OMOP Adoption Analysis

Date: October 26, 2026

## Recommendation

Adopt a small, rebuildable OMOP teaching layer alongside the existing
Silver-to-Gold pipeline. Its purpose is to demonstrate standardized clinical
concepts and let participants hack sample solutions, not to deliver clinically
validated measures or a production research network.

All participants use the same organizer-provided Synthea data and the same
existing Gold layer. "Multi-AMC" describes the participating institutions,
whose number is unknown; it does not imply separate institutional datasets,
EHR integrations, or comparisons between AMC patient populations.

The environment may be erased and rebuilt for each workshop. Prioritize
repeatable setup, understandable examples, and supported scenarios over
production operations or comprehensive OMOP coverage.

## Confirmed scope and planning assumptions

| Item | Basis |
|---|---|
| Objective | Owner-confirmed: OMOP hackathon demonstration and participant-built sample solutions |
| Clinical validity | Owner-confirmed: clinical validation is not required; examples remain educational |
| Data and Gold | Owner-confirmed: the same provided Synthea dataset and existing Gold layer for all participants |
| Lifecycle | Owner-confirmed: disposable and rebuildable between workshops |
| Candidate scenarios | Owner-confirmed: assess the tracks in [omop-sample-tracks.md](omop-sample-tracks.md); difficult or unsuitable candidates may be identified and skipped |
| CDM version | Owner permits any version; recommend pinning 5.4 for the first implementation |
| Vocabulary | Owner has an Athena download obtained October 1, 2026; record its actual vocabulary version metadata rather than treating the download date as a release identifier |
| Vocabulary licensing | Owner-confirmed: licensing is already validated for the training-only use; no further licensing review is a workshop prerequisite |
| Tooling | Analysis recommendation: Spark notebooks and existing Fabric consumers first; no required ATLAS, Achilles, or Data Quality Dashboard deployment |
| Delivery constraint | Workshop date, engineering availability, and capacity budget are not yet specified; these affect scheduling and sizing, not the adoption recommendation |

## What OMOP would provide

OMOP, the Observational Medical Outcomes Partnership Common Data Model,
standardizes both table structure and clinical meaning. The existing conformed
dimensions standardize this project; OMOP provides a community standard that
other institutions can also adopt.

| Capability | Value for this project |
|---|---|
| Standard clinical concepts | Consistent representation of diagnoses, medications, procedures, and measurements using OMOP concepts and vocabularies such as SNOMED CT, RxNorm, and LOINC |
| Reusable cohorts | Define populations such as "patients with diabetes and elevated HbA1c" using concept sets and temporal rules rather than separate institution-specific code lists |
| Cross-AMC learning | Participants from different AMCs reuse the same definitions against the same synthetic data; discuss federated research as a future application, not a demonstrated result |
| Longitudinal analysis | Consistent relationships among patients, encounters, conditions, medication exposures, and outcomes |
| Research tooling | Access to OHDSI tools for cohort development, data characterization, quality assessment, and observational studies, subject to database compatibility |
| Better-grounded AI | Give agents governed clinical concepts and cohort definitions instead of relying primarily on descriptions and free-text matching |

For the hackathon, start with one supported cardiometabolic cohort and show
how its standard concepts and patient membership can be reused in a second
analysis. Include readmissions or screening only when the relevant events
and eligibility evidence are present.

OMOP would not automatically provide validated CMS measures, clinical risk
adjustment, de-identification, cross-institution patient matching, or causal
conclusions. It also would not correct limitations in synthetic source data.

## Where it fits

The project already has typed Synthea Silver tables, source-separated CMS
data, Gold quality facts, two Direct Lake models, and a Fabric IQ ontology.
Preserve those contracts initially:

```text
Bronze sources
    |
Source-separated Silver
    |                         |
Existing Gold pipeline        OMOP transformation
    |                         |
Quality facts / CMS context    Standard clinical tables + vocabularies
    |                         |
Existing models / ontology     Cohorts / research analyses
                              |
                       Selected outputs into Gold
```

A separate, schema-enabled `OMOPLakehouse` is recommended for isolation and
independent rebuilds. An `omop` schema within the existing Silver lakehouse
is a smaller alternative, but couples the lifecycles. Reset only explicitly
designated workshop OMOP artifacts and their derived outputs, not shared
Silver, existing Gold, or unrelated workspace items.

Keep public CMS facility-level results and synthetic operational/survey data
in their existing schemas. Do not force everything into OMOP or imply that
synthetic clinical events explain real CMS performance.

## Implementation approach

### 1. Profile candidate tracks and pin the standard

Start by profiling the six preparation tracks below. Prefer a T2D cohort
using recorded diagnoses and HbA1c measurements if those inputs are supported.
Add subsequent inpatient utilization only if the available encounters support
a useful example and the simplified readmission rule is documented.

Recommend CDM 5.4 as a fixed workshop target, not as a claim that it is the
latest version. It provides a defined contract for the proposed tables and
aligns with Microsoft's documented transformation target if that path is
explored later. There is no workshop requirement justifying a newer version.
Pin the CDM schema and the actual supplied vocabulary snapshot independently.

Reference: [OHDSI OMOP CDM specification](https://ohdsi.github.io/CommonDataModel/).

### 2. Map the existing Silver clinical sources

The notebooks already ingest the principal inputs:

| Current Synthea source | Likely OMOP destination |
|---|---|
| Patients | `PERSON`, `DEATH`, `LOCATION` |
| Encounters | `VISIT_OCCURRENCE` |
| Conditions | `CONDITION_OCCURRENCE`, subject to concept-domain rules |
| Medications | `DRUG_EXPOSURE` |
| Procedures | `PROCEDURE_OCCURRENCE`, subject to concept-domain rules |
| Observations | `MEASUREMENT` or `OBSERVATION`, based on mapped concept and conventions |
| Providers / organizations | `PROVIDER`, `CARE_SITE` |

Also implement `OBSERVATION_PERIOD` using a defensible coverage rule, rather
than assuming that a patient's entire lifetime is observed.

### 3. Treat terminology mapping as the main engineering work

This is more than renaming columns. Load licensed vocabularies from
[Athena](https://athena.ohdsi.org/), resolve source codes to standard concepts,
and preserve source codes and provenance.

Important controls include stable numeric IDs, source-to-OMOP crosswalks,
units, concept validity, one-to-many mappings, and explicit handling of
unmapped concepts. A source SNOMED code is not an OMOP `concept_id`.

The owner confirmed that vocabulary licensing is already validated for this
training-only use. Treat that prerequisite as satisfied within the approved
training scope; it does not require publishing the vocabulary files in the
repository. Use organizer-controlled storage.

Before loading a package, check its version metadata and coverage of the
source code systems, mappings, and units needed by the selected scenarios.
Reuse an existing package when sufficient. The corrected upload now includes
the required clinical vocabularies and passes the concept/relationship
pre-load checks summarized below; source-code coverage and the remaining
supporting-file checks still belong to implementation.

### 4. Publish and validate independently

Add transformation and validation notebooks after the relevant Silver tables
are ready. Follow the existing configuration and publication-state patterns.

Check referential integrity, dates, concept domains, mapping coverage, and
source-to-target reconciliation. These technical checks remain necessary
even though clinical certification is out of scope. Report unsupported
concepts and missing evidence explicitly rather than fabricating coverage.

Use focused notebook checks for the first workshop. Treat
[Data Quality Dashboard](https://ohdsi.github.io/DataQualityDashboard/) and
Achilles as optional extensions where supported. Do not assume ATLAS or other OHDSI tools work
unchanged against Fabric's SQL endpoint; prove connectivity, SQL compatibility,
and results-table writes first.

### 5. Connect outputs without rebuilding everything

Publish cohort membership and selected educational analytical outputs as
additive Gold tables, with crosswalks to existing patient and encounter keys.
All participants use the same baseline Gold; no institution-specific Gold
pipeline is needed. Add selected cohort/concept relationships to Fabric IQ
only when required by a chosen sample solution.

Initially leave the existing six quality facts unchanged. Rebuild individual
facts from OMOP only when reconciliation demonstrates equivalent, or
deliberately improved, behavior.

## Custom transformation or Microsoft's package?

For this repository, a small custom Spark transformation is the preferred
initial approach. It uses the existing typed CSV-derived Silver tables and
avoids introducing another ingestion framework.

Microsoft also provides
[FHIR-to-OMOP transformations](https://learn.microsoft.com/en-us/industry/healthcare/healthcare-data-solutions/omop-transformations-overview).
However, the generator currently disables patient-level FHIR export and
consolidates only Organization/Location FHIR files, so this is not a drop-in
path.

The Microsoft package is an alternative for a workshop specifically teaching
that package or FHIR-to-OMOP transformation. Its deployment and lifecycle
requirements should be checked if selected; it is not a prerequisite for
the recommended custom Spark path.

## Candidate-track suitability

These are design-level suitability assessments, not findings from profiling
the current dataset. Follow the sample-track document's adaptive-coverage
approach: retain candidate-specific eligibility/event counts, limitations,
and reference checks; no universal per-disease minimum is imposed.

| Track | Workshop recommendation | Simplify or skip when |
|---|---|---|
| 1. Cardiometabolic and kidney health | Preferred first track: start with a supported recorded-condition cohort, then add relevant laboratory trends or medication exploration | Skip disease-specific staging, risk scoring, or lab-dependent examples when required measurements, units, or dates are missing |
| 2. Hospital utilization and transitions | Good second scenario if inpatient encounters are sufficient; use explicit encounter and follow-up rules | Skip readmission comparisons when repeat encounters or follow-up are inadequate; do not present them as CMS measures |
| 3. Cancer screening and diagnostic pathways | Use the approved ten-person fictional FIT screening care-gap in the sample-track document; demonstrate eligibility, lookback rules, and evidence review | Keep the fixture separate from shared Synthea/Gold; skip other unsupported cancer candidates and do not infer eligibility or screening intent |
| 4. Behavioral health and substance use | Suitable for recorded-diagnosis cohorts, overlap, and encounter exploration | Skip symptom severity, treatment effectiveness, and unsupported outcome claims |
| 5. Pain, mobility and musculoskeletal health | Suitable for recorded conditions, procedures, and utilization | Skip functional status, pain improvement, or mobility outcomes without direct supporting observations |
| 6. Respiratory health | Suitable for asthma/COPD cohorts and supported encounter or medication examples | Skip severity staging, exacerbation labels, or lung-function analyses without supporting evidence |

Dementia remains a cross-cutting recorded-diagnosis cohort, not a claim about
caregiver burden, dependence, or cognitive function. Avoid double-counting
patients/events in overall totals when groups overlap across tracks.

The owner approved a synthetic screening example on October 26, 2026.
The sample-track document now defines a ten-person fictional FIT screening
care-gap with explicit eligibility, coverage, event evidence, and expected
results. This supplies the required preparation example without depending on
incidental Synthea screening coverage. Live-demo readiness still requires a
repeatable fixture load and classification run; the documented example alone
does not establish that readiness.

## Recommended first scope

Implement one supported cohort, the OMOP tables it needs, pinned vocabularies,
technical quality checks, and one reusable sample analysis against the shared
Synthea data. Extend to other tracks only after profiling supports them.
Do not make all six tracks, federated execution, clinical certification,
production hardening, or OHDSI application hosting prerequisites.

### Proposed workshop acceptance criteria

These are analysis recommendations, not additional owner-stated requirements:

1. A documented build can recreate the designated OMOP artifacts and derived
   sample outputs from the same source snapshot and vocabulary without
   duplicating records or changing established source-to-target identifiers.
2. At least one supported cohort has documented concept sets, simplified
   eligibility/time rules, and a runnable participant example.
3. Mapping coverage, reconciliation counts, and key/date/domain checks are
   visible; limitations and unsupported scenarios are clearly labeled.
4. Existing Gold facts and consumers retain their contracts; additions are
   isolated and use explicit key crosswalks.
5. Reset/rebuild instructions identify the exact disposable artifacts and
   preserve shared inputs and unrelated items.
6. Workshop instructions label outputs as synthetic educational examples,
   not validated clinical measures or evidence of cross-AMC differences.

### Remaining implementation inputs

The scope is sufficient to complete this adoption recommendation. The owner
uploaded the Athena snapshot to
`https://fuusncstorage.blob.core.windows.net/athena`. Authenticated Azure CLI
inspection succeeded on October 26, 2026; anonymous listing still returned
HTTP 409. Keep the container private.

The container has twelve vocabulary/support files. `VOCABULARY.csv` identifies
the snapshot as `v5.0 29-AUG-26`; this is the vocabulary version, not the
selected clinical CDM schema version. After replacement on October 26, 2026,
concept counts confirm SNOMED, LOINC, RxNorm, RxNorm Extension, UCUM, CVX,
Gender, Race, and Ethnicity are present.

The corrected relationship file contains 34,435,970 rows against 4,091,865
unique concepts, with no missing source or target concept references.
Clinical mappings are present, and active `Maps to` relationships in the
nine checked vocabularies all target active standard concepts. These checks
resolve the earlier missing-vocabulary and stale-relationship findings.
They do not yet establish supporting-file integrity, actual Silver mapping
coverage, or successful Fabric loading. Retain the complete package and pin
its file manifest; licensing is already confirmed for the training scope.

The full remaining feature contract, including all six track assessments,
the screening fixture, and implementation acceptance gates, is in
[OMOP workshop requirements](omop-workshop-requirements.md). Before
implementation, confirm the CDM/destination choice, identify the target
workshop workspace and source lakehouses, finish vocabulary checks, and
profile candidate coverage. No patient-level records need to be supplied
in the conversation.

A workshop date, engineering allocation, and Fabric capacity/concurrency
envelope are needed for a committed schedule and sizing estimate. An exact
AMC count is not needed to choose the OMOP approach, although expected
concurrent participant activity matters for capacity planning.
