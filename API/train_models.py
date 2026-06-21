#!/usr/bin/env python3
"""
Train and save Random Forest model for text scam detection.

Usage:
    python train_models.py --mode default   # Use synthetic data
    python train_models.py --mode custom    # Use custom CSV data
    python train_models.py --mode evaluate  # Evaluate on test set
"""

import logging
import argparse
import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report
)
import pickle
import json

from feature_extractor import FeatureExtractor
from model_manager import save_random_forest_model, save_model_info

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def create_synthetic_data(num_samples: int = 100) -> tuple:
    """Create synthetic training data"""
    logger.info(f"Creating {num_samples} synthetic training samples...")
    
    feature_extractor = FeatureExtractor()
    
    # High-risk texts (scams/phishing)
    high_risk_templates = [
        "Your account will be {} unless you verify at {}",
        "Congratulations! You've won a {}. Click here to claim {}!",
        "{} Unauthorized activity detected. Confirm your {} immediately",
        "Your payment was declined. Update your {} urgently",
        "{}: You owe {}. Click here to pay immediately or face {}",
        "Verify your {} now or your account will be {}",
        "Suspicious login detected. {} your password immediately",
        "Limited time offer! Claim your {} now or lose it forever",
    ]
    
    high_risk_words = [
        ("blocked", "https://fake-bank.com"),
        ("prize", "your reward"),
        ("Account", "password"),
        ("credit card", ""),
        ("IRS Alert", "taxes", "legal action"),
        ("account", "locked"),
        ("Update", ""),
        ("reward", ""),
    ]
    
    # Low-risk texts (legitimate)
    low_risk_templates = [
        "Welcome to our service. Thank you for your business.",
        "Your order has been confirmed. Track it in your account.",
        "We have a new feature that might interest you.",
        "Your subscription will renew on {}.",
        "Thank you for your feedback. We appreciate your input.",
        "New product available. Check it out when you have time.",
        "Your account settings have been updated.",
        "We're here to help. Contact us with any questions.",
    ]
    
    X = []
    y = []
    
    # Generate high-risk samples
    for i in range(num_samples // 2):
        template = high_risk_templates[i % len(high_risk_templates)]
        words = high_risk_words[i % len(high_risk_words)]
        text = template.format(*words[:template.count('{}')])
        
        features = feature_extractor.extract_features(text)
        feature_array = np.array([features[name] for name in feature_extractor.feature_names])
        X.append(feature_array)
        y.append(1)  # High risk
    
    # Generate low-risk samples
    for i in range(num_samples // 2):
        template = low_risk_templates[i % len(low_risk_templates)]
        text = template.format("2024-12-31")
        
        features = feature_extractor.extract_features(text)
        feature_array = np.array([features[name] for name in feature_extractor.feature_names])
        X.append(feature_array)
        y.append(0)  # Low risk
    
    logger.info(f"Created {len(X)} samples: {sum(y)} high-risk, {len(X) - sum(y)} low-risk")
    
    return np.array(X), np.array(y)


def load_custom_data(csv_path: str) -> tuple:
    """
    Load custom training data from CSV.
    
    Expected CSV format:
    text,label
    "Your message here",1
    "Legitimate message",0
    """
    logger.info(f"Loading data from {csv_path}...")
    
    df = pd.read_csv(csv_path)
    feature_extractor = FeatureExtractor()
    
    if 'text' not in df.columns or 'label' not in df.columns:
        raise ValueError("CSV must have 'text' and 'label' columns")
    
    X = []
    y = []
    
    for idx, row in df.iterrows():
        try:
            text = str(row['text'])
            label = int(row['label'])
            
            features = feature_extractor.extract_features(text)
            feature_array = np.array([features[name] for name in feature_extractor.feature_names])
            X.append(feature_array)
            y.append(label)
            
            if (idx + 1) % 100 == 0:
                logger.info(f"Processed {idx + 1} samples...")
        
        except Exception as e:
            logger.warning(f"Skipping row {idx}: {str(e)}")
            continue
    
    logger.info(f"Loaded {len(X)} samples")
    return np.array(X), np.array(y)


def train_random_forest(
    X_train: np.ndarray,
    y_train: np.ndarray,
    n_estimators: int = 100,
    max_depth: int = 10,
    **kwargs
) -> RandomForestClassifier:
    """Train Random Forest model"""
    
    logger.info(f"Training Random Forest with {n_estimators} estimators, max_depth={max_depth}...")
    
    rf = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=max_depth,
        random_state=42,
        n_jobs=-1,
        verbose=1,
        **kwargs
    )
    
    rf.fit(X_train, y_train)
    
    logger.info("✅ Training complete")
    
    return rf


def evaluate_model(model: RandomForestClassifier, X_test: np.ndarray, y_test: np.ndarray):
    """Evaluate model performance"""
    
    logger.info("Evaluating model...")
    
    # Make predictions
    y_pred = model.predict(X_test)
    y_pred_proba = model.predict_proba(X_test)[:, 1]
    
    # Calculate metrics
    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, zero_division=0)
    recall = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    roc_auc = roc_auc_score(y_test, y_pred_proba)
    
    # Print results
    logger.info("\n" + "="*50)
    logger.info("MODEL EVALUATION RESULTS")
    logger.info("="*50)
    logger.info(f"Accuracy:  {accuracy:.4f}")
    logger.info(f"Precision: {precision:.4f}")
    logger.info(f"Recall:    {recall:.4f}")
    logger.info(f"F1 Score:  {f1:.4f}")
    logger.info(f"ROC AUC:   {roc_auc:.4f}")
    logger.info("="*50)
    
    # Confusion matrix
    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()
    logger.info(f"\nConfusion Matrix:")
    logger.info(f"  True Negatives:  {tn}")
    logger.info(f"  False Positives: {fp}")
    logger.info(f"  False Negatives: {fn}")
    logger.info(f"  True Positives:  {tp}")
    
    # Classification report
    logger.info("\nDetailed Classification Report:")
    logger.info(classification_report(y_test, y_pred, target_names=['Low Risk', 'High Risk']))
    
    # Feature importance
    feature_extractor = FeatureExtractor()
    importances = model.feature_importances_
    feature_names = feature_extractor.feature_names
    
    # Get top 10 features
    top_indices = np.argsort(importances)[-10:][::-1]
    
    logger.info("\nTop 10 Most Important Features:")
    for idx, feat_idx in enumerate(top_indices, 1):
        logger.info(f"{idx:2d}. {feature_names[feat_idx]:35s} {importances[feat_idx]:.4f}")
    
    return {
        'accuracy': float(accuracy),
        'precision': float(precision),
        'recall': float(recall),
        'f1_score': float(f1),
        'roc_auc': float(roc_auc),
        'confusion_matrix': {
            'tn': int(tn), 'fp': int(fp),
            'fn': int(fn), 'tp': int(tp)
        },
        'top_features': [
            {'name': feature_names[i], 'importance': float(importances[i])}
            for i in top_indices
        ]
    }


