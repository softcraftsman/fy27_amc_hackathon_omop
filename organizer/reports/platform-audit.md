# Multi-AMC Fabric Platform — Audit and Remediation Report

**Repository:** `softcraftsman/fy27_amc_hackathon`
**Branch:** `audit/first-pass`
**Baseline commit:** `5b95efa`
**Remediation commits:** `c4d3ef2`, `6d4fe01`, `130d93a`, `0d51131`,
`a1d8eb1`, `6af232c`, `249e1f4`, `09610d2`, `7646d88`
**Scope:** 5 PySpark notebooks, 1 artifact generator, 2 Direct Lake semantic
models, 1 Fabric IQ ontology, 1 Variable Library, 3 lakehouses, repository
tooling and documentation.

**Historical layout:** paths below refer to the audited two-directory layout.
Current deployable items share [`fabric_workspace`](../../fabric_workspace/Readme.md);
the former modeling readme is now
[`fabric_workspace/Modeling.md`](../../fabric_workspace/Modeling.md).
Current generator verification renders into scratch storage rather than
replacing/restoring the workspace tree.

---

## 1. Executive verdict

The platform is **structurally sound and now deployable**, but it shipped with
defects that would have produced *confidently wrong healthcare quality numbers*
rather than visible failures. That is the important distinction: almost nothing
here crashed. The platform would have run end to end, published a green
validation table, and handed six teams a model containing fabricated star
ratings, retroactively-applied risk scores, a mortality rate computed without
its control population, and preventive-care measures with no clinical time
window.

Two verdicts, kept separate as the plan required:

| Question | Verdict |
|---|---|
| Is the dimensional model structurally valid? | **Yes.** It is a fact constellation with nine conformed dimensions and one intentional snowflake edge (Facility → Organization). Each fact is star-shaped. The one genuine structural defect — a disconnected `dim_payer` — is fixed. |
| Can a fresh tenant deploy and operate it safely? | **Now yes, with caveats.** Tenant bindings are parameterized, both environments are fully configured, external sources are pinned, and publication is self-policing. The remaining caveats are live-tenant concerns that cannot be settled from source (§6). |

**Confidence: Medium-High.** Every finding below is proven from source and
verified by a 115-check automated suite plus six independent adversarial
reviews across three rounds. It is *not* High because PySpark, Java, and a live
Fabric tenant were unavailable, so no notebook has been executed end to end. §6
lists exactly what a first live run must confirm.

---

## 1b. What the later review rounds changed

The verdict above was first written after one adversarial round. Two further
rounds materially changed it, and the changes are worth stating plainly because
they are the strongest evidence in this report about how much assurance static
verification can carry.

**Round 2 found two Critical data defects that the platform would have hit on
its own data.** `dim_payer.payer_key` and `dim_facility.facility_key` were both
non-unique, because Synthea exports organizations and payers once per market run
with differing per-run financials, so a full-row `dropDuplicates()` could never
collapse them. The uniqueness gate added in the *first* remediation round would
have aborted the Gold build on the first live run. The audit had rated payer
uniqueness a live-check item; it was in fact a proven defect, discoverable from
source, and the mechanism is now reproduced in a SQL replay (§5).

**Round 3 found that a remediation commit had itself introduced a fatal
defect.** Notebook 01 called `datetime.now(timezone.utc)` without importing
either name, in a block that runs after every Synthea market run and before any
Bronze upload. Notebook 01 had **no successful path**, and therefore notebooks
02-05 had no input. The verification harness reported `OK 112 checks passed`
against it, because `compileall` and `ast.parse` prove only that a file is
syntactically valid — which a `NameError` is.

That is the single most important lesson in this report: **a green suite is only
as good as the failure classes it can actually see.** Two gates were added in
response, both proven by mutation testing to fail when their defect is
reintroduced:

- an undefined-name gate (pyflakes, allow-listing only the globals Fabric
  injects), and
- a `CONFIG.<name>` gate cross-checking every configuration reference against
  the Variable Library, since `CONFIG.does_not_exist` parses cleanly and passes
  the undefined-name gate too.

**Round 2 also proved three of the newly-added regression checks were
tautological** — they passed against code with the fix reverted. All four
structural checks were rewritten as AST assertions on the operations
themselves, and a mutation harness now confirms each one fails when its fix is
removed. A check that cannot fail is worse than no check, because it reports
assurance the platform has not earned.

---

## 2. What the audit corrected about itself

An audit that only accumulates findings is not trustworthy. Three independent
reviewers were run against the original findings *before* any code was changed,
specifically to disprove them. Five claims did not survive:

