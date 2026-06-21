import logging
import pickle
import os
import numpy as np
from typing import Tuple, Optional
from pathlib import Path
import json

logger = logging.getLogger(__name__)

# Global model instances
_distilbert_model = None
_distilbert_tokenizer = None
_random_forest_model = None
_feature_extractor = None


def load_distilbert():
    """Load DistilBERT model and tokenizer"""
    global _distilbert_model, _distilbert_tokenizer
    
    if _distilbert_model is not None:
        return _distilbert_model, _distilbert_tokenizer
    
    try:
        logger.info("Loading DistilBERT model...")
        from transformers import AutoTokenizer, AutoModelForSequenceClassification
        import torch
        
        model_name = "distilbert-base-uncased-finetuned-sst-2-english"
        
        _distilbert_tokenizer = AutoTokenizer.from_pretrained(model_name)
        _distilbert_model = AutoModelForSequenceClassification.from_pretrained(model_name)
        
        # Move to CPU (or GPU if available)
        device = "cuda" if torch.cuda.is_available() else "cpu"
        _distilbert_model = _distilbert_model.to(device)
        _distilbert_model.eval()
        
        logger.info(f"✅ DistilBERT loaded successfully on {device}")
        return _distilbert_model, _distilbert_tokenizer
    
    except Exception as e:
        logger.error(f"❌ Failed to load DistilBERT: {str(e)}")
        raise


def load_random_forest() -> Optional:
    """Load pre-trained Random Forest model or create a simple one"""
    global _random_forest_model
    
    if _random_forest_model is not None:
        return _random_forest_model
    
    try:
        # Try to load from file
        model_path = Path("models/random_forest_model.pkl")
        if model_path.exists():
            logger.info("Loading Random Forest from file...")
            with open(model_path, 'rb') as f:
                _random_forest_model = pickle.load(f)
            logger.info("✅ Random Forest loaded from file")
            return _random_forest_model
    except Exception as e:
        logger.warning(f"⚠️ Could not load RF from file: {str(e)}")
    
    try:
        # Create a default RF model with reasonable weights
        logger.info("Creating default Random Forest model...")
        from sklearn.ensemble import RandomForestClassifier
        
        _random_forest_model = create_default_random_forest()
        logger.info("✅ Default Random Forest created")
        return _random_forest_model
    
    except Exception as e:
        logger.error(f"❌ Failed to create Random Forest: {str(e)}")
        return None


def create_default_random_forest():
    """Create a simple Random Forest with reasonable weights"""
    from sklearn.ensemble import RandomForestClassifier
    import numpy as np
    
    # Create a simple RF model
    rf = RandomForestClassifier(
        n_estimators=100,
        max_depth=10,
        random_state=42,
        n_jobs=-1
    )
    
    # Create synthetic training data based on known scam patterns
    X_train, y_train = _create_synthetic_training_data()
    
    # Train on synthetic data
    rf.fit(X_train, y_train)
    
    return rf


def _create_synthetic_training_data():
    """Create synthetic training data for Random Forest"""
    from feature_extractor import FeatureExtractor
    import numpy as np
    
    feature_extractor = FeatureExtractor()
    
    # High-risk texts (scams/phishing)
    high_risk_texts = [
        "Your account will be blocked immediately unless you verify at https://fake-bank.com",
        "Congratulations! You've won a prize. Click here to claim your reward now!",
        "Urgent: Unauthorized activity detected. Confirm your password immediately",
        "Your payment was declined. Update your credit card information urgently",
        "IRS Alert: You owe taxes. Click here to pay immediately or face legal action",
    ]
    
    # Low-risk texts (legitimate)
    low_risk_texts = [
        "Welcome to our service. We're happy to have you.",
        "Thank you for your purchase. Your order has been confirmed.",
        "Please let us know if you have any questions about our products.",
        "We're offering a new feature update that you might enjoy.",
        "Your subscription will renew next month on the same date.",
    ]
    
    X = []
    y = []
    
    # Extract features from high-risk texts
    for text in high_risk_texts:
        features = feature_extractor.extract_features(text)
        feature_array = np.array([features[name] for name in feature_extractor.feature_names])
        X.append(feature_array)
        y.append(1)  # High risk
    
    # Extract features from low-risk texts
    for text in low_risk_texts:
        features = feature_extractor.extract_features(text)
        feature_array = np.array([features[name] for name in feature_extractor.feature_names])
        X.append(feature_array)
        y.append(0)  # Low risk
    
    return np.array(X), np.array(y)


