#!/usr/bin/env bash
# One-time setup for a Codespace or dev container: the same toolchain CI installs, hashes enforced.
set -euo pipefail
cd "$(dirname "$0")/.."

UV_VERSION=0.11.32  # keep in step with .github/workflows/ci.yml

python -m pip install --quiet --user "uv==${UV_VERSION}"
export PATH="$HOME/.local/bin:$PATH"

uv venv --allow-existing .venv
uv pip install --python .venv/bin/python --require-hashes -r requirements.lock
npm ci --prefix tools/web-export

.venv/bin/cad server start
.venv/bin/cad doctor || true
.venv/bin/python scripts/ci_checks.py --fast

cat <<'MSG'

MEDIS is ready.
  python scripts/ci_checks.py --fast      checks that need no CAD runtime (under a minute)
  python scripts/ci_checks.py             full run, builds the models (use when geometry changed)
  cad run engines/lycoming_o320_d2j/subassemblies/crankcase.py
The Preview Lab: cd preview-lab && npm ci && npm run fetch:assets && npm run dev
MSG
