# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "0248c1d4-8760-4ea9-b0b3-5fb6453b13c5",
# META       "default_lakehouse_name": "BronzeLakehouse",
# META       "default_lakehouse_workspace_id": "6e9e526b-57c7-466e-819d-840ff2a02198",
# META       "known_lakehouses": [
# META         {
# META           "id": "0248c1d4-8760-4ea9-b0b3-5fb6453b13c5"
# META         }
# META       ]
# META     }
# META   }
# META }

# MARKDOWN ********************

# # 03 - Ingest CMS Data to Bronze
 
 Downloads current authoritative CMS hospital datasets and stages release metadata and CSV files in BronzeLakehouse.


# CELL ********************

import csv
import json
from pathlib import Path
import shutil
from urllib.request import Request, urlopen


CONFIG = notebookutils.variableLibrary.getLibrary("MultiAMC_Config")
CMS_DATASETS = {
    "hospital_general_information": "xubh-q36u",
    "hcahps_hospital": "dgck-syfz",
    "complications_deaths_hospital": "ynj2-r877",
    "unplanned_hospital_visits": "632h-zaca",
    "healthcare_associated_infections": "77hc-ibv8",
    "timely_effective_care": "yv7e-xc69",
}

LOCAL_ROOT = Path("/tmp/cms_provider_data")
BRONZE_ROOT = CONFIG.bronze_cms_root
METADATA_API = CONFIG.cms_metadata_api


def download(url: str, destination: Path) -> None:
    request = Request(url, headers={"User-Agent": "Multi-AMC-Hack-Fabric/1.0"})
    with urlopen(request, timeout=180) as response:
        destination.write_bytes(response.read())


if LOCAL_ROOT.exists():
    shutil.rmtree(LOCAL_ROOT)
LOCAL_ROOT.mkdir(parents=True)

manifest = []
for dataset_key, dataset_id in CMS_DATASETS.items():
    metadata_path = LOCAL_ROOT / f"{dataset_key}.metadata.json"
    csv_path = LOCAL_ROOT / f"{dataset_key}.csv"
    metadata_url = f"{METADATA_API}/{dataset_id}"

    download(metadata_url, metadata_path)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    distributions = [
        item
        for item in metadata.get("distribution", [])
        if item.get("mediaType") == "text/csv" and item.get("downloadURL")
    ]
    if not distributions:
        raise ValueError(f"CMS dataset {dataset_id} has no CSV distribution")

    distribution_url = distributions[0]["downloadURL"]
    print(f"Downloading {metadata['title']} ({dataset_id})...")
    download(distribution_url, csv_path)
    if csv_path.stat().st_size == 0:
        raise ValueError(f"CMS dataset {dataset_id} downloaded as an empty file")

    with csv_path.open("r", encoding="utf-8-sig", newline="") as source_file:
        header = next(csv.reader(source_file), None)
    if not header or "Facility ID" not in header:
        raise ValueError(f"Unexpected CMS CSV header for {dataset_id}: {header}")

    manifest.append(
        {
            "dataset_key": dataset_key,
            "dataset_id": dataset_id,
            "title": metadata["title"],
            "released": metadata.get("released"),
            "modified": metadata.get("modified"),
            "download_url": distribution_url,
            "data_dictionary_url": distributions[0].get("describedBy"),
            "file_size_bytes": csv_path.stat().st_size,
        }
    )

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
