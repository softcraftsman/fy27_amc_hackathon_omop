# Multi-AMC Fabric Platform — Live-Run Report

**Date:** 2026-08-13
**Branch:** `deploy/test-tenant` (deploy-only; fixes backport to `audit/first-pass`)
**Baseline commit:** `f9e0ee8` — **fix commits:** `f03b9e3`, `91a79c7`, `7f9ac78`, `773c78b`, `dcee2ca`
**Primary journal:** `deployment-log.md` (append-only, Intent / Command / Result / Evidence / Why)
**Finding ledger:** 39 findings, `F-001` … `F-039`

**Historical layout:** paths below describe the layout used for this run.
Current deployable items share [`fabric_workspace`](../../fabric_workspace/Readme.md);
the former modeling readme is now
[`fabric_workspace/Modeling.md`](../../fabric_workspace/Modeling.md).
Current generator verification renders into scratch storage rather than
replacing/restoring the workspace tree.

---

## 0. One-paragraph summary

Before this run, the platform had been verified **statically only**: 115 automated
checks, six adversarial reviews, and no notebook ever executed. It was deployed to a
live Fabric F64 tenant and run end to end for the first time. All five notebooks now
complete and the final publication run `6063faec-…` records
**99 PASS / 43 INFO / 0 FAIL**. The run produced 39 findings, including **one blocker
and ten high-severity findings that static analysis could not have found**, because
every one of them produced a plausible, well-formatted, wrong number rather than an
error. The worst: 27 CMS quality measures — including hospital-wide mortality and
readmission — were scored so that **more deaths ranked as better performance**. The
blocker and seven of the ten highs are fixed and re-verified against real data; the
rest, plus 13 medium and low items, are open. The ones needing an owner decision are
in §7.

---

## 1. What was deployed, where, and how

Workspace, capacity, item and run identifiers are abbreviated to their first
segment throughout. Full GUIDs are in `deployment-log.md`; they are deliberately
not written into this repository, because the repository's own portability gate
rejects full tenant GUIDs in tracked files — that is the hardcoded-binding defect
class the audit exists to remove.

| Field | Value |
|---|---|
| Entra tenant | `6e31b117-…` |
| Identity | `admin@MngEnvMCAP083751.onmicrosoft.com` |
| Capacity | `49d8981e-…` — **F64**, Active, West US 3 |
| Data-engineering workspace | `AMC Hack` = `7754698d-…` (empty at start — no name-collision risk) |
| Modeling workspace | `AMC Hack Modeling` = `de763e1a-…` (created for this run) |

**Items created — data engineering (9):**

| Item | Id |
|---|---|
| `BronzeLakehouse` | `046ce78d-…` |
| `SilverLakehouse` | `5b5a6b3e-…` |
| `GoldLakehouse` | `0e47321f-…` |
| `MultiAMC_Config` (Variable Library) | `539a7b30-…` |
| Notebooks 01–05 | created in the same deployment |

All three lakehouses report `defaultSchema: dbo` (schema-enabled, which the notebooks
require) and all three SQL endpoints provisioned with status `Success`. Gold SQL
endpoint: `c6ytc3rk…-rvuvi5yh….datawarehouse.fabric.microsoft.com` (abbreviated, as
with the item ids above — the full hostname is tenant-specific and is recorded in the
deployment journal rather than in the repository).

**Items created — modeling (3):**

| Item | Id |
|---|---|
| `Shared Foundation` semantic model | `c9247c45-…` |
| `CMS Stars Reference` semantic model | `de7b2139-…` |
| Ontology (Fabric IQ, 100 parts) | `bb9ecc1b-…` |

### How it was deployed — and what that cost in coverage

The documented deployment path (workspace Git integration) **could not be used**. Two
blockers, both environmental:

1. **`fab auth login` failed** — `[UnexpectedError] No Windows console found. Are you
   running cmd.exe?`. The Fabric CLI's interactive sign-in requires an attached console
   host; the automation shell is not one. Spawning a detached `cmd.exe` kept the process
   alive but sign-in could not be completed unattended. (**F-001**)
2. **Fabric rejected the GitHub credential** — `POST /v1/connections` for a
   `GitHubSourceControl` connection returned HTTP 400
   `DM_GWPipeline_Gateway_MashupDataAccessError`: *"Unexpected PAT detected. Please
   provide a valid GitHub PAT (classic or fine-grained)"* (requestId
   `b442aaa3-…`). The only GitHub credential on the machine is
   the `gh` CLI **OAuth** token (`gho_` prefix). Fabric validates the token *shape* and
   accepts only `ghp_` or `github_pat_`. GitHub exposes no API to mint a PAT
   programmatically, so this needs a human. (**F-004**)

**Workaround used:** the Azure CLI was already signed in to the exact target tenant, so
Fabric access tokens were minted with
`az account get-access-token --resource https://api.fabric.microsoft.com` and used
against the **Fabric Items REST API** directly (`fabric-helper.ps1`). `fab` is itself a
wrapper over the same API, so this is strictly more capable, not a downgrade.

**What this leaves unverified — stated plainly (F-005):** the item definitions pushed
are byte-identical to the committed Git representation, so the notebook and model code
under test is unaffected. What is **not** tested is Fabric's Git sync, its auto-binding
behaviour, and the deployment instructions in `README.md` and
`organizer/deployment-guide.md`. Those remain unexercised.

