"""
Training Script for SafeRide-V2 Threat Classifier.

Fine-tunes 5 multilingual transformer models with 5-fold cross-validation
using Asymmetric Loss (ASL) for multi-label threat classification.

Models:
  1. MuRIL (google/muril-base-cased)
  2. HingRoBERTa-Mixed (l3cube-pune/hing-roberta-mixed)
  3. XLM-RoBERTa (FacebookAI/xlm-roberta-base)
  4. mDeBERTa v3 (microsoft/mdeberta-v3-base)
  5. IndicBERT v2 (ai4bharat/IndicBERTv2-MLM-Sam-TLM)

Usage:
  python -m training.train                    # Train all 5 models
  python -m training.train --model muril      # Train single model
  python -m training.train --skip-cv          # Skip CV, train directly on full set
"""

import argparse
import json
import logging
import os
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold
from torch.utils.data import Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    EarlyStoppingCallback,
    Trainer,
    TrainingArguments,
)

from training.config import (
    ASL_CLIP,
    ASL_GAMMA_NEG,
    ASL_GAMMA_POS,
    BATCH_SIZE,
    CATEGORIES,
    DEFAULT_THRESHOLD,
    DROPOUT_HEAD,
    EARLY_STOPPING_PATIENCE,
    ENS_BETA,
    GRADIENT_ACCUMULATION,
    LEARNING_RATE,
    MAX_LENGTH,
    MODELS,
    N_FOLDS,
    NUM_EPOCHS,
    NUM_LABELS,
    OUTPUT_DIR,
    PROCESSED_DIR,
    SEED,
    WARMUP_RATIO,
    WEIGHT_DECAY,
)
from training.losses import WeightedAsymmetricLoss, compute_class_weights

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


# =============================================================================
# Dataset
# =============================================================================

class ThreatDataset(Dataset):
    """PyTorch dataset for multi-label threat classification."""

    def __init__(self, texts: list[str], labels: list[list[int]], tokenizer, max_length: int):
        self.texts = texts
        self.labels = labels
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        encoding = self.tokenizer(
            self.texts[idx],
            truncation=True,
            max_length=self.max_length,
            padding="max_length",
            return_tensors="pt",
        )
        return {
            "input_ids": encoding["input_ids"].squeeze(0),
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "labels": torch.tensor(self.labels[idx], dtype=torch.float32),
        }


# =============================================================================
# Custom Trainer with ASL
# =============================================================================

