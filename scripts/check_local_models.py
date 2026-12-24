#!/usr/bin/env python3
"""Read-only preflight for the native OCR stack on Apple Silicon."""
from __future__ import annotations

import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SURYA_PY = ROOT / ".venvs" / "surya" / "bin" / "python"
UNIMER_PY = ROOT / ".venvs" / "unimernet" / "bin" / "python"
SURYA_CLI = ROOT / ".venvs" / "surya" / "bin" / "surya_ocr"


def run_check(command: list[str]) -> tuple[bool, str]:
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        output = (result.stdout or result.stderr).strip()
        return result.returncode == 0, output
    except Exception as exc:
        return False, str(exc)


def main() -> int:
    print("Kindle PDF Transfer · local OCR preflight")
    print(f"Platform: {platform.platform()}")
    print(f"Architecture: {platform.machine()}")
    if platform.machine() != "arm64":
        print("WARNING: this setup guide is optimized for Apple Silicon (arm64).")

    print("\n[Surya environment]")
    print(f"Python environment: {'OK' if SURYA_PY.exists() else 'MISSING'} ({SURYA_PY})")
    print(f"surya_ocr CLI: {'OK' if SURYA_CLI.exists() else 'MISSING'} ({SURYA_CLI})")
    print(f"llama-server: {__import__('shutil').which('llama-server') or 'NOT FOUND'}")
    if SURYA_CLI.exists():
        ok, output = run_check([str(SURYA_CLI), "--version"])
        print(f"CLI version: {output or ('OK' if ok else 'FAILED')}")

    print("\n[UniMERNet environment]")
    source = ROOT / "third_party" / "UniMERNet"
    checkpoint = ROOT / "models_local" / "unimernet_small" / "unimernet_small.pth"
    print(f"Source checkout: {'OK' if (source / 'demo.py').exists() else 'MISSING'}")
    print(f"Small checkpoint: {'OK' if checkpoint.is_file() else 'MISSING'}")
    print(f"Python environment: {'OK' if UNIMER_PY.exists() else 'MISSING'}")
    if UNIMER_PY.exists():
        ok, output = run_check([
            str(UNIMER_PY), "-c",
            "import torch; print('torch='+torch.__version__); "
            "print('mps_built='+str(torch.backends.mps.is_built())); "
            "print('mps_available='+str(torch.backends.mps.is_available()))"
        ])
        print(output or ("PyTorch check OK" if ok else "PyTorch check FAILED"))

    print("\nThis check does not download weights, start inference servers, or modify files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
