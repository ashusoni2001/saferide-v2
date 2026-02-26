"""
ONNX Export Script for SafeRide-V2 Threat Classifier.

Exports the fine-tuned HingRoBERTa model to ONNX format for:
  1. Server-side ONNX Runtime inference (faster than PyTorch)
  2. Future on-device mobile deployment (with quantization)

Features:
  - Dynamic axes for variable sequence length
  - Opset 14 (full attention op support)
  - Output validation: compares ONNX vs PyTorch outputs (max diff < 1e-4)
  - Optional INT8 dynamic quantization (~75% size reduction)

Usage:
  python -m training.export_onnx
  python -m training.export_onnx --quantize
  python -m training.export_onnx --source path/to/model --output path/to/output
"""

import argparse
import json
import logging
import time
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from training.config import CATEGORIES, MODELS_DIR, OUTPUT_DIR, MAX_LENGTH

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s"
)
logger = logging.getLogger(__name__)


def export_to_onnx(
    model_path: Path,
    output_path: Path,
    opset_version: int = 14,
) -> Path:
    """Export PyTorch model to ONNX format.

    Args:
        model_path: Path to the HuggingFace model directory.
        output_path: Directory to write model.onnx into.
        opset_version: ONNX opset version (14 recommended for attention).

    Returns:
        Path to the exported .onnx file.
    """
    logger.info(f"Loading model from {model_path}")
    tokenizer = AutoTokenizer.from_pretrained(str(model_path))
    model = AutoModelForSequenceClassification.from_pretrained(str(model_path))
    model.eval()

    # Create dummy input for tracing
    dummy_text = "यह एक परीक्षण वाक्य है"
    inputs = tokenizer(
        dummy_text,
        return_tensors="pt",
        max_length=MAX_LENGTH,
        padding="max_length",
        truncation=True,
    )

    input_ids = inputs["input_ids"]
    attention_mask = inputs["attention_mask"]

    # Dynamic axes: batch_size and sequence_length can vary
    dynamic_axes = {
        "input_ids": {0: "batch_size", 1: "sequence_length"},
        "attention_mask": {0: "batch_size", 1: "sequence_length"},
        "logits": {0: "batch_size"},
    }

    output_path.mkdir(parents=True, exist_ok=True)
    onnx_path = output_path / "model.onnx"

    logger.info(f"Exporting to ONNX (opset {opset_version})...")
    start = time.time()

    torch.onnx.export(
        model,
        (input_ids, attention_mask),
        str(onnx_path),
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_axes=dynamic_axes,
        opset_version=opset_version,
        do_constant_folding=True,
    )

    export_time = time.time() - start
    size_mb = onnx_path.stat().st_size / 1e6
    logger.info(f"Exported: {onnx_path} ({size_mb:.1f} MB) in {export_time:.1f}s")

    return onnx_path


def validate_onnx(
    model_path: Path,
    onnx_path: Path,
    tolerance: float = 1e-4,
) -> bool:
    """Validate ONNX model output matches PyTorch output.

    Args:
        model_path: Path to the original PyTorch model.
        onnx_path: Path to the exported ONNX model.
        tolerance: Maximum acceptable absolute difference.

    Returns:
        True if validation passes.
    """
    import onnxruntime as ort

    logger.info("Validating ONNX output vs PyTorch...")

    # PyTorch inference
    tokenizer = AutoTokenizer.from_pretrained(str(model_path))
    model = AutoModelForSequenceClassification.from_pretrained(str(model_path))
    model.eval()

    test_texts = [
        "यह एक परीक्षण वाक्य है",
        "तुम्हें जान से मार दूंगा",
        "aaj mausam bahut accha hai",
        "help me please someone",
    ]

    all_passed = True

    for text in test_texts:
        inputs = tokenizer(
            text,
            return_tensors="pt",
            max_length=MAX_LENGTH,
            padding="max_length",
            truncation=True,
        )

        # PyTorch
        with torch.no_grad():
            pt_output = model(
                input_ids=inputs["input_ids"],
                attention_mask=inputs["attention_mask"],
            )
        pt_logits = pt_output.logits.numpy()

        # ONNX Runtime
        session = ort.InferenceSession(str(onnx_path))
        ort_inputs = {
            "input_ids": inputs["input_ids"].numpy(),
            "attention_mask": inputs["attention_mask"].numpy(),
        }
        ort_logits = session.run(["logits"], ort_inputs)[0]

        # Compare
        max_diff = float(np.max(np.abs(pt_logits - ort_logits)))
        passed = max_diff < tolerance

        status = "PASS" if passed else "FAIL"
        logger.info(
            f"  [{status}] \"{text[:40]}...\" max_diff={max_diff:.6f}"
        )

        if not passed:
            all_passed = False

    return all_passed


