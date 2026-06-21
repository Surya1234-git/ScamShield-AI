"""
ScamShield AI - Feature Extractor
Extracts hand-crafted features from text for the Random Forest model.
"""

import re
import math
from typing import Dict, List, Tuple
from urllib.parse import urlparse


# ─── Scam keyword lists ───────────────────────────────────────────────────────

URGENCY_KEYWORDS = [
    "urgent", "immediately", "asap", "right now", "act now", "hurry",
    "limited time", "expires", "deadline", "last chance", "final notice",
    "time sensitive", "respond now", "within 24 hours", "don't delay",
    "account will be blocked", "account suspended", "verify now",
]

FINANCIAL_KEYWORDS = [
    "bank account", "credit card", "debit card", "wire transfer", "western union",
    "moneygram", "bitcoin", "crypto", "gift card", "amazon card", "itunes card",
    "google play card", "payment required", "fee", "tax refund", "lottery",
    "prize", "winner", "inheritance", "investment", "profit", "earn money",
    "make money", "income", "revenue", "cash", "dollars", "rupees", "reward",
]

THREAT_KEYWORDS = [
    "blocked", "suspended", "terminated", "closed", "cancelled", "arrested",
    "legal action", "lawsuit", "court", "police", "fbi", "irs", "income tax",
    "penalty", "fine", "warrant", "deportation", "virus detected", "hacked",
    "compromised", "unauthorized access", "security breach",
]

PERSONAL_INFO_KEYWORDS = [
    "otp", "one time password", "pin", "password", "ssn", "social security",
    "aadhaar", "pan card", "passport", "date of birth", "mother's maiden",
    "security question", "cvv", "card number", "bank details", "account number",
    "routing number", "ifsc", "swift code",
]

PROMISE_KEYWORDS = [
    "guaranteed", "100%", "no risk", "risk free", "free money", "free gift",
    "you have won", "congratulations", "selected", "chosen", "lucky",
    "special offer", "exclusive", "limited offer", "discount", "cashback",
]

SUSPICIOUS_DOMAINS = [
    ".xyz", ".tk", ".ml", ".ga", ".cf", ".gq", ".top", ".click",
    ".loan", ".win", ".bid", ".work", ".party",
]


# ─── Feature extraction ───────────────────────────────────────────────────────

def extract_features(text: str) -> Dict[str, float]:
    """
    Extract a rich set of hand-crafted features from raw text.
    Returns a flat dict of float features (suitable for sklearn).
    """
    text_lower = text.lower()
    words = text_lower.split()
    word_count = max(len(words), 1)

    features: Dict[str, float] = {}

    # ── Keyword group counts ──────────────────────────────────────────────────
    features["urgency_count"] = _count_keywords(text_lower, URGENCY_KEYWORDS)
    features["financial_count"] = _count_keywords(text_lower, FINANCIAL_KEYWORDS)
    features["threat_count"] = _count_keywords(text_lower, THREAT_KEYWORDS)
    features["personal_info_count"] = _count_keywords(text_lower, PERSONAL_INFO_KEYWORDS)
    features["promise_count"] = _count_keywords(text_lower, PROMISE_KEYWORDS)

    # Normalised versions
    features["urgency_ratio"] = features["urgency_count"] / word_count
    features["financial_ratio"] = features["financial_count"] / word_count
    features["threat_ratio"] = features["threat_count"] / word_count

    # ── URL features ──────────────────────────────────────────────────────────
    urls = _extract_urls(text)
    features["url_count"] = len(urls)
    features["has_url"] = float(len(urls) > 0)
    features["has_suspicious_tld"] = float(
        any(any(url.lower().endswith(tld) for tld in SUSPICIOUS_DOMAINS) for url in urls)
    )
    features["has_ip_url"] = float(any(_is_ip_url(u) for u in urls))
    features["has_shortened_url"] = float(any(_is_shortened(u) for u in urls))
    features["url_has_numbers"] = float(any(bool(re.search(r'\d{4,}', u)) for u in urls))

    # ── Linguistic features ───────────────────────────────────────────────────
    features["caps_ratio"] = _caps_ratio(text)
    features["exclamation_count"] = float(text.count("!"))
    features["question_count"] = float(text.count("?"))
    features["ellipsis_count"] = float(text.count("..."))

    # Spelling / grammar proxies
    features["digit_ratio"] = sum(c.isdigit() for c in text) / max(len(text), 1)
    features["special_char_ratio"] = _special_char_ratio(text)

    # ── Structural features ───────────────────────────────────────────────────
    features["text_length"] = float(len(text))
    features["word_count"] = float(word_count)
    features["avg_word_length"] = _avg_word_length(words)
    features["sentence_count"] = float(max(len(re.split(r'[.!?]+', text)), 1))
    features["has_phone_number"] = float(bool(re.search(r'\b\d{10,12}\b', text)))
    features["has_email"] = float(bool(re.search(r'\b[\w.+-]+@[\w-]+\.[a-z]{2,}\b', text_lower)))

    # ── Combination / derived ─────────────────────────────────────────────────
    features["total_red_flags"] = (
        features["urgency_count"]
        + features["threat_count"]
        + features["personal_info_count"]
        + features["has_suspicious_tld"]
        + features["has_ip_url"]
    )
    features["scam_keyword_density"] = (
        features["urgency_count"]
        + features["financial_count"]
        + features["threat_count"]
        + features["personal_info_count"]
        + features["promise_count"]
    ) / word_count

    return features


