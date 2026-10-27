# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse_name": "",
# META       "default_lakehouse_workspace_id": ""
# META     }
# META   }
# META }

# MARKDOWN ********************

# # 03 - Ingest CMS Data to Bronze
# Downloads current authoritative CMS hospital datasets and stages release metadata and CSV files in BronzeLakehouse.


# CELL ********************

import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


CONFIG = notebookutils.variableLibrary.getLibrary("AMC-OMOP")
CMS_DATASETS = {
    "hospital_general_information": "xubh-q36u",
    "hcahps_hospital": "dgck-syfz",
    "complications_deaths_hospital": "ynj2-r877",
    "unplanned_hospital_visits": "632h-zaca",
    "healthcare_associated_infections": "77hc-ibv8",
    "timely_effective_care": "yv7e-xc69",
}

# Schema contract per dataset. A CMS release that drops one of these columns must
# fail ingestion loudly rather than surfacing as an opaque AnalysisException in
# notebook 04. This is the full set notebook 04 dereferences, not a subset.
COMMON_RESULT_COLUMNS = {"Facility ID", "Facility Name", "State"}
REQUIRED_COLUMNS = {
    "hospital_general_information": COMMON_RESULT_COLUMNS
    | {
        "Hospital overall rating",
        "Hospital overall rating footnote",
        "Hospital Type",
        "Hospital Ownership",
    },
    "hcahps_hospital": COMMON_RESULT_COLUMNS
    | {
        "HCAHPS Measure ID",
        "HCAHPS Question",
        "HCAHPS Linear Mean Value",
        "HCAHPS Answer Percent",
        "Patient Survey Star Rating",
        "HCAHPS Answer Percent Footnote",
        "Patient Survey Star Rating Footnote",
        "Number of Completed Surveys",
        "Start Date",
        "End Date",
    },
    "complications_deaths_hospital": COMMON_RESULT_COLUMNS
    | {
        "Measure ID",
        "Measure Name",
        "Score",
        "Denominator",
        "Compared to National",
        "Lower Estimate",
        "Higher Estimate",
        "Footnote",
        "Start Date",
        "End Date",
    },
    "unplanned_hospital_visits": COMMON_RESULT_COLUMNS
    | {
        "Measure ID",
        "Measure Name",
        "Score",
        "Denominator",
        "Compared to National",
        "Lower Estimate",
        "Higher Estimate",
        "Footnote",
        "Start Date",
        "End Date",
    },
    "healthcare_associated_infections": COMMON_RESULT_COLUMNS
    | {
        "Measure ID",
        "Measure Name",
        "Score",
        "Compared to National",
        "Footnote",
        "Start Date",
        "End Date",
    },
    "timely_effective_care": COMMON_RESULT_COLUMNS
    | {
        "Measure ID",
        "Measure Name",
        "Score",
        "Sample",
        "Footnote",
        "Start Date",
        "End Date",
    },
}

LOCAL_ROOT = Path("/tmp/cms_provider_data")
# Bronze is resolved from configuration like Silver and Gold, so
# bronze_lakehouse_name is honoured rather than being dead configuration behind
# the notebook's Git auto-bound default lakehouse.
BRONZE_LAKEHOUSE = notebookutils.lakehouse.get(CONFIG.bronze_lakehouse_name)
BRONZE_LAKEHOUSE_ROOT = (
    f"abfss://{BRONZE_LAKEHOUSE.workspaceId}"
    "@onelake.dfs.fabric.microsoft.com/"
    f"{BRONZE_LAKEHOUSE.id}"
)
BRONZE_ROOT = f"{BRONZE_LAKEHOUSE_ROOT}/{CONFIG.bronze_cms_root}"
METADATA_API = CONFIG.cms_metadata_api
CMS_SOURCE_MODE = str(getattr(CONFIG, "cms_source_mode", "direct")).strip().lower()
CMS_STAGED_PACKAGE = str(getattr(CONFIG, "cms_staged_package", "") or "").strip()
if CMS_SOURCE_MODE not in {"direct", "staged"}:
    raise ValueError("cms_source_mode must be direct or staged")
if CMS_SOURCE_MODE == "staged" and not re.fullmatch(
    r"Files/cms_staged/[0-9a-f]{64}", CMS_STAGED_PACKAGE
):
    raise ValueError("Staged CMS ingestion requires an immutable cms_staged_package path")
