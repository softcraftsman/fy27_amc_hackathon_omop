# AMC-HDAA-DE fresh platform deployment review

## Status: STOP before live deployment

Deployment tooling is implemented, **not live-deployed**. This work performed
only offline planning and mocked tests: no live apply, notebook execution,
item mutation, capacity assignment, IAM change, or network change.
The previously reported empty workspace / Active F8 is supplied discovery
evidence, not a fresh check by this implementation.

The approved scope is a **fresh whole platform in the single existing
AMC-HDAA-DE workspace**: baseline generation 01–05, isolated OMOP 06, explorer
07, both baseline shared semantic models, and the shared ontology. Fresh
generation is intentional here, unlike an additive OMOP installation into
the old source workspaces. Do not run these deployment stages concurrently.

**A separate human predeployment review and future approval remain mandatory.**
The reviewed-plan fingerprint prevents accidentally applying different local
artifacts/options; possessing a fingerprint does not constitute approval.

## Tool behavior

`organizer\tools\deploy_workshop.py`:

- Defaults to local-only planning, with no authentication, API calls, output
  files, or generated model changes. `--dry-run` makes that choice explicit.
  Before issuing a plan it calls the OMOP generator's pure `render_notebooks`
  function and compares both 06/07 sources and platform files with checked-in
  artifacts. Drift blocks review without writing anything. The review
  fingerprint includes `generate_omop_artifacts.py`, `omop_workshop.py`, and
  `omop_spark.py`, in addition to deployed artifacts/configuration.
- Requires `--apply --reviewed-plan-sha256 <fingerprint>` for every live
  mutating stage. Baseline generation additionally needs
  `--initialize-baseline`. Wrong/missing approval fingerprints fail before
  authentication/discovery.
- Discovers the exact workspace name through paged lists, rejects ambiguity,
  reads its capacity assignment, and requires an accessible Active capacity.
  It neither creates workspaces nor assigns/resumes/scales capacity.
- Provisions schema-enabled Bronze, Silver, Gold, and OMOP lakehouses using
  configured names, then the Variable Library and notebooks.
- Materializes the selected `AMC-HDAA-DE` value set into `variables.json`
  defaults while preserving every value set and settings. No undocumented
  active-value-set API is used. The target set currently pins Synthea to
  `20261001`, enables OMOP CDM 5.4, and disables forced Synthea reload.
  The date still needs final review; CMS release selection is currently unpinned.
- Adds a deployment-only read/assert cell before notebook work, retaining any
  initial future import. It checks every runtime library value against the
  reviewed materialized defaults. A subsequently selected stale/other active
  value set fails before baseline generation rather than silently redirecting
  the build. Checked-in notebook source is not edited.
- Converts native Fabric `.py` cells to supported `ipynb` definition parts.
  Markdown, cell metadata/parameter tags, notebook metadata, explicit empty
  code outputs, and null execution counts are preserved. Lakehouse dependencies
  are replaced with discovered physical IDs in the same workspace. No
  `.platform` logical ID is treated as a physical ID.
- Creates/updates only the explicit managed names. Created items receive an
  ownership description. An existing same-name item without that marker, an
  ambiguous name, or a conflicting type blocks deployment. Unrelated items are
  untouched. Existing managed notebooks must have no active jobs before
  definitions/configuration are reprovisioned.
- Uses sequential REST notebook jobs, **not** the stale baseline pipeline.
  No pipeline is deployed. Explorer 07 is provisioned but never automatically
  run. Optional 00 is supported if a future artifact generator supplies it;
  the current generator does not.
- Lists jobs before submission. It monitors an existing active/recent job
  instead of duplicating it and captures its instance ID before monitoring.
  A completed job is reused **only** when its exact job ID and deployed
  notebook/configuration revision are recorded together in the managed item's
  description. A changed definition/configuration invalidates old proof before
  updateDefinition is attempted; successful deployment records the new revision.
  Job submission records its ID/revision before monitoring. Identical
  reprovisioning retains proof and avoids unnecessary definition updates.
  A failed/cancelled job is not automatically retried.
- Performs bounded LRO/job/SQL-readiness polling and bounded transient GET
  retries. POST is never automatically retried, including after ambiguous
  transport failures. All Fabric calls, retries, and polls carry
  `x-ms-fabric-skill: spark-cli`. Azure CLI tokens remain in memory; tokens,
  response bodies, SQL rows, and notebook failure details are not printed.