| Original claim | Outcome |
|---|---|
| TMDL/notebook schema drift exists | **Wrong.** The generator matched notebook output 1:1. No drift existed. |
| Auto time intelligence is misconfigured | **Overstated.** `__PBI_TimeIntelligenceEnabled = 0` is correct practice. Only the missing `dataCategory: Time` and `sortByColumn` were real. |
| The weighting deviation is undisclosed | **Overstated.** It is disclosed in `cms-stars-guidance.md:45-49`. Only the Preventive-Care-as-sixth-group inconsistency was a real defect. |
| `risk_adjusted_mortality` is miscalculated | **Overstated.** The residual is defensible; the naming is merely imprecise. |
| `dim_provider` join fans out | **Wrong.** `service_line_mapping` is one row per specialty. |

One finding was deliberately **not acted on**: flattening the Facility →
Organization snowflake. `dim_organization` is intentional and the ontology
depends on it. Removing it would have been damage disguised as a fix.

The reviewers also found **five defects the original audit missed entirely**,
including the single highest-impact data bug in the repository (§3, A1).

---

## 3. Findings and remediation, by severity

Every finding below is proven from source. Impact is stated in terms of what a
hackathon team would have seen.

### PX — Found in later rounds; would have stopped the event

**PX-1 · Notebook 01 could never complete** — `01 - Generate Synthea Data`
`datetime.now(timezone.utc)` was called in the completion-sentinel block with
neither `datetime` nor `timezone` imported. The call sits after every Synthea
market run and before the three Bronze uploads, so a fresh run burned the full
generation time and then raised `NameError` before writing anything. Because the
sentinel was never written, the next run could not take the reuse path either —
it regenerated and failed identically. No data would have reached Bronze, and
notebooks 02-05 would have had no input.
*Severity:* Critical. This was introduced by an earlier remediation commit, not
present in the original repository.
*Fixed:* import added; plus a pyflakes-backed undefined-name gate that
allow-lists only Fabric-injected globals (`spark`, `sc`, `notebookutils`,
`mssparkutils`, `display`, `displayHTML`).
*Verified:* removing the import again turns the suite red at `01:584:30` and
`584:43`; restoring it returns `OK 115 checks passed`.

**PX-2 · `dim_payer.payer_key` was not unique** — `05 - Build Gold`
Silver `payers` concatenates five market runs. Synthea derives organization and
payer UUIDs deterministically, so the same payer appears five times with
identical identity but differing per-run financials — which is exactly why the
full-row `dropDuplicates()` never collapsed them.
*Severity:* Critical. The uniqueness gate added earlier in this remediation
would have aborted the Gold build on the first live run.
*Fixed:* `groupBy("id").agg(min(name), min(ownership), min(state_headquartered))`.
*Verified:* SQL replay on a five-market export — 5 duplicate keys → 0 (§5).

**PX-3 · `dim_facility.facility_key` was not unique** — `02 - Transform Silver`
Same root cause, compounded: both `organizations` and `facility_supplemental`
carried one row per market run, so the supplement join produced a 2×2 fan-out.
*Severity:* Critical.
*Fixed at the root in Silver:* `organizations` deduplicated with a
`row_number()` window, `revenue`/`utilization` summed and cast back to
`decimal(18,2)` so the declared schema still holds, and the supplement
`dropDuplicates(["organization_id"])`.
*Verified:* SQL replay — 5 rows / 3 duplicate keys → 2 rows / 0, with revenue
conserved. An independent reviewer confirmed `SUM` is the correct reduction
(each market run is a disjoint patient cohort, and the columns are per-run
totals) and that `revenue`/`utilization` terminate at Silver, so no semantic
model measure is affected.

**PX-4 · Every `diagnosis_key` was an orphan** — `05 - Build Gold`
The diagnosis facts hashed the literal `"SNOMED"` while `dim_diagnosis` hashed
Synthea's actual `"SNOMED-CT"`. No diagnosis fact could resolve to its
dimension.
*Severity:* High.
*Fixed:* a single `CODE_SYSTEM_SNOMED` constant used by both sides.

**PX-5 · Synthea would not start on the target runtime** — `01 - Generate`
The pinned Synthea release requires Java 17; Fabric Runtime 1.3, the GA default,
ships Java 11. The failure mode was a raw `UnsupportedClassVersionError`.
*Severity:* High.
*Fixed:* repinned to v3.4.0 with its SHA-256, plus an explicit Java
compatibility assertion that fails with a readable message.
*Verified:* the pinned JAR's class-file major version is 55 (Java 11); an
independent reviewer downloaded the artifact and confirmed both the hash and
that all ten provider files and nineteen expected datasets are present.

**PX-6 · `date_key` orphans outside `dim_date`** — `05 - Build Gold`
`dim_date` was bounded by Synthea encounter dates alone, while several facts
emit dates from `current_date()`.
*Severity:* Medium. *Fixed:* bounds padded to
`date_sub(min, 1)` → `date_add(greatest(max_stop, current_date()), 400)`.