One deployment retry was needed, and the cause was in our helper, not Fabric:
PowerShell 7 returns `Headers['Location']` as a string array, which broke the
long-running-operation poller. Fixed in `fabric-helper.ps1`; the script is idempotent,
so the re-run was clean.

### Run configuration — SMOKE volume, deliberately

`synthea_patients_per_market` was set to **300**, not the configured 1,000, and
`cms_release_pin` to `2026-08-13` (commit `f03b9e3`).

- **Why 300 and not 50–100.** Pre-flight analysis predicted that at 50–100/market the
  1-in-20 patient-safety hash sample and the readmission and mortality facts would come
  out **empty**, tripping notebook 05's "Required Gold tables are empty" gate for a
  *data-volume* reason rather than a code defect — burning a full cycle on a misleading
  failure. (**F-009**)
- **Why the value is set in four places.** The highest-ranked pre-flight risk was
  setting the wrong Variable Library level and silently running at 1,000. The value is
  set in `variables.json` defaults **and** all three value sets, so no active-value-set
  selection can reintroduce 1,000. Verified by reading the deployed definition back out
  of Fabric.

**All results below are at SMOKE volume.** Row counts scale with it; the defects do not.

---

## 2. Execution results

**This was the first complete pipeline execution in the project's history.** Before it,
no notebook in this repository had ever been run.

| Notebook | Pass 1 (pre-fix) | Pass 2 (after `7f9ac78`) | Result |
|---|---|---|---|
| 01 — Generate Synthea Data | 324s | 244s | Completed |
| 02 — Transform Synthea Bronze → Silver | 284s | 263s | Completed |
| 03 — Ingest CMS Data to Bronze | 61s | 40s | Completed |
| 04 — Build Source-Separated Silver | 304s | 344s | Completed |
| 05 — Build Gold Dimensional Model | 284s | **325s FAILED**, then 284s | Completed after `773c78b` |

Notes:

- Pass 1 notebooks were run **sequentially** to keep failure attribution clean. In pass 2,
  02 and 03 were run **concurrently** — the DAG allows it and 03 has no Synthea
  dependency. 263s and 40s, no contention, no capacity error.
- The one pass-1 failure before NB05 succeeded was operator error, not platform: the job
  was submitted as `05 - Build Gold Layer`, which does not exist; the item is
  `05 - Build Gold Dimensional Model`.
- The pass-2 NB05 failure at 325s was a regression the engineer introduced while fixing
  F-027 — see §6.
- A third, partial pass followed `dcee2ca` (notebooks 04 and 05, to re-derive
  directionality) and produced the final publication run
  `6063faec-…`. **Durations for that pass are not recorded in
  the sources.**

**Publication runs, in order:**

| Run id | Outcome | Validation |
|---|---|---|
| `9c42e520-…` | COMPLETE (pre-fix) | 89 PASS / 41 INFO / 0 FAIL |
| `515955d3-…` | **FAILED** after writing all 14 Gold tables | no terminal row (correct behaviour, see F-034) |
| `6178161e-…` | COMPLETE | 99 PASS / 43 INFO / 0 FAIL |
| `6063faec-…` | **COMPLETE — final** | **99 PASS / 43 INFO / 0 FAIL** |

*Uncertainty, stated:* `model_validation` row counts are recorded as 131 (pre-fix) and
143 (post-fix), while the PASS/INFO/FAIL breakdowns sum to 130 and 142. One row in each
run is not accounted for by the three reported statuses and the sources do not identify
it. It is not a FAIL row.

### What the platform contains at SMOKE volume

| Measure | Value |
|---|---|
| Facilities (`dim_facility`) | **460** |
| Patients | **1,692** = 1,500 living + 192 deceased |
| Markets / health systems | 5 / 5 |
| Organizations (Silver) | 494 |
| Inpatient encounters | 1,815 |
| CMS measure result rows | **804,523** |
| CMS measures (`dim_cms_measure`) | 173 |
| CMS hospitals (`hospital_general_information`) | 5,419 |
| Gold tables | 19 across 4 schemas (14 rewritten per publication run) |
| Dimensions / facts / FK edges | 9 / 9 / **39, zero orphans** |
| Silver tables | 22 typed tables from 18 Synthea CSVs + FHIR + reference |
| Bronze | 18 Synthea CSVs (`claims_transactions` 560.8MB, `observations` 194.2MB), 2 FHIR ndjson, 2 reference CSVs, manifest; 6 CMS CSVs ≈ 211MB |

*Uncertainty, stated:* facility count is reported as **459** in the pre-fix run and
**460** in the post-fix runs. The sources do not explain the one-row difference. All
per-facility percentages quoted from the pre-fix run use 459; the final figure is 460.

---

## 3. Defects, by severity

Every defect below shares one property: **nothing crashed**. Each produced a plausible,
well-formatted, confidently wrong number. That is why 115 static checks and six
adversarial reviews did not find them.

**Ledger totals** (39 findings, `deploy_findings`):

| Severity | Fixed / verified live | Open or deferred | Verified as correct behaviour |
|---|---|---|---|
| blocker | 1 (F-026) | — | — |
| high | 7 (F-014, F-020, F-022, F-034, F-035, F-037, F-038) | 3 (F-004 deferred, F-018, F-039) | — |
| medium | 4 (F-001, F-023, F-027, F-030) | 12 | — |
| low | — | 1 (F-003) | 2 (F-013, F-031) |
| info / not-a-defect | 1 (F-009) | — | 8 (F-010–F-012, F-016, F-017, F-021, F-024, F-033) |

