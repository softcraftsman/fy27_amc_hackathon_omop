# AMC Shared Fabric Workspace

Connect one Fabric workspace to the repository directory `/fabric_workspace`.
This folder contains all source-controlled lakehouses, notebooks,
`AMC-OMOP`, both shared semantic models, and the Fabric IQ ontology.
Items are siblings so their definitions share one Git synchronization boundary.
See [modeling guidance](Modeling.md) for target binding and consumer validation.

## Environment configuration

The Variable Library provides three value sets:

- `FauxUni` for the authoring environment.
- `Established Corp` for the target tenant.
- `AMC-HDAA-DE` for the proposed fresh OMOP workshop installation. This is an
  target observed **empty at discovery**: build its baseline in the same workspace, rather
  than reading source data from another workspace. The `20261001` Synthea
  reference date is proposed for review before deployment.

The target workspace must contain schema-enabled lakehouses named
`BronzeLakehouse`, `SilverLakehouse`, and `GoldLakehouse`, plus `OMOPLakehouse`
for the optional extension. If those names or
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

1. Confirm all configured lakehouses are schema-enabled.
2. Open `AMC-OMOP` and activate the environment's value set.
3. Run notebooks `01` through `05` in order.

> **Wait about five minutes after notebook `05` before running steps 4-6.**
> Fabric syncs Delta metadata into the SQL analytics endpoint asynchronously, so
> for the first few minutes after a *successful* publication the endpoint can
> still show `publication_state` with only an `IN_PROGRESS` row and no
> `model_validation` table at all. Read literally, step 5 then tells you the run
> was killed when it in fact completed cleanly. This was observed on a live run:
> the terminal `COMPLETE` row and 131 validation rows appeared roughly four
> minutes later with no further action. If you need an immediate answer, list
> the Delta folders in OneLake directly -- OneLake is authoritative and correct
> as soon as the notebook finishes; only the SQL endpoint lags.

4. Confirm `GoldLakehouse.scorecard.model_validation` contains only `PASS` and
   `INFO` results and that `run_state` is `COMPLETE`. A `FAILED` row means the
   run stopped deliberately and the Gold tables are a mixture of runs.
   An `INFO` on a `*_uniqueness` check means the check passed but could not
   cover every row -- see `fact_grain_coverage` for how many rows were tested.
5. Confirm the newest `publication_run_id` in
   `GoldLakehouse.scorecard.publication_state` has both an `IN_PROGRESS` and a
   `COMPLETE` row. A `FAILED` row means the notebook detected a problem and
   stopped; an `IN_PROGRESS` with no terminal row means the run was killed
   before it could record an outcome **or that the endpoint has not yet caught
   up** -- re-check after a few minutes before concluding failure. In both cases
   `model_validation` may still describe the *previous* publication and must not
   be read as current. `publication_state` is append-only and is the only record
   a failed run cannot overwrite.
6. Confirm every Gold table carries that same `publication_run_id`. A table on
   an older run id was not rewritten by the last publication.

Lakehouse tables and Files content are not stored in Git. The notebooks
recreate them in the target tenant.

## Optional isolated OMOP workshop

The generated `OMOPLakehouse`, `06 - Build OMOP Workshop`, and
`07 - Explore OMOP Workshop` artifacts are additive. OMOP is disabled by default
and in both existing value sets; their baseline settings are unchanged.
`AMC-HDAA-DE` enables OMOP and sets `synthea_force_reload=false`. Repository
value-set ordering/default selection remains unchanged; the new set is appended,
not activated.

For a **fresh install after review**, deploy the entire baseline and both
existing semantic models/ontology into **the same `AMC-HDAA-DE` workspace**.
Activate the reviewed target value set there, bind notebooks to their local
lakehouses, and run `01`–`05` sequentially before `06`. Generate the initial
baseline only after review; no historical or cross-workspace data is reused.
After the baseline exists, rerun only `06` for OMOP rebuilds. `07` checks the
completed publication and displays aggregate results only.

Regenerate new artifacts after changing the OMOP implementation:

```powershell
python organizer\tools\generate_omop_artifacts.py
```

See the [OMOP deployment guide](../organizer/omop-deployment-guide.md) for
configuration, reset safeguards, and remaining runtime gates. These are local
artifacts, not evidence of live readiness. **Stop for review before deployment.**