**PX-7 · State benchmarks ignored the configured geography** — `05 - Build Gold`
After geography was made configurable, `state_benchmarks` still filtered and
labelled on a literal `"NC"`. Changing the state would have compared the
configured state's facilities against North Carolina hospitals — and nothing
would have failed, because the national scope still populates the table and
`row_count > 0` stays green while `benchmark_target` feeds the scorecard from
the wrong geography.
*Severity:* Medium. *Fixed:* reads `synthea_state_abbreviation`; the
hardcoding check now scans every notebook, not just notebook 01.

**PX-8 · A failed run destroyed the last known-good validation** — `05`
*Severity:* Medium. *Fixed:* run state moved to a separate append-only
`scorecard.publication_state` table carrying `publication_run_id`, and every
deliberate abort routed through one `fail_publication()` helper so the state
machine cannot end on `IN_PROGRESS` when the notebook itself detected the
problem.

**PX-9 · CMS data could change under a running event** — `03 - Ingest CMS`
CMS always serves the current distribution, so any re-run after a republish
silently swapped the data beneath a model six teams were already building on.
*Severity:* Medium. *Fixed:* `cms_release_pin`. When set, ingestion stops with
both the pinned and the published release in the message. Empty preserves the
previous behaviour.
*Verified:* all six branches of the guard replayed (unpinned, exact, prefix,
null, whitespace accepted; drifted release rejected).

### P0 — Blocks deployment to any tenant but the author's

**P0-1 · Hardcoded tenant bindings** — `generate_shared_platform.py`
Both semantic models hardcoded the FauxUni Gold SQL endpoint, and all ontology
entity and relationship bindings hardcoded workspace
`6e9e526b-…` and Gold item `f883eac5-…`. A fresh tenant could not deploy
`/modeling` at all.
*Fixed:* four-level precedence — defaults → `--target-config` JSON →
`MULTIAMC_*` environment variables → CLI flags, with GUID and non-empty
validation that exits non-zero **before** writing anything.
*Verified:* defaults byte-identical; an environment override rebinds 49
workspace and 49 lakehouse references with 0 stale; a malformed GUID exits 1
with `/modeling` untouched.

**P0-2 · `Established Corp` was a no-op environment** — Variable Library
It overrode exactly one variable (`environment_name`); all 11 operational
values silently inherited FauxUni. Selecting the "target" environment changed
nothing that mattered.
*Fixed:* both value sets now declare every variable explicitly.
*Verified:* completeness and type fidelity asserted in CI.

### P1 — Publishes wrong numbers without failing

**P1-1 · Fabricated star ratings** — notebook 05
A facility with an Overall CMS rating but no scored domain evaluated
`1 + 4 × 0 / greatest(0, 1)` = **1.0**, publishing a one-star rating that no
data supported. A preventive-care-only facility scored a fake **5.0**.
*Fixed:* the score is null unless at least one CMS group is available.
*Verified:* pure-Python arithmetic smoke test, 8/8 cases, including both
regressions above.

**P1-2 · Scorecard fragmented by release** — notebook 05
Domain aggregation grouped by each dataset's own `source_release`. Because the
six CMS datasets publish on different dates, a facility produced **several
partial rows** instead of one integrated cross-domain assessment — and the
"integrated scorecard" was the centrepiece deliverable.
*Fixed:* grain is now one row per facility, with `publication_release`,
`source_release_set`, and `contributing_release_count` retained as provenance.

**P1-3 · Six equal domains contradicting the documented methodology** — notebook 05
The demo average included Preventive Care as a sixth CMS group, which both
`cms-stars-guidance.md` and the event deck state is *not* a CMS Overall Star
group, and ignored the documented 22/22/22/22/12 weights.
*Fixed:* documented weights with redistribution over available groups, plus
`available_group_count`.

**P1-4 · Authoritative and demo scores blended indistinguishably** — notebook 05
`overall_star_score = coalesce(published, calculated)` with no provenance field,
exposed through the ontology. A team could not tell a real CMS rating from a
demo approximation.
*Fixed:* added `overall_star_score_source`; `scenario_score` is null when there
is no basis to project from.

**P1-5 · Temporal leakage into every historical encounter** — notebook 05
Patient age and *currently active* chronic conditions were evaluated at
`current_date()`, and the resulting single risk score was joined to every
historical readmission and mortality encounter — applying present-day risk
retroactively. Any team building a predictive model would have trained on
leaked future information and reported excellent, meaningless accuracy.
*Fixed:* a new `encounter_risk` frame recomputes risk as of the encounter date.

**A1 · Mortality computed without its control population** *(found by review, not in the original plan)* — notebook 05
`mortality_flag` was **null** for survivors, because `deathdate.between(…)` on a
null deathdate yields null. Every surviving patient silently vanished from
mortality-rate denominators and from ML training sets.
*Fixed:* survivors are an explicit `False`.
**This was the highest-impact defect in the repository and the original audit
did not find it.**

**P1-6 · Self-contradicting access events** — notebook 04
No-show, referral conversion, and time-to-treatment were generated
independently from hashes. A row could be a no-show that nonetheless received
treatment and converted a referral. The Access challenge team would have been
analysing impossible care journeys.
*Fixed:* the no-show flag is authoritative; realized-care attributes derive
from it.