### BLOCKER — F-026: 27 CMS measures scored backwards

| | |
|---|---|
| **Symptom** | `H_RECMND_DN` — *"Patients who reported NO, they would probably not or definitely not recommend the hospital"* — was labelled **"Higher is better"**. A hospital more patients would refuse to recommend scored as performing better. `Hybrid_HWM` (hospital-wide mortality) and `Hybrid_HWR` (hospital-wide readmission) were inverted the same way, along with three hospital-harm measures, four unplanned-visit rates, and negative-sentiment HCAHPS items. |
| **Root cause** | Notebook 04 inferred direction from an **anchored regex on the measure-id prefix**, `^(MORT\|READM\|EDAC\|HAI\|PSI\|COMP\|OP_18\|OP_22\|OP_23)` = lower-is-better, **and defaulted everything else to higher-is-better**. HCAHPS ids all begin `H_`, so none matched. CMS publishes hospital-wide mortality and readmission under a `Hybrid_` prefix, which the anchor never reaches. **The defect is the unsafe default, not the regex.** A regex that matches nothing is harmless; a regex that matches nothing *and falls through to "higher is better"* silently asserts a clinical claim. |
| **Blast radius** | Notebook 05 reverses percentiles only for rows flagged lower-is-better, so the error propagates into every percentile and every demo-calculated score. Independent analysis put affected fact rows at 133,360 and exposed scorecard facilities at 19/19. The 18 **CMS-published** star ratings are unaffected — they are taken as published. |
| **Evidence** | `SELECT measure_id, measure_name, directionality FROM conformed.dim_cms_measure` returned 4 negative-sentiment HCAHPS rows all "Higher is better". Pre-fix totals: 70 Lower / 103 Higher across 173 measures. |
| **Fix (`7f9ac78`)** | Explicit per-measure classification replacing inference-with-a-default, plus a third state **"Not directional"** for HCAHPS middle-box responses (`_U_P` "Usually", `_7_8`, `_PY` "probably would recommend") and `EDV` (emergency-department *volume* — a census, not a quality result). **Both consumers in notebook 05 were changed too**: `benchmark_target` and `performance_percentile` now return NULL for unclassified measures instead of falling through to the higher-is-better branch. Without that, the fix would have been cosmetic — the dimension would read correctly while the scoring carried on unchanged. |
| **Verified live** | 97 Lower / 60 Higher / 16 Not directional. `H_RECMND_DN`, `Hybrid_HWM`, `Hybrid_HWR`, `HH_HYPO`, `OP_35_ED` now Lower-is-better; `H_RECMND_DY`, `H_HSP_RATING_9_10` still Higher; `H_HSP_RATING_7_8` and `EDV` now Not directional. Pre-deployment unit test: 46 classification cases, 0 misclassified. |

**How the worst case was found, and why it matters.** The engineer set out to fix the
eight HCAHPS measures already known to be wrong. Instead they read **all 103**
higher-is-better measure names. That is what surfaced `Hybrid_HWM` and `Hybrid_HWR` —
the platform's headline mortality and readmission measures, the two numbers an AMC
executive looks at first. Fixing only the observed symptom would have left them
inverted. (**F-035**)

**Two further inversions found by adversarial review after the fix (`dcee2ca`):**

| Finding | Measure | Was | Should be | Why it was wrong |
|---|---|---|---|---|
| **F-037** | `OP_23` "Head CT results" | Lower | **Higher** | It sits between `OP_18` and `OP_22` by id, so the *original* prefix list swept it in with two genuine delay measures. It is not a delay — it is the percentage of stroke patients whose scan was read within 45 minutes. **This predates the F-026 fix and was preserved by it.** Confirmed by distribution: 0–100 averaging 70.5 (the shape of `SEP_1`, a higher-is-better percentage), where the real delay measure `OP_18b` spans 42–413 minutes. |
| **F-038** | `SAFE_USE_OF_OPIOIDS` | Higher | **Lower** | The name reads as a positive; the measure reports the **rate of unsafe** concurrent opioid and benzodiazepine prescribing. It matched no lower-is-better pattern and inherited the default. Scores average 15.03 with a 57 ceiling — an adverse rate, not a compliance rate. |

F-037 directly falsifies an earlier written claim in this project that "the listed
prefixes are all correct." They were not. Name-based intuition is unsafe for CMS
measures; the catalogue needs explicit per-measure classification, which it now has.

### HIGH — F-014: one hyphen made a seeded market 81% invisible

- **Symptom** — Piedmont Triad reported 62 facilities; the true figure is 100. 153 of 459
  facilities (33%) sat in the `North Carolina Other` catch-all. No error was raised.
- **Root cause** — Notebook 01 built `CITY_TO_MARKET` keyed on `city.strip().upper()`.
  That normalises case and whitespace but **not punctuation**. The Synthea provider
  reference spells the same city two ways *in the same file*: `WINSTON SALEM` (38 rows)
  and `WINSTON-SALEM` (9 rows). The configured market city is `Winston-Salem`, so only
  the 9 hyphenated rows matched.
- **Evidence** — SQL replay of the notebook's own lookup against `dbo.organizations`:
  unnormalised Piedmont Triad 65 / Other 163; with punctuation normalisation 103 / 125.
  The delta is exactly the 38 `WINSTON SALEM` rows.
