"""
ScamShield AI - Random Forest Classifier
Trains and runs the Random Forest component of the ensemble.
Includes a built-in seed dataset so the model works out-of-the-box.
"""

import os
import pickle
import logging
from typing import Tuple, List, Dict

import numpy as np
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
from sklearn.pipeline import Pipeline

from feature_extractor import extract_features, get_feature_names

logger = logging.getLogger(__name__)

MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "rf_model.pkl")


# ─── Seed training data ───────────────────────────────────────────────────────
# (label: 1 = scam, 0 = legitimate)

SEED_DATA: List[Tuple[str, int]] = [
    # ── HIGH-RISK scam messages ──
    ("Your bank account has been suspended! Verify immediately at http://192.168.1.1/secure to avoid permanent closure.", 1),
    ("URGENT: You have won Rs 50,00,000 in our lottery! Send your OTP and bank details to claim your prize now!", 1),
    ("Dear customer, your SBI account will be blocked. Click http://sbi-verify.xyz to update KYC within 24 hours!", 1),
    ("IRS final notice: You owe $3,200 in unpaid taxes. Failure to pay will result in arrest. Call 1-800-555-0199 NOW.", 1),
    ("Congratulations! You've been selected for a $500 Amazon gift card. Verify your identity at amazn-rewards.tk", 1),
    ("ALERT: Unauthorized login detected on your PayPal account. Suspend immediately: bit.ly/pp-secure12", 1),
    ("Your electricity connection will be disconnected in 2 hours due to unpaid bills. Pay now: bit.ly/ebill-pay", 1),
    ("Hello, I am a Nigerian prince with $15 million. Help me transfer funds and receive 30% commission.", 1),
    ("FREE COVID-19 test kit! Claim yours now. Pay only $4.95 shipping. Enter card details at covid-free-test.com", 1),
    ("Your computer has a virus! Call Microsoft Support at 1-800-555-0123 immediately to avoid data loss.", 1),
    ("Earn $500/day working from home! No experience needed. Send Rs 2000 registration fee to start.", 1),
    ("FINAL WARNING: Your social security number has been suspended due to suspicious activity. Press 1 now.", 1),
    ("Whatsapp Gold invitation! Upgrade to the new version and get exclusive features. Click: whatsapp-gold.xyz", 1),
    ("Your Aadhaar card is linked to illegal activities. Contact cybercrime department: 9876543210", 1),
    ("KBC lottery winner! You have won 25 lakh. Share your bank account number and OTP to receive funds.", 1),
    ("URGENT: Your UPI account shows suspicious transaction of Rs 9,999. Call 8800XXXXXX to reverse it NOW.", 1),
    ("Dear user, your Amazon account is on hold. Verify at http://amaz0n-secure.top within 1 hour.", 1),
    ("Investment opportunity! Guaranteed 300% returns in 30 days. No risk! Send Bitcoin to wallet: 1A2B3C...", 1),
    ("Your HDFC credit card EMI payment failed. Account will be closed. Update at hdfc-emi-update.click", 1),
    ("You have a pending courier package. Pay Rs 25 customs fee at: fedex-india-delivery.ml to release it.", 1),
    ("INCOME TAX DEPARTMENT: Refund of Rs 18,500 pending. Provide bank details at incometax-refund.ga", 1),
    ("Flash sale! iPhone 15 at Rs 999 only! Limited stock. Order now: apple-flash-sale.cf", 1),
    ("Your Netflix subscription has expired. Update payment: netflix-renew.xyz or lose access in 24 hours.", 1),
    ("Congratulations! Your mobile number won Rs 10 lakh in Jio Dhan Dhana Dhan offer. OTP sent to verify.", 1),
    ("POLICE CYBER CELL: Your IP address used in cybercrime. Settle case by paying Rs 5000. Call: 9800000000", 1),

    # ── LEGITIMATE messages ──
    ("Hi Sarah, are we still on for coffee at 3pm tomorrow? Let me know!", 0),
    ("Your order #12345 has been shipped and will arrive by Friday. Track at amazon.com/orders", 0),
    ("Reminder: Your dental appointment is scheduled for Monday, June 20th at 10 AM.", 0),
    ("Meeting notes from today's standup: reviewed sprint backlog, assigned tasks, next sync Thursday.", 0),
    ("Thank you for your payment of $45.99. Your subscription has been renewed. Receipt: #INV-2024-789", 0),
    ("Your OTP for login is 482910. Valid for 10 minutes. Do not share this with anyone.", 0),
    ("Python tip: Use list comprehensions instead of map() for better readability in most cases.", 0),
    ("The quarterly sales report is ready. Revenue up 12% YoY. Check the attached PDF for details.", 0),
    ("Reminder: School holiday on Monday. Classes resume Tuesday. Have a great weekend!", 0),
    ("Your blood test results are ready. Please visit the lab to collect them or log in to the patient portal.", 0),
    ("Hi team, the office will be closed on Friday for maintenance. WFH approved for that day.", 0),
    ("Your package was delivered at 2:34 PM and left at your front door. Enjoy your order!", 0),
    ("New blog post: 10 tips for better Python code — clean, readable, and efficient.", 0),
    ("Cricket update: India scored 287/4 in 50 overs. Pakistan chasing now.", 0),
    ("Your electricity bill for May is Rs 1,240. Last date to pay: June 15. Pay at bescom.in", 0),
    ("Thanks for registering! Here's your conference schedule and session links for tomorrow.", 0),
    ("Gentle reminder: your passport expires in 6 months. Renew at passportindia.gov.in", 0),
    ("Zoom meeting link for tomorrow's interview: zoom.us/j/92834752 at 11 AM IST.", 0),
    ("Your GitHub Actions workflow completed successfully. All 42 tests passed. ✅", 0),
    ("Happy birthday! Wishing you a wonderful day filled with joy and celebration 🎂", 0),
    ("The library book you reserved is now available for pickup. Holds expire in 7 days.", 0),
    ("Team lunch tomorrow at 1 PM. We're going to Spice Garden — please confirm attendance.", 0),
    ("Your Swiggy order is out for delivery. Estimated arrival: 25 minutes.", 0),
    ("IRCTC booking confirmed! PNR: 4526789321. Journey: BLR to MAS, 22 June. Happy travels!", 0),
    ("Webinar: Introduction to Machine Learning — Thursday 6 PM. Register at ml-webinar.eventbrite.com", 0),
]


