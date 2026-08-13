# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse_name": "BronzeLakehouse",
# META       "default_lakehouse_workspace_id": "",
# META       "known_lakehouses": []
# META     }
# META   }
# META }

# MARKDOWN ********************

# # Generate Enhanced Synthea Data
# 
# Generates a deterministic patient population across the configured synthea_markets, stages header-safe CSV data, extracts provider references, exports FHIR R4 Organization/Location resources, and creates explicitly synthetic facility supplements.


# CELL ********************

import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import urllib.request
import zipfile


CONFIG = notebookutils.variableLibrary.getLibrary("MultiAMC_Config")
SYNTHEA_STATE = CONFIG.synthea_state
# Synthea takes the full state name but its bundled provider references are keyed
# by the two-letter postal abbreviation, so both have to travel together.
SYNTHEA_STATE_ABBREVIATION = CONFIG.synthea_state_abbreviation.strip().upper()
if len(SYNTHEA_STATE_ABBREVIATION) != 2:
    raise ValueError(
        "synthea_state_abbreviation must be a two-letter postal code, got "
        f"{CONFIG.synthea_state_abbreviation!r}"
    )
# Markets travel with the state. Previously the cities were hardcoded to North
# Carolina while synthea_state was configurable, so changing the state produced a
# population whose geography contradicted its cities.
MARKETS = json.loads(CONFIG.synthea_markets)
if not MARKETS:
    raise ValueError("synthea_markets must contain at least one {city, seed} entry")
for market in MARKETS:
    missing_keys = {"city", "seed", "market_name"} - set(market)
    if missing_keys:
        raise ValueError(
            f"synthea_markets entry {market} is missing {sorted(missing_keys)}"
        )