- **Fix (`7f9ac78`)** — the market key is re-subbed to alphanumerics, so all spellings
  collapse. While editing, removing `city_upper` would have left a later line
  referencing a dead name — **the same `NameError` class the audit had already flagged
  as fatal**; all three sites were fixed together.

### HIGH — F-020: every health system labelled "Charlotte Metro"

- **Symptom** — `conformed.dim_organization` reported `market_name` = `region` =
  "Charlotte Metro" for all 5 health systems. Any report sliced by organization market
  showed 100% Charlotte Metro. In reality every system spans all four markets, and
  Charlotte Metro is usually not the largest: Blue Ridge Health Partners has 32
  facilities in North Carolina Other, 26 in Research Triangle, 17 in Charlotte Metro and
  14 in Piedmont Triad.
- **Root cause** — `F.min("market_name")` grouped by `health_system_id`. The code comment
  shows the author understood the problem exactly: *"A health system can span markets, so
  market is not a function of the system. Choosing deterministically keeps the dimension
  stable across runs."* **The instinct was right and the outcome was wrong.** `F.min` on
  a string returns the alphabetically first market, and "Charlotte Metro" sorts before
  "North Carolina Other", "Piedmont Triad" and "Research Triangle". A fix for
  non-determinism produced a systematic bias: stable, repeatable, and wrong for four of
  five markets. The same value was aliased to `region`, doubling the error surface.
- **Evidence** — the dimension returned Charlotte Metro for all 5 rows; a facility join by
  system and market shows all 5 systems in all 4 markets. Gold validation already computed
  `multi_market_organizations = 5` but recorded it only as INFO.
- **Fix (`7f9ac78`)** — market-spanning systems are labelled **"Multi-Market"**. Dropping
  the columns was considered and rejected: `market_name` and `region` are bound by the
  ontology (`generate_shared_platform.py`) and by both semantic models, so dropping them
  would force a schema change across three artifacts to fix a truthfulness problem.

### HIGH — F-022: the best-performing facilities disappeared from reports

- **Symptom** — REX HOSPITAL: 25 eligible discharges, **blank** readmissions, **blank**
  rate. 53 of the 66 facilities with discharges were affected — only 13 have any
  readmission event.
- **Root cause** — `30-Day Readmission Rate = DIVIDE([30-Day Readmissions], [Eligible
  Discharges])`, where the numerator is `CALCULATE(COUNTROWS(...), flag = TRUE())`.
  `COUNTROWS` returns **BLANK, not 0**, when no rows match, and `DIVIDE` propagates BLANK.
  **The consequence is inverted from the intent**: a facility with a perfect zero
  readmission rate — the best possible clinical result — vanishes from any ranked or
  filtered report, while a poor performer is displayed. The same pattern affected
  Post-Discharge ED Rate and the other flag-driven rate measures.
- **Evidence** — DAX against the deployed model: REX 25/null/null; CAROLINAS MEDICAL
  CENTER 51/null/null; NORTH CAROLINA SPECIALTY HOSPITAL 53/null/null.
- **Fix (`7f9ac78`)** — the readmission, post-discharge-ED and mortality numerators are
  `COALESCE`d to 0. Facilities with **no eligible discharges** still blank correctly,
  because `DIVIDE` blanks on a blank denominator. The fix had to distinguish "zero events"
  from "no denominator", and it does.

### HIGH — F-004: Git integration blocked (environment)

Covered in §1. `tenant-env`, deferred — needs a human to issue a classic or fine-grained
GitHub PAT. Consequence F-005 (Git path unverified) remains open.

### MEDIUM — validation gates that could not fail

| Finding | Symptom | Root cause | Fix |
|---|---|---|---|
| **F-030** | The grain assertion on `fact_cms_measure_result` reported **0 duplicates / PASS having examined 3,215 of 804,523 rows (0.4%)** | Notebook 05 filtered every grain column `isNotNull()` before testing uniqueness. The declared grain includes `facility_key`, which is null on 99.6% of rows, so almost the whole table was silently dropped from its own assertion. This is static finding F-006 (orphan checks ignoring nulls) reappearing on **grain** instead of referential integrity. | Partial-coverage assertions now report **INFO, not PASS**, and emit a companion `fact_grain_coverage` metric. The null filter was deliberately **not** simply removed: NULL is not an identity, so grouping on it would collapse every unmatched facility into one bucket and manufacture duplicates. The honest fix was to stop calling a partial check a pass. **No data defect underlies it** — the true natural key `(cms_provider_id, measure_id, source_release, source_dataset)` was independently tested across all 804,523 rows and is unique. |
| **F-027** | `matched_cms_facilities = 23` of 459 (5.4%) recorded as **PASS** | The gate asserts only `> 0`, so 5% coverage passes exactly as cleanly as 95% would. Static finding F-007, proven at scale. | Coverage is now reported as a rate against a declared floor. |

**On F-027, the join itself is sound.** Zero rows that should have matched failed to, and
no out-of-network row is wrongly keyed. Most of the apparent shortfall is legitimate: of
213 distinct CCNs in the crosswalk, **190 are absent from Hospital Compare because they
are not hospitals** — 96 skilled nursing (`345xxx`), 38 home health (`347xxx`), 14
hospice/RHC (`341xxx`), plus `34S`/`34T` subunit codes. CMS publishes hospital measures
only. The genuine residue is smaller but real: 8 hospitals in the configured core cities
and 97 of 120 North Carolina hospitals remain unkeyed, leaving 1,322 core-market fact rows
with a null facility key. **The defect that mattered was the gate, not the join.**