- Does not alter live Git integration. All deployable definitions now reside
  under `/fabric_workspace`, suitable for one future workspace Git connection.
  The REST route deploys that same local source into one workspace.

## Gold / SQL gate and model generation

OMOP 06 and model deployment require successful latest jobs for baseline
01–05 and no active baseline job. Gold SQL endpoint discovery/polling then
requires:

1. Endpoint provisioning success and a discovered server/database.
2. Exactly one latest `scorecard.publication_state` record, `COMPLETE`, matching
   the configured Gold model version and not older than the latest 05 job.
3. Matching current-run validation with a COMPLETE publication metric and no
   FAIL/stale-run validation records.
4. Every model table/column synchronized to the SQL endpoint, with nonempty
   tables and every output row stamped with that completed publication run.

The SQL gate issues only SELECTs, reads technical metadata/aggregate checks,
and fails closed on permission problems or endpoint lag. It does not trigger
an undocumented SQL sync API. Readiness polling is capped at ten minutes (or
the shorter configured timeout); retry inspection later if synchronization
has not completed.

Baseline job success must also have current-revision proof for every notebook
01–05. A completed job from an older or unknown revision is not evidence that
new code/configuration has run. Baseline regeneration is never implicit.

Only after this gate does the tool call the existing
`generate_shared_platform.py` functions. It redirects the generator's
`MODELING_ROOT` into a unique, project-local scratch folder, supplies the
complete discovered workspace / Gold item / SQL server / database target,
deploys TMDL semantic models and ontology parts, then removes its scratch
folder. Checked-in modeling items under `fabric_workspace` are not regenerated
or overwritten by REST deployment.
Ontology bindings and contextualizations point to the fresh Gold item in the
same workspace. These are the existing baseline consumers, not new OMOP
models/relationships.

## Commands

Run from `C:\Fabric\fy27_amc_hackathon_omop`.

### Review now: no writes

```powershell
python -B organizer\tools\deploy_workshop.py --dry-run
python -B organizer\tools\deploy_workshop.py --stage all --initialize-baseline --dry-run
```

Optional **read-only live** discovery (not executed as part of this work):

```powershell
python -B organizer\tools\deploy_workshop.py --inspect
```

Stop here for human approval. Review target names, empty-workspace expectation,
active capacity/SKU, population/markets, proposed reference date, unpinned CMS
release policy, runtime Athena access, and stage fingerprints. Inspect the
materialized target defaults in the prepared value set. Any artifact or
relevant option change invalidates the previous fingerprint.

### Future approved apply: staged, not executed

Replace each placeholder with the fingerprint printed by the preceding
reviewed plan command. Do not blindly pipe a newly computed fingerprint into
an apply command.

```powershell
# Provision four lakehouses, configuration/defaults, and notebooks only.
python -B organizer\tools\deploy_workshop.py --stage provision --dry-run
python -B organizer\tools\deploy_workshop.py --stage provision --apply --reviewed-plan-sha256 "<reviewed-provision-fingerprint>"

# Explicitly generate the fresh baseline, sequentially 01 through 05.
python -B organizer\tools\deploy_workshop.py --stage baseline --initialize-baseline --dry-run
python -B organizer\tools\deploy_workshop.py --stage baseline --initialize-baseline --apply --reviewed-plan-sha256 "<reviewed-baseline-fingerprint>"

# Read-only COMPLETE/SQL synchronization inspection before OMOP/consumers.
python -B organizer\tools\deploy_workshop.py --stage models --inspect

# Run only 06, after baseline and Gold/SQL readiness.
python -B organizer\tools\deploy_workshop.py --stage omop --dry-run
python -B organizer\tools\deploy_workshop.py --stage omop --apply --reviewed-plan-sha256 "<reviewed-omop-fingerprint>"

# Generate/deploy both shared semantic models and ontology after the Gold gate.
python -B organizer\tools\deploy_workshop.py --stage models --dry-run
python -B organizer\tools\deploy_workshop.py --stage models --apply --reviewed-plan-sha256 "<reviewed-models-fingerprint>"
```

Alternatively, after reviewing the full-plan fingerprint and receiving explicit
approval for all stages:

```powershell
python -B organizer\tools\deploy_workshop.py --stage all --initialize-baseline --apply --reviewed-plan-sha256 "<reviewed-all-fingerprint>"
```