# ─── Model class ──────────────────────────────────────────────────────────────

class ScamRandomForest:
    """
    Wraps a scikit-learn Pipeline (StandardScaler + RandomForestClassifier).
    Provides train / predict / load / save helpers.
    """

    def __init__(self):
        self.pipeline: Pipeline | None = None
        self.feature_names = get_feature_names()
        self.is_trained = False

    # ── Public API ─────────────────────────────────────────────────────────────

    def train(self, extra_data: List[Tuple[str, int]] | None = None) -> Dict:
        """
        Train the model using the seed dataset + any extra samples.
        Returns a metrics dict.
        """
        data = SEED_DATA.copy()
        if extra_data:
            data.extend(extra_data)

        texts, labels = zip(*data)
        X = np.array([list(extract_features(t).values()) for t in texts])
        y = np.array(labels)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        self.pipeline = Pipeline([
            ("scaler", StandardScaler()),
            ("clf", RandomForestClassifier(
                n_estimators=200,
                max_depth=10,
                min_samples_split=2,
                min_samples_leaf=1,
                class_weight="balanced",
                random_state=42,
                n_jobs=-1,
            )),
        ])
        self.pipeline.fit(X_train, y_train)
        self.is_trained = True

        y_pred = self.pipeline.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        report = classification_report(y_test, y_pred, output_dict=True)

        logger.info(f"RF model trained. Accuracy: {accuracy:.3f}")
        self._save()

        return {
            "accuracy": round(accuracy, 4),
            "precision": round(report.get("1", {}).get("precision", 0), 4),
            "recall": round(report.get("1", {}).get("recall", 0), 4),
            "f1_score": round(report.get("1", {}).get("f1-score", 0), 4),
            "samples": len(data),
        }

    def predict(self, text: str) -> Tuple[float, float]:
        """
        Predict scam probability for a single text.
        Returns (scam_probability, legitimate_probability).
        """
        if not self.is_trained:
            self.load()

        X = np.array([list(extract_features(text).values())])
        proba = self.pipeline.predict_proba(X)[0]
        # proba[0] = P(legitimate), proba[1] = P(scam)
        return float(proba[1]), float(proba[0])

    def get_feature_importance(self) -> Dict[str, float]:
        """Return top feature importances as a dict."""
        if not self.is_trained:
            return {}
        importances = self.pipeline.named_steps["clf"].feature_importances_
        return dict(sorted(
            zip(self.feature_names, importances),
            key=lambda x: x[1],
            reverse=True
        ))

    # ── Persistence ────────────────────────────────────────────────────────────

    def _save(self):
        os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
        with open(MODEL_PATH, "wb") as f:
            pickle.dump(self.pipeline, f)
        logger.info(f"RF model saved to {MODEL_PATH}")

    def load(self) -> bool:
        """Load a pre-trained model from disk. Auto-trains if not found."""
        if os.path.exists(MODEL_PATH):
            with open(MODEL_PATH, "rb") as f:
                self.pipeline = pickle.load(f)
            self.is_trained = True
            logger.info("RF model loaded from disk.")
            return True
        else:
            logger.warning("No saved RF model found — training from seed data.")
            self.train()
            return False


# ─── Singleton ────────────────────────────────────────────────────────────────

_rf_instance: ScamRandomForest | None = None


def get_rf_model() -> ScamRandomForest:
    global _rf_instance
    if _rf_instance is None:
        _rf_instance = ScamRandomForest()
        _rf_instance.load()
    return _rf_instance