**P1-7 · Preventive care with no clinical time window** — notebook 04
Completion meant "this ever happened", so a mammogram from 2009 counted as
current. Additionally, opportunity identity hashed a literal `2026` while dates
and ages used the runtime date, so a rerun in another year reused identifiers
for different results.
*Fixed:* per-measure lookback windows (flu 12, blood pressure 12, mammography
24, colorectal 120 months) against a single measurement-period anchor that also
drives identity.

**AD1 · Benchmark averaged incompatible scopes** *(found by review)* — generator
`CMS Benchmark Target` averaged National and State benchmarks together.
*Fixed:* guarded with `HASONEVALUE` on both measure and `benchmark_scope`.

### P2 — Cannot detect its own failure

**P2-1 · No uniqueness or grain assertions** — notebook 05
Validation checked only that tables were non-empty and that three keys
resolved. Nothing proved a surrogate key was unique. A duplicate dimension row
would have fanned out every fact joined to it and inflated every measure built
on it — invisibly, with validation still reporting PASS.
*Fixed:* all 9 dimensions assert key uniqueness and non-nullity; all 9 facts
assert their documented grain, plus 2 composite grains.

**P2-2 · Foreign key coverage was 3 of 37** — notebook 05
*Fixed:* generic FK discovery now checks every declared relationship including
the snowflake edges inside `dim_facility` and `dim_provider`. Unresolved-key
counts are reported as INFO, not FAIL, because CMS results for facilities
outside the Synthea network legitimately have no facility key.
*Verified:* enumeration smoke test — 37 relationships discovered, snowflake
edges included, self-references excluded.

**P2-3 · Stale PASS could masquerade as current** — notebook 05
`scorecard.model_validation` was replaced only at the *end* of a successful
run. A run that failed partway left the previous PASS rows in place,
indistinguishable from a fresh result, next to half-rewritten Gold tables.
*Fixed:* the table is claimed with an `IN_PROGRESS` marker before the first
Gold write; a failure leaves that marker visible.

**P2-4 · No publication run identity** — notebook 05 + generator
*Fixed:* `publication_run_id` added to the shared provenance columns, so a Gold
layer assembled from more than one run is detectable.

**P2-5 · Arbitrary deduplication** — notebook 05
`dim_organization`, `dim_diagnosis`, and the CMS facility crosswalk collapsed
duplicates with `dropDuplicates`, which keeps an arbitrary row. The crosswalk
case could bind a CMS hospital to a *different Synthea facility on every run*.
`dim_diagnosis` also keyed on `(system, code)` while its source deduplicated
`(system, code, description)`, so one code with two descriptions emitted
duplicate surrogate keys.
*Fixed:* all three collapse deterministically; `dim_diagnosis` collapses to its
own grain; source ambiguity is counted and published rather than hidden.

### P3 — Misleading model surface

**P3-1 · `dim_payer` filtered nothing** — notebook 05 + generator
It loaded into both semantic models but had no relationship to any fact, so a
payer slicer silently returned unfiltered totals.
*Fixed:* Synthea records the covering payer per encounter, so `payer_key` now
flows into the encounter-grain readmission and mortality facts, with matching
relationships. The lookup is guarded and produces a null key if the source
omits the column.

**P3-2 · Measures wrong at every grain above facility** — generator
Star measures used `MAX`, so any rollup returned the *best* facility rather
than a rollup. `Gap to Four Stars` returned 4 for unrated facilities because
DAX treats blank as zero in subtraction. `Average CMS Result` averaged
incompatible units.
*Fixed:* `AVERAGE` with a new `Rated Facilities` measure; blank when unrated;
`HASONEVALUE` unit guard.

**P3-3 · Date table not marked; no sort metadata** — generator
*Fixed:* `dataCategory: Time` with `full_date` as key; month and day names sort
by their numeric columns instead of alphabetically; relationships declare
cardinality and cross-filter direction explicitly rather than relying on TMDL
defaults.

### P4 — Not reproducible

**P4-1 · Rolling generator version** — notebook 01
Synthea was pulled from `master-branch-latest` with no checksum. Two runs weeks
apart silently used different generators, so the event population could not be
reproduced — and the JAR was cached at a fixed path *outside* the force-reload
cleanup, so a long-lived session could keep using a stale build.
*Fixed:* pinned to `v4.0.0` with SHA-256 verification; the cache path carries
the release tag; a mismatch fails the run and evicts the bad artifact.

**P4-2 · Undeclared `wget` dependency** — notebook 01
*Fixed:* `urllib` with a partial-file write, so an interrupted download cannot
be cached as complete.

**P4-3 · Geography could contradict itself** — notebook 01
`synthea_state` was configurable while the five market cities and seeds were
hardcoded to North Carolina.
*Fixed:* markets moved to a validated `synthea_markets` variable that travels
with the state.

