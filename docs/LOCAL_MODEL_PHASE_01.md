# Phase 01 — Native local OCR models

Target: Apple Silicon Mac M4, 32 GB unified memory.

This phase installs and validates two independent open-weight models:

- **Surya 2.5** for page OCR, layout, reading order and table HTML.
- **UniMERNet Small** for formula-image → LaTeX recognition.

No Ollama, hosted API, API key or paid inference endpoint is required.

## Why two environments?

Surya and UniMERNet have different dependency stacks. Keep them isolated from the Streamlit application and from each other:

- `.venvs/surya`: Surya 2.5 client and CLI.
- `.venvs/unimernet`: official UniMERNet code and PyTorch formula inference.
- `third_party/UniMERNet`: upstream source checkout.
- `models_local/unimernet_small`: downloaded model checkpoint (not committed to Git).

Surya 2.5 on Apple Silicon currently supports llama.cpp and an experimental MLX backend. Phase 01 defaults to llama.cpp because the upstream project documents it as a tested Apple Silicon path. MLX can be evaluated separately after the baseline works.

## Install

From the repository root:

```bash
bash scripts/setup_local_models.sh
```

The script asks before downloading model code and weights. It installs Homebrew `llama.cpp`, clones UniMERNet, downloads the Small checkpoint, and creates isolated environments.

Surya weights are fetched by the upstream CLI on its first inference. Keep the Mac connected to the internet for this first model download. Once the model and all dependencies are cached, inference can run offline.

## Preflight

```bash
.venvs/surya/bin/python scripts/check_local_models.py
```

This check reports architecture, MPS availability, CLI availability, source checkout and checkpoint presence. It does not download or load weights.

## Surya single-page test

Prepare a PNG or JPEG page image, then run:

```bash
SURYA_INFERENCE_BACKEND=llamacpp \
.venvs/surya/bin/python scripts/run_surya_page.py \
  /absolute/path/to/page.png \
  --output ./artifacts/surya_page.json
```

The script uses Surya's documented `surya_ocr INPUT --stdout` interface and saves the structured JSON. The first run downloads model weights and starts the local llama.cpp inference backend. Do not interpret its published H100 throughput as an M4 speed estimate.

## UniMERNet formula batch test

The official UniMERNet inference code uses its own repository config and checkpoint layout. The adapter in `scripts/unimernet_batch.py` follows the upstream `demo.py` model-loading path and adds MPS device selection.

Put cropped formula images in a directory, then run:

```bash
.venvs/unimernet/bin/python scripts/unimernet_batch.py \
  --input-dir /absolute/path/to/formula_crops \
  --output ./artifacts/unimernet_predictions.json
```

The adapter expects the official Small checkpoint file `models_local/unimernet_small/unimernet_small.pth`. Verify the downloaded repository contains this file before running.

## Important compatibility note

The upstream demo config defaults to CUDA. The adapter overrides the device to MPS when available and disables distributed execution. This is an integration adaptation, not proof that every UniMERNet training or inference operator is MPS-compatible. If a runtime operator is unsupported, capture the exact error and test CPU fallback before changing model code.

## What Phase 01 does not do

- It does not yet connect Surya's equation-region blocks to UniMERNet automatically.
- It does not yet replace the existing OCR path in the Streamlit application.
- It does not fine-tune either model.
- It does not claim an accuracy improvement before a local benchmark is run.

Those are Phase 02–05 tasks. Keep model weights, original PDFs and personal training data out of Git.
