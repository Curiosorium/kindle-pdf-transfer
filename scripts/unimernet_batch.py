#!/usr/bin/env python3
"""Batch formula-image recognition using the official UniMERNet inference API.

The implementation follows opendatalab/UniMERNet demo.py, with Apple MPS support.
Run this script inside the dedicated UniMERNet environment.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import torch
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPO = ROOT / "third_party" / "UniMERNet"
DEFAULT_MODEL = ROOT / "models_local" / "unimernet_small"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--repo-dir", type=Path, default=DEFAULT_REPO)
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL)
    args = parser.parse_args()

    repo_dir = args.repo_dir.resolve()
    model_dir = args.model_dir.resolve()
    config_path = repo_dir / "configs" / "demo.yaml"
    weight_path = model_dir / "unimernet_small.pth"
    if not (repo_dir / "unimernet").is_dir() or not config_path.is_file():
        parser.error(f"UniMERNet source checkout is incomplete: {repo_dir}")
    if not weight_path.is_file():
        parser.error(f"Checkpoint not found: {weight_path}")

    sys.path.insert(0, str(repo_dir))
    from unimernet.common.config import Config
    import unimernet.tasks as tasks
    from unimernet.processors import load_processor

    device = torch.device("mps" if torch.backends.mps.is_available() else "cpu")
    cfg = Config(argparse.Namespace(cfg_path=str(config_path), options=None))
    cfg.config.model.model_config.model_name = str(model_dir)
    cfg.config.model.pretrained = str(weight_path)
    cfg.config.model.tokenizer_config.path = str(model_dir)
    cfg.config.run.device = device.type
    cfg.config.run.distributed = False
    cfg.config.run.world_size = 1

    task = tasks.setup_task(cfg)
    model = task.build_model(cfg).to(device)
    model.eval()
    processor_cfg = cfg.config.datasets.formula_rec_eval.vis_processor.eval
    vis_processor = load_processor("formula_image_eval", processor_cfg)

    image_paths = sorted(p for p in args.input_dir.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"})
    if not image_paths:
        parser.error(f"No formula images found in {args.input_dir}")

    predictions = []
    with torch.inference_mode():
        for index, image_path in enumerate(image_paths, start=1):
            with Image.open(image_path) as source:
                image = source.convert("RGB")
                tensor = vis_processor(image).unsqueeze(0).to(device)
            result = model.generate({"image": tensor})
            predictions.append({
                "image": image_path.name,
                "latex": str(result["pred_str"][0]).strip(),
                "device": device.type,
            })
            print(f"[{index}/{len(image_paths)}] {image_path.name}", flush=True)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(predictions, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved {len(predictions)} predictions to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