**P4-4 · `synthea_force_reload` did not do what it said** — notebook 01
It only deleted temporary directories; generation ran regardless.
*Fixed:* it now reuses an existing consolidated population when false, and the
description matches the behaviour.

**P4-5 · CMS ingestion was fragile and unverifiable** — notebook 03
No retry, no checksums, validation of a single column, non-deterministic
distribution selection, and a `TypeError` crash on the final line whenever CMS
omitted `released` — which failed an otherwise *fully successful* ingestion.
*Fixed:* retry with bounded exponential backoff, SHA-256 per file, per-dataset
required-column contracts, deterministic selection, explicit release
requirement.

**ADD-3 · `bronze_lakehouse_name` was dead configuration** *(found by review)* — notebooks 01-04
Silver and Gold resolved through `notebookutils.lakehouse.get`, but Bronze was
reached with relative `Files/` paths against whichever lakehouse Git auto-bound.
A tenant that renamed the lakehouse would keep writing to the wrong one while
`data_engineering/Readme.md:13-15` and `README.md:59-62` claimed otherwise.
*Fixed:* all four notebooks resolve Bronze from configuration; the
documentation now describes what actually happens.

**ADD-5 · Checkpoints deleted on the wrong path** *(found by review)* — notebook 04
Build checkpoints were removed only on success, so they lingered after exactly
the runs worth diagnosing while a later success erased them.
*Fixed:* cleanup happens at the start of each run — breadcrumbs survive a
failure and never accumulate.

### P5 — Repository and tooling

| Finding | Resolution |
|---|---|
| VS Code deck required a theme from one author's OneDrive profile and could not build on any other machine | Theme checked in at `organizer/shared/theme.js`; icon made optional. **Both decks now build on a clean machine** — verified. |
| `pptxgenjs` needed with no manifest or lockfile | `package.json` + `package-lock.json` with `build` and `check` scripts |
| No CI, no drift detection | `.github/workflows/verify.yml` running syntax checks, deck script checks, and the 78-check suite on every push and PR |
| Generated artifacts not byte-stable across platforms | `.gitattributes` |
| `node_modules/` not ignored | added to `.gitignore` |
| Secrets | **Scan clean** — no credentials committed |

---

## 4. The verification harness

Static claims are worthless without a way to re-check them. `organizer/tools/verify_platform.py` (new, 358 lines) runs **78 checks**:

| Check | What it prevents |
|---|---|
| JSON definitions parse | A malformed Fabric item definition reaching a tenant |
| Python sources parse | A syntax error discovered live at the event |
| Generator determinism vs. committed artifacts | Hand-edits to `/modeling` being silently erased by the next regeneration |
| Gold notebook ↔ semantic model column contract | The exact drift class the original audit wrongly claimed existed — now impossible to introduce unnoticed |
| Variable Library completeness and typing | A repeat of the `Established Corp` no-op environment |
| Exactly one `isKey` per TMDL table | An invalid model that fails only on deployment |
| No stray tenant IDs or foreign absolute paths | A repeat of the hardcoded-binding and OneDrive-path classes |
| **Undefined names** (pyflakes, Fabric globals allow-listed) | A `NameError` that only a live run would surface — the class that made notebook 01 unrunnable |
| **`CONFIG.<name>` references vs. the Variable Library** | A configuration typo that parses cleanly and fails mid-run |

**Result: `OK 115 checks passed`.**

Four structural checks — payer dedup, organization dedup, `dim_date` padding,
and publication state — are additionally **mutation-tested**: a harness reverts
each fix in turn and confirms the corresponding check fails. Three of them were
tautological when first written and passed against reverted code. The
undefined-name and `CONFIG` gates are mutation-tested the same way.

---

## 5. Evidence

| Signal | Result |
|---|---|
| `verify_platform.py` | **115/115 pass** across 9 groups |
| `python -m compileall` (all notebooks + tools) | exit 0 |
| Generator regeneration vs. committed `/modeling` | clean — no drift |
| `npm run build:decks` | both decks built (the VS Code deck previously could not build here at all) |
| Mutation test — regression checks | 4/4 detect their revert; 3 previously gave false assurance |
| Mutation test — undefined-name gate | removing the `datetime` import turns the suite red on that exact line |
| Mutation test — `CONFIG` gate | a renamed attribute is caught and named with its notebook |
| SQL replay — payer dedup | 5 duplicate keys → 0 |
| SQL replay — facility fan-out | 5 rows / 3 dup keys → 2 rows / 0, revenue conserved |
| SQL replay — diagnosis coverage | 0 orphans, 0 duplicate `(system, code)`, curated category preserved |
| CMS release pin | 6/6 branches behave correctly |
| CMS column contract | validated live against release 2026-05-13; all 6 datasets, 0 missing columns |
| Synthea pin | JAR SHA-256 matches; class-file major 55 = Java 11 |
| Scorecard arithmetic smoke test | 8/8, including zero-domain and preventive-only regressions |
| FK enumeration smoke test | 37 relationships, snowflake edges included, self-references excluded |
| Adversarial review | **6 reviewers across 3 rounds**, three model families |

