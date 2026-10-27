# OMOP workshop: review and fresh-install guide

**Status: local implementation only. Stop for review before deployment.**
No Fabric mutation, baseline generation, storage permission change, networking
change, model deployment, or live-readiness claim is authorized by this guide.

## Review scope and configuration

`AMC-HDAA-DE` was empty at read-only discovery. The approved installation places all data engineering,
both existing semantic models, and the existing ontology in that **same
workspace**. Create its baseline after review; do not copy business rows or
reuse cross-workspace sources. Model/ontology contracts are unchanged.

The new value set is appended, not activated. Existing active/default selection
and baseline values are unchanged. Proposed target overrides:

| Variable | Target value |
|---|---|
| `environment_name` | `AMC-HDAA-DE` |
| `omop_enabled` | Boolean `true` (default and existing sets: `false`) |
| `omop_lakehouse_name` | `OMOPLakehouse` |
| `omop_cdm_version` | `5.4` |
| `omop_vocabulary_version` | `v5.0 29-AUG-26` |
| `omop_athena_url` | Unsigned private Athena container URL |
| `omop_assessment_date` | Empty: auto-pin from the first Silver snapshot |
| `synthea_force_reload` | Boolean `false` |
| `synthea_reference_date` | **Proposed** `20261001`; confirm before deployment |

CDM and vocabulary versions are independent. The fixture always uses October 1,
2026; the shared-data assessment date is separately pinned. CMS release remains
unpinned unless the organizer selects an observed release before generation.
Do not claim complete baseline reproducibility while that input is unpinned.
No credentials, SAS query strings, tokens, or signed URLs belong in this library.

## Post-review build order

1. Review configuration, mappings, artifact/reset allowlists, runtime identity,
   capacity, and delivery envelope. Approve deployment separately.
2. Provision/sync schema-enabled local `BronzeLakehouse`, `SilverLakehouse`,
   `GoldLakehouse`, and `OMOPLakehouse` (`dbo` default). Use deployment tooling
   to resolve fresh physical IDs; `.platform` UUID5 IDs are logical only.
3. Use the [review-first REST deployment tool](reports/omop-deployment-plan.md)
   to materialize reviewed target values into deployed library defaults and
   bind fresh physical lakehouse IDs. Its injected runtime assertion rejects
   a conflicting active set. For a separately reviewed manual UI installation,
   activate the reviewed target value set and resolve bindings explicitly.
   Checked-in `06`/`07` definitions intentionally have blank physical IDs.
4. Run existing notebooks `01`, `02`, `03`, `04`, `05` sequentially to build
   this workspace's initial baseline. `synthea_force_reload=false` prevents
   forced regeneration when baseline inputs already exist; inspect source
   provenance rather than treating this flag as permission to overwrite data.
5. Verify baseline Gold's completed publication/validation before OMOP. Deploy
   and bind both baseline models and ontology to this same workspace following
   their existing deployment contracts; never substitute remote sources.
6. Prove private Athena read access from the Fabric runtime using its existing
   authenticated identity. CLI access alone is insufficient. Notebook `06`
   performs an authenticated, metadata-only access preflight before any build
   writes. HTTP 403 stops with a reminder to enable **Public network access**
   on the configured storage account under **Azure Portal > Networking** and
   allow the Fabric runtime. Any network change is a manual organizer action;
   the notebook does not change IAM, networking, or connections. Keep anonymous
   blob access disabled. An approved private endpoint is an alternative.
   A successful preflight does not guarantee subsequent downloads will succeed.
7. Run `06 - Build OMOP Workshop` with `stage="build"` (the default). It embeds
   reviewed sources; no uploaded wheel, resource packaging, or `%pip` is needed.
   The first build fingerprints all twelve files and pins Silver Delta versions.
8. Run `07 - Explore OMOP Workshop`. It invokes `ready()` before all reads and
   displays candidate-level aggregates, selected-cohort utilization/lab coverage,
   and the isolated fixture summary/proportion only. No patient/event display.
9. Review proposed scenario selection/fallbacks, all-candidate limitations,
   baseline regression, rebuild/interruption behavior, and capacity timings.
   Local syntax checks do not satisfy live gates G1–G5.

There is deliberately no new all-in-one initializer. Explicit sequential runs
avoid unproven cross-default-lakehouse reference-session behavior and keep
baseline generation separate from repeatable OMOP-only builds.

## Output and safety contract

Standard-shaped CDM outputs live in `cdm`; Athena standard/support package data
in `vocab`; concept sets, cohorts, crosswalks, and readiness in `workshop`;
standalone fictional data in `fixture`; inventory, checks, and independent
publication state in `ops`. Companions are extensions, not additional standard
CDM tables. See `omop_workshop.py` for typed schemas and definitions and
`omop_spark.py` for source mapping and exact reset allowlists.

