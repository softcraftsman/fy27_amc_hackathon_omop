#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
venv="${repo_root}/.venv"

if [[ ! -x "${venv}/bin/python" ]]; then
  echo "Missing ${venv}. Rebuild the Codespace to run postCreateCommand." >&2
  exit 1
fi

for command in git gh node java; do
  command -v "${command}" >/dev/null || {
    echo "Missing required command: ${command}" >&2
    exit 1
  }
done

# shellcheck disable=SC1091
source "${venv}/bin/activate"

command -v fab >/dev/null || {
  echo "Fabric CLI is not installed in the project virtual environment." >&2
  exit 1
}
fab --version

python - <<'PY'
import importlib

modules = [
    "delta",
    "ipykernel",
    "mlflow",
    "nbformat",
    "pandas",
    "pyarrow",
    "pyspark",
    "sklearn",
]

for module in modules:
    importlib.import_module(module)

print("Python, notebook, ML, Spark, Delta, and Fabric CLI dependencies are available.")
PY

echo "Fabric authentication is intentionally not checked; each participant signs in interactively."
