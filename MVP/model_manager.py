"""
ScamShield AI - Ensemble Model Manager
Combines DistilBERT + Random Forest into a final risk score,
and generates explanations (with optional Gemini, falling back to templates).
"""

import os
import time
import logging
from typing import Dict, List

from feature_extractor import extract_features, get_red_flags
from rf_classifier import get_rf_model
from bert_classifier import get_bert_classifier

logger = logging.getLogger(__name__)

# ── Ensemble weights (matches the architecture doc: RF 60% / BERT 40%) ───────
RF_WEIGHT = 0.6
BERT_WEIGHT = 0.4

# ── Risk thresholds ───────────────────────────────────────────────────────────
HIGH_RISK_THRESHOLD = 70
MEDIUM_RISK_THRESHOLD = 30

# ── Gemini (optional) ─────────────────────────────────────────────────────────
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
try:
    import google.generativeai as genai
    if GEMINI_API_KEY:
        genai.configure(api_key=GEMINI_API_KEY)
        GEMINI_AVAILABLE = True
    else:
        GEMINI_AVAILABLE = False
except ImportError:
    GEMINI_AVAILABLE = False


class ModelManager:
    """
    Orchestrates the full text-analysis pipeline:
      1. Extract hand-crafted features
      2. Run Random Forest -> P(scam)
      3. Run DistilBERT (or fallback) -> P(scam)
      4. Combine with weighted ensemble
      5. Detect red flags
      6. Generate explanation (Gemini or template)
    """

    def __init__(self):
        self.rf_model = get_rf_model()
        self.bert_model = get_bert_classifier()
        logger.info("ModelManager initialized (RF + BERT ensemble ready).")

    def analyze_text(self, text: str) -> Dict:
        """
        Main entry point. Returns the full analysis result dict
        matching the API schema used by /analyze/text.
        """
        start = time.time()

        if not text or not text.strip():
            raise ValueError("Input text is empty.")

        # ── 1. Run both models ────────────────────────────────────────────────
        rf_scam_prob, rf_legit_prob = self.rf_model.predict(text)
        bert_scam_prob, bert_mode = self.bert_model.predict(text)

        # ── 2. Weighted ensemble ──────────────────────────────────────────────
        ensemble_prob = (rf_scam_prob * RF_WEIGHT) + (bert_scam_prob * BERT_WEIGHT)
        risk_score = round(ensemble_prob * 100, 1)
        risk_score = max(0.0, min(100.0, risk_score))

        # ── 3. Risk level ─────────────────────────────────────────────────────
        risk_level = self._get_risk_level(risk_score)

        # ── 4. Red flags & recommendations ────────────────────────────────────
        red_flags = get_red_flags(text)
        recommendations = self._get_recommendations(risk_level, red_flags)

        # ── 5. Explanation ────────────────────────────────────────────────────
        explanation = self._generate_explanation(text, risk_level, red_flags, risk_score)

        elapsed_ms = round((time.time() - start) * 1000, 1)

        return {
            "risk_score": risk_score,
            "risk_level": risk_level,
            "red_flags": red_flags,
            "recommendations": recommendations,
            "explanation": explanation,
            "confidence_score": round(max(rf_scam_prob, bert_scam_prob, 1 - ensemble_prob), 3),
            "model_breakdown": {
                "random_forest_score": round(rf_scam_prob * 100, 1),
                "distilbert_score": round(bert_scam_prob * 100, 1),
                "bert_mode": bert_mode,
                "ensemble_weights": {"random_forest": RF_WEIGHT, "distilbert": BERT_WEIGHT},
            },
            "response_time_ms": elapsed_ms,
        }

    # ── Internal helpers ────────────────────────────────────────────────────────

    def _get_risk_level(self, score: float) -> str:
        if score >= HIGH_RISK_THRESHOLD:
            return "HIGH"
        elif score >= MEDIUM_RISK_THRESHOLD:
            return "MEDIUM"
        return "LOW"

    def _get_recommendations(self, risk_level: str, red_flags: List[str]) -> List[str]:
        if risk_level == "HIGH":
            recs = [
                "Do NOT click any links or download attachments in this message",
                "Do NOT share OTP, passwords, or card details with anyone",
                "Verify the sender by contacting the organization through official channels",
                "Report this message as spam/phishing and block the sender",
            ]
        elif risk_level == "MEDIUM":
            recs = [
                "Verify the sender's identity before responding or clicking links",
                "Avoid sharing personal or financial information until confirmed legitimate",
                "Check the official website/app directly instead of using links in the message",
            ]
        else:
            recs = [
                "This message appears low-risk, but always stay cautious online",
                "Never share OTPs or passwords even with seemingly trusted contacts",
            ]

        if any("personal" in f.lower() or "financial" in f.lower() for f in red_flags):
            recs.insert(0, "Banks and government agencies never ask for OTP/PIN via SMS or call")

        return recs

    def _generate_explanation(self, text: str, risk_level: str,
                               red_flags: List[str], risk_score: float) -> str:
        if GEMINI_AVAILABLE:
            try:
                return self._gemini_explanation(text, risk_level, red_flags, risk_score)
            except Exception as e:
                logger.warning(f"Gemini explanation failed ({e}), using template.")

        return self._template_explanation(risk_level, red_flags, risk_score)

    def _gemini_explanation(self, text: str, risk_level: str,
                             red_flags: List[str], risk_score: float) -> str:
        model = genai.GenerativeModel("gemini-1.5-flash")
        prompt = f"""You are a cybersecurity assistant explaining scam detection results to a non-technical user.

Message analyzed: "{text[:500]}"
Risk Score: {risk_score}/100
Risk Level: {risk_level}
Detected red flags: {", ".join(red_flags) if red_flags else "None"}

Write a clear, friendly 2-3 sentence explanation of WHY this message received this risk level.
Be specific about what makes it suspicious or safe. Avoid jargon. Do not repeat the raw red flag list verbatim."""

        response = model.generate_content(prompt)
        return response.text.strip()

    def _template_explanation(self, risk_level: str, red_flags: List[str], risk_score: float) -> str:
        if risk_level == "HIGH":
            base = f"This message scores {risk_score}/100, indicating a very high likelihood of being a scam."
        elif risk_level == "MEDIUM":
            base = f"This message scores {risk_score}/100. Some suspicious elements were found, so caution is advised."
        else:
            base = f"This message scores {risk_score}/100 and appears largely safe, with few or no scam indicators."

        if red_flags:
            flag_summary = "; ".join(red_flags[:3])
            base += f" Key concerns include: {flag_summary}."
        else:
            base += " No major red flags were detected in the text."

        return base

    def get_diagnostics(self) -> Dict:
        """Useful for a /health or /stats endpoint."""
        return {
            "rf_model_trained": self.rf_model.is_trained,
            "bert_mode": self.bert_model.mode,
            "gemini_available": GEMINI_AVAILABLE,
            "ensemble_weights": {"random_forest": RF_WEIGHT, "distilbert": BERT_WEIGHT},
        }


# ─── Singleton accessor ────────────────────────────────────────────────────────

_manager_instance: ModelManager | None = None


def get_model_manager() -> ModelManager:
    global _manager_instance
    if _manager_instance is None:
        _manager_instance = ModelManager()
    return _manager_instance
