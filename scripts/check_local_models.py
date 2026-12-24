#!/usr/bin/env python3
"""Read-only preflight for the native OCR stack on Apple Silicon."""
from __future__ import annotations

import importlib.util
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_command(name: str) -> str | None:
    path = shutil.which(name)
    return path


def main() -> int:
    print("Kindle PDF Transfer · local OCR preflight")
    print(f"Python: {sys.version.split()[0]} ({sys.executable})")
    print(f"Platform: {platform.platform()}")
    print(f"Architecture: {platform.machine()}")
    if platform.machine() != "arm64":
        print("WARNING: this setup guide is optimized for Apple Silicon (arm64).")

    print("\n[Surya]")
    surya = check_command("surya_ocr")
    llama = check_command("llama-server")
    print(f"surya_ocr: {surya or 'NOT FOUND'}")
    print(f"llama-server: {llama or 'NOT FOUND'}")
    if surya:
        try:
            result = subprocess.run([surya, "--version"], capture_output=True, text=True, timeout=20)
            print((result.stdout or result.stderr).strip() or f"exit={result.returncode}")
        except Exception as exc:
            print(f"Version check failed: {exc}")

    print("\n[UniMERNet]")
    repo = Path(__file__).resolve().parents[1] / "third_party" / "UniMERNet"
    model = Path(__file__).resolve().parents[1] / "models_local" / "unimernet_small"
    print(f"Source checkout: {'OK' if (repo / 'demo.py').exists() else 'MISSING'} ({repo})")
    print(f"Small checkpoint: {'OK' if (model / 'unimernet_small.pth').exists() else 'MISSING'} ({model})")

    try:
        import torch
        print(f"PyTorch: {torch.__version__}")
        print(f"MPS available: {torch.backends.mps.is_available()}")
        print(f"MPS built: {torch.backends.mps.is_built()}")
    except Exception as exc:
        print(f"PyTorch import failed: {exc}")

    print("\n[Optional dependencies]")
    for module in ("surya", "unimernet", "fitz", "PIL"):
        print(f"{module}: {'installed' if importlib.util.find_spec(module) else 'not installed in this interpreter'}")

    print("\nThis check does not download weights or start model servers.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