### Remaining findings from the run — high, medium and low

| Finding | Severity | Summary | Status |
|---|---|---|---|
| **F-015** | medium | Even after F-014, 125 of 494 organizations (25%) remain in the catch-all: `nearby_cities` lists 5 suburbs while the NC provider reference spans ~60 municipalities plainly inside the three configured metros (Matthews, Huntersville, Morrisville, Apex, Kernersville, Clemmons …). Config incompleteness, not a code bug, but it understates every market. | open — config |
| **F-018** | high | `reference.service_line_mapping` contains **exactly one row**: `GENERAL PRACTICE → General Medicine`. Every service line and clinical program collapses to one value, so any service-line analysis shows one bar at 100%. Cause: notebook 04 derives service line from `DISTINCT synthea.providers.speciality` and branches on regexes for card/ortho/oncol/obstet/pediatr/emergency. Synthea v3.4.0 emits the literal `GENERAL PRACTICE` for **all 494 providers**, so six of seven branches are unreachable and only the `otherwise()` fallback fires. `encounters.encounterclass` carries 10 distinct values and is a viable alternative signal. | **open** |
| **F-028** | medium | `ambiguous_cms_crosswalk_providers` reports 14, but only 2 of the 14 provider ids correspond to a real current CMS hospital — a ~7× overstatement. The ambiguity is many Synthea facilities collapsing onto one provider id, never the reverse; several are the same hospital under different Synthea UUIDs. Resolved by `F.min` on facility id: deterministic, stable, and business-arbitrary. | open |
| **F-029** | medium | Only 19 of 459 facilities receive a scorecard; the semantic model reports 18. Arithmetic fully explained (25 matched → 23 distinct providers → 4 with only non-numeric results → 19; one more lacks a 5th measure group). The scorecard itself is internally sound. What is undefined is **intent** — should a scorecard cover every facility, every unique CMS hospital, or only scoreable acute-care hospitals? | open — needs owner |
| **F-032** | medium | 57 facilities are typed "Acute Care Hospital" but only 23 can ever display CMS data, because `facility_type` is inherited from Synthea reference data rather than derived from the CCN provider-type digit. A user filtering on it sees 34 facilities render blank with no explanation. The platform already computes `match_status` (25 Matched / 434 no match) but does not surface it on `dim_facility`. | open |
| **F-039 / F-025 / F-019** | ~~high~~ **medium** | **This finding was overstated and is retracted in its original form — see §9.** Deck headline statistics are hardcoded, but they are *accurate for a default-volume run* and merely drift. Deck says 5,612 patients / 540 matched facilities / 804K+ results. At 1,000 patients/market the live figures are **5,668 / 527 matched (543 total) / 804,523** — every one within ~2.4%, and 804K+ exact. The original "540 exceeds the entire facility population" verdict was an artefact of judging a default-volume statistic against smoke-volume data. | open — derive from manifest |
| **F-002** | medium | `verify_platform.py` check [4/9] (generator determinism) is environment-dependent: same tree, same commit, EXIT=0 without `MULTIAMC_*` env vars and EXIT=1 with them. Nothing in the repo records which tenant the committed `/modeling` artifacts target, so the check silently assumes the FauxUni defaults and any branch legitimately targeting another tenant goes red. The check restores `/modeling` from backup in its `finally` block, so it is non-destructive. Fix: a committed target descriptor read by both generator and check. | open |
| **F-003** | low | `modeling/Readme.md` states the checked-in definitions point at the FauxUni endpoint — stale immediately after any retarget, because the generator regenerates item directories but not prose. | open |
| **F-008** | medium | The `subprocess.run` invoking the Synthea JAR has no `timeout`, so a hung market generation blocks the notebook indefinitely with no diagnostic. | open |
| **F-031** | low | `diagnosis_key` is null on 364 of 1,815 rows (20.1%) in both mortality and readmission facts. **Proven source-faithful, not a join defect**: exactly 364 inpatient encounters have a null `reasoncode` in Synthea, matching 1:1. Remains a live analytic hazard — any measure sliced by diagnosis silently drops a fifth of inpatient encounters — but no code change is warranted. | documented |
| **F-013** | low | `GET /lakehouses/{id}/tables` returns HTTP 400 `UnsupportedOperationForSchemasEnabledLakehouse`. **Not a defect** — positive confirmation that all three lakehouses deployed schema-enabled, which the notebooks require. Enumeration must go via SQL endpoint `INFORMATION_SCHEMA` or the OneLake DFS API; `fabric-sql.ps1` was built for this. | closed |

---

## 4. What the live run proved works

Rigour cuts both ways. These are results, not reassurance — each is a claim the static
audit could not make.

