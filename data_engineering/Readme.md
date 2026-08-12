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
cities and seeds that belong to `synthea_state`. Change the state and the
markets together, or the generated geography will contradict itself. Notebook
`01` fails rather than proceeding if the downloaded JAR does not match the
recorded checksum, and records what it used in
`Files/synthea_reference/synthea_manifest.json`.

After syncing into a new workspace:

1. Confirm all three lakehouses are schema-enabled.
2. Open `MultiAMC_Config` and activate the environment's value set.
3. Run notebooks `01` through `05` in order.
4. Confirm `GoldLakehouse.scorecard.model_validation` contains only `PASS` and
   `INFO` results, and that `run_state` is `COMPLETE`. A row of `IN_PROGRESS`
   means the last publication did not finish and the Gold tables are a mixture
   of runs.

Lakehouse tables and Files content are not stored in Git. The notebooks
recreate them in the target tenant.