class SafeRideTrainer(Trainer):
    """HuggingFace Trainer with custom Asymmetric Loss."""

    def __init__(self, *args, loss_fn=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.loss_fn = loss_fn

    def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
        labels = inputs.pop("labels")
        outputs = model(**inputs)
        logits = outputs.logits

        if self.loss_fn is not None:
            loss = self.loss_fn(logits, labels)
        else:
            # Fallback to BCEWithLogitsLoss
            loss = torch.nn.functional.binary_cross_entropy_with_logits(logits, labels)

        return (loss, outputs) if return_outputs else loss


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


def load_train_data() -> tuple[list[str], list[list[int]]]:
    """Load training data (real + synthetic)."""
    texts, labels = [], []

    # Load real data
    real_path = PROCESSED_DIR / "train.jsonl"
    if real_path.exists():
        t, l = load_jsonl(real_path)
        texts.extend(t)
        labels.extend(l)
        logger.info(f"  Loaded {len(t)} real training samples")

    # Load synthetic data (train only!)
    synth_path = PROCESSED_DIR / "synthetic.jsonl"
    if synth_path.exists():
        t, l = load_jsonl(synth_path)
        texts.extend(t)
        labels.extend(l)
        logger.info(f"  Loaded {len(t)} synthetic training samples")

    logger.info(f"  Total training samples: {len(texts)}")
    return texts, labels


def load_eval_data(split: str = "val") -> tuple[list[str], list[list[int]]]:
    """Load evaluation data (real only — no synthetic in val/test)."""
    path = PROCESSED_DIR / f"{split}.jsonl"
    if not path.exists():
        logger.warning(f"  {split} set not found at {path}")
        return [], []
    texts, labels = load_jsonl(path)
    logger.info(f"  Loaded {len(texts)} {split} samples (real data only)")
    return texts, labels


def load_data_for_final_training() -> tuple[
    list[str], list[list[int]], list[str], list[list[int]]
]:
    """Load data for final training with synthetic split for proper evaluation.

    Real datasets have 0 samples for sexual_harassment, intimidation, kidnapping.
    To get meaningful val metrics for early stopping and model selection, we split
    synthetic data 80/20 and include 20% in the validation set.

    Returns: (train_texts, train_labels, val_texts, val_labels)
    """
    # Load real data
    real_train_texts, real_train_labels = [], []
    real_path = PROCESSED_DIR / "train.jsonl"
    if real_path.exists():
        real_train_texts, real_train_labels = load_jsonl(real_path)

    real_val_texts, real_val_labels = [], []
    val_path = PROCESSED_DIR / "val.jsonl"
    if val_path.exists():
        real_val_texts, real_val_labels = load_jsonl(val_path)

    # Load and split synthetic data 80/20
    synth_train_texts, synth_train_labels = [], []
    synth_val_texts, synth_val_labels = [], []

    synth_path = PROCESSED_DIR / "synthetic.jsonl"
    if synth_path.exists():
        synth_texts, synth_labels = load_jsonl(synth_path)
        rng = np.random.RandomState(SEED)
        indices = rng.permutation(len(synth_texts))
        split_idx = int(0.8 * len(indices))

        for i in indices[:split_idx]:
            synth_train_texts.append(synth_texts[i])
            synth_train_labels.append(synth_labels[i])

        for i in indices[split_idx:]:
            synth_val_texts.append(synth_texts[i])
            synth_val_labels.append(synth_labels[i])

    # Combine
    train_texts = real_train_texts + synth_train_texts
    train_labels = real_train_labels + synth_train_labels
    val_texts = real_val_texts + synth_val_texts
    val_labels = real_val_labels + synth_val_labels

    logger.info("Final training data split:")
    logger.info(f"  Train: {len(real_train_texts)} real + {len(synth_train_texts)} synthetic = {len(train_texts)}")
    logger.info(f"  Val:   {len(real_val_texts)} real + {len(synth_val_texts)} synthetic = {len(val_texts)}")

    return train_texts, train_labels, val_texts, val_labels


# =============================================================================
# Metrics
# =============================================================================

def compute_metrics(eval_pred) -> dict:
    """Compute multi-label metrics for HuggingFace Trainer."""
    logits, labels = eval_pred
    probs = 1 / (1 + np.exp(-logits))  # Sigmoid
    preds = (probs >= DEFAULT_THRESHOLD).astype(int)

    # Per-sample metrics
    f1_macro = f1_score(labels, preds, average="macro", zero_division=0)
    f1_micro = f1_score(labels, preds, average="micro", zero_division=0)
    precision_macro = precision_score(labels, preds, average="macro", zero_division=0)
    recall_macro = recall_score(labels, preds, average="macro", zero_division=0)

    # Per-category F1
    per_category = {}
    for i, cat in enumerate(CATEGORIES):
        cat_f1 = f1_score(labels[:, i], preds[:, i], zero_division=0)
        cat_prec = precision_score(labels[:, i], preds[:, i], zero_division=0)
        cat_rec = recall_score(labels[:, i], preds[:, i], zero_division=0)
        per_category[f"f1_{cat}"] = cat_f1
        per_category[f"precision_{cat}"] = cat_prec
        per_category[f"recall_{cat}"] = cat_rec

    return {
        "f1_macro": f1_macro,
        "f1_micro": f1_micro,
        "precision_macro": precision_macro,
        "recall_macro": recall_macro,
        **per_category,
    }


# =============================================================================
# Model Training
# =============================================================================

def train_single_fold(
    model_key: str,
    model_id: str,
    train_texts: list[str],
    train_labels: list[list[int]],
    val_texts: list[str],
    val_labels: list[list[int]],
    fold: int,
    output_base: Path,
) -> dict:
    """Train a single model on a single fold."""
    fold_dir = output_base / model_key / f"fold_{fold}"
    fold_dir.mkdir(parents=True, exist_ok=True)

    logger.info(f"  Fold {fold}: {len(train_texts)} train, {len(val_texts)} val")

    # Load tokenizer
    tokenizer = AutoTokenizer.from_pretrained(model_id)

    # Create datasets
    train_dataset = ThreatDataset(train_texts, train_labels, tokenizer, MAX_LENGTH)
    val_dataset = ThreatDataset(val_texts, val_labels, tokenizer, MAX_LENGTH)

    # Load model
    model = AutoModelForSequenceClassification.from_pretrained(
        model_id,
        num_labels=NUM_LABELS,
        problem_type="multi_label_classification",
    )

    # Add dropout to classification head
    if hasattr(model, "classifier") and DROPOUT_HEAD > 0:
        import torch.nn as nn
        original_classifier = model.classifier
        model.classifier = nn.Sequential(
            nn.Dropout(DROPOUT_HEAD),
            original_classifier,
        )
    elif hasattr(model, "cls") and DROPOUT_HEAD > 0:
        import torch.nn as nn
        original_cls = model.cls
        model.cls = nn.Sequential(
            nn.Dropout(DROPOUT_HEAD),
            original_cls,
        )

    # Compute class weights from training data
    label_counts = np.array(train_labels).sum(axis=0)
    class_weights = compute_class_weights(label_counts, NUM_LABELS, ENS_BETA)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    class_weights = class_weights.to(device)

    # Initialize loss
    loss_fn = WeightedAsymmetricLoss(
        gamma_neg=ASL_GAMMA_NEG,
        gamma_pos=ASL_GAMMA_POS,
        clip=ASL_CLIP,
        class_weights=class_weights,
    ).to(device)

    # Training arguments
    training_args = TrainingArguments(
        output_dir=str(fold_dir),
        num_train_epochs=NUM_EPOCHS,
        per_device_train_batch_size=BATCH_SIZE,
        per_device_eval_batch_size=BATCH_SIZE * 2,
        gradient_accumulation_steps=GRADIENT_ACCUMULATION,
        learning_rate=LEARNING_RATE,
        weight_decay=WEIGHT_DECAY,
        warmup_ratio=WARMUP_RATIO,
        lr_scheduler_type="cosine",
        fp16=torch.cuda.is_available(),
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_steps=50,
        load_best_model_at_end=True,
        metric_for_best_model="f1_macro",
        greater_is_better=True,
        save_total_limit=1,
        seed=SEED,
        report_to="none",
        dataloader_num_workers=0,  # Windows compatibility
    )

    # Trainer
    trainer = SafeRideTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        compute_metrics=compute_metrics,
        loss_fn=loss_fn,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=EARLY_STOPPING_PATIENCE)],
    )

    # Train
    train_result = trainer.train()

    # Evaluate on validation set
    eval_result = trainer.evaluate()

    # Save training history for learning curves
    history = {
        "train_loss": [
            log["loss"] for log in trainer.state.log_history if "loss" in log
        ],
        "eval_loss": [
            log["eval_loss"] for log in trainer.state.log_history if "eval_loss" in log
        ],
        "eval_f1_macro": [
            log["eval_f1_macro"] for log in trainer.state.log_history if "eval_f1_macro" in log
        ],
        "epochs_trained": train_result.metrics.get("epoch", 0),
    }

    history_path = fold_dir / "training_history.json"
    with open(history_path, "w") as f:
        json.dump(history, f, indent=2)

    # Cleanup to free GPU memory
    del model, trainer, loss_fn
    torch.cuda.empty_cache() if torch.cuda.is_available() else None

    return {
        "fold": fold,
        "eval_metrics": eval_result,
        "train_loss": train_result.metrics.get("train_loss", 0),
        "epochs_trained": history["epochs_trained"],
        "history": history,
    }


