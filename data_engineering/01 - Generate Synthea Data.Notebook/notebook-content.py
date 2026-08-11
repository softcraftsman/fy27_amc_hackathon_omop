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

# # Generate Synthea Data
# 
# This notebook generates synthetic healthcare data with Synthea.


# CELL ********************

# =============================================================================
# CONFIGURATION & IMPORTS
# =============================================================================

# Standard library imports
import os
import subprocess
import shutil

from pyspark.sql import DataFrame

# -----------------------------------------------------------------------------
# Synthea settings
# -----------------------------------------------------------------------------
SYNTHEA_STATE = "North Carolina"

# Idempotency control
FORCE_RELOAD = False  # Set True to overwrite existing tables

print(f"Synthea:          Patients in {SYNTHEA_STATE}")
print(f"Force reload:     {FORCE_RELOAD}")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# =============================================================================
# PHASE 1A: Download Synthea
# =============================================================================
SYNTHEA_DIR = "/tmp/synthea"
SYNTHEA_JAR_URL = "https://github.com/synthetichealth/synthea/releases/download/master-branch-latest/synthea-with-dependencies.jar"
SYNTHEA_JAR = os.path.join(SYNTHEA_DIR, "synthea-with-dependencies.jar")
SYNTHEA_OUTPUT = os.path.join(SYNTHEA_DIR, "output", "csv")

os.makedirs(SYNTHEA_DIR, exist_ok=True)

if not os.path.exists(SYNTHEA_JAR):
    print("Downloading Synthea JAR (this may take a minute)...")
    subprocess.run(["wget", "-q", "-O", SYNTHEA_JAR, SYNTHEA_JAR_URL], check=True)
    print(f"Downloaded to {SYNTHEA_JAR}")
else:
    print(f"Synthea JAR already exists at {SYNTHEA_JAR}")

print(f"JAR size: {os.path.getsize(SYNTHEA_JAR) / 1024 / 1024:.1f} MB")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# Absolute path to synthea.properties in the notebook's builtin/ folder
SYNTHEA_PROPERTIES_PATH = f"{notebookutils.nbResPath}/builtin/synthea.properties"
print(f"Using synthea.properties at: {SYNTHEA_PROPERTIES_PATH}")

# Check if CSVs already exist
csvs_exist = (
    os.path.exists(SYNTHEA_OUTPUT)
    and any(f.endswith(".csv") for f in os.listdir(SYNTHEA_OUTPUT))
)

if csvs_exist and not FORCE_RELOAD:
    csv_files = sorted(f for f in os.listdir(SYNTHEA_OUTPUT) if f.endswith(".csv"))
    print(f"SKIP: {len(csv_files)} Synthea CSVs already exist. Set FORCE_RELOAD=True to regenerate.")
else:
    if os.path.exists(SYNTHEA_OUTPUT):
        shutil.rmtree(os.path.join(SYNTHEA_DIR, "output"))

    print(f"Generating Patients in {SYNTHEA_STATE}...")
    print("This typically takes 2-5 minutes for 1,000 patients.\n")

    os.makedirs(SYNTHEA_OUTPUT, exist_ok=True)

    # Explicitly request a population so we don't depend only on config defaults
    population = os.environ.get("SYNTHEA_POPULATION", "1000")

    result = subprocess.run(
        [
            "java", "-jar", SYNTHEA_JAR,
            "-c", SYNTHEA_PROPERTIES_PATH,   # absolute path to synthea.properties
            "-p", population,                # requested number of patients
            "-s", "12345",                   # fixed seed
            SYNTHEA_STATE,
        ],
        capture_output=True,
        text=True,
        cwd=SYNTHEA_DIR,                     # IMPORTANT: so it sees relative paths correctly
    )

    if result.returncode != 0:
        print("STDOUT (tail):", result.stdout[-2000:] if len(result.stdout) > 2000 else result.stdout)
        print("STDERR (tail):", result.stderr[-2000:] if len(result.stderr) > 2000 else result.stderr)
        raise RuntimeError(f"Synthea exited with code {result.returncode}")

    csv_files = sorted(f for f in os.listdir(SYNTHEA_OUTPUT) if f.endswith(".csv"))
    print(f"\nGenerated {len(csv_files)} CSV files.")

    # If we still got 0 CSVs, show logs to understand why
    if len(csv_files) == 0:
        print("\nWARNING: No CSV files were generated. Showing the tail of Synthea logs for diagnosis.\n")
        if result.stdout:
            print("=== STDOUT (tail) ===")
            print(result.stdout[-2000:] if len(result.stdout) > 2000 else result.stdout)
        if result.stderr:
            print("\n=== STDERR (tail) ===")
            print(result.stderr[-2000:] if len(result.stderr) > 2000 else result.stderr)

# Show files
if os.path.exists(SYNTHEA_OUTPUT):
    for f in sorted(os.listdir(SYNTHEA_OUTPUT)):
        if f.endswith(".csv"):
            size_mb = os.path.getsize(os.path.join(SYNTHEA_OUTPUT, f)) / 1024 / 1024
            print(f"  {f:40s} {size_mb:6.2f} MB")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# =============================================================================
# PHASE 2: Copy Synthea CSVs into default Lakehouse Files
# =============================================================================

import os

# Source: local Synthea CSV output (from earlier cells)
source_dir = SYNTHEA_OUTPUT  # /tmp/synthea/output/csv

# Destination: default Lakehouse Files directory
# In Python notebooks, Lakehouse Files are under /lakehouse/default/Files
dest_dir = "Files/synthea"

# Ensure source exists and has CSV files
if not os.path.exists(source_dir):
    raise FileNotFoundError(f"Source directory does not exist: {source_dir}")

csv_files = [f for f in os.listdir(source_dir) if f.endswith(".csv")]
if not csv_files:
    raise FileNotFoundError(f"No CSV files found in {source_dir}. Run the generation step first.")

# Create destination folder in Lakehouse Files
notebookutils.fs.mkdirs(dest_dir)

# Copy files
for f in csv_files:
    src_path = os.path.join(source_dir, f)
    src_path = f"file:{src_path}"
    dst_path = f"{dest_dir}/{f}"
    print(f"Copying {src_path} -> {dst_path}")
    notebookutils.fs.cp(src_path, dst_path, recurse=False)

print(f"\nCopied {len(csv_files)} CSV files to {dest_dir}")


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