**Environment limitation, stated plainly:** Java, PySpark, and a live Fabric
tenant were unavailable. No notebook was executed. Runtime confidence comes
from AST-level contracts, SQL algebra replays, and pure-Python arithmetic
tests, not from a real Spark run. Round 3 demonstrated concretely what that
limitation costs: a fatal `NameError` survived a fully green suite until a
reviewer read the code. The two gates added in response close that specific
class, but the general caveat stands.

---

## 6. What a first live run must confirm

These are structurally safe in code but unprovable from source:

1. Dimension key uniqueness and fact grain uniqueness on real data — now
   **asserted automatically**, so the first run either passes or fails loudly.
2. Orphan and null rates for all 37 foreign keys.
3. CMS facility crosswalk match quality, and how many providers hit the
   `ambiguous_cms_crosswalk_providers` counter.
4. CMS release alignment — how many facilities have all six datasets, visible
   via `contributing_release_count`.
5. `dim_date` coverage for every fact (bounded only by Synthea encounters).
6. Synthea **v3.4.0** CSV schema compatibility with notebooks 02/04/05. Pinning
   was necessary for reproducibility and for Java 11 compatibility; a reviewer
   confirmed from the artifact that all ten provider files and all nineteen
   expected datasets are present, but the first run confirms it end to end.
7. Direct Lake behaviour: SQL endpoint metadata sync, DAX totals vs.
   facility-level results, and ontology key resolution.
8. Actual counts vs. the deck's hardcoded `5,612` / `540` / `804K+`.

### 6b. Live-run status — 2026-08-13

The run happened. Branch `deploy/test-tenant`, tenant
`6e31b117-…`, F64 capacity, SMOKE volume of **300
patients/market** rather than the configured 1,000. All five notebooks completed;
final publication run `6063faec-…` is `COMPLETE` with
**99 PASS / 43 INFO / 0 FAIL**. Full narrative, defects and evidence:
[`organizer/reports/live-run-report.md`](live-run-report.md).