| Claim | Evidence |
|---|---|
| **The round-2 `dim_payer` fix prevented a real fivefold key duplication** | Silver holds **50 payer rows with only 10 distinct ids** — five market exports each emitting the same 10 payers. Without the `groupBy("id")` added in round 2, `payer_key` would have been duplicated fivefold. Live: `dim_payer` = 10 rows / 10 distinct keys. The remediation is **load-bearing, not defensive**. (F-033) |
| **All 39 foreign-key edges have zero orphans** | Independent SQL replay reproduced every counter in `scorecard.model_validation`. All 9 dimensions have unique non-null keys; all 9 facts are unique on **both** surrogate and business keys. (F-033) |
| **`dim_date` is gap-free and covers every fact** | 1923-09-17 → 2027-09-17, no sentinel or future values. (F-033) |
| **No table was stranded on an old publication run** | Every Gold table carries the single current `publication_run_id`. (F-033) |
| **Direct Lake resolves correctly against the retargeted bindings** | **25 of 25 partitions authored `mode: directLake`**, queries succeed, no DirectQuery fallback. **Facility Count 460 and Patient Count 1,692 match Gold exactly.** The crosswalk resolved real NC hospitals — Duke, UNC, Novant, Rex, Presbyterian. (F-024) |
| **Published and demo ratings stay distinct** | Published Overall Star Rating 4.06 vs Demo Calculated 3.05 vs Demo Scenario 4.33 — demo scenario logic does not contaminate published ratings. Audit §6.7 satisfied. (F-024) |
| **Fabric IQ is available in this tenant and region** | The 100-part Ontology item created successfully: **16 entities, 33 relationships, every binding resolves**. (F-024) |
| **Synthea v3.4.0 CSV schema is compatible with the ingestion contract** | 22 typed Silver tables from all 18 CSVs with **no column-level failure**, including `claims_transactions` at 560MB and `observations` at 194MB. Audit §6.6 recorded this as unverifiable without a live run. (F-016) |
| **The PX-1 fatal `NameError` fix is correct** | Notebook 01 completed and all five markets uploaded to Bronze — its first ever successful execution. (F-011) |
| **The CMS release pin works against a live metadata response** | Pin `2026-08-13` matched the published release for all six datasets, so the republish-mismatch abort correctly did **not** fire. The column contract validated statically against release 2026-05-13 still holds. (F-012, F-010) |
| **Configuration propagated end to end** | 1,500 living + 192 deceased = 1,692 across exactly 5 cities, confirming `synthea_patients_per_market=300` reached the Synthea CLI for all five market runs. 1,692 is correct behaviour — Synthea's `-p` targets living population and generates deceased on top — not overshoot. (F-017) |
| **Public egress from Fabric notebooks works** | Synthea JAR pulled from github.com; six datasets from data.cms.gov. |
| **The static suite still passes after every fix** | `verify_platform.py`: **OK 139 checks passed** (115 baseline + 24 from the new Test Tenant value set), re-run after each fix commit. |
| **The retarget is surgical** | `91a79c7`: 51 files, 100 insertions / 100 deletions; only binding values moved. The **579 uuid5 logical identifiers** derived from artifact names are untouched, confirming the generator separates tenant bindings from stable identity as designed. |

---

## 5. Findings rejected after investigation

### F-021 — "`fact_mortality` and `fact_readmission` are unfiltered copies" — REJECTED

A validation agent reported **as a blocker** that `quality.fact_mortality` and
`quality.fact_readmission` are unfiltered copies of the 1,815 inpatient encounters, on
the evidence that both have exactly 1,815 rows with identical year distributions.

**The claim is wrong.** It was verified directly and rejected:

- Both facts are deliberately grained at the **denominator population**, with numerator
  events carried as flags. This is the standard construction for healthcare quality
  measures.
- `fact_readmission` = one row per eligible discharge, with `readmitted_30_days_flag`
  TRUE on **250** rows (13.77%) and `ed_visit_after_discharge_flag` TRUE on 17.
- `fact_mortality` = one row per inpatient encounter, with `mortality_flag`,
  `expected_mortality`, `icu_flag` and `sepsis_flag`. The numerators are not the same
  events: **~251 readmissions against 37 deaths**, and the two facts share **no
  surrogate keys**.
- **The column sets are entirely different**: `length_of_stay` and `readmission_days`
  versus `expected_mortality` and `risk_adjusted_mortality`.
- The semantic model confirms the intent: `Eligible Discharges = COUNTROWS(fact_readmission)`
  and `30-Day Readmissions = CALCULATE(COUNTROWS(fact_readmission), readmitted_30_days_flag = TRUE())`.
  250/1815 = 0.13774, which equals the DAX measure exactly.
- Equal row counts are the **expected consequence** of both denominators being the
  inpatient encounter set.

Publishing this finding would have been precisely the confidently-wrong failure the whole
exercise exists to prevent. It is recorded so the reasoning is not relitigated.

*Note on numbers:* the finding record cites 250 readmission events and the run brief
cites 251; the difference is a run-to-run count between publication runs and does not
affect the conclusion. The 37-death and zero-shared-key figures come from the run brief;
the finding ledger records the readmission flag counts directly but not the mortality
flag count, so those two figures are not independently reproduced here.

### Two suspicious null rates, both proven legitimate

- **`fact_cms_measure_result.facility_key` 99.6% null** — by design, not a broken join.
  See F-027 above: 190 of 213 crosswalk CCNs are not hospitals, and CMS publishes
  hospital measures only.
- **`diagnosis_key` 20% null** — source-faithful. Exactly 364 of 1,815 inpatient
  encounters have a null `reasoncode` in Synthea, matching the fact null count 1:1.
  Orphans are structurally impossible because `dim_diagnosis` is built by unioning those
  same reason codes. (F-031)

---

## 6. Two defects the engineer introduced or fell for

Reported plainly, because both are evidence that the safety mechanisms work.

### F-034 — a float into a bigint column, failing *after* all 14 Gold tables were written

