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

Each notebook enables Lakehouse auto-binding in Git. Default lakehouses are
resolved by name, while cross-lakehouse paths are resolved at runtime through
`notebookutils.lakehouse.get`. No tenant-specific workspace or item IDs are
stored in notebook source.

After syncing into a new workspace:

1. Confirm all three lakehouses are schema-enabled.
2. Open `MultiAMC_Config` and activate the environment's value set.
3. Run notebooks `01` through `05` in order.
4. Confirm `GoldLakehouse.scorecard.model_validation` contains only `PASS`
   results.

Lakehouse tables and Files content are not stored in Git. The notebooks
recreate them in the target tenant.