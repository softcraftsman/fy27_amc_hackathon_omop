#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
venv="${repo_root}/.venv"

python -m venv "${venv}"
# shellcheck disable=SC1091
source "${venv}/bin/activate"

python -m pip install --upgrade pip wheel
python -m pip install --requirement "${repo_root}/.devcontainer/requirements.txt"
python -m ipykernel install \
  --user \
  --name multi-amc-team \
  --display-name "Python (Multi-AMC Team)"

bash "${repo_root}/.devcontainer/scripts/verify-environment.sh"

cat <<'MESSAGE'

Multi-AMC team environment is ready.

1. Open team_solution/README.md.
2. Run the "Fabric: Sign in" command in VS Code.
3. Run the "Fabric CLI: Sign in" task if CLI automation is needed.
4. Begin with read-only workspace discovery before creating Fabric items.

MESSAGE