While fixing F-027, the new coverage metric emitted `round(rate * 100, 2)` — a **float** —
into `model_validation.metric_value`, which is a **bigint**. `spark.createDataFrame`
infers that column's type from the tuples, so a single float makes inference fail with
`Can not merge type LongType and DoubleType`.

The failure mode is the bad part: it occurs in `write_validation`, which runs **after
every Gold table has already been rewritten**. Run `515955d3` wrote all 14 tables and
then died at 325s.

**The append-only `publication_state` design worked exactly as documented.** The run left
`IN_PROGRESS` with no `COMPLETE` row — precisely the signal the runbook says means
"`model_validation` describes an earlier publication." The safety mechanism the static
audit praised in theory proved itself under a real failure.

**Fix (`773c78b`)** — report the rate in **basis points** (integer) and coerce every
`metric_value` to `int` inside `write_validation`, so no future ratio-valued metric can
abort an otherwise successful publication.

### F-036 — walked straight into the SQL-endpoint trap documented an hour earlier

**F-023** (found earlier the same day): the Fabric SQL analytics endpoint lags Delta
writes by roughly 3–4 minutes. Immediately after notebook 05 finished, the endpoint
showed `publication_state` with only an `IN_PROGRESS` row and **no `model_validation`
table at all**; four minutes later the same queries returned the `COMPLETE` row and 131
validation rows. OneLake DFS listing was authoritative and correct the whole time. This
actively sabotages the documented procedure — `data_engineering/Readme.md` steps 4–6 tell
the operator that "an `IN_PROGRESS` with no terminal row means the run was killed", so an
operator following the doc immediately after a successful run reaches exactly the wrong
conclusion.

**Then, roughly an hour later, while diagnosing F-034:** the engineer queried
`publication_state`, saw no row for run `515955d3`, and concluded it had died at startup.
**Wrong.** The IN_PROGRESS row appeared minutes later, timestamped at actual run start —
the run had reached line 184 immediately and died 300 seconds later in validation.

What localised the failure correctly was a different check: **which Gold tables carry the
new `publication_run_id`**. 13 of 14 did; `model_validation` did not. That pinpointed the
validation block precisely and is immediate, with no sync lag.

**Status:** the lag is documented in `data_engineering/Readme.md` (`7f9ac78`). The
**run-id cross-check is not yet documented as the primary localisation procedure** —
F-036 remains open for that reason.

The lesson is worth stating without softening: knowing about a trap, and having written
it down an hour earlier, was not enough to avoid it. Only a procedure that does not
depend on the lagging surface avoids it.

---

## 7. Open items requiring an owner decision

These need a decision, not a patch.

| # | Item | Decision needed | Finding |
|---|---|---|---|
| 1 | **GitHub PAT for Fabric Git integration** | Issue a classic (`ghp_`) or fine-grained (`github_pat_`) PAT so the documented Git deployment path can be exercised at all. Until then the README/deployment-guide instructions are unverified. | F-004, F-005 |
| 2 | **Deck headline statistics** | ~~Decide which metric "matched facilities" should show.~~ **Largely resolved by the full-volume run (§9): the stats are correct for default volume.** The remaining, narrower decision is whether to derive deck stats from the publication manifest so they cannot go stale, or accept ~2% drift between Synthea runs. | F-039, F-025, F-019 |
| 3 | **Scorecard coverage intent** | Is a scorecard meant to cover every facility, every unique CMS hospital, or only scoreable acute-care hospitals? 19 of 460 is either correct-by-design or a failure, and the answer determines the gate threshold. | F-029, F-027 |
| 4 | **Service line signal** | `providers.speciality` is single-valued in Synthea v3.4.0, so the service-line dimension is a single bar at 100%. Switch to `encounters.encounterclass` (10 distinct values), curate a mapping, or accept a degenerate dimension for the event. | F-018 |
| 5 | **`nearby_cities` completeness** | Extend the market configuration to the ~60 NC municipalities inside the three configured metros, or accept that ~25% of organizations sit in the catch-all and label it as such. | F-015 |
| 6 | **Duplicate facility identities** | Several Synthea facilities are the same hospital under different UUIDs. Reconcile identity, or keep arbitrating collisions by lexicographic minimum (deterministic but business-arbitrary) and restrict the ambiguity counter to CCNs that actually match a CMS hospital. | F-028 |
| 7 | **`facility_type` self-consistency** | Derive it from the CCN provider-type digit, or surface `match_status` on `dim_facility` so a blank scorecard is legible to a report user. | F-032 |
| 8 | **Committed-artifact target descriptor** | Record in the repo which tenant `/modeling` was generated against, so the determinism check stops being environment-dependent and CI stops going red on legitimately retargeted branches. | F-002 |
| 9 | **Run-id localisation procedure** | Promote "which Gold tables carry the new `publication_run_id`" to the primary failure-localisation step in the runbook, and demote the `publication_state` read to confirmation. | F-036, F-023 |
| 10 | **Static gaps still unfixed** | Orphan checks still pass vacuously on all-null FKs (F-006); the Synthea subprocess still has no `timeout` (F-008). Both were found statically and are not fixed. | F-006, F-008 |

---

## 8. Reproducing this

