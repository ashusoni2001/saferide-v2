"""
Dataset Preparation for SafeRide-V2 Threat Classifier.

Downloads, processes, and merges Hindi/Hinglish hate speech/abuse datasets
into a unified multi-label format for fine-tuning.

Datasets (verified compatible with datasets v4.5.0):
  1. textdetox/multilingual_toxicity_dataset (hi + hin splits) — ~9.3K
  2. nikitadesai/hasoc — ~4.9K Hindi HASOC tweets
  3. FrancophonIA/multilingual-hatespeech-dataset (Hindi_test) — ~5.7K
  4. Jayveersinh-Raj/hindi-abuse-detection-train/test — ~2K
  5. Arsive/toxicity_classification_jigsaw — English with threat column

Output: data/processed/{train,val,test}.jsonl with format:
  {"text": "...", "labels": [0, 1, 0, 0, 1, 0]}

Usage:
  python -m training.prepare_dataset
"""

import json
import hashlib
import logging
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from training.config import (
    CATEGORIES,
    NUM_LABELS,
    PROCESSED_DIR,
    SEED,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


# =============================================================================
# Text Normalization
# =============================================================================

def normalize_text(text: str) -> str:
    """Normalize text for deduplication and training."""
    if not isinstance(text, str):
        return ""
    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"https?://\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    text = re.sub(r"#(\w+)", r"\1", text)
    text = text.strip()
    return text


def text_hash(text: str) -> str:
    """Get hash for deduplication."""
    return hashlib.md5(text.lower().encode("utf-8")).hexdigest()


def make_label_vector(categories: list[str]) -> list[int]:
    """Convert category names to multi-hot label vector."""
    vec = [0] * NUM_LABELS
    for cat in categories:
        if cat in CATEGORIES:
            vec[CATEGORIES.index(cat)] = 1
    return vec


# =============================================================================
# Dataset Loaders
# =============================================================================

def load_textdetox() -> list[dict]:
    """
    Load textdetox/multilingual_toxicity_dataset (Hindi + Hinglish splits).

    hi split: 5,000 rows (Devanagari Hindi), balanced toxic/non-toxic
    hin split: 4,363 rows (Romanized Hinglish), balanced toxic/non-toxic

    Labels: toxic (1) → verbal_abuse; non-toxic (0) → safe
    """
    logger.info("Loading textdetox/multilingual_toxicity_dataset...")
    samples = []

    try:
        from datasets import load_dataset

        for split_name in ["hi", "hin"]:
            try:
                ds = load_dataset(
                    "textdetox/multilingual_toxicity_dataset",
                    split=split_name,
                )
                for row in ds:
                    text = normalize_text(str(row.get("text", "")))
                    if len(text) < 5:
                        continue

                    toxic = row.get("toxic", 0)
                    if toxic == 1:
                        categories = ["verbal_abuse"]
                    else:
                        categories = ["safe"]

                    samples.append({
                        "text": text,
                        "labels": make_label_vector(categories),
                        "source": f"textdetox_{split_name}",
                    })
            except Exception as e:
                logger.warning(f"  Failed to load split {split_name}: {e}")

    except Exception as e:
        logger.warning(f"  Failed to load textdetox: {e}")

    logger.info(f"  Loaded {len(samples)} samples from textdetox")
    return samples


def load_hasoc() -> list[dict]:
    """
    Load nikitadesai/hasoc — Hindi HASOC tweets.

    Columns: rawtweets, binary class, Context class, cleaned Tweets
    Labels:
      binary class: HOF → verbal_abuse; NOT → safe
      Context class: SHOF/CHOF → more detail (not used for now)
    """
    logger.info("Loading nikitadesai/hasoc...")
    samples = []

    try:
        from datasets import load_dataset

        ds = load_dataset("nikitadesai/hasoc", split="train")

        for row in ds:
            text = normalize_text(str(row.get("cleaned Tweets", row.get("rawtweets", ""))))
            if len(text) < 5:
                continue

            label = str(row.get("binary class", "NOT")).strip().upper()
            if label == "HOF":
                categories = ["verbal_abuse"]
            else:
                categories = ["safe"]

            samples.append({
                "text": text,
                "labels": make_label_vector(categories),
                "source": "hasoc",
            })

    except Exception as e:
        logger.warning(f"  Failed to load HASOC: {e}")

    logger.info(f"  Loaded {len(samples)} samples from HASOC")
    return samples


def load_francophonia_hindi() -> list[dict]:
    """
    Load FrancophonIA/multilingual-hatespeech-dataset (Hindi_test config).

    Columns: text, label (float: 0.0 or 1.0)
    Labels: 1.0 → verbal_abuse; 0.0 → safe
    """
    logger.info("Loading FrancophonIA/multilingual-hatespeech-dataset (Hindi)...")
    samples = []

    try:
        from datasets import load_dataset

        ds = load_dataset(
            "FrancophonIA/multilingual-hatespeech-dataset",
            "Hindi_test",
            split="test",
        )

        for row in ds:
            text = normalize_text(str(row.get("text", "")))
            if len(text) < 5:
                continue

            label = row.get("label", 0.0)
            if label == 1.0:
                categories = ["verbal_abuse"]
            else:
                categories = ["safe"]

            samples.append({
                "text": text,
                "labels": make_label_vector(categories),
                "source": "francophonia",
            })

    except Exception as e:
        logger.warning(f"  Failed to load FrancophonIA Hindi: {e}")

    logger.info(f"  Loaded {len(samples)} samples from FrancophonIA Hindi")
    return samples


def load_hindi_abuse() -> list[dict]:
    """
    Load Jayveersinh-Raj/hindi-abuse-detection-train + test.

    Columns: Sentences, encoded_labels (0 or 1)
    Labels: 1 → verbal_abuse; 0 → safe
    """
    logger.info("Loading Jayveersinh-Raj/hindi-abuse-detection...")
    samples = []

    try:
        from datasets import load_dataset

        for ds_name in [
            "Jayveersinh-Raj/hindi-abuse-detection-train",
            "Jayveersinh-Raj/hindi-abuse-detection-test",
        ]:
            try:
                ds = load_dataset(ds_name, split="train")
                for row in ds:
                    text = normalize_text(str(row.get("Sentences", "")))
                    if len(text) < 5:
                        continue

                    label = row.get("encoded_labels", 0)
                    if label == 1:
                        categories = ["verbal_abuse"]
                    else:
                        categories = ["safe"]

                    samples.append({
                        "text": text,
                        "labels": make_label_vector(categories),
                        "source": "hindi_abuse",
                    })
            except Exception as e:
                logger.warning(f"  Failed to load {ds_name}: {e}")

    except Exception as e:
        logger.warning(f"  Failed to load Hindi abuse detection: {e}")

    logger.info(f"  Loaded {len(samples)} samples from Hindi abuse detection")
    return samples


def load_jigsaw_english() -> list[dict]:
    """
    Load Arsive/toxicity_classification_jigsaw — English multi-label toxicity.

    This provides the `threat` label we need. Multi-label columns:
      toxic, severe_toxic, obscene, threat, insult, identity_hate

    We map:
      threat → threat
      severe_toxic → threat + verbal_abuse
      toxic/obscene/insult → verbal_abuse
      identity_hate → verbal_abuse
      clean → safe
    """
    logger.info("Loading Arsive/toxicity_classification_jigsaw (English)...")
    samples = []

    try:
        from datasets import load_dataset

        ds = load_dataset("Arsive/toxicity_classification_jigsaw", split="train")

        count = 0
        max_samples = 5000  # Limit English samples to avoid dominating

        for row in ds:
            if count >= max_samples:
                break

            text = normalize_text(str(row.get("comment_text", "")))
            if len(text) < 5:
                continue

            categories = []
            if row.get("threat", 0) == 1:
                categories.append("threat")
            if row.get("severe_toxic", 0) == 1:
                categories.extend(["threat", "verbal_abuse"])
            if row.get("toxic", 0) == 1 or row.get("obscene", 0) == 1 or row.get("insult", 0) == 1:
                categories.append("verbal_abuse")
            if row.get("identity_hate", 0) == 1:
                categories.append("verbal_abuse")

            if not categories:
                categories = ["safe"]

            categories = list(set(categories))

            samples.append({
                "text": text,
                "labels": make_label_vector(categories),
                "source": "jigsaw_en",
            })
            count += 1

    except Exception as e:
        logger.warning(f"  Failed to load Jigsaw: {e}")

    logger.info(f"  Loaded {len(samples)} samples from Jigsaw (English)")
    return samples


# =============================================================================
# Merge + Deduplicate + Balance + Split
# =============================================================================

def merge_datasets(all_samples: list[dict]) -> pd.DataFrame:
    """Merge all samples into a single DataFrame, deduplicate by text."""
    logger.info(f"Merging {len(all_samples)} total raw samples...")

    df = pd.DataFrame(all_samples)

    # Deduplicate by normalized text hash
    df["text_hash"] = df["text"].apply(text_hash)
    before = len(df)
    df = df.drop_duplicates(subset=["text_hash"])
    after = len(df)
    logger.info(f"  Deduplicated: {before} -> {after} ({before - after} duplicates removed)")

    # Remove very short texts (less than 3 words)
    df["word_count"] = df["text"].apply(lambda t: len(t.split()))
    df = df[df["word_count"] >= 3]
    logger.info(f"  After removing short texts: {len(df)}")

    df = df.drop(columns=["text_hash", "word_count"])
    return df


def balance_safe_class(df: pd.DataFrame, max_safe_ratio: float = 0.35) -> pd.DataFrame:
    """Downsample safe-only samples to avoid overwhelming the dataset."""
    safe_only_mask = df["labels"].apply(lambda l: l[0] == 1 and sum(l[1:]) == 0)
    n_safe = safe_only_mask.sum()
    n_total = len(df)
    n_threat = n_total - n_safe

    target_safe = int(n_threat * max_safe_ratio / (1 - max_safe_ratio))

    if n_safe > target_safe:
        safe_df = df[safe_only_mask].sample(n=target_safe, random_state=SEED)
        threat_df = df[~safe_only_mask]
        df = pd.concat([threat_df, safe_df], ignore_index=True)
        logger.info(f"  Balanced safe class: {n_safe} -> {target_safe} safe-only samples")
    else:
        logger.info(f"  Safe class balance OK: {n_safe}/{n_total} = {n_safe/n_total:.1%}")

    return df


def stratified_multilabel_split(
    df: pd.DataFrame,
    test_size: float = 0.1,
    val_size: float = 0.1,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split dataset into train/val/test with approximate stratification."""
    df = df.copy()
    df["label_key"] = df["labels"].apply(lambda l: "".join(map(str, l)))

    # Merge rare label combinations
    from collections import Counter
    key_counts = Counter(df["label_key"])
    min_count = 5
    for i, key in enumerate(df["label_key"]):
        if key_counts[key] < min_count:
            df.iloc[i, df.columns.get_loc("label_key")] = "other"

    train_val, test = train_test_split(
        df, test_size=test_size, random_state=SEED, stratify=df["label_key"],
    )

    adjusted_val_size = val_size / (1 - test_size)
    train, val = train_test_split(
        train_val, test_size=adjusted_val_size, random_state=SEED, stratify=train_val["label_key"],
    )

    train = train.drop(columns=["label_key"])
    val = val.drop(columns=["label_key"])
    test = test.drop(columns=["label_key"])

    return train, val, test


def print_label_distribution(df: pd.DataFrame, split_name: str):
    """Print per-category sample counts."""
    labels_array = np.array(df["labels"].tolist())
    counts = labels_array.sum(axis=0).astype(int)

    logger.info(f"  {split_name} set ({len(df)} samples):")
    for cat, count in zip(CATEGORIES, counts):
        logger.info(f"    {cat:20s}: {count:5d} ({count/len(df):5.1%})")

    if "source" in df.columns:
        source_counts = df["source"].value_counts()
        logger.info(f"  Sources: {dict(source_counts)}")


def save_split(df: pd.DataFrame, filepath: Path):
    """Save DataFrame as JSONL."""
    filepath.parent.mkdir(parents=True, exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        for _, row in df.iterrows():
            record = {"text": row["text"], "labels": row["labels"]}
            if "source" in row:
                record["source"] = row["source"]
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    logger.info(f"  Saved {len(df)} samples to {filepath}")


# =============================================================================
# Main
# =============================================================================

def main():
    """Download, process, merge, and split all datasets."""
    logger.info("=" * 60)
    logger.info("SafeRide-V2 Dataset Preparation")
    logger.info("=" * 60)

    all_samples = []

    loaders = [
        ("TextDetox Hindi+Hinglish", load_textdetox),
        ("HASOC Hindi", load_hasoc),
        ("FrancophonIA Hindi", load_francophonia_hindi),
        ("Hindi Abuse Detection", load_hindi_abuse),
        ("Jigsaw English (threat labels)", load_jigsaw_english),
    ]

    for name, loader in loaders:
        try:
            samples = loader()
            all_samples.extend(samples)
        except Exception as e:
            logger.error(f"  {name} failed: {e}")

    if not all_samples:
        logger.error("No samples loaded! Check network and dataset availability.")
        return

    logger.info(f"\nTotal raw samples: {len(all_samples)}")
    source_counts = Counter(s["source"] for s in all_samples)
    for source, count in source_counts.most_common():
        logger.info(f"  {source}: {count}")

    # Merge and deduplicate
    df = merge_datasets(all_samples)

    # Balance safe class
    df = balance_safe_class(df)

    # Print overall distribution
    logger.info("\nOverall label distribution:")
    print_label_distribution(df, "Full")

    # Stratified split
    logger.info("\nSplitting into train/val/test (80/10/10)...")
    train_df, val_df, test_df = stratified_multilabel_split(df)

    print_label_distribution(train_df, "Train")
    print_label_distribution(val_df, "Val")
    print_label_distribution(test_df, "Test")

    # Save
    logger.info("\nSaving splits...")
    save_split(train_df, PROCESSED_DIR / "train.jsonl")
    save_split(val_df, PROCESSED_DIR / "val.jsonl")
    save_split(test_df, PROCESSED_DIR / "test.jsonl")
    save_split(df, PROCESSED_DIR / "dataset.jsonl")

    # Save summary
    labels_array = np.array(df["labels"].tolist())
    counts = labels_array.sum(axis=0).astype(int)
    summary = {
        "total_samples": len(df),
        "train_samples": len(train_df),
        "val_samples": len(val_df),
        "test_samples": len(test_df),
        "label_counts": {cat: int(c) for cat, c in zip(CATEGORIES, counts)},
        "sources": dict(Counter(df["source"])),
        "categories": CATEGORIES,
    }
    summary_path = PROCESSED_DIR / "dataset_summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    logger.info(f"  Saved summary to {summary_path}")

    logger.info("\n" + "=" * 60)
    logger.info("Dataset preparation complete!")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