# Organizations appear in cities beyond the seeded ones, so each market declares
# the surrounding cities it absorbs. Anything unmatched rolls up to "<state> Other".
# Source city names are not punctuated consistently: the Synthea provider
# reference spells the same city both "WINSTON SALEM" and "WINSTON-SALEM", so
# matching on case alone stranded 38 organizations in the catch-all and left a
# seeded market reporting 62 facilities instead of 100. Fold away every
# non-alphanumeric character on both sides of the lookup so spelling variants
# collapse onto one key.
def market_city_key(city: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", str(city).upper())


CITY_TO_MARKET = {}
for market in MARKETS:
    for city in [market["city"], *market.get("nearby_cities", [])]:
        CITY_TO_MARKET[market_city_key(city)] = market["market_name"]
UNASSIGNED_MARKET_NAME = f"{SYNTHEA_STATE} Other"
HEALTH_SYSTEMS = json.loads(CONFIG.synthea_health_systems)
if not HEALTH_SYSTEMS:
    raise ValueError("synthea_health_systems must contain at least one name")
# Empty means "simulate up to today", which keeps the data looking current but
# makes the encounter set depend on the run date. Set a yyyyMMdd value for a
# fully reproducible population.
SYNTHEA_REFERENCE_DATE = (CONFIG.synthea_reference_date or "").strip()
if SYNTHEA_REFERENCE_DATE and not re.fullmatch(r"\d{8}", SYNTHEA_REFERENCE_DATE):
    raise ValueError(
        "synthea_reference_date must be empty or yyyyMMdd, got "
        f"{SYNTHEA_REFERENCE_DATE!r}"
    )
PATIENTS_PER_MARKET = CONFIG.synthea_patients_per_market
FORCE_RELOAD = CONFIG.synthea_force_reload
# A pinned release tag makes the population reproducible. master-branch-latest is
# a rolling tag, so two runs weeks apart silently used different generators.
SYNTHEA_RELEASE = CONFIG.synthea_release
EXPECTED_JAR_SHA256 = (CONFIG.synthea_jar_sha256 or "").strip().lower()

# Bronze is resolved from configuration like Silver and Gold. Relying on the
# notebook's default lakehouse binding instead made bronze_lakehouse_name dead
# configuration, so a target tenant that renamed the lakehouse would silently
# keep writing to whichever lakehouse Git auto-bound.
BRONZE_LAKEHOUSE = notebookutils.lakehouse.get(CONFIG.bronze_lakehouse_name)
BRONZE_FILES = (
    f"abfss://{BRONZE_LAKEHOUSE.workspaceId}"
    "@onelake.dfs.fabric.microsoft.com/"
    f"{BRONZE_LAKEHOUSE.id}/Files"
)

SYNTHEA_DIR = Path("/tmp/synthea")
RUNS_DIR = SYNTHEA_DIR / "runs"
CONSOLIDATED_DIR = SYNTHEA_DIR / "consolidated"
CSV_OUTPUT = CONSOLIDATED_DIR / "csv"
FHIR_OUTPUT = CONSOLIDATED_DIR / "fhir"
REFERENCE_OUTPUT = CONSOLIDATED_DIR / "reference"
SYNTHEA_JAR_URL = (
    "https://github.com/synthetichealth/synthea/releases/download/"
    f"{SYNTHEA_RELEASE}/synthea-with-dependencies.jar"
)
# The cache path carries the release, so switching releases cannot silently reuse
# a JAR downloaded by an earlier session.
SYNTHEA_JAR = SYNTHEA_DIR / f"synthea-with-dependencies-{SYNTHEA_RELEASE}.jar"

PROVIDER_FILES = {
    "hospitals.csv": "Acute Care Hospital",
    "longterm.csv": "Long-Term Care Hospital",
    "nursing.csv": "Skilled Nursing Facility",
    "rehab.csv": "Rehabilitation Facility",
    "hospice.csv": "Hospice",
    "dialysis.csv": "Dialysis Center",
    "home_health_agencies.csv": "Home Health Agency",
    "urgent_care_facilities.csv": "Urgent Care",
    "primary_care_facilities.csv": "Primary Care",
    "ambulatory_surgical_center.csv": "Ambulatory Surgical Center",
}

print(
    f"Generating {PATIENTS_PER_MARKET * len(MARKETS):,} patients across "
    f"{len(MARKETS)} {SYNTHEA_STATE} markets"
)
print(f"Markets: {', '.join(market['city'] for market in MARKETS)}")
print(f"Synthea release: {SYNTHEA_RELEASE}")
print(f"Force reload: {FORCE_RELOAD}")


def read_base_properties() -> str:
    with zipfile.ZipFile(SYNTHEA_JAR) as jar:
        candidates = [
            name for name in jar.namelist()
            if name == "synthea.properties" or name.endswith("/synthea.properties")
        ]
        if not candidates:
            raise FileNotFoundError("synthea.properties was not found in the Synthea JAR")
        return jar.read(candidates[0]).decode("utf-8")


def run_synthea(market: dict) -> tuple[Path, Path]:
    slug = market["city"].lower().replace(" ", "-")
    run_dir = RUNS_DIR / slug
    output_dir = run_dir / "output"
    csv_dir = output_dir / "csv"
    fhir_dir = output_dir / "fhir"
    properties_path = run_dir / "synthea.properties"

    run_dir.mkdir(parents=True, exist_ok=True)
    properties_text = read_base_properties()
    overrides = f"""

# Multi-AMC Hack deterministic multi-market overrides
exporter.baseDirectory = {output_dir.as_posix()}
exporter.csv.export = true
exporter.csv.append_mode = false
exporter.csv.folder_per_run = false
exporter.csv.included_files =
exporter.csv.excluded_files =
exporter.fhir.export = false
exporter.fhir.bulk_data = true
exporter.fhir.transaction_bundle = false
exporter.hospital.fhir.export = true
exporter.practitioner.fhir.export = false
generate.log_patients.detail = none
"""
    properties_path.write_text(properties_text + overrides, encoding="utf-8")

    command = [
        "java",
        "-jar",
        str(SYNTHEA_JAR),
        "-c",
        str(properties_path),
        "-p",
        str(PATIENTS_PER_MARKET),
        "-s",
        str(market["seed"]),
        # -s seeds the patient stream only. clinicianSeed and referenceTime both
        # default to System.currentTimeMillis(), so without these the clinician
        # UUIDs behind dim_provider.provider_key churn on every run and the
        # simulation end date moves, which the release pin alone cannot prevent.
        "-cs",
        str(market.get("clinician_seed", market["seed"] + 1)),
    ]
    if SYNTHEA_REFERENCE_DATE:
        command += ["-r", SYNTHEA_REFERENCE_DATE]
    command += [SYNTHEA_STATE, market["city"]]
    print(
        f"Generating {PATIENTS_PER_MARKET:,} patients for {market['city']} "
        f"(seed {market['seed']})..."
    )
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        cwd=str(run_dir),
    )
    if result.returncode != 0:
        print(result.stdout[-4000:])
        print(result.stderr[-4000:])
        raise RuntimeError(
            f"Synthea failed for {market['city']} with exit code {result.returncode}"
        )
    if not csv_dir.exists() or not any(csv_dir.glob("*.csv")):
        raise FileNotFoundError(f"Synthea did not create CSV output for {market['city']}")
    return csv_dir, fhir_dir