`workshop.person_crosswalk` relates Synthea identifiers to OMOP people;
`gold_patient_crosswalk` links only verified existing Gold source identifiers.
The fixture has its own ID namespace, never invented Synthea/Gold links.
`cohort_membership` is track/candidate/person grain; `cohort_evidence` preserves
source-event linkage. Overall totals use unique people/events across overlaps.
Utilization groups selected membership by calendar year and recorded visit
class. Absence of an event never proves complete history or a clinical outcome.

Consumers must call `ready()` and use the matching completed run, not a stale
validation table. `IN_PROGRESS`, `COMPLETE`, and `FAILED` are independent
publication states. SQL endpoint metadata can lag authoritative Spark/Delta;
check lag before rerunning a successful build.

Athena concepts are keyed by `concept_id`. Multiple concepts may reuse a
`(vocabulary_id, concept_code)` pair; `concept_code_reuse` records the number of
active reused-code groups as `INFO` without dropping or choosing concept rows.
Duplicate concept IDs, missing required fields, and broken references remain
blocking errors. Build errors include failed check identifiers and counts, never
raw row-bearing exception messages.

Synthea organization exports can repeat shared organizations across markets
with different run-scoped revenue/utilization totals. OMOP care-site creation
consolidates identical mapped care-site payloads, not arbitrary rows by ID.
Conflicting mapped attributes for the same care-site ID still fail uniqueness.
The source tables, their run-scoped statistics, and their pinned versions are
not changed.

Source events whose end timestamp precedes their start are quarantined before
terminology mapping. `workshop.event_quarantine` retains original timestamps,
source table/event linkage, person/visit linkage, reason, and run ID inside
Fabric; it is not displayed in notebook `07`. No source dates are swapped,
clamped, or rewritten. Quarantined events do not enter standard clinical tables,
event evidence, or cohort calculations.

`ops.event_quality` reconciles raw, deduplicated, accepted, and quarantined source
event counts, including sources with no accepted events. The source-specific
reconciliation tables also carry accepted/quarantined counts. Notebook `07`
shows aggregate exclusion counts before its cohort analyses. Published OMOP
date-order checks remain blocking. Correcting source dates through a separately
reviewed refresh is an alternative; quarantine is not a clinical correction.

Expected fictional FIT totals: **3 up to date, 2 potential gaps, 3 unknown,
2 not eligible**. Potential-gap proportion: **2/5 = 40%** among assessable
eligible people. These are educational fixture reference results, not observed
live results or clinical recommendations.

## Explicit reset and troubleshooting

Investigate failed/partial runs or an existing lock in approved Fabric
diagnostics without exporting rows or exception details to assistant output.
Never reset automatically on error.

To deliberately discard OMOP state, run `06` with `stage="reset"` and exact
`reset_confirmation="RESET OMOPLakehouse"` (substitute the configured name).
The runtime deletes only explicit allowlisted OMOP tables, downloaded package
files, manifest/snapshot, and build lock. It never deletes a lakehouse root,
shared Silver/Gold inputs, or unrelated artifacts. Inspect the allowlist in
`Workshop.reset` before execution; reset also removes pins, so obtain review
before accepting changed inputs. Reset does **not** rebuild automatically.
Run a separate `stage="build"` only after inspecting the reset outcome.

Wrong version/binding, missing sources, changed fingerprints, structural errors,
or no supported shared-data cohort fail closed. Do not bypass checks or replace
the required shared-data cohort with the fixture. Keep measured limitations
visible and record organizer selection before advertising a live scenario.

## Regeneration and local validation

From the repository root:

```powershell
python organizer\tools\generate_omop_artifacts.py
python -B -m unittest discover -s organizer\tools\tests -v
python -B organizer\tools\verify_platform.py
python -B organizer\tools\deploy_workshop.py --stage all --initialize-baseline --dry-run
```

The deterministic generator embeds both source modules into `06` and `07`,
hoists future imports and removes only the local `from omop_workshop import`
dependency using AST source ranges. Ordinary definitions and the runtime class
remain visible with Markdown navigation. It compiles generated Python and checks
undefined global references against the Fabric-provided globals before saving.
Regeneration only appends missing configuration definitions/overrides; it
preserves reviewed defaults, existing target settings, and custom override
metadata. Initial target settings in this guide are proposals for first
creation, not values that regeneration forces back onto a reviewed target.
Deployment drift checks can call `render_notebooks()` to obtain expected
platform/source text without writing files.
Regenerate after implementation changes and run the independently maintained
OMOP tests. Deployment, runtime access, aggregate reconciliation, regression,
performance, and second-organizer rehearsal remain separate acceptance work.

The integrated local suite passed **62 tests**, and the existing platform
verifier passed **163 checks**. Local Spark 4.1.1 / Python 3.12 / Java 21
execution includes actual transformations over fabricated frames, not a live
Fabric run. Runtime compatibility, private storage access, and workshop
readiness remain unverified until the separately approved deployment/rehearsal.