def train_model_cv(
    model_key: str,
    model_id: str,
    texts: list[str],
    labels: list[list[int]],
    output_base: Path,
) -> dict:
    """Train a model with K-fold cross-validation."""
    logger.info(f"\n{'='*60}")
    logger.info(f"Training {model_key} ({model_id}) — {N_FOLDS}-fold CV")
    logger.info(f"{'='*60}")

    # Create stratification key from label combinations
    label_keys = ["".join(map(str, l)) for l in labels]

    # Handle rare label combinations (merge into nearest)
    from collections import Counter
    key_counts = Counter(label_keys)
    min_count = N_FOLDS  # Need at least N_FOLDS samples per class for stratification
    for i, key in enumerate(label_keys):
        if key_counts[key] < min_count:
            label_keys[i] = "other"

    skf = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED)

    fold_results = []
    start_time = time.time()

    for fold, (train_idx, val_idx) in enumerate(skf.split(texts, label_keys)):
        fold_start = time.time()
        logger.info(f"\n--- {model_key} Fold {fold + 1}/{N_FOLDS} ---")

        train_texts = [texts[i] for i in train_idx]
        train_labels = [labels[i] for i in train_idx]
        val_texts = [texts[i] for i in val_idx]
        val_labels = [labels[i] for i in val_idx]

        result = train_single_fold(
            model_key=model_key,
            model_id=model_id,
            train_texts=train_texts,
            train_labels=train_labels,
            val_texts=val_texts,
            val_labels=val_labels,
            fold=fold,
            output_base=output_base,
        )
        fold_results.append(result)

        fold_time = time.time() - fold_start
        f1 = result["eval_metrics"].get("eval_f1_macro", 0)
        logger.info(f"  Fold {fold + 1} done: F1-macro={f1:.4f}, time={fold_time:.0f}s")

    total_time = time.time() - start_time

    # Aggregate CV results
    f1_scores = [r["eval_metrics"].get("eval_f1_macro", 0) for r in fold_results]
    prec_scores = [r["eval_metrics"].get("eval_precision_macro", 0) for r in fold_results]
    rec_scores = [r["eval_metrics"].get("eval_recall_macro", 0) for r in fold_results]

    cv_summary = {
        "model_key": model_key,
        "model_id": model_id,
        "n_folds": N_FOLDS,
        "f1_macro_mean": float(np.mean(f1_scores)),
        "f1_macro_std": float(np.std(f1_scores)),
        "precision_macro_mean": float(np.mean(prec_scores)),
        "precision_macro_std": float(np.std(prec_scores)),
        "recall_macro_mean": float(np.mean(rec_scores)),
        "recall_macro_std": float(np.std(rec_scores)),
        "total_time_seconds": total_time,
        "fold_results": fold_results,
    }

    # Per-category CV averages
    for cat in CATEGORIES:
        cat_f1s = [r["eval_metrics"].get(f"eval_f1_{cat}", 0) for r in fold_results]
        cat_precs = [r["eval_metrics"].get(f"eval_precision_{cat}", 0) for r in fold_results]
        cat_recs = [r["eval_metrics"].get(f"eval_recall_{cat}", 0) for r in fold_results]
        cv_summary[f"f1_{cat}_mean"] = float(np.mean(cat_f1s))
        cv_summary[f"precision_{cat}_mean"] = float(np.mean(cat_precs))
        cv_summary[f"recall_{cat}_mean"] = float(np.mean(cat_recs))

    # Save CV summary
    summary_path = output_base / model_key / "cv_summary.json"
    with open(summary_path, "w") as f:
        json.dump(cv_summary, f, indent=2, default=str)

    logger.info(f"\n{model_key} CV Results:")
    logger.info(f"  F1-macro:    {cv_summary['f1_macro_mean']:.4f} ± {cv_summary['f1_macro_std']:.4f}")
    logger.info(f"  Precision:   {cv_summary['precision_macro_mean']:.4f} ± {cv_summary['precision_macro_std']:.4f}")
    logger.info(f"  Recall:      {cv_summary['recall_macro_mean']:.4f} ± {cv_summary['recall_macro_std']:.4f}")
    logger.info(f"  Total time:  {total_time:.0f}s ({total_time/60:.1f}min)")

    return cv_summary