Default timeout is 1,800 seconds per notebook/control-plane operation.
`--timeout-seconds 7200` raises the notebook deadline; include exactly the same
option during planning/review and apply. Timeouts do not cancel remote jobs.
The tool prints captured job IDs even when a stage fails.

For a reviewed failed-job recovery, wait at least five minutes, diagnose first,
then add `--retry-failed-jobs` to **both** a new plan and its approved apply
command. Recent failures still block.

After a reviewed definition/configuration update, reprovision first.
For OMOP 06, an old successful job without current-revision proof causes a
**new** job on the next approved OMOP invocation once the five-minute recent-job
window has passed. A current active/recent unproven job is monitored, never
duplicated, but cannot be credited to the new revision; an unproven recent
completed job blocks until the cooldown expires.

For baseline 01–05, historical success without current-revision proof instead
fails closed. Only a separately reviewed command with **both**
`--initialize-baseline --rerun-baseline` can regenerate those stale/unproven
baseline successes. These flags must appear in the plan and its approved apply:

```powershell
python -B organizer\tools\deploy_workshop.py --stage baseline --initialize-baseline --rerun-baseline --dry-run
python -B organizer\tools\deploy_workshop.py --stage baseline --initialize-baseline --rerun-baseline --apply --reviewed-plan-sha256 "<reviewed-baseline-rerun-fingerprint>"
```

The revision conservatively includes the entire deployed Variable Library,
so even an OMOP-only configuration change can invalidate baseline proof.
Review that situation instead of assuming baseline reruns are harmless.
Existing managed items created by earlier tool versions have no proof and
require this explicit baseline recovery path. No reset/delete is implemented.

## Prerequisites, constraints, and remaining live evidence

- Azure CLI already signed in to the intended tenant; sufficient Fabric
  permissions and active supported capacity. No login/IAM setup is performed.
- SQL gating requires `pyodbc` and Microsoft ODBC Driver 18 for SQL Server,
  plus existing Entra SQL access/network reachability. Missing dependencies
  block the gate; no packages were installed by this work.
- Notebook validation uses `nbformat` if already installed; otherwise the
  conversion constructs the supported standard envelope with explicit fields.
- Athena remains private. The current 06 runner obtains an Entra storage token
  through `notebookutils.credentials.getToken("storage")`, performs authenticated
  read-only downloads to OMOP Files, and must fail on denial. Deployment does
  not grant permissions, expose the container, create SAS credentials, or
  change networking. Propose any required IAM/network change separately.
- No transactional rollback or remote deployment lock is claimed. A failure
  can leave successfully provisioned managed items or completed earlier stages.
  Reinspect before resuming; never launch concurrent deployment processes.
  Revision/job proof assumes this tool is the exclusive writer of its managed
  definitions and description metadata. Do not manually edit those artifacts
  behind its revision records. A failed metadata write after job submission
  preserves the captured ID but cannot establish reusable completion proof.
- Live notebook correctness, runtime Athena access, SQL visibility timing,
  semantic model credentials/queryability, ontology service availability,
  actual F8 execution times, OMOP completion/fixtures/cohort selection, and
  end-to-end consumer regression still require the approved live rehearsal.
  An item-definition success is not a claim of refreshed/query-validated models.

## Verification performed

```powershell
python -B -m unittest discover -s organizer\tools\tests -p test_deploy_workshop.py -v
python -B organizer\tools\deploy_workshop.py --stage all --initialize-baseline --dry-run
```

Twenty-four focused tests passed. Tests use fake transports/workspace/jobs/SQL
only. They cover no-write defaults and approval blocking; paged discovery,
skill attribution on retry/LRO polls, host-bound continuation protection,
bounded polling/no POST retry; selected defaults and exact notebook envelope;
active capacity/ownership guards, schema-enabled idempotent provisioning,
runtime active-set mismatch rejection before writes,
physical dependency binding, sequential/deduplicated jobs, explicit old-failure
recovery; source/artifact drift rejection and source-inclusive fingerprints;
revision-bound reuse, new OMOP jobs after changed deployed definitions,
explicit baseline recovery after configuration changes, unproven-active-job
monitoring without false reuse; COMPLETE/current-run/SQL-column gates; and generated consumer
bindings with unchanged checked-in modeling artifacts and scratch cleanup.

No live deployment or live execution evidence is claimed.
