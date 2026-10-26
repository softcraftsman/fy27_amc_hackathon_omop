# Athena Vocabulary Download for the OMOP Workshop

Date: October 26, 2026

## Required selections

Select these eight entries exactly as shown in Athena:

- **SNOMED**
- **LOINC**
- **RxNorm**
- **RxNorm Extension**
- **Gender**
- **Race**
- **Ethnicity**
- **CVX**

These selections cover the vocabulary needs of the six planned workshop
tracks in [omop-sample-tracks.md](omop-sample-tracks.md). Actual scenario
support still depends on the available data and documented evidence rules.

**UCUM** is present in the current uploaded package but was not shown as a
selectable entry in the supplied Athena list. Retain Athena's automatically
included OMOP supporting vocabularies and verify that UCUM remains in the
replacement package.

**ICD10**, **ICD10PCS**, and **CO-CONNECT** are not needed for the current
scope. Deselect them if they are selected; retain automatically required
dependencies.

## Optional extensions

These selections are not prerequisites for the current workshop.

| Extension | Additional Athena selections |
|---|---|
| US claims and billing | ICD10CM, ICD10PCS, CPT4, HCPCS, NDC, CMS Place of Service |
| Medication-class exploration | ATC |
| Provider-specialty analysis | NUCC, Medicare Specialty |
| Cancer registry and treatment pathways | ICDO3, NAACCR, HemOnc, Cancer Modifier |

Add optional vocabularies when the source codes or selected analyses require
them, not simply because another disease is included.

## Download and upload

1. Generate one Athena package containing the required selections and their
   supporting vocabularies.
2. Upload all files from that package together to
   `https://fuusncstorage.blob.core.windows.net/athena`.
3. Replace the previous file set as a complete package. Do not mix concept,
   relationship, ancestor, or other supporting files from different snapshots.
4. Verify the uploaded vocabulary inventory, UCUM coverage, and actual
   vocabulary version before loading.

The owner has confirmed that licensing is validated for the training-only
use. Keep the container private; authenticated Azure CLI access has been
verified.

## Replacement history and current verification

Inspection on October 26, 2026 found that the original upload contained UCUM,
CVX, and administrative vocabularies but no SNOMED, LOINC, RxNorm, or RxNorm
Extension concepts. Its vocabulary version was `v5.0 29-AUG-26`, which is
distinct from the clinical CDM schema version.

The replacement was uploaded on October 26, 2026. Checks confirmed all eight
requested vocabularies plus UCUM across 4,091,865 unique concepts. After the
relationship file was corrected at 18:23:02 UTC, all 34,435,970 relationships
referenced existing concepts. SNOMED, LOINC, RxNorm, and RxNorm Extension
relationships are now present; active `Maps to` relationships for the nine
checked vocabularies all target active standard concepts.

The replacement still reports `v5.0 29-AUG-26`. These are pre-load checks,
not proof of complete supporting-file consistency, source-code coverage,
or a completed Fabric load. Retain and validate the complete package together.

See [omop-adoption-analysis.md](omop-adoption-analysis.md) for the broader
implementation recommendation and [omop-workshop-requirements.md](omop-workshop-requirements.md)
for the remaining requirements and acceptance criteria.