def train_final_model(
    model_key: str,
    model_id: str,
    train_texts: list[str],
    train_labels: list[list[int]],
    val_texts: list[str],
    val_labels: list[list[int]],
    output_base: Path,
) -> Path:
    """Train the best model on the full training set and save it."""
    logger.info(f"\n{'='*60}")
    logger.info(f"Final Training: {model_key} on full dataset")
    logger.info(f"{'='*60}")

    final_dir = output_base / "final_model"
    final_dir.mkdir(parents=True, exist_ok=True)

    # Load tokenizer and model
    tokenizer = AutoTokenizer.from_pretrained(model_id)

    model = AutoModelForSequenceClassification.from_pretrained(
        model_id,
        num_labels=NUM_LABELS,
        problem_type="multi_label_classification",
    )

    # Add dropout to classification head
    if hasattr(model, "classifier") and DROPOUT_HEAD > 0:
        import torch.nn as nn
        original_classifier = model.classifier
        model.classifier = nn.Sequential(
            nn.Dropout(DROPOUT_HEAD),
            original_classifier,
        )

    # Create datasets
    train_dataset = ThreatDataset(train_texts, train_labels, tokenizer, MAX_LENGTH)
    val_dataset = ThreatDataset(val_texts, val_labels, tokenizer, MAX_LENGTH)

    # Compute class weights
    label_counts = np.array(train_labels).sum(axis=0)
    class_weights = compute_class_weights(label_counts, NUM_LABELS, ENS_BETA)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    class_weights = class_weights.to(device)

    loss_fn = WeightedAsymmetricLoss(
        gamma_neg=ASL_GAMMA_NEG,
        gamma_pos=ASL_GAMMA_POS,
        clip=ASL_CLIP,
        class_weights=class_weights,
    ).to(device)

    training_args = TrainingArguments(
        output_dir=str(final_dir / "checkpoints"),
        num_train_epochs=NUM_EPOCHS,
        per_device_train_batch_size=BATCH_SIZE,
        per_device_eval_batch_size=BATCH_SIZE * 2,
        gradient_accumulation_steps=GRADIENT_ACCUMULATION,
        learning_rate=LEARNING_RATE,
        weight_decay=WEIGHT_DECAY,
        warmup_ratio=WARMUP_RATIO,
        lr_scheduler_type="cosine",
        fp16=torch.cuda.is_available(),
        eval_strategy="epoch",
        save_strategy="epoch",
        logging_steps=50,
        load_best_model_at_end=True,
        metric_for_best_model="f1_macro",
        greater_is_better=True,
        save_total_limit=1,
        seed=SEED,
        report_to="none",
        dataloader_num_workers=0,
    )

    trainer = SafeRideTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=val_dataset,
        compute_metrics=compute_metrics,
        loss_fn=loss_fn,
        callbacks=[EarlyStoppingCallback(early_stopping_patience=EARLY_STOPPING_PATIENCE)],
    )

    trainer.train()

    # Unwrap dropout from classifier before saving for clean weight names.
    # During training, classifier = Sequential(Dropout, original_classifier).
    # This prefixes weight keys with "1.", breaking standard loading.
    import torch.nn as nn
    best_model = trainer.model
    if hasattr(best_model, "classifier") and isinstance(best_model.classifier, nn.Sequential):
        best_model.classifier = best_model.classifier[1]
        logger.info("  Unwrapped dropout from classifier for clean weight names")

    # Save the best model
    save_dir = final_dir / "model"
    trainer.save_model(str(save_dir))
    tokenizer.save_pretrained(str(save_dir))

    # Save training metadata
    eval_result = trainer.evaluate()
    metadata = {
        "model_key": model_key,
        "model_id": model_id,
        "categories": CATEGORIES,
        "num_labels": NUM_LABELS,
        "train_samples": len(train_texts),
        "val_samples": len(val_texts),
        "eval_metrics": eval_result,
        "hyperparameters": {
            "max_length": MAX_LENGTH,
            "batch_size": BATCH_SIZE,
            "learning_rate": LEARNING_RATE,
            "num_epochs": NUM_EPOCHS,
            "weight_decay": WEIGHT_DECAY,
            "warmup_ratio": WARMUP_RATIO,
            "dropout_head": DROPOUT_HEAD,
            "asl_gamma_neg": ASL_GAMMA_NEG,
            "asl_gamma_pos": ASL_GAMMA_POS,
            "asl_clip": ASL_CLIP,
        },
    }
    with open(save_dir / "training_metadata.json", "w") as f:
        json.dump(metadata, f, indent=2, default=str)

    logger.info(f"  Final model saved to {save_dir}")
    logger.info(f"  Val F1-macro: {eval_result.get('eval_f1_macro', 0):.4f}")

    # Cleanup
    del model, trainer, loss_fn
    torch.cuda.empty_cache() if torch.cuda.is_available() else None

    return save_dir


