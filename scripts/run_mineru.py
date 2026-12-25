#!/usr/bin/env python3
"""Run the official MinerU Kit local parser and export Markdown."""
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
        description="Parse a PDF locally with MinerU Kit and export structured Markdown."
    )
    parser.add_argument("pdf", type=Path, help="Input PDF")
    parser.add_argument("-o", "--output", type=Path, required=True, help="Output Markdown file")
    parser.add_argument(
        "--pages",
        default="1-3",
        help="PDF page range (default: 1-3 for a first test; use 'all' for the whole PDF)",
    )
    parser.add_argument(
        "--tier",
        choices=("basic", "standard", "advanced", "flash"),
        default="basic",
        help="Local parse tier (default: basic)",
    )
    parser.add_argument(
        "--ocr-mode",
        choices=("auto", "txt", "ocr"),
        default="auto",
        help="OCR mode (default: auto)",
    )
    args = parser.parse_args()

    if not args.pdf.is_file():
        parser.error(f"PDF not found: {args.pdf}")
    if not MINERU_BIN.is_file():
        parser.error("MinerU Kit is not installed. Run: bash scripts/setup_mineru.sh")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    output = args.output.expanduser().resolve()
    command = [
        str(MINERU_BIN),
        "parse",
        str(args.pdf.expanduser().resolve()),
        "--pages",
        args.pages,
        "--tier",
        args.tier,
        "--ocr-mode",
        args.ocr_mode,
        "--format",
        "markdown",
        "--output",
        str(output),
    ]

    env = os.environ.copy()
    env.setdefault("MINERU_TELEMETRY_DISABLED", "1")

    print("Running MinerU Kit's local parser; --remote is not enabled.", flush=True)
    print(f"Pages: {args.pages} | tier: {args.tier} | OCR mode: {args.ocr_mode}", flush=True)
    print("Command:", " ".join(command), flush=True)

    # Check the installed executable's own parser before starting model inference.
    help_result = subprocess.run(
        [str(MINERU_BIN), "parse", "--help"],
        cwd=ROOT,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if help_result.returncode != 0:
        print("Could not read the installed MinerU Kit parse help:", file=sys.stderr)
        print(help_result.stdout, file=sys.stderr)
        return help_result.returncode

    required_options = ("--pages", "--tier", "--ocr-mode", "--format", "--output")
    missing = [option for option in required_options if option not in help_result.stdout]
    if missing:
        print(
            "Installed MinerU CLI does not expose the expected options: " + ", ".join(missing),
            file=sys.stderr,
        )
        print("Installed CLI help follows:\n" + help_result.stdout, file=sys.stderr)
        return 2

    completed = subprocess.run(command, cwd=ROOT, env=env)
    if completed.returncode:
        print(f"MinerU exited with status {completed.returncode}.", file=sys.stderr)
        return completed.returncode

    if not output.is_file():
        print(
            "MinerU returned success but did not create the requested Markdown file: "
            + str(output),
            file=sys.stderr,
        )
        return 2

    if output.stat().st_size == 0:
        print("MinerU created an empty Markdown file.", file=sys.stderr)
        return 3

    print(f"Markdown saved: {output}")
    print(f"Output size: {output.stat().st_size:,} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