# CMS republishes these datasets on its own schedule and always serves the
# current distribution, so an unpinned re-run silently swaps the data under a
# model that six teams are already building on. Setting cms_release_pin makes
# that drift a loud failure instead: the run stops and the operator decides
# whether to accept the new release rather than discovering it in the numbers.
# Leave it empty to accept whatever CMS is currently publishing.
#
# Read defensively: this variable is optional and was added after the first
# deployments, so a workspace whose Variable Library predates it must fall back
# to the previous behaviour rather than crash on an attribute that is allowed
# to be absent. Every other CONFIG value is required, and failing loudly on
# those is correct.
CMS_RELEASE_PIN = (getattr(CONFIG, "cms_release_pin", "") or "").strip()
# MARKDOWN ********************

# ## Source transfer and integrity helpers
# Direct mode uses explicit HTTP content types. Staged mode avoids external HTTP
# from Spark by reading an approved OneLake package. SHA256 and byte counts must
# match before either the original metadata or CSV is trusted.

# CELL ********************

DOWNLOAD_ATTEMPTS = 3


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as binary_file:
        for chunk in iter(lambda: binary_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def copy_staged_file(filename: str, destination: Path, checksum: str, size: int) -> None:
    notebookutils.fs.cp(
        f"{BRONZE_LAKEHOUSE_ROOT}/{CMS_STAGED_PACKAGE}/{filename}",
        f"file:{destination}",
        recurse=False,
    )
    if destination.stat().st_size != size or file_sha256(destination) != checksum:
        raise ValueError("Staged CMS file failed SHA256/size validation")


def download(url: str, destination: Path, *, accept: str) -> None:
    # CMS metadata can return HTTP 403 when JSON content negotiation is omitted.
    request = Request(
        url,
        headers={
            "User-Agent": "Multi-AMC-Hack-Fabric/1.0",
            "Accept": accept,
        },
    )
    last_error: Exception | None = None
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        try:
            with urlopen(request, timeout=180) as response:
                destination.write_bytes(response.read())
            return
        except (URLError, TimeoutError, OSError) as error:
            last_error = error
            if attempt < DOWNLOAD_ATTEMPTS:
                backoff = 2**attempt
                print(
                    f"  attempt {attempt} for {url} failed ({error}); "
                    f"retrying in {backoff}s"
                )
                time.sleep(backoff)
    raise RuntimeError(
        f"Failed to download {url} after {DOWNLOAD_ATTEMPTS} attempts"
    ) from last_error


# MARKDOWN ********************

# ## Validate the complete CMS release
# The package manifest is addressed by its own SHA256. Every dataset must match
# the configured inventory, original CMS distribution and release pin. Both modes
# retain the same required-column checks; staging is not a quality-gate bypass.

# CELL ********************

if LOCAL_ROOT.exists():
    shutil.rmtree(LOCAL_ROOT)
LOCAL_ROOT.mkdir(parents=True)

staged_entries = {}
if CMS_SOURCE_MODE == "staged":
    package_path = LOCAL_ROOT / "package.json"
    notebookutils.fs.cp(
        f"{BRONZE_LAKEHOUSE_ROOT}/{CMS_STAGED_PACKAGE}/package.json",
        f"file:{package_path}",
        recurse=False,
    )
    if file_sha256(package_path) != CMS_STAGED_PACKAGE.rsplit("/", 1)[-1]:
        raise ValueError("Staged CMS package manifest failed SHA256 validation")
    package = json.loads(package_path.read_text(encoding="utf-8"))
    entries = package.get("datasets", [])
    staged_entries = {entry["dataset_key"]: entry for entry in entries}
    if (
        package.get("version") != 1
        or len(entries) != len(CMS_DATASETS)
        or set(staged_entries) != set(CMS_DATASETS)
    ):
        raise ValueError("Staged CMS package does not match the required dataset inventory")

manifest = []
for dataset_key, dataset_id in CMS_DATASETS.items():
    metadata_path = LOCAL_ROOT / f"{dataset_key}.metadata.json"
    csv_path = LOCAL_ROOT / f"{dataset_key}.csv"
    metadata_url = f"{METADATA_API}/{dataset_id}"

    if CMS_SOURCE_MODE == "direct":
        download(metadata_url, metadata_path, accept="application/json")
    else:
        entry = staged_entries[dataset_key]
        if entry["dataset_id"] != dataset_id or entry["metadata_url"] != metadata_url:
            raise ValueError("Staged CMS metadata identity/source does not match configuration")
        copy_staged_file(
            metadata_path.name, metadata_path, entry["metadata_sha256"], entry["metadata_bytes"]
        )
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    distributions = [
        item
        for item in metadata.get("distribution", [])
        if item.get("mediaType") == "text/csv" and item.get("downloadURL")
    ]
    if not distributions:
        raise ValueError(f"CMS dataset {dataset_id} has no CSV distribution")

    # Distribution order is not guaranteed by the API, so select deterministically
    # instead of trusting the first element.
    distribution = sorted(
        distributions,
        key=lambda item: (
            item.get("title") or "",
            item.get("downloadURL") or "",
        ),
    )[0]
    distribution_url = distribution["downloadURL"]
    released = metadata.get("released") or metadata.get("modified")
    if not released:
        raise ValueError(
            f"CMS dataset {dataset_id} metadata has no released or modified date; "
            "release provenance cannot be recorded"
        )
    # Check the pin before downloading so a drifted release costs nothing.
    if CMS_RELEASE_PIN and not str(released).startswith(CMS_RELEASE_PIN):
        raise ValueError(
            f"CMS dataset {dataset_id} ({dataset_key}) is published at release "
            f"{released}, but cms_release_pin requires {CMS_RELEASE_PIN}. CMS has "
            "republished this dataset. Re-point the pin to the new release and "
            "rerun notebooks 03 through 05 together, or clear cms_release_pin to "
            "accept the current release."
        )
    print(f"Downloading {metadata['title']} ({dataset_id})...")
    if CMS_SOURCE_MODE == "direct":
        download(distribution_url, csv_path, accept="text/csv")
    else:
        if entry["download_url"] != distribution_url or entry["released"] != released:
            raise ValueError("Staged CMS provenance differs from the original metadata")
        copy_staged_file(csv_path.name, csv_path, entry["csv_sha256"], entry["csv_bytes"])
    if csv_path.stat().st_size == 0:
        raise ValueError(f"CMS dataset {dataset_id} downloaded as an empty file")

    # Checksum every payload so a published release can be reproduced and
    # verified later instead of only being described by a date string.
    checksum = file_sha256(csv_path)

    with csv_path.open("r", encoding="utf-8-sig", newline="") as source_file:
        header = next(csv.reader(source_file), None)
    if not header:
        raise ValueError(f"CMS dataset {dataset_id} has no header row")
    required_columns = REQUIRED_COLUMNS.get(dataset_key, {"Facility ID"})
    missing_columns = sorted(required_columns - set(header))
    if missing_columns:
        raise ValueError(
            f"CMS dataset {dataset_id} is missing required column(s) "
            f"{missing_columns}. Header was: {header}"
        )

    manifest.append(
        {
            "dataset_key": dataset_key,
            "dataset_id": dataset_id,
            "title": metadata["title"],
            "released": released,
            "modified": metadata.get("modified"),
            "download_url": distribution_url,
            "data_dictionary_url": distribution.get("describedBy"),
            "file_size_bytes": csv_path.stat().st_size,
            "sha256": checksum,
            "ingestion_mode": CMS_SOURCE_MODE,
            "staged_package": CMS_STAGED_PACKAGE if CMS_SOURCE_MODE == "staged" else "",
        }
    )

# MARKDOWN ********************

# ## Publish validated Bronze files
# Replace the published landing folder only after all six datasets pass. Keep
# the source mode, immutable package path and original CMS provenance so the
# staged route remains visible to downstream consumers and workshop reviewers.

# CELL ********************

manifest_path = LOCAL_ROOT / "manifest.csv"
with manifest_path.open("w", encoding="utf-8", newline="") as output_file:
    writer = csv.DictWriter(output_file, fieldnames=list(manifest[0]))
    writer.writeheader()
    writer.writerows(manifest)

if notebookutils.fs.exists(BRONZE_ROOT):
    notebookutils.fs.rm(BRONZE_ROOT, recurse=True)
notebookutils.fs.mkdirs(BRONZE_ROOT)

for local_path in sorted(LOCAL_ROOT.iterdir()):
    if local_path.is_file():
        destination = f"{BRONZE_ROOT}/{local_path.name}"
        notebookutils.fs.cp(f"file:{local_path}", destination, recurse=False)
        print(f"Staged {local_path.name} -> {destination}")

print(
    f"CMS Bronze ingestion completed: {len(CMS_DATASETS)} datasets, "
    f"release {max(item['released'] for item in manifest)}"
)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
