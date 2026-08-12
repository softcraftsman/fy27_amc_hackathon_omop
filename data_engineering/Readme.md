# Multi-AMC Data Engineering

This folder contains the source-controlled Fabric lakehouses, notebooks, and
`MultiAMC_Config` Variable Library for the Multi-AMC medallion pipeline.

## Environment configuration

The Variable Library provides two value sets:

- `FauxUni` for the authoring environment.
- `Established Corp` for the target tenant.

The target workspace must contain schema-enabled lakehouses named
`BronzeLakehouse`, `SilverLakehouse`, and `GoldLakehouse`. If those names or
runtime settings differ, change only the target value set.

All three lakehouses are resolved at runtime from the Variable Library through
`notebookutils.lakehouse.get`, so `bronze_lakehouse_name`,
`silver_lakehouse_name`, and `gold_lakehouse_name` all take effect. The Git
default-lakehouse binding on each notebook is a convenience for interactive
authoring; it is not what the pipeline writes through. No tenant-specific
workspace or item IDs are stored in notebook source.

Reproducibility is pinned in the same value set. `synthea_release` and
`synthea_jar_sha256` fix the generator build, and `synthea_markets` carries the
cities and seeds that belong to `synthea_state`. Set `synthea_state` and
`synthea_state_abbreviation` together with `synthea_markets`, or the generated
geography will contradict itself; `synthea_health_systems` names the parent
systems the markets roll up to. Synthea seeds the patient and clinician streams
separately, so notebook `01` passes `-cs` as well as `-s`, and
`synthea_reference_date` pins the simulation end date when it is set. Leave it
empty to generate up to today. Notebook `01` fails rather than proceeding if the
downloaded JAR does not match the recorded checksum, or if the cluster's Java
runtime is older than the release requires, and records what it used in
`Files/synthea_reference/synthea_manifest.json`.

`synthea_release` is pinned to a build that runs on Java 11 because that is what
Fabric Runtime 1.3 ships. Later Synthea releases require Java 17 and will not
start. Raise the pin only alongside a runtime that supports it.

CMS is the other moving input. Notebook `03` always fetches whatever CMS is
currently publishing, so a re-run after CMS republishes silently changes the
data underneath a model teams are already building on. Set `cms_release_pin` to
the release date prefix in use before the event starts. Notebook `03` then stops
with the old and new release in the message instead of ingesting the new one.
Clear it, or move it forward, to accept a new release deliberately, and rerun
notebooks `03` through `05` together so Silver and Gold agree.

After syncing into a new workspace:

1. Confirm all three lakehouses are schema-enabled.
2. Open `MultiAMC_Config` and activate the environment's value set.
3. Run notebooks `01` through `05` in order.
4. Confirm `GoldLakehouse.scorecard.model_validation` contains only `PASS` and
   `INFO` results and that `run_state` is `COMPLETE`. A `FAILED` row means the
   run stopped deliberately and the Gold tables are a mixture of runs.
5. Confirm the newest `publication_run_id` in
   `GoldLakehouse.scorecard.publication_state` has both an `IN_PROGRESS` and a
   `COMPLETE` row. A `FAILED` row means the notebook detected a problem and
   stopped; an `IN_PROGRESS` with no terminal row means the run was killed
   before it could record an outcome. In both cases `model_validation` may
   still describe the *previous* publication and must not be read as current.
   `publication_state` is append-only and is the only record a failed run
   cannot overwrite.
6. Confirm every Gold table carries that same `publication_run_id`. A table on
   an older run id was not rewritten by the last publication.

Lakehouse tables and Files content are not stored in Git. The notebooks
recreate them in the target tenant.