| Artifact | Where |
|---|---|
| Deployment journal (478 lines, Intent/Command/Result/Evidence/Why) | `deployment-log.md` |
| Finding ledger, 39 rows with severity, symptom, root cause, evidence, disposition, status | `deploy_findings` |
| Verification ledger, 38 checks with command, exit code and output snippet | `anvil_checks` |
| Raw notebook job responses | `raw/run-*.json`, `raw/smoke-*.json` |
| Deployment helpers | `fabric-helper.ps1`, `fabric-sql.ps1`, `run-notebook.ps1`, `deploy-data-engineering.ps1`, `deploy-modeling.ps1` |
| Fix commits | `7f9ac78` (seven fixes), `773c78b` (the regression), `dcee2ca` (two residual inversions) |

**Pre-deployment gates run on every fix:** AST parse of all edited files; unit test of
`market_city_key` variants (hyphen/space/case collapse); unit test of the directionality
classifier (46 cases, 0 misclassified); generator regeneration scope check (only
`fact_mortality.tmdl` and `fact_readmission.tmdl` changed, no binding drift);
`verify_platform.py` **139 checks passed**.

**Caveats on everything above:**

1. The **139-check** figure is the suite as committed at `dcee2ca`, re-run after each
   fix. At the time of writing, the working tree carries two uncommitted changes made
   outside this run — an extension of `verify_platform.py` to a tenth check group
   (145 checks) and a revert of `synthea_patients_per_market` to 1,000 — so a suite
   run today will not reproduce "139" exactly. The one failing check in the current
   tree is `generator-determinism`, which is F-002: it compares regenerated `/modeling`
   output against whatever is committed, and this branch legitimately commits
   tenant-retargeted artifacts.
2. Every number in this report comes from the deployment journal, the finding ledger,
   the verification ledger, or a commit message. Where two sources disagree, or where a
   figure is missing, that is said explicitly rather than reconciled silently.
3. The defect findings above were established at **SMOKE volume** (300 patients/market).
   A subsequent **full-volume run at the configured 1,000/market** (§9) reproduced every
   fix and found no new defect class.
4. The **Git-integration deployment path is unverified** (F-005).
5. `cms_release_pin = 2026-08-13` — CMS republication changes counts.
6. Only the fix commits listed above are candidates for backport to `audit/first-pass`.
   `91a79c7` (tenant retarget) must **not** be backported — it would reintroduce the
   hardcoded-binding defect class that branch exists to remove.

---

## 9. The full-volume run — and the finding it retracted

Everything in §1–§8 was established at smoke volume, 300 patients per market. The
platform was then re-run at its configured default of **1,000 per market** — 3.3×
the data. Run `8b8ed82b`.

### Result: no new defects

| Notebook | Smoke | Full volume |
|---|---|---|
| 01 Generate Synthea | 324s | 487s |
| 02 Bronze → Silver | 284s | 405s |
| 03 Ingest CMS | 61s | **41s** |
| 04 Source-Separated Silver | 304s | 344s |
| 05 Gold Dimensional Model | 284s | 385s |

Publication **COMPLETE**, **99 PASS / 43 INFO / 0 FAIL** — an identical status
distribution to smoke. All nine fixes held: five balanced markets (1,100–1,167
patients each, so F-014 stays fixed), `dim_organization` a single `Multi-Market`
row (F-020), directionality a genuine three-state domain at 97 / 60 / 16 (F-022),
and all four corrected measures — `Hybrid_HWM`, `Hybrid_HWR`, `OP_23`,
`SAFE_USE_OF_OPIOIDS` — carrying their corrected direction.

Two observations worth keeping. Durations scaled about **1.3× for 3.3× the data**,
so Spark job startup dominates at these sizes rather than data volume. And
notebook 03 ran *faster* concurrently (41s) than it had alone sequentially (61s) —
the 01/02 branch never starved it, so on an F64 there is no capacity contention to
confuse with a code defect.

### The finding it retracted — F-039

**F-039 claimed the deck's "540 matched facilities" exceeded the entire facility
population and was "indefensible under every interpretation." That was wrong.**

The error was methodological, and it is the most instructive thing in this report.
The deck's statistics were generated from a run at the repository's **default**
volume. They were then reconciled against **smoke** data, where the facility
population genuinely is only 460 — so a claim of 540 looked arithmetically
impossible. It was not impossible; it was measured against the wrong baseline.

At default volume:

| Deck claim | Live value | Delta |
|---|---|---|
| 5,612 synthetic patients | 5,668 `dim_patient` | 1.0% |
| 540 matched facilities | 527 `matched_provider_reference` (543 total) | 2.4% |
| 804K+ CMS result rows | 804,523 | exact |

Every figure is within Synthea's run-to-run variance. The real defect is far
narrower than recorded: the statistics are **hardcoded**, so they drift silently
as the generator varies. Severity drops from high to medium, and the owner
decision — "which metric should the slide show?" — largely evaporates.

The general lesson: **a reconciliation is only as good as the baseline it reconciles
against.** Comparing a production-configuration statistic against smoke-configuration
data manufactures a defect that does not exist. This is the third time in this
exercise that a conclusion was drawn from an experiment that did not test what it
appeared to test (see F-036, and the mutation-test misfire in the deployment
journal). Documented rather than quietly corrected, because the pattern matters
more than the individual error.

### One small mystery closed (F-041)

The report previously noted "one `model_validation` row per run unaccounted for by
PASS/INFO/FAIL." It is a sentinel row carrying `validation_status = 'COMPLETE'`
written alongside the 142 real metric rows: 99 + 43 + 1 = 143. Benign and by
design.