def quantize_onnx(onnx_path: Path, output_path: Path) -> Path:
    """Apply INT8 dynamic quantization to reduce model size.

    Args:
        onnx_path: Path to the full-precision ONNX model.
        output_path: Directory to write the quantized model.

    Returns:
        Path to the quantized .onnx file.
    """
    from onnxruntime.quantization import quantize_dynamic, QuantType

    quantized_path = output_path / "model_quantized.onnx"

    logger.info("Applying INT8 dynamic quantization...")
    start = time.time()

    quantize_dynamic(
        model_input=str(onnx_path),
        model_output=str(quantized_path),
        weight_type=QuantType.QInt8,
    )

    quant_time = time.time() - start
    orig_size = onnx_path.stat().st_size / 1e6
    quant_size = quantized_path.stat().st_size / 1e6
    reduction = (1 - quant_size / orig_size) * 100

    logger.info(
        f"Quantized: {quantized_path} ({quant_size:.1f} MB) in {quant_time:.1f}s"
    )
    logger.info(f"Size reduction: {orig_size:.1f} MB -> {quant_size:.1f} MB ({reduction:.0f}%)")

    return quantized_path


def main():
    parser = argparse.ArgumentParser(
        description="Export SafeRide-V2 threat classifier to ONNX"
    )
    parser.add_argument(
        "--source",
        type=str,
        default=None,
        help="Source model directory (default: models/threat_classifier/)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output directory (default: models/threat_classifier/)",
    )
    parser.add_argument(
        "--quantize",
        action="store_true",
        help="Also export INT8 quantized model",
    )
    parser.add_argument(
        "--opset",
        type=int,
        default=14,
        help="ONNX opset version (default: 14)",
    )
    parser.add_argument(
        "--skip-validation",
        action="store_true",
        help="Skip output validation step",
    )
    args = parser.parse_args()

    source = Path(args.source) if args.source else MODELS_DIR / "threat_classifier"
    output = Path(args.output) if args.output else MODELS_DIR / "threat_classifier"

    logger.info("=" * 60)
    logger.info("SafeRide-V2 ONNX Export")
    logger.info("=" * 60)
    logger.info(f"Source:   {source}")
    logger.info(f"Output:   {output}")
    logger.info(f"Opset:    {args.opset}")
    logger.info(f"Quantize: {args.quantize}")

    # Validate source
    if not source.exists() or not (source / "config.json").exists():
        logger.error(
            f"Model not found at {source}. "
            "Run `python -m training.export_model` first."
        )
        return

    # Export
    onnx_path = export_to_onnx(source, output, opset_version=args.opset)

    # Validate
    if not args.skip_validation:
        valid = validate_onnx(source, onnx_path)
        if not valid:
            logger.error("Validation FAILED! ONNX output does not match PyTorch.")
            logger.error("The exported model may produce incorrect results.")
            return
        logger.info("Validation PASSED — ONNX output matches PyTorch.")
    else:
        logger.warning("Skipping validation (--skip-validation)")

    # Quantize
    quantized_path = None
    if args.quantize:
        quantized_path = quantize_onnx(onnx_path, output)

    # Write export metadata
    metadata = {
        "exported_at": datetime.now().isoformat(),
        "source_path": str(source),
        "onnx_path": str(onnx_path),
        "onnx_size_mb": round(onnx_path.stat().st_size / 1e6, 1),
        "opset_version": args.opset,
        "categories": CATEGORIES,
        "max_length": MAX_LENGTH,
        "validation_passed": not args.skip_validation,
    }

    if quantized_path and quantized_path.exists():
        metadata["quantized_path"] = str(quantized_path)
        metadata["quantized_size_mb"] = round(
            quantized_path.stat().st_size / 1e6, 1
        )

    meta_path = output / "onnx_export_metadata.json"
    with open(meta_path, "w") as f:
        json.dump(metadata, f, indent=2)

    # Summary
    logger.info("")
    logger.info("=" * 60)
    logger.info("Export complete!")
    logger.info(f"  ONNX model:     {onnx_path}")
    logger.info(f"  Size:           {metadata['onnx_size_mb']} MB")
    if quantized_path:
        logger.info(f"  Quantized:      {quantized_path}")
        logger.info(f"  Quantized size: {metadata.get('quantized_size_mb', '?')} MB")
    logger.info(f"  Metadata:       {meta_path}")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
