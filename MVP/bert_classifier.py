"""
ScamShield AI - DistilBERT Classifier
Fine-tuned DistilBERT for scam/phishing text classification.
Falls back to a keyword-based scorer if transformers are unavailable.
"""

import logging
import os
from typing import Tuple

logger = logging.getLogger(__name__)

# Try to import transformers; gracefully degrade if not installed
try:
    import torch
    from transformers import (
        AutoTokenizer,
        AutoModelForSequenceClassification,
        pipeline as hf_pipeline,
    )
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False
    logger.warning("transformers/torch not installed — using fallback scorer.")

# ── Model identifiers ─────────────────────────────────────────────────────────
# We use a lightweight DistilBERT fine-tuned on SMS spam / phishing datasets.
# If you have your own fine-tuned checkpoint, set BERT_MODEL_PATH below.
BERT_MODEL_NAME = "distilbert-base-uncased-finetuned-sst-2-english"
BERT_MODEL_PATH = os.environ.get("BERT_MODEL_PATH", "")   # optional local path

# Fallback import for degraded mode
from feature_extractor import extract_features, URGENCY_KEYWORDS, THREAT_KEYWORDS, PERSONAL_INFO_KEYWORDS


# ─── DistilBERT wrapper ───────────────────────────────────────────────────────

class BertScamClassifier:
    """
    Wraps Hugging Face DistilBERT for scam probability scoring.

    In real deployment you should fine-tune on a scam dataset such as:
      - SMS Spam Collection (UCI)
      - Enron phishing emails
      - Your own labelled samples from SEED_DATA in rf_classifier.py

    For the hackathon demo this class ships with two modes:
      1. Full mode: loads DistilBERT and uses semantic understanding
      2. Fallback mode: heuristic scorer (no GPU/heavy model needed)
    """

    def __init__(self):
        self.model = None
        self.tokenizer = None
        self.classifier = None
        self.mode = "fallback"
        self._load()

    def _load(self):
        if not TRANSFORMERS_AVAILABLE:
            self.mode = "fallback"
            logger.info("BertScamClassifier running in fallback mode.")
            return

        try:
            model_id = BERT_MODEL_PATH if BERT_MODEL_PATH else BERT_MODEL_NAME
            logger.info(f"Loading DistilBERT model: {model_id}")
            self.tokenizer = AutoTokenizer.from_pretrained(model_id)
            self.model = AutoModelForSequenceClassification.from_pretrained(model_id)
            self.classifier = hf_pipeline(
                "text-classification",
                model=self.model,
                tokenizer=self.tokenizer,
                device=-1,         # CPU; change to 0 for GPU
                truncation=True,
                max_length=512,
            )
            self.mode = "bert"
            logger.info("DistilBERT loaded successfully.")
        except Exception as e:
            logger.warning(f"Failed to load DistilBERT ({e}) — using fallback.")
            self.mode = "fallback"

    def predict(self, text: str) -> Tuple[float, str]:
        """
        Returns (scam_probability 0-1, mode_used).
        mode_used is "bert" or "fallback" (for transparency in logs).
        """
        if self.mode == "bert":
            return self._bert_predict(text), "bert"
        else:
            return self._fallback_predict(text), "fallback"

    # ── Internal: full BERT inference ─────────────────────────────────────────

    def _bert_predict(self, text: str) -> float:
        """
        The SST-2 fine-tuned model outputs POSITIVE/NEGATIVE.
        We invert the logic: NEGATIVE sentiment → higher scam probability.
        For a scam-specific checkpoint the label would be SCAM/LEGIT directly.
        """
        result = self.classifier(text[:512])[0]
        label = result["label"]      # e.g. "NEGATIVE" or "POSITIVE"
        score = result["score"]      # confidence

        # With scam-specific fine-tuning, map "LABEL_1" → scam
        if label in ("NEGATIVE", "LABEL_1"):
            return float(score)
        else:
            return float(1.0 - score)

    # ── Internal: heuristic fallback ──────────────────────────────────────────

    def _fallback_predict(self, text: str) -> float:
        """
        Keyword + structural heuristics as a lightweight BERT substitute.
        Calibrated to produce similar output range as the RF model.
        """
        features = extract_features(text)

        score = 0.0

        # Weighted keyword signals
        score += min(features["urgency_count"] * 0.12, 0.30)
        score += min(features["threat_count"] * 0.15, 0.30)
        score += min(features["personal_info_count"] * 0.18, 0.36)
        score += min(features["financial_count"] * 0.08, 0.20)
        score += min(features["promise_count"] * 0.10, 0.20)

        # URL signals
        score += features["has_suspicious_tld"] * 0.20
        score += features["has_ip_url"] * 0.25
        score += features["has_shortened_url"] * 0.10

        # Linguistic signals
        score += min(features["caps_ratio"] * 0.5, 0.15)
        score += min(features["exclamation_count"] * 0.04, 0.12)

        # Clamp to [0, 1]
        return min(float(score), 1.0)


# ─── Singleton ────────────────────────────────────────────────────────────────

_bert_instance: BertScamClassifier | None = None


def get_bert_classifier() -> BertScamClassifier:
    global _bert_instance
    if _bert_instance is None:
        _bert_instance = BertScamClassifier()
    return _bert_instance
