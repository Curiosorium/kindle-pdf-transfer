#!/usr/bin/env python3
"""Run the official MinerU CLI against a PDF without involving the web/API service."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MINERU_BIN = ROOT / ".venvs" / "mineru" / "bin" / "mineru-kit"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Parse every page of a PDF locally with MinerU and export Markdown."
    )
    parser.add_argument("pdf", type=Path, help="Input PDF")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output Markdown path")
    parser.add_argument(
        "--tier",
        choices=("basic", "standard"),
        default="basic",
        help="basic = small local OCR/formula models; standard = adds a local VLM",
    )
    parser.add_argument(
        "--model-source",
        choices=("auto", "huggingface", "modelscope", "local"),
        default=None,
        help="Optional model source override; local requires all selected weights to be present",
    )
    args = parser.parse_args()

    if not args.pdf.is_file():
        parser.error(f"PDF not found: {args.pdf}")
    if not MINERU_BIN.is_file():
        parser.error("MinerU is not installed. Run: bash scripts/setup_mineru.sh")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(MINERU_BIN), "parse", str(args.pdf.resolve()),
        "--pages", "all",
        "-o", str(args.output.resolve()),
        "--tier", args.tier,
        "--force",
    ]

    env = os.environ.copy()
    env.setdefault("MINERU_TELEMETRY_DISABLED", "1")
    if args.model_source:
        env["MINERU_MODEL_SOURCE"] = args.model_source

    print("Running local MinerU; input PDF is processed on this Mac.", flush=True)
    print("All PDF pages are selected.", flush=True)
    print("Command:", " ".join(command), flush=True)
    completed = subprocess.run(command, cwd=ROOT, env=env)
    if completed.returncode:
        print(f"MinerU exited with status {completed.returncode}.", file=sys.stderr)
        return completed.returncode

    if not args.output.exists():
        print(
            "MinerU exited successfully but the requested Markdown path was not created. "
            "Inspect the CLI output and actual export directory.",
            file=sys.stderr,
        )
        return 2

    print(f"Markdown saved: {args.output.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
