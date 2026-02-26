"""
Model Export Script for SafeRide-V2 Threat Classifier.

Copies the best trained model from training/outputs/final_model/model/
to the runtime models directory: models/threat_classifier/

Also copies:
  - training_metadata.json (training info)
  - optimal_thresholds.json (per-category thresholds)

Usage:
  python -m training.export_model
  python -m training.export_model --source path/to/model --dest path/to/output
"""

import argparse
import json
import logging
import shutil
from datetime import datetime
from pathlib import Path

from training.config import CATEGORIES, MODELS_DIR, NUM_LABELS, OUTPUT_DIR

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description="Export trained model for runtime use")
    parser.add_argument("--source", type=str, default=None, help="Source model directory")
    parser.add_argument("--dest", type=str, default=None, help="Destination directory")
    args = parser.parse_args()

    source = Path(args.source) if args.source else OUTPUT_DIR / "final_model" / "model"
    dest = Path(args.dest) if args.dest else MODELS_DIR / "threat_classifier"

    logger.info("=" * 60)
    logger.info("SafeRide-V2 Model Export")
    logger.info("=" * 60)
    logger.info(f"Source: {source}")
    logger.info(f"Destination: {dest}")

    if not source.exists():
        logger.error(f"Source model not found at {source}. Run train.py first.")
        return

    # Check source has necessary files
    required_files = ["config.json"]
    for f in required_files:
        if not (source / f).exists():
            logger.error(f"Missing required file: {source / f}")
            return

    # Create destination
    if dest.exists():
        logger.warning(f"Destination exists, will overwrite: {dest}")
        shutil.rmtree(dest)

    dest.mkdir(parents=True, exist_ok=True)

    # Copy model files
    model_files = [
        "config.json",
        "model.safetensors",
        "pytorch_model.bin",
        "tokenizer.json",
        "tokenizer_config.json",
        "special_tokens_map.json",
        "vocab.txt",
        "sentencepiece.bpe.model",
        "training_metadata.json",
    ]

    copied = 0
    for filename in model_files:
        src_file = source / filename
        if src_file.exists():
            shutil.copy2(src_file, dest / filename)
            size_mb = src_file.stat().st_size / 1e6
            logger.info(f"  Copied {filename} ({size_mb:.1f} MB)")
            copied += 1

    # Also copy any files not in the explicit list (e.g., added_tokens.json)
    for src_file in source.iterdir():
        if src_file.is_file() and src_file.name not in model_files:
            shutil.copy2(src_file, dest / src_file.name)
            logger.info(f"  Copied {src_file.name} (extra)")
            copied += 1

    # Copy optimal thresholds
    thresholds_path = OUTPUT_DIR / "optimal_thresholds.json"
    if thresholds_path.exists():
        shutil.copy2(thresholds_path, dest / "optimal_thresholds.json")
        logger.info("  Copied optimal_thresholds.json")
    else:
        # Create default thresholds
        default_thresholds = {cat: 0.5 for cat in CATEGORIES}
        with open(dest / "optimal_thresholds.json", "w") as f:
            json.dump(default_thresholds, f, indent=2)
        logger.info("  Created default thresholds (no optimized thresholds found)")

    # Create export metadata
    export_metadata = {
        "exported_at": datetime.now().isoformat(),
        "source_path": str(source),
        "categories": CATEGORIES,
        "num_labels": NUM_LABELS,
    }

    # Merge with training metadata if available
    training_meta_path = source / "training_metadata.json"
    if training_meta_path.exists():
        with open(training_meta_path) as f:
            training_meta = json.load(f)
        export_metadata["training"] = training_meta

    with open(dest / "export_metadata.json", "w") as f:
        json.dump(export_metadata, f, indent=2, default=str)

    logger.info(f"\nExported {copied} files to {dest}")

    # Verify export
    logger.info("\nVerification:")
    total_size = sum(f.stat().st_size for f in dest.iterdir() if f.is_file())
    logger.info(f"  Total size: {total_size / 1e6:.1f} MB")
    logger.info(f"  Files: {len(list(dest.iterdir()))}")

    config_path = dest / "config.json"
    if config_path.exists():
        with open(config_path) as f:
            config = json.load(f)
        logger.info(f"  Model type: {config.get('model_type', 'unknown')}")
        logger.info(f"  Num labels: {config.get('num_labels', 'unknown')}")

    logger.info("\n" + "=" * 60)
    logger.info("Export complete!")
    logger.info(f"Runtime path: models/threat_classifier/")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