def get_feature_names() -> List[str]:
    """Return ordered list of feature names (matches extract_features output)."""
    dummy = extract_features("dummy text")
    return list(dummy.keys())


def get_red_flags(text: str) -> List[str]:
    """
    Return human-readable list of detected red flags for the explanation card.
    """
    text_lower = text.lower()
    flags: List[str] = []

    if _count_keywords(text_lower, URGENCY_KEYWORDS) > 0:
        flags.append("Urgency language pressuring immediate action")
    if _count_keywords(text_lower, THREAT_KEYWORDS) > 0:
        flags.append("Threat of account suspension or legal action")
    if _count_keywords(text_lower, PERSONAL_INFO_KEYWORDS) > 0:
        flags.append("Request for sensitive personal or financial information")
    if _count_keywords(text_lower, FINANCIAL_KEYWORDS) >= 2:
        flags.append("Multiple financial references (payments, rewards, etc.)")
    if _count_keywords(text_lower, PROMISE_KEYWORDS) > 0:
        flags.append("Unrealistic promises or lottery/prize claims")

    urls = _extract_urls(text)
    if any(any(u.lower().endswith(t) for t in SUSPICIOUS_DOMAINS) for u in urls):
        flags.append("Suspicious URL with unusual domain extension")
    if any(_is_ip_url(u) for u in urls):
        flags.append("URL uses raw IP address instead of domain name")
    if any(_is_shortened(u) for u in urls):
        flags.append("Shortened/masked URL hiding true destination")

    if _caps_ratio(text) > 0.3:
        flags.append("Excessive use of CAPITAL LETTERS")
    if text.count("!") >= 3:
        flags.append("Excessive exclamation marks creating false urgency")
    if re.search(r'\b\d{10,12}\b', text):
        flags.append("Unsolicited phone number in message")

    return flags


# ─── Internal helpers ─────────────────────────────────────────────────────────

def _count_keywords(text_lower: str, keywords: List[str]) -> float:
    return float(sum(1 for kw in keywords if kw in text_lower))


def _extract_urls(text: str) -> List[str]:
    pattern = r'https?://[^\s<>"\']+|www\.[^\s<>"\']+\.[^\s<>"\']+'
    return re.findall(pattern, text, re.IGNORECASE)


def _is_ip_url(url: str) -> bool:
    try:
        host = urlparse(url).netloc or url
        host = host.split(":")[0]
        parts = host.split(".")
        return len(parts) == 4 and all(p.isdigit() and 0 <= int(p) <= 255 for p in parts)
    except Exception:
        return False


def _is_shortened(url: str) -> bool:
    shorteners = {"bit.ly", "tinyurl.com", "goo.gl", "t.co", "ow.ly",
                  "is.gd", "buff.ly", "short.link", "rb.gy", "cutt.ly"}
    try:
        host = urlparse(url).netloc.lower().replace("www.", "")
        return host in shorteners
    except Exception:
        return False


def _caps_ratio(text: str) -> float:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    return sum(1 for c in letters if c.isupper()) / len(letters)


def _special_char_ratio(text: str) -> float:
    specials = sum(1 for c in text if not c.isalnum() and not c.isspace())
    return specials / max(len(text), 1)


def _avg_word_length(words: List[str]) -> float:
    if not words:
        return 0.0
    return sum(len(w) for w in words) / len(words)
