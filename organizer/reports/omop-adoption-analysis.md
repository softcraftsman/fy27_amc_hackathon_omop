# OMOP Adoption Analysis

Date: October 26, 2026

## Recommendation

OMOP would add a standardized clinical research layer to this project, not
replace the existing quality-reporting model. Its strongest value is making
clinical definitions and analyses reusable across academic medical centers,
even when their source EHRs and coding systems differ.

Introduce it alongside the current Silver-to-Gold pipeline, initially using
Synthea.

## What OMOP would provide

OMOP, the Observational Medical Outcomes Partnership Common Data Model,
standardizes both table structure and clinical meaning. The existing conformed
dimensions standardize this project; OMOP provides a community standard that
other institutions can also adopt.

| Capability | Value for this project |
|---|---|
| Standard clinical concepts | Consistent representation of diagnoses, medications, procedures, and measurements using OMOP concepts and vocabularies such as SNOMED CT, RxNorm, and LOINC |
| Reusable cohorts | Define populations such as "patients with diabetes and elevated HbA1c" using concept sets and temporal rules rather than separate institution-specific code lists |
| Cross-AMC research | Execute the same study logic at participating institutions and share approved aggregate results rather than centralizing patient records |
| Longitudinal analysis | Consistent relationships among patients, encounters, conditions, medication exposures, and outcomes |
| Research tooling | Access to OHDSI tools for cohort development, data characterization, quality assessment, and observational studies, subject to database compatibility |
| Better-grounded AI | Give agents governed clinical concepts and cohort definitions instead of relying primarily on descriptions and free-text matching |

For the hackathon, the most compelling demonstration would be one clinically
defined cohort reused across readmissions, mortality, and preventive-care
analyses.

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
independent refresh/versioning. An `omop` schema within the existing Silver
lakehouse is a smaller alternative, but couples the lifecycles.

Keep public CMS facility-level results and synthetic operational/survey data
in their existing schemas. Do not force everything into OMOP or imply that
synthetic clinical events explain real CMS performance.

## Implementation approach

### 1. Pick one use case and pin the standard

Start with diabetes-related readmission analysis: identify a cohort using
diagnoses and laboratory results, then analyze subsequent inpatient utilization
with an explicit readmission definition.

As of this analysis, OHDSI identifies CDM 5.5 as its current version;
Microsoft's documented Fabric healthcare implementation targets 5.4. Choose
based on the transformation path and required tools, then pin both the CDM
and vocabulary release.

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

Vocabulary licensing and redistribution terms must be checked individually.
Do not assume all vocabulary downloads can be committed to this repository.

### 4. Publish and validate independently

Add transformation and validation notebooks after the relevant Silver tables
are ready. Follow the existing configuration and publication-state patterns.

Check referential integrity, dates, concept domains, mapping coverage, and
source-to-target reconciliation. Use
[Data Quality Dashboard](https://ohdsi.github.io/DataQualityDashboard/) and
Achilles where supported. Do not assume ATLAS or other OHDSI tools work
unchanged against Fabric's SQL endpoint; prove connectivity, SQL compatibility,
and results-table writes first.

### 5. Connect outputs without rebuilding everything

Publish cohort membership and approved analytical outputs into Gold, with
crosswalks to existing patient and encounter keys. Add selected cohort/concept
relationships to Fabric IQ.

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

There is also a deployment consideration: since October 1, 2026, new customers
must use Microsoft's downloadable, customer-managed healthcare solution
package, rather than newly deploying the managed solution. Microsoft's
overview states that support for the current managed solution ends on
December 31, 2027.

## Recommended first scope

Implement one clinical cohort, the OMOP tables it needs, pinned vocabularies,
quality checks, and one comparison across synthetic AMC populations. This
demonstrates the interoperability benefit without putting the existing
hackathon platform through a wholesale redesign.
