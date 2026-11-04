# OneLake DICOM teaching sample

This optional organizer extension stores original synthetic DICOM files in a
separate, schema-enabled `AMC_Imaging_Sample` lakehouse. It uses OneLake and Delta
tables only: **no Azure Health Data Services or DICOM service is required**.
It does not modify the existing Silver, OMOP, semantic model, ontology, or labs.

## What the sample represents

The source is the [MITRE Synthea Coherent Data Set](https://registry.opendata.aws/synthea-coherent-data/),
licensed CC-BY-4.0. Attribution is retained in the package manifest; see
[Walonoski et al., Electronics 2022, 11(8), 1199](https://doi.org/10.3390/electronics11081199).
The initial selection contains three DICOM files totaling 100,725,010 bytes.
They are three sample studies with modality `OT` (Other), not a CT/MR cohort.
Only selected objects are downloaded; the full archive is not needed.

The Coherent population is **different from the existing generated workshop
population**. Consequently, these are stable teaching associations to existing
Synthea imaging records, people, and visits, **not authentic patient matches**.
Every linkage is labeled `association_kind = 'demonstration_association'` and
`clinical_match = false`. Names, dates, modality, diagnosis, and findings are
not matched or asserted to agree. No fuzzy matching is performed.

Original bytes, UIDs, and synthetic headers are preserved. This is not a DICOM
de-identification pipeline; do not substitute real clinical files. Extracted
metadata excludes names, birth dates, accession numbers, free text, and private
tags. Source patient identifiers are namespace-hashed.

## Deploy and synchronize

Run from the repository root with Python and Azure CLI signed into the workshop
tenant. The account needs Fabric item creation/execution and OneLake write
access in the target workspace.

```powershell
python -m pip install -r organizer\tools\requirements-imaging.txt

# Local plan and notebook generation only; no tenant writes or sample download.
python organizer\tools\imaging_setup.py

# Download/validate the pinned sample, deploy, execute, and verify aggregate output.
python organizer\tools\imaging_setup.py --workspace AMC-HDAA-DE --apply --run
```

`--apply` without `--run` stages and deploys without executing the notebook.
Selection is pinned in the ignored `.workspace\dicom-sample` directory; reruns
verify local checksums and refuse missing/changed files. Use `--source-directory`
with a new local directory to deliberately select another package.
The deployment cap is 10 objects and 128 MiB total; current object sizes mean
fewer than 10 can fit. A requested count that cannot fit fails rather than
silently reducing the sample.

The organizer notebook is `09 - Sync DICOM Teaching Sample`. It installs
`pydicom==3.0.1`; its default parameters refuse unreviewed execution. The deployment
script supplies discovered lakehouse IDs and explicitly approves demonstration
associations. Uploads are verified by size and SHA-256 readback.

## Storage and publication

Original files and attribution manifest live under
`Files/imaging/packages/<package_id>/`. DICOM filenames are hashes.

| Delta table in `imaging` | Contents |
|---|---|
| `instance` | Allowlisted technical fields, checksum, pixel decode status, original-file URI |
| `series` | Sample instance/frame counts per series |
| `study` | Sample series/instance/frame counts per study |
| `linkage` | Explicit demonstration links to existing imaging/person/visit keys |
| `quarantine` | Checksums and bounded rejection reasons |
| `sync_state` | Current published snapshot, pinned source versions, aggregate summary |

**Always filter each consumer table to `sync_state.snapshot_id`.** For example:

```sql
SELECT COUNT(*) AS demonstration_links
FROM imaging.linkage AS l
JOIN imaging.sync_state AS s ON l.snapshot_id = s.snapshot_id
WHERE l.association_kind = 'demonstration_association'
  AND l.clinical_match = false;
```

Previous snapshots remain available; an interrupted run may leave an unpublished
snapshot. The pointer is published last, after readback checks and confirmation
that source Delta versions did not change. Counts describe only the imported
sample, not complete source studies or series.

The source contract reads Silver `synthea.imaging_studies`, OMOP
`workshop.person_crosswalk`, `workshop.visit_crosswalk`, `cdm.visit_occurrence`,
and `ops.publication_state`. OMOP must be published `COMPLETE`. Links must resolve
to a visit belonging to the selected person. Existing associations are retained;
target drift stops publication instead of silently reassigning them.

## Reruns and recovery

An unchanged package, source versions, and notebook revision reuse the published
snapshot without duplicating metadata or reassigning studies. Aggregate results
are written to `Files/imaging/summary.json`. Row-safe execution stages and exception
class/stack locations are written to `Files/imaging/progress.json`; no exception
messages, local variable values, or patient rows are included.

Only one sync may run at a time. Recent jobs are monitored rather than duplicated;
wait at least five minutes before deliberately requesting another completed run.
The local `job-receipt.json` prevents automatic retries after failures or ambiguous
submission. Inspect Fabric run history and the progress file first. Archive that
specific receipt only after confirming the old run is terminal and that no other
imaging run is active.

`Files/imaging/sync.lock` uses conditional creation. Normal completion or a caught
failure removes it. A terminated session can leave it behind: confirm there is
no active imaging run before removing this exact lock file. Never delete the
package directory or existing published tables as a routine retry step.

Invalid or unsupported files and inconsistent UID families are quarantined.
A fully rejected package leaves publication unchanged. Fixing associations or
changing source versions creates a new snapshot; it never rewrites baseline data.

This extension supplies storage, metadata, and teaching linkage only. It does not
provide a diagnostic viewer, DICOMweb endpoint, clinical matching, image-derived
findings, or Power BI/ontology integration.

Learn more: [OneLake access APIs](https://learn.microsoft.com/fabric/onelake/onelake-access-api),
[lakehouse schemas](https://learn.microsoft.com/fabric/data-engineering/lakehouse-schemas),
and [Fabric notebook execution APIs](https://learn.microsoft.com/fabric/data-engineering/notebook-public-api).