def main():
    parser = argparse.ArgumentParser(
        description='Train Random Forest model for scam detection'
    )
    parser.add_argument(
        '--mode',
        choices=['default', 'custom', 'evaluate'],
        default='default',
        help='Training mode'
    )
    parser.add_argument(
        '--data-path',
        type=str,
        help='Path to CSV file with custom training data'
    )
    parser.add_argument(
        '--num-samples',
        type=int,
        default=100,
        help='Number of synthetic samples to generate (default: 100)'
    )
    parser.add_argument(
        '--test-size',
        type=float,
        default=0.2,
        help='Test set size (default: 0.2)'
    )
    parser.add_argument(
        '--n-estimators',
        type=int,
        default=100,
        help='Number of trees (default: 100)'
    )
    parser.add_argument(
        '--max-depth',
        type=int,
        default=10,
        help='Maximum depth (default: 10)'
    )
    
    args = parser.parse_args()
    
    logger.info("🚀 Starting Random Forest Training Pipeline")
    logger.info(f"Mode: {args.mode}")
    
    try:
        # Load data
        if args.mode == 'custom':
            if not args.data_path:
                raise ValueError("--data-path required for custom mode")
            X, y = load_custom_data(args.data_path)
        else:
            X, y = create_synthetic_data(args.num_samples)
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=args.test_size, random_state=42, stratify=y
        )
        
        logger.info(f"Train set: {len(X_train)} samples")
        logger.info(f"Test set:  {len(X_test)} samples")
        
        # Train model
        model = train_random_forest(
            X_train, y_train,
            n_estimators=args.n_estimators,
            max_depth=args.max_depth
        )
        
        # Evaluate
        metrics = evaluate_model(model, X_test, y_test)
        
        # Save model
        save_random_forest_model(model)
        
        # Save model info
        model_info = {
            'name': 'Random Forest Scam Detector',
            'version': '1.0.0',
            'date_trained': pd.Timestamp.now().isoformat(),
            'parameters': {
                'n_estimators': args.n_estimators,
                'max_depth': args.max_depth,
                'random_state': 42
            },
            'metrics': metrics,
            'training_data': {
                'total_samples': len(X),
                'train_samples': len(X_train),
                'test_samples': len(X_test),
                'high_risk_samples': int(sum(y)),
                'low_risk_samples': int(len(y) - sum(y))
            },
            'features': {
                'total': len(FeatureExtractor().feature_names),
                'names': FeatureExtractor().feature_names
            }
        }
        save_model_info(model_info)
        
        logger.info("✅ Model training and evaluation complete!")
        logger.info(f"Accuracy: {metrics['accuracy']:.2%}")
        logger.info(f"F1 Score: {metrics['f1_score']:.4f}")
        logger.info(f"ROC AUC:  {metrics['roc_auc']:.4f}")
    
    except Exception as e:
        logger.error(f"❌ Error: {str(e)}", exc_info=True)
        return 1
    
    return 0


if __name__ == '__main__':
    exit(main())
