#!/usr/bin/env python3
"""Run the official MinerU CLI locally and export Markdown from selected PDF pages."""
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
        description="Parse a PDF locally with MinerU and export structured Markdown."
    )
    parser.add_argument("pdf", type=Path, help="Input PDF")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output Markdown file")
    parser.add_argument(
        "--pages",
        default="1-3",
        help="PDF page range (default: 1-3 for a safe first test; use 'all' for the whole PDF)",
    )
    parser.add_argument(
        "--tier",
        choices=("basic", "standard", "advanced", "flash"),
        default="basic",
        help="Local parse tier (default: basic)",
    )
    parser.add_argument(
        "--wait",
        type=int,
        default=300,
        help="Maximum seconds to wait for local parsing to finish (default: 300)",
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
    if args.wait < 1:
        parser.error("--wait must be a positive number")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(MINERU_BIN), "parse", str(args.pdf.resolve()),
        "--pages", args.pages,
        "--tier", args.tier,
        "--wait", str(args.wait),
        "--output", str(args.output.resolve()),
        "--force",
        "--verbose",
    ]

    env = os.environ.copy()
    env.setdefault("MINERU_TELEMETRY_DISABLED", "1")
    if args.model_source:
        env["MINERU_MODEL_SOURCE"] = args.model_source

    print("Running MinerU through its local CLI; no remote service is requested.", flush=True)
    print(f"Pages: {args.pages} | tier: {args.tier} | wait: {args.wait}s", flush=True)
    completed = subprocess.run(command, cwd=ROOT, env=env)
    if completed.returncode:
        print(f"MinerU exited with status {completed.returncode}.", file=sys.stderr)
        return completed.returncode

    if not args.output.is_file():
        print(
            "MinerU returned success but the requested Markdown file was not created. "
            "Check the CLI output above and the output path.",
            file=sys.stderr,
        )
        return 2

    if args.output.stat().st_size == 0:
        print("MinerU created an empty Markdown file.", file=sys.stderr)
        return 3

    print(f"Markdown saved: {args.output.resolve()}")
    print(f"Output size: {args.output.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