# =============================================================================
# Main
# =============================================================================

def main():
    parser = argparse.ArgumentParser(description="Train SafeRide-V2 threat classifier")
    parser.add_argument("--model", type=str, default=None, help="Train specific model (key from MODELS)")
    parser.add_argument("--skip-cv", action="store_true", help="Skip CV, train directly on full set")
    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("SafeRide-V2 Threat Classifier Training")
    logger.info("=" * 60)
    logger.info(f"Device: {'CUDA' if torch.cuda.is_available() else 'CPU'}")
    if torch.cuda.is_available():
        logger.info(f"GPU: {torch.cuda.get_device_name(0)}")
        logger.info(f"VRAM: {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")

    # Load data
    logger.info("\nLoading training data...")
    train_texts, train_labels = load_train_data()

    logger.info("Loading validation data...")
    val_texts, val_labels = load_eval_data("val")

    if not train_texts:
        logger.error("No training data found! Run prepare_dataset.py and synthetic_data.py first.")
        return

    # Select models to train
    if args.model:
        if args.model not in MODELS:
            logger.error(f"Unknown model: {args.model}. Available: {list(MODELS.keys())}")
            return
        models_to_train = {args.model: MODELS[args.model]}
    else:
        models_to_train = MODELS

    output_base = OUTPUT_DIR
    output_base.mkdir(parents=True, exist_ok=True)

    # Phase 1: Cross-validation for all models
    all_cv_results = {}

    if not args.skip_cv:
        logger.info(f"\n{'='*60}")
        logger.info(f"Phase 1: {N_FOLDS}-Fold Cross-Validation")
        logger.info(f"{'='*60}")

        for model_key, model_id in models_to_train.items():
            try:
                cv_result = train_model_cv(
                    model_key=model_key,
                    model_id=model_id,
                    texts=train_texts,
                    labels=train_labels,
                    output_base=output_base,
                )
                all_cv_results[model_key] = cv_result
            except Exception as e:
                logger.error(f"Failed to train {model_key}: {e}")
                import traceback
                traceback.print_exc()

        # Print comparison table
        if all_cv_results:
            logger.info(f"\n{'='*60}")
            logger.info("Model Comparison (Cross-Validation)")
            logger.info(f"{'='*60}")
            logger.info(f"{'Model':<16} {'F1-macro':>12} {'Precision':>12} {'Recall':>12}")
            logger.info("-" * 56)

            for key, result in sorted(
                all_cv_results.items(),
                key=lambda x: x[1]["f1_macro_mean"],
                reverse=True,
            ):
                f1 = f"{result['f1_macro_mean']:.4f}±{result['f1_macro_std']:.4f}"
                prec = f"{result['precision_macro_mean']:.4f}±{result['precision_macro_std']:.4f}"
                rec = f"{result['recall_macro_mean']:.4f}±{result['recall_macro_std']:.4f}"
                logger.info(f"{key:<16} {f1:>12} {prec:>12} {rec:>12}")

            # Save comparison
            comparison_path = output_base / "model_comparison.json"
            with open(comparison_path, "w") as f:
                json.dump(all_cv_results, f, indent=2, default=str)
            logger.info(f"\nSaved comparison to {comparison_path}")

    # Phase 2: Train final model (best from CV or specified model)
    if all_cv_results:
        best_model_key = max(all_cv_results, key=lambda k: all_cv_results[k]["f1_macro_mean"])
    elif args.model:
        best_model_key = args.model
    else:
        best_model_key = "muril"  # Default fallback

    best_model_id = MODELS[best_model_key]

    logger.info(f"\n{'='*60}")
    logger.info(f"Phase 2: Final Training with Best Model: {best_model_key}")
    logger.info(f"{'='*60}")

    # Load data with synthetic split for proper val metrics on all 6 categories
    final_train_texts, final_train_labels, final_val_texts, final_val_labels = (
        load_data_for_final_training()
    )

    final_model_path = train_final_model(
        model_key=best_model_key,
        model_id=best_model_id,
        train_texts=final_train_texts,
        train_labels=final_train_labels,
        val_texts=final_val_texts,
        val_labels=final_val_labels,
        output_base=output_base,
    )

    logger.info(f"\n{'='*60}")
    logger.info(f"Training Complete!")
    logger.info(f"Best model: {best_model_key} ({best_model_id})")
    logger.info(f"Saved to: {final_model_path}")
    logger.info(f"{'='*60}")


if __name__ == "__main__":
    main()
