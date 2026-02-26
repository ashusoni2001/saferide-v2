"""
Training Configuration for SafeRide-V2 Threat Classifier.

All hyperparameters and model configurations in one place.
"""

from pathlib import Path

# =============================================================================
# Paths
# =============================================================================
BASE_DIR = Path(__file__).parent.parent  # backend/
DATA_DIR = BASE_DIR / "data"
PROCESSED_DIR = DATA_DIR / "processed"
MODELS_DIR = BASE_DIR / "models"
OUTPUT_DIR = Path(__file__).parent / "outputs"

# =============================================================================
# Categories (multi-label, order matters — matches label vector indices)
# =============================================================================
CATEGORIES = [
    "safe",                 # 0 — No threat detected
    "verbal_abuse",         # 1 — Insults, slurs, offensive language
    "threat",               # 2 — Direct threats of violence
    "sexual_harassment",    # 3 — Unwanted sexual comments/advances
    "intimidation",         # 4 — Coercive, controlling behavior
    "kidnapping",           # 5 — Route deviation, confinement, abduction
]
NUM_LABELS = len(CATEGORIES)

# =============================================================================
# Model Candidates
# =============================================================================
MODELS = {
    "muril": "google/muril-base-cased",
    "hing-roberta": "l3cube-pune/hing-roberta-mixed",
    "xlm-roberta": "FacebookAI/xlm-roberta-base",
    "mdeberta": "microsoft/mdeberta-v3-base",
    "indicbert": "ai4bharat/IndicBERTv2-MLM-Sam-TLM",
}

# =============================================================================
# Training Hyperparameters
# =============================================================================
MAX_LENGTH = 128            # Token limit (short utterances, not documents)
BATCH_SIZE = 32             # Reduce to 16 if OOM on RTX 4070
LEARNING_RATE = 2e-5        # Standard for BERT fine-tuning
NUM_EPOCHS = 10             # Early stopping will cut this short
WARMUP_RATIO = 0.1          # Linear warmup for first 10% of steps
WEIGHT_DECAY = 0.01         # L2 regularization via AdamW
LABEL_SMOOTHING = 0.05      # Prevents overconfident predictions
DROPOUT_HEAD = 0.3          # Dropout on classification head
EARLY_STOPPING_PATIENCE = 3 # Stop if no improvement for 3 epochs
GRADIENT_ACCUMULATION = 1   # Increase to 2 or 4 if reducing batch size

# =============================================================================
# Cross-Validation
# =============================================================================
N_FOLDS = 5                 # 5-fold stratified CV for model selection
SEED = 42                   # Reproducibility

# =============================================================================
# Asymmetric Loss (ASL) Hyperparameters
# =============================================================================
ASL_GAMMA_NEG = 4           # Aggressively suppress easy negatives (reduce FP)
ASL_GAMMA_POS = 0           # Never discount real threats (preserve recall)
ASL_CLIP = 0.05             # Hard-threshold negatives with <5% probability

# Effective Number of Samples (ENS) for class weighting
ENS_BETA = 0.9999           # Higher = more aggressive reweighting

# =============================================================================
# Evaluation Thresholds
# =============================================================================
DEFAULT_THRESHOLD = 0.5     # Default sigmoid threshold for classification
THRESHOLD_SEARCH_RANGE = [0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6]

# =============================================================================
# Acceptance Criteria
# =============================================================================
MIN_F1_MACRO = 0.70
MIN_RECALL_SAFETY = 0.80    # For threat + kidnapping categories
MIN_PRECISION_OVERALL = 0.80
MAX_FP_RATE_SAFE = 0.15     # Max 15% of safe text triggers false alarm
MAX_CV_STD = 0.05           # Max CV standard deviation (stability)
