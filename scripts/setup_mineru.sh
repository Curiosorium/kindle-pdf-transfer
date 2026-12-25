#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ "$(uname -s)" != "Darwin" || "$(uname -m)" != "arm64" ]]; then
  echo "This setup path is intended for Apple Silicon macOS." >&2
  exit 1
fi

PYTHON_BIN="\${PYTHON_BIN:-}"
if [[ -z "$PYTHON_BIN" ]]; then
  for candidate in python3.12 python3.13 python3.11 python3.14; do
    if command -v "$candidate" >/dev/null 2>&1; then
      PYTHON_BIN="$candidate"
      break
    fi
  done
fi

command -v git >/dev/null 2>&1 || { echo "Git is required." >&2; exit 1; }
command -v "$PYTHON_BIN" >/dev/null 2>&1 || {
  echo "Python 3.11–3.14 is required. Set PYTHON_BIN to its executable." >&2
  exit 1
}

echo "This installs the official MinerU 4.5.1 source in an isolated environment."
echo "It downloads the Basic OCR/formula model package (roughly 600–700 MB)."
echo "No API key or hosted inference endpoint is required."
read -r -p "Continue? [y/N] " answer
[[ "$answer" =~ ^[Yy]$ ]] || exit 0

mkdir -p third_party .venvs
if [[ ! -d third_party/MinerU/.git ]]; then
  git clone --depth 1 --branch mineru-4.5.1-released \
    https://github.com/opendatalab/MinerU.git third_party/MinerU
else
  echo "Using existing third_party/MinerU checkout."
fi

if [[ ! -d .venvs/mineru ]]; then
  "$PYTHON_BIN" -m venv .venvs/mineru
fi

.venvs/mineru/bin/python -m pip install --upgrade pip
.venvs/mineru/bin/python -m pip install -e third_party/MinerU

# Apple Silicon auto-selects Torch/MPS for the small-model backend.
# Basic avoids the additional VLM model and is the first local validation target.
.venvs/mineru/bin/mineru-kit models download --tier basic
.venvs/mineru/bin/mineru-kit models verify --tier basic

echo
echo "MinerU setup completed."
echo "Check hardware: .venvs/mineru/bin/mineru-kit hardware info --json"
echo "Parse a PDF:     .venvs/mineru/bin/python scripts/run_mineru.py input.pdf -o output.md"