def consolidate_csvs(csv_dirs: list[Path], destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    file_names = sorted({path.name for directory in csv_dirs for path in directory.glob("*.csv")})
    for file_name in file_names:
        expected_header = None
        destination_path = destination / file_name
        with destination_path.open("w", encoding="utf-8", newline="") as output_file:
            writer = None
            for source_dir in csv_dirs:
                source_path = source_dir / file_name
                if not source_path.exists():
                    continue
                with source_path.open("r", encoding="utf-8-sig", newline="") as source_file:
                    reader = csv.reader(source_file)
                    header = next(reader, None)
                    if not header:
                        raise ValueError(f"Missing CSV header in {source_path}")
                    normalized_header = [column.strip().upper() for column in header]
                    if expected_header is None:
                        expected_header = normalized_header
                        writer = csv.writer(output_file)
                        writer.writerow(header)
                    elif normalized_header != expected_header:
                        raise ValueError(
                            f"Inconsistent header for {file_name}: "
                            f"{normalized_header} != {expected_header}"
                        )
                    writer.writerows(reader)
        if expected_header is None or not any(
            column == "ID" or "PATIENT" in column for column in expected_header
        ):
            raise ValueError(f"Unrecognized Synthea header in {destination_path}")


def consolidate_fhir(fhir_dirs: list[Path], destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    patterns = {
        "Organization.ndjson": "Organization*.ndjson",
        "Location.ndjson": "Location*.ndjson",
    }
    for output_name, pattern in patterns.items():
        source_files = sorted(
            path for directory in fhir_dirs if directory.exists() for path in directory.glob(pattern)
        )
        if not source_files:
            raise FileNotFoundError(f"No FHIR R4 files matched {pattern}")
        with (destination / output_name).open("w", encoding="utf-8", newline="\n") as output_file:
            for source_path in source_files:
                with source_path.open("r", encoding="utf-8") as source_file:
                    for line in source_file:
                        if line.strip():
                            output_file.write(line.rstrip("\r\n") + "\n")


def extract_provider_references(destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    rows = []
    fieldnames = []
    with zipfile.ZipFile(SYNTHEA_JAR) as jar:
        for file_name, facility_type in PROVIDER_FILES.items():
            resource_name = f"providers/{file_name}"
            if resource_name not in jar.namelist():
                raise FileNotFoundError(f"{resource_name} is missing from the Synthea JAR")
            with jar.open(resource_name) as raw_file:
                text_lines = (
                    line.decode("utf-8-sig") for line in raw_file
                )
                reader = csv.DictReader(text_lines)
                for column in reader.fieldnames or []:
                    if column not in fieldnames:
                        fieldnames.append(column)
                for row in reader:
                    if (
                        row.get("state", "").strip().upper()
                        != SYNTHEA_STATE_ABBREVIATION
                    ):
                        continue
                    row["source_file"] = file_name
                    row["facility_type"] = facility_type
                    rows.append(row)

    output_fields = fieldnames + ["source_file", "facility_type"]
    output_path = destination / "provider_facilities.csv"
    with output_path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=output_fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    if not rows:
        raise ValueError(
            f"No {SYNTHEA_STATE} provider reference rows were extracted"
        )
    print(f"Extracted {len(rows):,} {SYNTHEA_STATE} provider reference rows")


def normalize_match(value: str) -> str:
    return "".join(character for character in value.upper() if character.isalnum())


def create_facility_supplement(destination: Path) -> None:
    provider_path = destination / "provider_facilities.csv"
    with provider_path.open("r", encoding="utf-8-sig", newline="") as provider_file:
        provider_rows = list(csv.DictReader(provider_file))
    providers_by_name_zip = {
        (
            normalize_match(row.get("name", "")),
            "".join(character for character in row.get("zip", "") if character.isdigit())[:5],
        ): row
        for row in provider_rows
    }

    organizations_path = CSV_OUTPUT / "organizations.csv"
    with organizations_path.open("r", encoding="utf-8-sig", newline="") as organizations_file:
        organizations = list(csv.DictReader(organizations_file))

    systems = [
        (f"SYNTH-SYS-{index:02d}", name)
        for index, name in enumerate(HEALTH_SYSTEMS, start=1)
    ]
    ownership_types = ["Nonprofit", "Public", "For Profit"]
    urban_cities = {market_city_key(market["city"]) for market in MARKETS}
    output_rows = []

    for organization in organizations:
        organization_id = organization.get("Id") or organization.get("ID")
        name = organization.get("NAME", "")
        city = organization.get("CITY", "")
        zip_code = organization.get("ZIP", "")
        key = (
            normalize_match(name),
            "".join(character for character in zip_code if character.isdigit())[:5],
        )
        provider = providers_by_name_zip.get(key, {})
        digest = int(hashlib.sha256(organization_id.encode("utf-8")).hexdigest()[:12], 16)
        system_id, system_name = systems[digest % len(systems)]
        bed_count_text = provider.get("bed_count", "").strip()
        bed_count = int(float(bed_count_text)) if bed_count_text else None
        if bed_count is not None and bed_count >= 300:
            teaching_status = "Major Teaching"
        elif bed_count is not None and bed_count >= 150:
            teaching_status = "Minor Teaching"
        else:
            teaching_status = "Non-Teaching"

        city_key = market_city_key(city)
        market_name = CITY_TO_MARKET.get(city_key, UNASSIGNED_MARKET_NAME)

        output_rows.append(
            {
                "organization_id": organization_id,
                "health_system_id": system_id,
                "health_system_name": system_name,
                "market_name": market_name,
                "teaching_status": teaching_status,
                "ownership_type": ownership_types[digest % len(ownership_types)],
                "rural_urban_classification": (
                    "Urban" if city_key in urban_cities else "Suburban/Rural"
                ),
                "supplemental_is_synthetic": "true",
                "supplemental_source": (
                    "Synthetic hackathon enrichment; not an authoritative facility attribute"
                ),
            }
        )

    output_path = destination / "facility_supplemental.csv"
    with output_path.open("w", encoding="utf-8", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=list(output_rows[0]))
        writer.writeheader()
        writer.writerows(output_rows)
    print(f"Created synthetic supplements for {len(output_rows):,} utilized organizations")


def replace_lakehouse_folder(local_source: Path, lakehouse_destination: str) -> None:
    # Validate the source before deleting the destination. Removing first meant a
    # missing local folder destroyed good Bronze data and only then raised.
    if not local_source.is_dir():
        raise FileNotFoundError(
            f"{local_source} does not exist, so {lakehouse_destination} was left "
            "untouched. Set synthea_force_reload to true and rerun."
        )
    source_files = [path for path in sorted(local_source.iterdir()) if path.is_file()]
    if not source_files:
        raise FileNotFoundError(
            f"{local_source} contains no files, so {lakehouse_destination} was "
            "left untouched. Set synthea_force_reload to true and rerun."
        )
    if notebookutils.fs.exists(lakehouse_destination):
        notebookutils.fs.rm(lakehouse_destination, recurse=True)
    notebookutils.fs.mkdirs(lakehouse_destination)
    for source_path in source_files:
        destination_path = f"{lakehouse_destination}/{source_path.name}"
        notebookutils.fs.cp(f"file:{source_path}", destination_path, recurse=False)
        print(f"Copied {source_path.name} -> {destination_path}")


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ensure_synthea_jar() -> str:
    """Download the pinned Synthea JAR and prove it is the expected artifact."""
    if not SYNTHEA_JAR.exists():
        print(f"Downloading Synthea {SYNTHEA_RELEASE}...")
        temporary_path = SYNTHEA_JAR.with_suffix(".jar.partial")
        # urllib removes the undeclared dependency on the wget binary, and the
        # partial file keeps an interrupted download from being cached as valid.
        try:
            with urllib.request.urlopen(SYNTHEA_JAR_URL, timeout=300) as response:
                with temporary_path.open("wb") as handle:
                    shutil.copyfileobj(response, handle)
        except Exception:
            temporary_path.unlink(missing_ok=True)
            raise
        temporary_path.replace(SYNTHEA_JAR)

    checksum = sha256_of(SYNTHEA_JAR)
    if EXPECTED_JAR_SHA256 and checksum != EXPECTED_JAR_SHA256:
        SYNTHEA_JAR.unlink(missing_ok=True)
        raise ValueError(
            f"Synthea {SYNTHEA_RELEASE} checksum mismatch. "
            f"Expected {EXPECTED_JAR_SHA256}, got {checksum}. "
            "Update synthea_jar_sha256 if the pinned release changed."
        )
    if not EXPECTED_JAR_SHA256:
        print(
            "synthea_jar_sha256 is empty; recording the checksum without "
            "enforcing it"
        )
    return checksum


def required_java_major(jar_path: Path) -> int:
    """Read the class-file major version the JAR was compiled against."""
    with zipfile.ZipFile(jar_path) as jar:
        class_names = [
            name
            for name in jar.namelist()
            if name.startswith("org/mitre/synthea/") and name.endswith(".class")
        ]
        if not class_names:
            raise ValueError(f"{jar_path.name} contains no Synthea classes")
        with jar.open(sorted(class_names)[0]) as handle:
            header = handle.read(8)
    # Class-file major 55 is Java 11, 61 is Java 17, 65 is Java 21.
    return int.from_bytes(header[6:8], "big")


def installed_java_major() -> int | None:
    """Return the running JVM feature version, or None if java is unavailable."""
    try:
        completed = subprocess.run(
            ["java", "-version"],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
    except (FileNotFoundError, subprocess.SubprocessError):
        return None
    match = re.search(r'version "(\d+)(?:\.(\d+))?', completed.stderr + completed.stdout)
    if not match:
        return None
    major = int(match.group(1))
    # Java 8 and earlier report as 1.8.0_xxx.
    if major == 1 and match.group(2):
        major = int(match.group(2))
    return major


def assert_java_compatible() -> None:
    """Fail fast with an actionable message instead of UnsupportedClassVersionError.

    Fabric Runtime 1.3 ships Java 11 and Runtime 2.0 ships Java 21. Synthea
    v4.0.0 and later are compiled for Java 17, so pinning a newer release
    without also moving the notebook to Runtime 2.0 fails at generation time.
    """
    class_major = required_java_major(SYNTHEA_JAR)
    needed = class_major - 44
    installed = installed_java_major()
    if installed is None:
        raise RuntimeError(
            "java was not found on the Spark driver. Attach the notebook to a "
            "Fabric runtime that provides a JVM."
        )
    if installed < needed:
        raise RuntimeError(
            f"Synthea {SYNTHEA_RELEASE} is compiled for Java {needed} but this "
            f"runtime provides Java {installed}. Either pin synthea_release to a "
            "Java-{installed}-compatible version (v3.4.0 targets Java 11) or "
            "attach this notebook to Fabric Runtime 2.0, which ships Java 21."
        )
    print(f"Java {installed} satisfies Synthea {SYNTHEA_RELEASE} (needs {needed})")


SYNTHEA_DIR.mkdir(parents=True, exist_ok=True)
jar_checksum = ensure_synthea_jar()
print(
    f"Synthea JAR: {SYNTHEA_JAR.stat().st_size / 1024 / 1024:.1f} MB, "
    f"sha256 {jar_checksum}"
)
assert_java_compatible()

if FORCE_RELOAD:
    for directory in (RUNS_DIR, CONSOLIDATED_DIR):
        if directory.exists():
            shutil.rmtree(directory)

# Written only after every consolidation step succeeds, so a run interrupted
# midway through consolidate_csvs cannot be mistaken for a complete population.
COMPLETION_SENTINEL = CONSOLIDATED_DIR / "generation_complete.json"
GENERATION_INPUTS = {
    "synthea_release": SYNTHEA_RELEASE,
    "synthea_jar_sha256": jar_checksum,
    "synthea_state": SYNTHEA_STATE,
    "synthea_state_abbreviation": SYNTHEA_STATE_ABBREVIATION,
    "synthea_reference_date": SYNTHEA_REFERENCE_DATE,
    "patients_per_market": PATIENTS_PER_MARKET,
    "markets": MARKETS,
    "health_systems": HEALTH_SYSTEMS,
}


def reusable_population_available() -> bool:
    """A previous population may only be reused if it is complete and matching."""
    if FORCE_RELOAD or not COMPLETION_SENTINEL.exists():
        return False
    try:
        previous = json.loads(COMPLETION_SENTINEL.read_text(encoding="utf-8"))
    except ValueError:
        print("Completion sentinel is unreadable; regenerating")
        return False
    if previous.get("inputs") != GENERATION_INPUTS:
        print("Configuration changed since the cached population; regenerating")
        return False
    # Every downstream folder must still be present, because the upload step
    # replaces all three Bronze folders regardless of which path produced them.
    for directory in (CSV_OUTPUT, FHIR_OUTPUT, REFERENCE_OUTPUT):
        if not directory.exists() or not any(directory.iterdir()):
            print(f"{directory.name} is missing or empty; regenerating")
            return False
    return True


# synthea_force_reload previously only deleted temporary directories; generation
# ran unconditionally, so the variable did not do what its name promised.
reusable_population = reusable_population_available()
if reusable_population:
    print(
        "synthea_force_reload is false and a complete, matching population "
        "already exists; reusing it instead of regenerating"
    )
else:
    csv_outputs = []
    fhir_outputs = []
    for market in MARKETS:
        csv_dir, fhir_dir = run_synthea(market)
        csv_outputs.append(csv_dir)
        fhir_outputs.append(fhir_dir)

    consolidate_csvs(csv_outputs, CSV_OUTPUT)
    consolidate_fhir(fhir_outputs, FHIR_OUTPUT)
    extract_provider_references(REFERENCE_OUTPUT)
    create_facility_supplement(REFERENCE_OUTPUT)
    COMPLETION_SENTINEL.parent.mkdir(parents=True, exist_ok=True)
    COMPLETION_SENTINEL.write_text(
        json.dumps(
            {"completed_at": datetime.now(timezone.utc).isoformat(), "inputs": GENERATION_INPUTS},
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )

# Records exactly which generator and inputs produced this Bronze population.
# On the reuse path the values come from the sentinel, so the manifest describes
# the population that actually exists rather than the current configuration.
REFERENCE_OUTPUT.mkdir(parents=True, exist_ok=True)
(REFERENCE_OUTPUT / "synthea_manifest.json").write_text(
    json.dumps(
        {
            **GENERATION_INPUTS,
            "synthea_jar_url": SYNTHEA_JAR_URL,
            "regenerated": not reusable_population,
        },
        indent=2,
        sort_keys=True,
    ),
    encoding="utf-8",
)

replace_lakehouse_folder(CSV_OUTPUT, f"{BRONZE_FILES}/synthea")
replace_lakehouse_folder(FHIR_OUTPUT, f"{BRONZE_FILES}/synthea_fhir")
replace_lakehouse_folder(REFERENCE_OUTPUT, f"{BRONZE_FILES}/synthea_reference")

print(
    f"Completed Bronze refresh: {len(list(CSV_OUTPUT.glob('*.csv')))} CSV files, "
    f"{len(list(FHIR_OUTPUT.glob('*.ndjson')))} FHIR files, "
    f"{len(list(REFERENCE_OUTPUT.glob('*.csv')))} reference files"
)


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
