#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ "$(uname -m)" != "arm64" ]]; then
  echo "This setup is designed for Apple Silicon (arm64)." >&2
  exit 1
fi

PYTHON_BIN="${PYTHON_BIN:-python3.11}"
command -v brew >/dev/null 2>&1 || {
  echo "Homebrew is required to install llama.cpp. See https://brew.sh/" >&2
  exit 1
}
command -v git >/dev/null 2>&1 || { echo "git is required." >&2; exit 1; }
command -v "$PYTHON_BIN" >/dev/null 2>&1 || {
  echo "Python 3.11 is required for the model environments." >&2
  echo "Install Python 3.11 or set PYTHON_BIN to its executable path." >&2
  exit 1
}

echo "This setup downloads open model code and weights. No API key or paid service is used."
echo "Surya 2.5 weights are downloaded on its first inference; UniMERNet Small is about 773 MB."
read -r -p "Continue? [y/N] " answer
[[ "$answer" =~ ^[Yy]$ ]] || exit 0

brew list --versions llama.cpp >/dev/null 2>&1 || brew install llama.cpp

mkdir -p third_party models_local .venvs
if [[ ! -d third_party/UniMERNet/.git ]]; then
  git clone https://github.com/opendatalab/UniMERNet.git third_party/UniMERNet
else
  echo "Using existing third_party/UniMERNet checkout."
fi

if [[ ! -d models_local/unimernet_small/.git ]]; then
  git lfs version >/dev/null 2>&1 || brew install git-lfs
  git lfs install
  git clone https://huggingface.co/wanderkid/unimernet_small models_local/unimernet_small
else
  echo "Using existing UniMERNet Small checkpoint."
fi

if [[ ! -d .venvs/surya ]]; then
  "$PYTHON_BIN" -m venv .venvs/surya
fi
.venvs/surya/bin/python -m pip install --upgrade pip
.venvs/surya/bin/python -m pip install "surya-ocr==0.24.1"

if [[ ! -d .venvs/unimernet ]]; then
  "$PYTHON_BIN" -m venv .venvs/unimernet
fi
.venvs/unimernet/bin/python -m pip install --upgrade pip
.venvs/unimernet/bin/python -m pip install -e "third_party/UniMERNet[full]"

echo
echo "Setup completed. Run:"
echo "  .venvs/surya/bin/python scripts/check_local_models.py"
echo "  SURYA_INFERENCE_BACKEND=llamacpp .venvs/surya/bin/surya_ocr --help"
echo "Then test UniMERNet with scripts/unimernet_batch.py using .venvs/unimernet/bin/python."
