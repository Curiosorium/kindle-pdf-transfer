#!/usr/bin/env python3
"""Run Surya 2.5 on one page image and emit its structured JSON."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


def resolve_surya_cli() -> str | None:
    # Prefer the CLI installed beside the Python interpreter used to run this script.
    sibling = Path(sys.executable).resolve().parent / "surya_ocr"
    return str(sibling) if sibling.is_file() else shutil.which("surya_ocr")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("image", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--backend", choices=("llamacpp", "mlx"), default="llamacpp")
    parser.add_argument("--keep-server", action="store_true")
    args = parser.parse_args()

    if not args.image.is_file():
        parser.error(f"Image not found: {args.image}")
    cli = resolve_surya_cli()
    if not cli:
        parser.error("surya_ocr not found. Run scripts/setup_local_models.sh first.")

    command = [cli, str(args.image), "--stdout"]
    if args.keep_server:
        command.append("--keep_server")
    env = os.environ.copy()
    env["SURYA_INFERENCE_BACKEND"] = args.backend
    if args.backend == "mlx":
        env.setdefault("SURYA_INFERENCE_PARALLEL", "1")

    completed = subprocess.run(command, capture_output=True, text=True, env=env)
    if completed.returncode:
        sys.stderr.write(completed.stderr[-6000:])
        return completed.returncode

    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        sys.stderr.write("Surya did not return valid JSON on stdout.\n")
        sys.stderr.write(completed.stderr[-3000:])
        sys.stderr.write(completed.stdout[-3000:])
        raise SystemExit(2) from exc

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved Surya result: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
