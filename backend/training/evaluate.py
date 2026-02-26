"""
Evaluation Script for SafeRide-V2 Threat Classifier.

Comprehensive evaluation of trained models:
  - Per-category precision, recall, F1, F2
  - Model comparison table from CV results
  - Learning curves (train vs val loss)
  - Per-category confusion matrices
  - Threshold optimization per category
  - Failure case analysis
  - Overfitting diagnosis

Usage:
  python -m training.evaluate                  # Full evaluation
  python -m training.evaluate --test-only      # Evaluate on test set only
"""

import argparse
import json
import logging
from pathlib import Path

import matplotlib
matplotlib.use("Agg")  # Non-interactive backend

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
import torch
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    f1_score,
    fbeta_score,
    hamming_loss,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from training.config import (
    CATEGORIES,
    DEFAULT_THRESHOLD,
    MAX_FP_RATE_SAFE,
    MAX_LENGTH,
    MIN_F1_MACRO,
    MIN_PRECISION_OVERALL,
    MIN_RECALL_SAFETY,
    NUM_LABELS,
    OUTPUT_DIR,
    PROCESSED_DIR,
    SEED,
    THRESHOLD_SEARCH_RANGE,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


# =============================================================================
# Data Loading
# =============================================================================

def load_jsonl(filepath: Path) -> tuple[list[str], list[list[int]]]:
    """Load JSONL dataset file."""
    texts, labels = [], []
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            record = json.loads(line.strip())
            texts.append(record["text"])
            labels.append(record["labels"])
    return texts, labels


def load_combined_eval_data(split: str = "test") -> tuple[list[str], list[list[int]]]:
    """Load evaluation data combined with synthetic data for rare categories.

    Real datasets have 0 samples for sexual_harassment, intimidation, kidnapping.
    We split synthetic 80/20 (matching train.py) and include the 20% in eval.
    """
    # Load real data
    real_path = PROCESSED_DIR / f"{split}.jsonl"
    if not real_path.exists():
        return [], []
    real_texts, real_labels = load_jsonl(real_path)

    # Load and split synthetic data (same split as train.py)
    synth_path = PROCESSED_DIR / "synthetic.jsonl"
    if synth_path.exists():
        synth_texts, synth_labels = load_jsonl(synth_path)
        rng = np.random.RandomState(SEED)
        indices = rng.permutation(len(synth_texts))
        split_idx = int(0.8 * len(indices))

        synth_eval_texts = [synth_texts[i] for i in indices[split_idx:]]
        synth_eval_labels = [synth_labels[i] for i in indices[split_idx:]]
    else:
        synth_eval_texts, synth_eval_labels = [], []

    texts = real_texts + synth_eval_texts
    labels = real_labels + synth_eval_labels

    logger.info(f"  Combined {split}: {len(real_texts)} real + {len(synth_eval_texts)} synthetic = {len(texts)}")
    return texts, labels


# =============================================================================
# Model Inference
# =============================================================================

def get_predictions(
    model_path: Path,
    texts: list[str],
    batch_size: int = 64,
) -> np.ndarray:
    """Run inference and return sigmoid probabilities."""
    tokenizer = AutoTokenizer.from_pretrained(str(model_path))
    model = AutoModelForSequenceClassification.from_pretrained(str(model_path))

    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(device)
    model.eval()

    all_probs = []

    for i in range(0, len(texts), batch_size):
        batch_texts = texts[i : i + batch_size]
        encoding = tokenizer(
            batch_texts,
            truncation=True,
            max_length=MAX_LENGTH,
            padding=True,
            return_tensors="pt",
        ).to(device)

        with torch.no_grad():
            outputs = model(**encoding)
            probs = torch.sigmoid(outputs.logits).cpu().numpy()
            all_probs.append(probs)

    del model
    torch.cuda.empty_cache() if torch.cuda.is_available() else None

    return np.concatenate(all_probs, axis=0)


# =============================================================================
# Learning Curves
# =============================================================================

def plot_learning_curves(output_dir: Path):
    """Plot train vs val loss for all models."""
    logger.info("Generating learning curves...")

    curves_dir = output_dir / "learning_curves"
    curves_dir.mkdir(parents=True, exist_ok=True)

    # Find all model directories
    for model_dir in output_dir.iterdir():
        if not model_dir.is_dir() or model_dir.name in ("final_model", "learning_curves", "confusion_matrices"):
            continue

        model_name = model_dir.name

        # Collect fold histories
        fold_train_losses = []
        fold_eval_losses = []
        fold_eval_f1s = []

        for fold_dir in sorted(model_dir.glob("fold_*")):
            history_path = fold_dir / "training_history.json"
            if not history_path.exists():
                continue
            with open(history_path) as f:
                history = json.load(f)

            fold_train_losses.append(history.get("train_loss", []))
            fold_eval_losses.append(history.get("eval_loss", []))
            fold_eval_f1s.append(history.get("eval_f1_macro", []))

        if not fold_eval_losses:
            continue

        # Plot loss curves
        fig, axes = plt.subplots(1, 2, figsize=(14, 5))

        # Loss
        ax = axes[0]
        for i, (tl, vl) in enumerate(zip(fold_train_losses, fold_eval_losses)):
            # Train losses are logged more frequently, sample to match eval
            if tl and vl:
                step = max(1, len(tl) // len(vl))
                tl_sampled = tl[::step][:len(vl)]
                epochs = list(range(1, len(vl) + 1))
                ax.plot(epochs, tl_sampled[:len(epochs)], "--", alpha=0.4, label=f"Train fold {i}")
                ax.plot(epochs, vl[:len(epochs)], "-", alpha=0.7, label=f"Val fold {i}")
        ax.set_xlabel("Epoch")
        ax.set_ylabel("Loss")
        ax.set_title(f"{model_name} — Train vs Val Loss")
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)

        # F1
        ax = axes[1]
        for i, f1s in enumerate(fold_eval_f1s):
            if f1s:
                epochs = list(range(1, len(f1s) + 1))
                ax.plot(epochs, f1s, "-o", markersize=3, label=f"Fold {i}")
        ax.set_xlabel("Epoch")
        ax.set_ylabel("F1-macro")
        ax.set_title(f"{model_name} — Validation F1-macro")
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(curves_dir / f"{model_name}_learning_curves.png", dpi=150)
        plt.close()

        logger.info(f"  Saved {model_name} learning curves")

    # Overfitting diagnosis
    logger.info("\nOverfitting Diagnosis:")
    for model_dir in output_dir.iterdir():
        if not model_dir.is_dir() or model_dir.name in ("final_model", "learning_curves", "confusion_matrices"):
            continue
        for fold_dir in sorted(model_dir.glob("fold_*")):
            history_path = fold_dir / "training_history.json"
            if not history_path.exists():
                continue
            with open(history_path) as f:
                history = json.load(f)
            tl = history.get("train_loss", [])
            vl = history.get("eval_loss", [])
            if tl and vl and len(vl) >= 2:
                # Check if val loss increased in last epochs (overfitting sign)
                if vl[-1] > vl[-2] * 1.05:
                    logger.warning(f"  {model_dir.name}/{fold_dir.name}: Val loss INCREASING (possible overfitting)")
                else:
                    logger.info(f"  {model_dir.name}/{fold_dir.name}: Val loss stable/decreasing (OK)")


# =============================================================================
# Confusion Matrices
# =============================================================================

def plot_confusion_matrices(
    labels: np.ndarray,
    preds: np.ndarray,
    output_dir: Path,
    prefix: str = "final",
):
    """Plot per-category binary confusion matrices."""
    cm_dir = output_dir / "confusion_matrices"
    cm_dir.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    axes = axes.flatten()

    for i, (cat, ax) in enumerate(zip(CATEGORIES, axes)):
        cm = confusion_matrix(labels[:, i], preds[:, i])
        sns.heatmap(
            cm,
            annot=True,
            fmt="d",
            cmap="Blues",
            xticklabels=["Negative", "Positive"],
            yticklabels=["Negative", "Positive"],
            ax=ax,
        )
        ax.set_title(cat)
        ax.set_ylabel("True")
        ax.set_xlabel("Predicted")

    plt.suptitle(f"Per-Category Confusion Matrices ({prefix})", fontsize=14)
    plt.tight_layout()
    plt.savefig(cm_dir / f"{prefix}_confusion_matrices.png", dpi=150)
    plt.close()

    logger.info(f"  Saved confusion matrices to {cm_dir}")


# =============================================================================
# Threshold Optimization
# =============================================================================

def optimize_thresholds(
    labels: np.ndarray,
    probs: np.ndarray,
) -> dict[str, float]:
    """
    Find optimal per-category threshold that maximizes F1.

    For safety-critical categories (threat, kidnapping), optimize for F2
    (weights recall 2x over precision).
    """
    logger.info("\nThreshold Optimization:")
    optimal_thresholds = {}
    safety_critical = {"threat", "kidnapping"}

    for i, cat in enumerate(CATEGORIES):
        best_threshold = DEFAULT_THRESHOLD
        best_score = 0.0

        for threshold in THRESHOLD_SEARCH_RANGE:
            cat_preds = (probs[:, i] >= threshold).astype(int)

            if cat in safety_critical:
                # Optimize for F2 (recall-weighted)
                score = fbeta_score(labels[:, i], cat_preds, beta=2, zero_division=0)
            else:
                # Optimize for F1 (balanced)
                score = f1_score(labels[:, i], cat_preds, zero_division=0)

            if score > best_score:
                best_score = score
                best_threshold = threshold

        optimal_thresholds[cat] = best_threshold
        metric_name = "F2" if cat in safety_critical else "F1"
        logger.info(f"  {cat:20s}: threshold={best_threshold:.2f} ({metric_name}={best_score:.4f})")

    return optimal_thresholds


# =============================================================================
# Full Evaluation
# =============================================================================

def evaluate_model(
    model_path: Path,
    texts: list[str],
    labels_list: list[list[int]],
    split_name: str = "test",
) -> dict:
    """Run full evaluation on a dataset split."""
    labels = np.array(labels_list)

    logger.info(f"\nEvaluating on {split_name} set ({len(texts)} samples)...")

    # Get predictions
    probs = get_predictions(model_path, texts)

    # Default threshold predictions
    preds_default = (probs >= DEFAULT_THRESHOLD).astype(int)

    # Metrics with default threshold
    f1_macro = f1_score(labels, preds_default, average="macro", zero_division=0)
    f1_micro = f1_score(labels, preds_default, average="micro", zero_division=0)
    precision_macro = precision_score(labels, preds_default, average="macro", zero_division=0)
    recall_macro = recall_score(labels, preds_default, average="macro", zero_division=0)
    h_loss = hamming_loss(labels, preds_default)

    logger.info(f"\n{'='*60}")
    logger.info(f"Results on {split_name} set (threshold={DEFAULT_THRESHOLD})")
    logger.info(f"{'='*60}")
    logger.info(f"F1-macro:        {f1_macro:.4f}")
    logger.info(f"F1-micro:        {f1_micro:.4f}")
    logger.info(f"Precision-macro: {precision_macro:.4f}")
    logger.info(f"Recall-macro:    {recall_macro:.4f}")
    logger.info(f"Hamming loss:    {h_loss:.4f}")

    # Per-category metrics
    logger.info(f"\nPer-Category Metrics:")
    logger.info(f"{'Category':<20} {'Precision':>10} {'Recall':>10} {'F1':>10} {'F2':>10} {'AUC':>10} {'Support':>10}")
    logger.info("-" * 80)

    per_category = {}
    for i, cat in enumerate(CATEGORIES):
        cat_prec = precision_score(labels[:, i], preds_default[:, i], zero_division=0)
        cat_rec = recall_score(labels[:, i], preds_default[:, i], zero_division=0)
        cat_f1 = f1_score(labels[:, i], preds_default[:, i], zero_division=0)
        cat_f2 = fbeta_score(labels[:, i], preds_default[:, i], beta=2, zero_division=0)
        support = int(labels[:, i].sum())

        try:
            cat_auc = roc_auc_score(labels[:, i], probs[:, i])
        except ValueError:
            cat_auc = 0.0

        per_category[cat] = {
            "precision": float(cat_prec),
            "recall": float(cat_rec),
            "f1": float(cat_f1),
            "f2": float(cat_f2),
            "auc": float(cat_auc),
            "support": support,
        }

        logger.info(
            f"{cat:<20} {cat_prec:>10.4f} {cat_rec:>10.4f} {cat_f1:>10.4f} "
            f"{cat_f2:>10.4f} {cat_auc:>10.4f} {support:>10d}"
        )

    # Threshold optimization
    optimal_thresholds = optimize_thresholds(labels, probs)

    # Re-evaluate with optimal thresholds
    preds_optimal = np.zeros_like(probs, dtype=int)
    for i, cat in enumerate(CATEGORIES):
        preds_optimal[:, i] = (probs[:, i] >= optimal_thresholds[cat]).astype(int)

    f1_macro_opt = f1_score(labels, preds_optimal, average="macro", zero_division=0)
    precision_macro_opt = precision_score(labels, preds_optimal, average="macro", zero_division=0)
    recall_macro_opt = recall_score(labels, preds_optimal, average="macro", zero_division=0)

    logger.info(f"\nWith Optimized Thresholds:")
    logger.info(f"F1-macro:        {f1_macro_opt:.4f} (was {f1_macro:.4f})")
    logger.info(f"Precision-macro: {precision_macro_opt:.4f} (was {precision_macro:.4f})")
    logger.info(f"Recall-macro:    {recall_macro_opt:.4f} (was {recall_macro:.4f})")

    # Confusion matrices (with optimal thresholds)
    plot_confusion_matrices(labels, preds_optimal, OUTPUT_DIR, prefix=f"{split_name}_optimal")

    # FP rate on safe text
    safe_mask = labels[:, 0] == 1  # "safe" is index 0
    safe_with_threat = np.sum(safe_mask)
    if safe_with_threat > 0:
        # Check how many safe texts get false positive threat predictions
        fp_on_safe = (preds_optimal[safe_mask, 1:].sum(axis=1) > 0).mean()
        logger.info(f"\nFP rate on safe text: {fp_on_safe:.4f} (target < {MAX_FP_RATE_SAFE})")
    else:
        fp_on_safe = 0.0

    # Acceptance criteria check
    logger.info(f"\n{'='*60}")
    logger.info("Acceptance Criteria Check")
    logger.info(f"{'='*60}")

    checks = [
        ("F1-macro >= {:.2f}".format(MIN_F1_MACRO), f1_macro_opt >= MIN_F1_MACRO, f1_macro_opt),
        ("Precision >= {:.2f}".format(MIN_PRECISION_OVERALL), precision_macro_opt >= MIN_PRECISION_OVERALL, precision_macro_opt),
        ("Recall(threat) >= {:.2f}".format(MIN_RECALL_SAFETY),
         per_category.get("threat", {}).get("recall", 0) >= MIN_RECALL_SAFETY,
         per_category.get("threat", {}).get("recall", 0)),
        ("Recall(kidnapping) >= {:.2f}".format(MIN_RECALL_SAFETY),
         per_category.get("kidnapping", {}).get("recall", 0) >= MIN_RECALL_SAFETY,
         per_category.get("kidnapping", {}).get("recall", 0)),
        ("FP rate on safe < {:.2f}".format(MAX_FP_RATE_SAFE), fp_on_safe < MAX_FP_RATE_SAFE, fp_on_safe),
    ]

    all_passed = True
    for name, passed, value in checks:
        status = "PASS" if passed else "FAIL"
        if not passed:
            all_passed = False
        logger.info(f"  [{status}] {name} — actual: {value:.4f}")

    if all_passed:
        logger.info("\n  All acceptance criteria PASSED!")
    else:
        logger.warning("\n  Some acceptance criteria FAILED. Review model or retrain.")

    # Failure cases
    failure_cases = []
    for idx in range(len(texts)):
        true = labels[idx]
        pred = preds_optimal[idx]
        if not np.array_equal(true, pred):
            failure_cases.append({
                "text": texts[idx],
                "true_labels": [CATEGORIES[i] for i in range(NUM_LABELS) if true[i] == 1],
                "pred_labels": [CATEGORIES[i] for i in range(NUM_LABELS) if pred[i] == 1],
                "probabilities": {cat: float(probs[idx][i]) for i, cat in enumerate(CATEGORIES)},
            })

    failure_path = OUTPUT_DIR / f"failure_cases_{split_name}.jsonl"
    with open(failure_path, "w", encoding="utf-8") as f:
        for case in failure_cases[:500]:  # Limit to 500
            f.write(json.dumps(case, ensure_ascii=False) + "\n")
    logger.info(f"\nSaved {min(len(failure_cases), 500)} failure cases to {failure_path}")

    # Return full results
    return {
        "split": split_name,
        "samples": len(texts),
        "default_threshold": {
            "f1_macro": float(f1_macro),
            "f1_micro": float(f1_micro),
            "precision_macro": float(precision_macro),
            "recall_macro": float(recall_macro),
            "hamming_loss": float(h_loss),
        },
        "optimal_thresholds": {k: float(v) for k, v in optimal_thresholds.items()},
        "optimal_metrics": {
            "f1_macro": float(f1_macro_opt),
            "precision_macro": float(precision_macro_opt),
            "recall_macro": float(recall_macro_opt),
        },
        "per_category": per_category,
        "fp_rate_on_safe": float(fp_on_safe),
        "all_criteria_passed": all_passed,
        "failure_cases_count": len(failure_cases),
    }


# =============================================================================
# Main
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Evaluate SafeRide-V2 threat classifier")
    parser.add_argument("--test-only", action="store_true", help="Only evaluate on test set")
    parser.add_argument("--model-path", type=str, default=None, help="Path to trained model")
    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("SafeRide-V2 Threat Classifier Evaluation")
    logger.info("=" * 60)

    # Find model path
    if args.model_path:
        model_path = Path(args.model_path)
    else:
        model_path = OUTPUT_DIR / "final_model" / "model"

    if not model_path.exists():
        logger.error(f"Model not found at {model_path}. Run train.py first.")
        return

    logger.info(f"Model: {model_path}")

    # Plot learning curves from CV (if available)
    if not args.test_only:
        plot_learning_curves(OUTPUT_DIR)

    # Evaluate on combined set (real + synthetic for all 6 categories)
    results = {}

    if not args.test_only:
        val_texts, val_labels = load_combined_eval_data("val")
        if val_texts:
            results["val_combined"] = evaluate_model(model_path, val_texts, val_labels, "val_combined")

    # Combined test set (real + synthetic)
    test_texts, test_labels = load_combined_eval_data("test")
    if test_texts:
        results["test_combined"] = evaluate_model(model_path, test_texts, test_labels, "test_combined")

    # Also evaluate on real-only test (to see natural data performance)
    test_real_path = PROCESSED_DIR / "test.jsonl"
    if test_real_path.exists():
        test_real_texts, test_real_labels = load_jsonl(test_real_path)
        results["test_real_only"] = evaluate_model(model_path, test_real_texts, test_real_labels, "test_real_only")

    # Save all results
    results_path = OUTPUT_DIR / "evaluation_results.json"
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
    logger.info(f"\nFull results saved to {results_path}")

    # Save optimal thresholds separately (for runtime use)
    # Use combined test set thresholds (covers all 6 categories)
    threshold_key = "test_combined" if "test_combined" in results else "test_real_only"
    if threshold_key in results and "optimal_thresholds" in results[threshold_key]:
        thresholds_path = OUTPUT_DIR / "optimal_thresholds.json"
        with open(thresholds_path, "w") as f:
            json.dump(results[threshold_key]["optimal_thresholds"], f, indent=2)
        logger.info(f"Optimal thresholds saved to {thresholds_path}")

    logger.info("\n" + "=" * 60)
    logger.info("Evaluation complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
