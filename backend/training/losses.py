"""
Loss Functions for SafeRide-V2 Threat Classifier.

Implements Asymmetric Loss (ASL) for multi-label classification
with false positive minimization.

Reference: Ridnik et al., "Asymmetric Loss For Multi-Label Classification", ICCV 2021
           https://arxiv.org/abs/2009.14119
"""

import torch
import torch.nn as nn
import numpy as np


class AsymmetricLoss(nn.Module):
    """
    Asymmetric Loss for multi-label classification.

    Key idea: different gamma for positive and negative samples.
    - gamma_pos=0: Never discount real threats (full gradient for positives)
    - gamma_neg=4: Aggressively suppress easy negatives (reduce false positives)
    - clip>0: Hard-threshold very easy negatives (zero loss contribution)

    Args:
        gamma_neg: Focusing parameter for negatives. Higher = more FP suppression.
        gamma_pos: Focusing parameter for positives. 0 = no discount on real threats.
        clip: Probability margin for hard thresholding negatives. 0 = disabled.
        eps: Numerical stability epsilon.
    """

    def __init__(
        self,
        gamma_neg: float = 4.0,
        gamma_pos: float = 0.0,
        clip: float = 0.05,
        eps: float = 1e-8,
    ):
        super().__init__()
        self.gamma_neg = gamma_neg
        self.gamma_pos = gamma_pos
        self.clip = clip
        self.eps = eps

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        Compute asymmetric loss.

        Args:
            logits: Raw model output, shape (batch_size, num_labels)
            targets: Multi-hot target labels, shape (batch_size, num_labels)

        Returns:
            Scalar loss value.
        """
        # Sigmoid probabilities
        xs_pos = torch.sigmoid(logits)
        xs_neg = 1.0 - xs_pos

        # Asymmetric clipping (hard thresholding for negatives)
        if self.clip > 0:
            xs_neg = (xs_neg + self.clip).clamp(max=1.0)

        # Basic cross-entropy terms
        los_pos = targets * torch.log(xs_pos.clamp(min=self.eps))
        los_neg = (1.0 - targets) * torch.log(xs_neg.clamp(min=self.eps))
        loss = los_pos + los_neg

        # Asymmetric focusing
        if self.gamma_neg > 0 or self.gamma_pos > 0:
            pt0 = xs_pos * targets                    # p for positives
            pt1 = xs_neg * (1.0 - targets)            # 1-p for negatives
            pt = pt0 + pt1
            one_sided_gamma = self.gamma_pos * targets + self.gamma_neg * (1.0 - targets)
            one_sided_w = torch.pow(1.0 - pt, one_sided_gamma)
            loss *= one_sided_w

        return -loss.sum() / logits.size(0)


class WeightedAsymmetricLoss(nn.Module):
    """
    Asymmetric Loss with per-class Effective Number of Samples (ENS) weighting.

    Combines ASL's positive/negative asymmetry with ENS inter-class reweighting.
    - ASL handles: too many "not threat" labels per sample (pos/neg imbalance)
    - ENS handles: kidnapping is 100x rarer than verbal_abuse (inter-class imbalance)

    Reference (ENS): Cui et al., "Class-Balanced Loss Based on Effective Number
                     of Samples", CVPR 2019.

    Args:
        gamma_neg: Focusing parameter for negatives.
        gamma_pos: Focusing parameter for positives.
        clip: Probability margin for hard thresholding negatives.
        class_weights: Per-class weight tensor, shape (num_labels,).
                       Computed from ENS formula externally.
        eps: Numerical stability epsilon.
    """

    def __init__(
        self,
        gamma_neg: float = 4.0,
        gamma_pos: float = 0.0,
        clip: float = 0.05,
        class_weights: torch.Tensor = None,
        eps: float = 1e-8,
    ):
        super().__init__()
        self.gamma_neg = gamma_neg
        self.gamma_pos = gamma_pos
        self.clip = clip
        self.eps = eps
        if class_weights is not None:
            self.register_buffer("class_weights", class_weights)
        else:
            self.class_weights = None

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """
        Compute weighted asymmetric loss.

        Args:
            logits: Raw model output, shape (batch_size, num_labels)
            targets: Multi-hot target labels, shape (batch_size, num_labels)

        Returns:
            Scalar loss value.
        """
        xs_pos = torch.sigmoid(logits)
        xs_neg = 1.0 - xs_pos

        # Asymmetric clipping
        if self.clip > 0:
            xs_neg = (xs_neg + self.clip).clamp(max=1.0)

        # Cross-entropy terms
        los_pos = targets * torch.log(xs_pos.clamp(min=self.eps))
        los_neg = (1.0 - targets) * torch.log(xs_neg.clamp(min=self.eps))
        loss = los_pos + los_neg

        # Asymmetric focusing
        if self.gamma_neg > 0 or self.gamma_pos > 0:
            pt0 = xs_pos * targets
            pt1 = xs_neg * (1.0 - targets)
            pt = pt0 + pt1
            one_sided_gamma = self.gamma_pos * targets + self.gamma_neg * (1.0 - targets)
            one_sided_w = torch.pow(1.0 - pt, one_sided_gamma)
            loss *= one_sided_w

        # Apply class weights (ENS-based)
        if self.class_weights is not None:
            loss = loss * self.class_weights.unsqueeze(0)

        return -loss.sum() / logits.size(0)


def compute_class_weights(
    label_counts: np.ndarray,
    num_labels: int,
    beta: float = 0.9999,
) -> torch.Tensor:
    """
    Compute per-class weights using Effective Number of Samples (ENS).

    ENS accounts for data overlap — as you add more samples of a class,
    each new sample contributes less because it likely overlaps with existing data.

    Formula:
        E_n = (1 - beta^n) / (1 - beta)
        weight_c = 1 / E_n
        Normalize so weights sum to num_labels.

    Args:
        label_counts: Array of per-class positive sample counts, shape (num_labels,).
        num_labels: Number of label classes.
        beta: ENS beta parameter. Higher = more aggressive reweighting. Default 0.9999.

    Returns:
        Tensor of per-class weights, shape (num_labels,).
    """
    # Ensure no zero counts (add 1 smoothing)
    counts = np.maximum(label_counts, 1).astype(np.float64)

    # Effective number of samples
    effective_num = (1.0 - np.power(beta, counts)) / (1.0 - beta)

    # Inverse effective number as weights
    weights = 1.0 / effective_num

    # Normalize so weights sum to num_labels
    weights = weights / weights.sum() * num_labels

    return torch.tensor(weights, dtype=torch.float32)