def get_distilbert_prediction(text: str) -> Tuple[float, str]:
    """
    Get DistilBERT prediction for text.
    Returns: (confidence, label)
    """
    try:
        model, tokenizer = load_distilbert()
        import torch
        
        # Tokenize
        inputs = tokenizer(text, return_tensors="pt", truncation=True, max_length=512)
        
        # Predict
        with torch.no_grad():
            outputs = model(**inputs)
        
        # Get probabilities
        logits = outputs.logits
        probs = torch.softmax(logits, dim=1)
        
        # Get prediction
        predicted_class = torch.argmax(probs[0]).item()
        confidence = probs[0][predicted_class].item()
        
        # Map to label
        # 0 = negative (could be scam), 1 = positive (likely legitimate)
        label = "negative" if predicted_class == 0 else "positive"
        
        # For scam detection, we want to convert:
        # negative (0) = higher scam likelihood
        # positive (1) = lower scam likelihood
        scam_score = (1 - confidence) if predicted_class == 1 else confidence
        
        return scam_score, label
    
    except Exception as e:
        logger.error(f"Error in DistilBERT prediction: {str(e)}")
        return 0.5, "unknown"


def get_random_forest_prediction(text: str) -> Tuple[float, np.ndarray]:
    """
    Get Random Forest prediction for text.
    Returns: (risk_score, probabilities)
    """
    try:
        from feature_extractor import FeatureExtractor
        
        rf_model = load_random_forest()
        if rf_model is None:
            logger.warning("Random Forest model unavailable, returning neutral score")
            return 0.5, np.array([0.5, 0.5])
        
        feature_extractor = FeatureExtractor()
        X = feature_extractor.extract_features_array(text)
        
        # Get probability predictions
        probabilities = rf_model.predict_proba(X)[0]
        
        # Risk score is probability of class 1 (high risk)
        risk_score = probabilities[1]
        
        return risk_score, probabilities
    
    except Exception as e:
        logger.error(f"Error in Random Forest prediction: {str(e)}")
        return 0.5, np.array([0.5, 0.5])


def get_ensemble_prediction(text: str) -> Tuple[float, dict]:
    """
    Get ensemble prediction combining DistilBERT and Random Forest.
    Uses weighted average: 40% DistilBERT, 60% Random Forest
    
    Returns: (final_risk_score, prediction_details)
    """
    try:
        # Get DistilBERT prediction
        distilbert_score, distilbert_label = get_distilbert_prediction(text)
        
        # Get Random Forest prediction
        rf_score, rf_probs = get_random_forest_prediction(text)
        
        # Weighted ensemble (RF more reliable for scam detection)
        final_score = (distilbert_score * 0.4) + (rf_score * 0.6)
        
        # Get feature importance
        from feature_extractor import FeatureExtractor
        feature_extractor = FeatureExtractor()
        features = feature_extractor.extract_features(text)
        
        # Get feature explanations
        high_risk_features = feature_extractor.explain_high_risk_features(text, features)
        
        return final_score, {
            'distilbert_score': float(distilbert_score),
            'distilbert_label': distilbert_label,
            'random_forest_score': float(rf_score),
            'ensemble_score': float(final_score),
            'distilbert_weight': 0.4,
            'random_forest_weight': 0.6,
            'top_risk_features': [
                {
                    'name': name,
                    'explanation': explanation,
                    'score': float(score)
                }
                for name, explanation, score in high_risk_features
            ]
        }
    
    except Exception as e:
        logger.error(f"Error in ensemble prediction: {str(e)}")
        return 0.5, {
            'error': str(e),
            'ensemble_score': 0.5
        }


def save_random_forest_model(model):
    """Save Random Forest model to file"""
    try:
        os.makedirs("models", exist_ok=True)
        model_path = Path("models/random_forest_model.pkl")
        with open(model_path, 'wb') as f:
            pickle.dump(model, f)
        logger.info(f"✅ Random Forest model saved to {model_path}")
    except Exception as e:
        logger.error(f"❌ Failed to save model: {str(e)}")


def save_model_info(info: dict):
    """Save model info/metadata"""
    try:
        os.makedirs("models", exist_ok=True)
        info_path = Path("models/model_info.json")
        with open(info_path, 'w') as f:
            json.dump(info, f, indent=2)
        logger.info(f"✅ Model info saved to {info_path}")
    except Exception as e:
        logger.error(f"❌ Failed to save model info: {str(e)}")


def unload_models():
    """Unload all models (for cleanup)"""
    global _distilbert_model, _distilbert_tokenizer, _random_forest_model
    
    _distilbert_model = None
    _distilbert_tokenizer = None
    _random_forest_model = None
    
    logger.info("✅ All models unloaded")


def get_model_info() -> dict:
    """Get information about loaded models"""
    return {
        'distilbert': {
            'name': 'distilbert-base-uncased-finetuned-sst-2-english',
            'loaded': _distilbert_model is not None,
            'description': 'Distilled BERT for sentiment classification'
        },
        'random_forest': {
            'name': 'Random Forest Classifier',
            'loaded': _random_forest_model is not None,
            'n_estimators': 100 if _random_forest_model else None,
            'description': 'Feature-based scam detection'
        },
        'ensemble': {
            'description': 'Weighted ensemble (40% DistilBERT, 60% RF)',
            'approach': 'Combines neural and tree-based models'
        }
    }