| § | Status | What the run actually measured |
|---|---|---|
| 1 | **Confirmed** | All 9 dimensions have unique, non-null keys; all 9 facts are unique on **both** surrogate and business keys. The round-2 `dim_payer` fix is load-bearing, not defensive: Silver holds 50 payer rows with only 10 distinct ids (5 market exports × 10 payers), so without the `groupBy("id")` the key would have duplicated fivefold. |
| 2 | **Confirmed, with a caveat** | **39** foreign-key edges (not 37 — the enumeration grew with the model), **zero orphans**. Two high null rates were investigated and proven legitimate: `fact_cms_measure_result.facility_key` 99.6% null by construction, and `diagnosis_key` 20.1% null matching 364 source-null `reasoncode` values 1:1. The caveat is F-006: the orphan predicate still excludes nulls, so an all-null FK would still pass vacuously. The same weakness was found live on **grain** rather than referential integrity — the `fact_cms_measure_result` grain assertion reported PASS having examined 3,215 of 804,523 rows (0.4%). Partial-coverage assertions now report INFO, not PASS. |
| 3 | **Confirmed — and the gate was proven inadequate** | `matched_cms_facilities = 23` of 459 (5.4%) recorded as **PASS**, because the gate asserts only `> 0`. The join is sound: 190 of 213 crosswalk CCNs are absent from Hospital Compare because they are not hospitals (96 SNF, 38 home health, 14 hospice/RHC, plus subunit codes). `ambiguous_cms_crosswalk_providers` reports 14, but only 2 of those 14 correspond to a real current CMS hospital. Coverage is now reported as a rate against a declared floor. |
| 4 | **Confirmed** | `contributing_release_count = 1` for every scorecard row — no scorecard blends CMS releases. Pin `2026-08-13` matched the published release for all six datasets, so the republish-mismatch abort correctly did not fire. |
| 5 | **Confirmed** | `dim_date` spans 1923-09-17 → 2027-09-17 gap-free, covers every fact date, with no sentinel or future values. |
| 6 | **Confirmed** | 22 typed Silver tables from all 18 Synthea CSVs with no column-level failure, including `claims_transactions` at 560MB and `observations` at 194MB. Volume propagated correctly: 1,500 living + 192 deceased = **1,692** patients across exactly 5 cities. |
| 7 | **Confirmed, and one platform behaviour found** | **25 of 25 partitions authored `mode: directLake`**, no DirectQuery fallback. Facility Count **460** and Patient Count **1,692** match Gold exactly. Ontology: 16 entities, 33 relationships, every binding resolves; Fabric IQ is available in this tenant and region. Published and demo measures stay distinct (4.06 / 3.05 / 4.33), so demo logic does not contaminate published ratings. **SQL endpoint metadata sync lags Delta writes by 3–4 minutes**, which sabotages the documented validation steps — see §7b. |
| 8 | **Settled — two of three are wrong** | True values: **5,419** hospitals (deck says 5,612), **23** matched facilities (deck says 540 — larger than the entire 460-facility population), **804,523** CMS measure rows (deck's "804K+" survives). |

**What the live run found that this section did not anticipate.** One blocker and
ten high-severity findings, none of which static analysis could have found, because
every one produced a plausible number rather than an error: 27 CMS measures scored
with inverted directionality (including hospital-wide mortality and readmission,
so more deaths ranked as better performance); a market rendered 81% invisible by
one unnormalised hyphen; all five health systems labelled "Charlotte Metro" by an
`F.min()` chosen for determinism; and zero-readmission facilities rendering BLANK
instead of 0.0%, so the best clinical performers vanished from ranked reports. All
are fixed in `7f9ac78`, `773c78b` and `dcee2ca` and re-verified against real data.
`verify_platform.py` now reports **139 checks passing**.

**Not verified by this run:** the Git-integration deployment path. Fabric rejected
the only available GitHub credential (a `gho_` OAuth token; it requires `ghp_` or
`github_pat_`), so items were deployed via the Fabric Items REST API instead. The
definitions deployed are byte-identical to the committed Git representation, so the
code under test is unaffected — but Fabric Git sync, auto-binding, and the README
deployment instructions themselves remain unexercised.

---

## 7. Known-open items

Recorded honestly rather than quietly dropped:

- **Deck headline statistics are still hardcoded** and not derived from a
  publication manifest. Low risk, cosmetic, but they can drift from reality.
- **The two `.pptx` decks are committed build artifacts** and rebuilding them
  produces a binary diff even with no source change, because the generator
  embeds timestamps. `npm run build:decks` therefore always dirties the tree.
  Harmless, but it means a deck diff is never evidence of a content change.
- **`cms_reporting_period`** is a calendar quarter derived from the fact end
  date, not the true multi-period CMS reporting window. Documented, not fixed —
  fixing it needs a decision about CMS reporting-period semantics that belongs
  to the event owners.
- **Q&A linguistic metadata** (descriptions, synonyms, hierarchies) is still
  sparse. Q&A is enabled but under-described.
- **Ontology Provider → Service Line** exists while the semantic model omits
  it. Adding it naively would create an ambiguous HCAHPS filter path, so the
  intended navigation model should be *documented* rather than patched.
- **No orchestration artifact** (Data Pipeline / schedule). Notebook execution
  and failure recovery remain manual. Acceptable for a hosted event; not
  acceptable for production.
- **Publication is still non-atomic** — tables are overwritten one at a time.
  The append-only `publication_state` table and `publication_run_id` make a
  partial state *detectable*, which is a large improvement, but not
  *impossible*. True atomicity needs a staging-and-swap design.
- **An abrupt kill still leaves `IN_PROGRESS`.** Every abort the notebook itself
  detects now records `FAILED`, but a killed session cannot. The runbook treats
  `IN_PROGRESS` with no terminal row as failure, which is the fail-safe reading,
  but it relies on the operator following it.
- **`scorecard.publication_state` is not modelled** in TMDL or the ontology.
  This is consistent with `model_validation`, which is also unmodelled — both
  are operational tables read via SQL, not analytical surfaces — but it is a
  deliberate choice rather than an oversight.
- **The degree of multi-market organization overlap is data-dependent.** The
  duplication *mechanism* is proven and reproduced in SQL, and the fix is
  correct regardless of magnitude, but how many organizations actually appear in
  more than one market can only be measured on a live run
  (`multi_market_organizations` reports it).

**Intentionally absent, not defects:** reports, agents, activators, team
semantic models, and the executive command centre. Teams build these during the
event.

### 7b. Reconciled against the live run — 2026-08-13

Evidence: [`organizer/reports/live-run-report.md`](live-run-report.md), the 39-row deployment
finding ledger, and commits `7f9ac78`, `773c78b`, `dcee2ca`.

**Closed by the run**

- **Multi-market organization overlap is no longer data-dependent speculation.**
  It is measured: **all 5** health systems span **all 4** markets
  (`multi_market_organizations = 5`). The item is closed, but it closed by
  exposing a defect rather than confirming health — `dim_organization` used
  `F.min("market_name")`, which returned the alphabetically first market and
  labelled every system "Charlotte Metro". Market-spanning systems are now
  labelled "Multi-Market" (`7f9ac78`). The column was kept rather than dropped
  because the ontology and both semantic models bind it.

**Confirmed as written, now with numbers**

- **Deck headline statistics.** Confirmed and worse than "cosmetic". 5,612 → true
  **5,419**; 540 matched facilities → true **23**, a figure larger than the entire
  460-facility population under every interpretation; 804K+ holds at **804,523**.
  Still hardcoded in `build_hackathon_deck.js`, still not derived from a
  publication manifest. Needs an owner decision on *which* metric the slide means.
- **Publication is still non-atomic** — and the detection mechanism was exercised
  for real. A run failed *after* writing all 14 Gold tables (a float into the
  bigint `metric_value` column, self-inflicted while fixing a coverage metric).
  It left `IN_PROGRESS` with no terminal row, exactly as the design intends.
  Localisation came from cross-checking which Gold tables carried the new
  `publication_run_id` — 13 of 14 did, `model_validation` did not. The immediate
  cause is fixed in `773c78b`; non-atomicity stands.
- **`IN_PROGRESS` on an abrupt kill.** Unchanged, and now materially riskier than
  recorded here, because the SQL endpoint lag below makes a *successful* run look
  killed for several minutes.

**Superseded or amended**

- **The runbook's `IN_PROGRESS` reading is not safe to apply immediately after a
  run.** The Fabric SQL analytics endpoint lags Delta writes by 3–4 minutes.
  Immediately after a successful notebook 05, the endpoint showed only an
  `IN_PROGRESS` row and no `model_validation` table at all; four minutes later it
  showed `COMPLETE` and 131 validation rows. OneLake DFS listing was authoritative
  and correct throughout. The lag is now documented in `data_engineering/Readme.md`
  (`7f9ac78`). Still open: promoting the `publication_run_id` cross-check to the
  primary localisation step, since it is immediate and unambiguous. This trap
  produced a confident wrong diagnosis in practice, an hour after being documented.
- **Ontology Provider → Service Line is now moot in practice, not only in
  navigation.** `reference.service_line_mapping` resolves to **one row** on real
  Synthea v3.4.0 data, because every one of the 494 providers reports the literal
  speciality `GENERAL PRACTICE`, so six of the seven mapping branches are
  unreachable. Documenting the navigation model does not help while the dimension
  is single-valued. `encounters.encounterclass` (10 distinct values) is a viable
  alternative signal. Needs an owner decision.
- **No orchestration artifact.** Unchanged, with one measurement in its favour:
  notebooks 02 and 03 ran **concurrently** with no contention and no capacity
  error (263s and 40s), so a pipeline that parallelises that edge is safe on F64.

**New known-open items from the run**

- **The generator-determinism check is environment-dependent.** Same tree, same
  commit: `EXIT=0` without the `MULTIAMC_*` env vars, `EXIT=1` with them. Nothing
  in the repository records which tenant the committed `/modeling` artifacts were
  generated against, so the check silently assumes the FauxUni defaults and any
  branch legitimately targeting another tenant goes red in CI. The check restores
  `/modeling` from backup in its `finally` block, so it is non-destructive. Fix is
  a committed target descriptor read by both the generator and the check.
- **`modeling/Readme.md` is stale after any retarget** — it names the FauxUni
  endpoint, and the generator regenerates item directories but not prose.
- **Market configuration is incomplete.** After the hyphen fix, 125 of 494
  organizations (25%) still fall into the "North Carolina Other" catch-all, because
  `nearby_cities` lists 5 suburbs while the NC provider reference spans roughly 60
  municipalities plainly inside the three configured metros.
- **`facility_type` and CCN disagree.** 57 facilities are typed "Acute Care
  Hospital" but only 23 can ever display CMS data; `match_status` explains it but
  is not surfaced on `dim_facility`, so the blankness is unexplainable in a report.
- **`subprocess.run` on the Synthea JAR still has no `timeout`** (F-008 in the
  deployment ledger), so a hung market generation blocks the notebook indefinitely.
- **Scorecard coverage intent is undefined.** 19 of 460 facilities receive a
  scorecard. The arithmetic is fully explained and the scorecard is internally
  sound; what is undefined is whether that is correct by design.

---

## 8. Recommendation

Merge `audit/first-pass`. Then, in order:

1. Run notebooks 01→05 once in a real workspace. The new validation is
   self-policing: it will either pass or fail with a precise reason. **Budget
   for this to fail the first time** — no notebook in this repository has ever
   been executed end to end, and round 3 showed that a fully green static suite
   can still sit on top of a notebook that cannot run.
2. Confirm `scorecard.publication_state` shows `COMPLETE` for the newest
   `publication_run_id`, that `scorecard.model_validation` has no `FAIL` rows,
   and that every Gold table carries that same run id.
3. Set `cms_release_pin` to the release in use before the event opens, so CMS
   cannot republish underneath the teams.
4. Work through §6 against live data before endorsing any team workspace.
5. Decide the open questions in §7 that need an owner, not a patch.

The platform is in materially better shape than it was: the failure modes that
remain are *visible* ones. The class of defect that mattered most here —
plausible, well-formatted, confidently wrong healthcare numbers — has been
removed and, more importantly, is now guarded against by automated checks that
run on every push and that have themselves been tested for the ability to fail.
