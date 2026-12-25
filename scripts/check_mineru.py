#!/usr/bin/env python3
"""Read-only diagnostics for the isolated MinerU installation."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / ".venvs" / "mineru" / "bin" / "mineru-kit"


def run(args: list[str]) -> None:
    print("\n$", " ".join(args))
    try:
        result = subprocess.run(args, cwd=ROOT, text=True, capture_output=True, timeout=90)
        print(result.stdout.strip() or result.stderr.strip() or f"exit={result.returncode}")
    except Exception as exc:
        print(f"Could not run: {exc}")


def main() -> int:
    if not BIN.is_file():
        print(f"MinerU is not installed: {BIN}")
        print("Run: bash scripts/setup_mineru.sh")
        return 1

    run([str(BIN), "version", "--json"])
    run([str(BIN), "hardware", "info", "--json"])
    run([str(BIN), "models", "show"])
    print("\nDiagnostics are read-only; they do not parse a document or download model weights.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
