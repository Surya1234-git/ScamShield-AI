import logging
import hashlib
import time
from typing import Dict, List, Tuple, Optional
import numpy as np
from feature_extractor import FeatureExtractor
from model_manager import (
    get_ensemble_prediction,
    get_distilbert_prediction,
    get_random_forest_prediction
)
from gemini_utils import get_or_generate_explanation, get_simple_explanation
import asyncio

logger = logging.getLogger(__name__)


class AdvancedTextAnalysisPipeline:
    """
    Advanced ML pipeline for text scam detection.
    Combines DistilBERT + Random Forest with feature extraction and Gemini explanations.
    """
    
    def __init__(self):
        self.feature_extractor = FeatureExtractor()
        self.analysis_cache = {}
        logger.info("✅ Advanced Text Analysis Pipeline initialized")
    
    def _hash_text(self, text: str) -> str:
        """Create hash of text for caching"""
        return hashlib.sha256(text.encode()).hexdigest()
    
    def _extract_features(self, text: str) -> Dict[str, float]:
        """Extract features from text"""
        return self.feature_extractor.extract_features(text)
    
    def _get_ml_predictions(self, text: str) -> Dict:
        """Get predictions from both DistilBERT and Random Forest"""
        
        try:
            # Get ensemble prediction
            ensemble_score, predictions = get_ensemble_prediction(text)
            
            return {
                'ensemble_score': float(ensemble_score),
                'distilbert_score': float(predictions.get('distilbert_score', 0)),
                'distilbert_label': predictions.get('distilbert_label', 'unknown'),
                'random_forest_score': float(predictions.get('random_forest_score', 0)),
                'top_risk_features': predictions.get('top_risk_features', []),
                'confidence': float(max(ensemble_score, 0.5))
            }
        except Exception as e:
            logger.error(f"Error in ML predictions: {str(e)}")
            return {
                'ensemble_score': 0.5,
                'distilbert_score': 0.5,
                'random_forest_score': 0.5,
                'top_risk_features': [],
                'confidence': 0.5,
                'error': str(e)
            }
    
    def _extract_red_flags(self, text: str, features: Dict[str, float]) -> List[str]:
        """Extract red flags from text and features"""
        red_flags = []
        text_lower = text.lower()
        
        # Feature-based red flags
        feature_flags = self.feature_extractor.explain_high_risk_features(text, features)
        for feature_name, explanation, score in feature_flags:
            if score > 0.3:
                red_flags.append(explanation)
        
        # Additional rule-based flags
        if features.get('urgency_score', 0) > 0.6:
            red_flags.append("Uses urgency tactics to pressure immediate action")
        
        if features.get('verify_score', 0) > 0.6:
            red_flags.append("Requests sensitive account or personal information")
        
        if features.get('threat_score', 0) > 0.6:
            red_flags.append("Contains threats (account closure, legal action, etc.)")
        
        if features.get('financial_urgency_combination', 0) > 0.5:
            red_flags.append("Combines financial requests with urgent language")
        
        if features.get('has_generic_greeting', 0) > 0.5:
            red_flags.append("Uses generic greeting instead of personalized address")
        
        if features.get('grammatical_errors_score', 0) > 0.4:
            red_flags.append("Contains grammar errors typical of phishing messages")
        
        if features.get('all_caps_ratio', 0) > 0.2:
            red_flags.append("Uses excessive capital letters")
        
        if features.get('url_count', 0) > 0:
            red_flags.append(f"Contains {int(features.get('url_count', 1))} URL(s) - verify before clicking")
        
        # Remove duplicates and limit
        red_flags = list(set(red_flags))[:8]
        
        return red_flags if red_flags else ["No obvious red flags detected"]
    
    def _generate_recommendations(self, risk_level: str, red_flags: List[str]) -> List[str]:
        """Generate safety recommendations based on risk level"""
        
        base_recommendations = []
        
        if risk_level == "HIGH":
            base_recommendations = [
                "⛔ DO NOT click any links or download attachments",
                "🚫 DO NOT provide personal or financial information",
                "📞 Contact the organization directly using official channels only",
                "📧 Report as spam/phishing to your email provider",
                "🔒 Enable fraud alerts on your accounts",
                "👁️ Monitor your accounts for unauthorized activity"
            ]
        elif risk_level == "MEDIUM":
            base_recommendations = [
                "⚠️ Proceed with caution and skepticism",
                "🔍 Verify sender identity through official channels",
                "🔗 Do not click links until you've verified authenticity",
                "📞 Call the organization directly to confirm",
                "🕐 Take time to verify before responding",
                "💡 Be aware of common social engineering tactics"
            ]
        else:  # LOW
            base_recommendations = [
                "✅ This message appears safe",
                "🔒 Still maintain security best practices",
                "🔐 Never share passwords or OTPs via message",
                "2️⃣ Enable two-factor authentication on important accounts",
                "🔄 Keep software and security systems updated",
                "👁️ Stay alert even for low-risk messages"
            ]
        
        # Add context-specific recommendations
        if any("password" in flag.lower() or "otp" in flag.lower() for flag in red_flags):
            base_recommendations.insert(0, "🔐 Legitimate organizations NEVER ask for passwords or OTPs via message")
        
        if any("urgent" in flag.lower() for flag in red_flags):
            base_recommendations.insert(1, "⏰ Time pressure is a common scam tactic - don't let urgency override caution")
        
        if any("url" in flag.lower() for flag in red_flags):
            base_recommendations.insert(2, "🔗 Verify URLs by hovering (not clicking) to see the actual destination")
        
        return base_recommendations[:6]  # Return top 6
    
    def _determine_risk_level(self, risk_score: float) -> str:
        """Determine risk level from score"""
        if risk_score >= 70:
            return "HIGH"
        elif risk_score >= 30:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _calculate_final_score(self, ml_predictions: Dict, features: Dict) -> float:
        """Calculate final risk score combining ML and feature-based approaches"""
        
        # ML ensemble score (60% weight)
        ml_score = ml_predictions.get('ensemble_score', 0.5) * 100
        
        # Feature-based score (40% weight)
        feature_score = (
            features.get('urgency_score', 0) * 10 +
            features.get('verify_score', 0) * 10 +
            features.get('threat_score', 0) * 10 +
            features.get('financial_urgency_combination', 0) * 3 +
            features.get('verification_urgency_combination', 0) * 3
        ) / 5
        feature_score = min(feature_score, 100)
        
        # Combine with weights
        final_score = (ml_score * 0.6) + (feature_score * 0.4)
        
        # Ensure in 0-100 range
        final_score = max(0, min(100, final_score))
        
        return final_score
    
    async def analyze(
        self,
        text: str,
        use_cache: bool = True,
        generate_explanation: bool = True
    ) -> Dict:
        """
        Perform complete text analysis.
        
        Args:
            text: Text to analyze
            use_cache: Whether to use cached results
            generate_explanation: Whether to generate detailed explanation
        
        Returns:
            Analysis results dictionary
        """
        
        start_time = time.time()
        
        try:
            # Check cache
            text_hash = self._hash_text(text)
            if use_cache and text_hash in self.analysis_cache:
                logger.info(f"Using cached analysis for text (hash: {text_hash[:8]})")
                cached_result = self.analysis_cache[text_hash]
                cached_result['from_cache'] = True
                return cached_result
            
            # Step 1: Extract features
            logger.debug("Extracting features...")
            features = self._extract_features(text)
            
            # Step 2: Get ML predictions
            logger.debug("Getting ML predictions...")
            ml_predictions = self._get_ml_predictions(text)
            
            # Step 3: Calculate final risk score
            risk_score = self._calculate_final_score(ml_predictions, features)
            risk_level = self._determine_risk_level(risk_score)
            
            logger.debug(f"Risk score: {risk_score:.1f}% ({risk_level})")
            
            # Step 4: Extract red flags
            red_flags = self._extract_red_flags(text, features)
            
            # Step 5: Generate recommendations
            recommendations = self._generate_recommendations(risk_level, red_flags)
            
            # Step 6: Generate detailed explanation (optional)
            explanation = ""
            if generate_explanation:
                try:
                    explanation = await get_or_generate_explanation(
                        text_hash,
                        text,
                        risk_score,
                        risk_level,
                        red_flags,
                        ml_predictions
                    )
                except Exception as e:
                    logger.warning(f"Could not generate detailed explanation: {str(e)}")
                    explanation = get_simple_explanation(risk_level, red_flags)
            
            # Calculate response time
            response_time_ms = int((time.time() - start_time) * 1000)
            
            # Build result
            result = {
                'risk_score': float(risk_score),
                'risk_level': risk_level,
                'red_flags': red_flags,
                'recommendations': recommendations,
                'explanation': explanation,
                'confidence_score': float(ml_predictions.get('confidence', 0.5)),
                'response_time_ms': response_time_ms,
                
                # Additional details for transparency
                'model_breakdown': {
                    'distilbert_score': float(ml_predictions.get('distilbert_score', 0)),
                    'random_forest_score': float(ml_predictions.get('random_forest_score', 0)),
                    'ensemble_score': float(ml_predictions.get('ensemble_score', 0)),
                    'distilbert_weight': 0.4,
                    'random_forest_weight': 0.6,
                },
                'top_risk_features': [
                    {
                        'name': f.get('name', 'N/A'),
                        'explanation': f.get('explanation', 'N/A'),
                        'score': float(f.get('score', 0))
                    }
                    for f in ml_predictions.get('top_risk_features', [])[:3]
                ],
                'from_cache': False
            }
            
            # Cache result
            self.analysis_cache[text_hash] = result
            
            logger.info(
                f"Analysis complete: {risk_level} ({risk_score:.1f}%) in {response_time_ms}ms"
            )
            
            return result
        
        except Exception as e:
            logger.error(f"Error in analysis pipeline: {str(e)}", exc_info=True)
            return {
                'error': str(e),
                'risk_score': 50.0,
                'risk_level': 'UNKNOWN',
                'red_flags': ['Unable to analyze text'],
                'recommendations': ['Please try again or contact support'],
                'explanation': f'An error occurred during analysis: {str(e)}',
                'confidence_score': 0.0,
                'response_time_ms': int((time.time() - start_time) * 1000)
            }
    
    def analyze_sync(self, text: str, **kwargs) -> Dict:
        """Synchronous wrapper for analyze (for non-async code)"""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If loop is already running, create a task
                future = asyncio.ensure_future(self.analyze(text, **kwargs))
                return future
            else:
                # Run in event loop
                return loop.run_until_complete(self.analyze(text, **kwargs))
        except RuntimeError:
            # No event loop, create a new one
            new_loop = asyncio.new_event_loop()
            asyncio.set_event_loop(new_loop)
            result = new_loop.run_until_complete(self.analyze(text, **kwargs))
            new_loop.close()
            return result
    
    def get_cache_info(self) -> Dict:
        """Get cache statistics"""
        return {
            'cached_analyses': len(self.analysis_cache),
            'max_cache_size': 1000,
            'cache_hit_rate': 'N/A'
        }
    
    def clear_cache(self):
        """Clear analysis cache"""
        self.analysis_cache.clear()
        logger.info("✅ Analysis cache cleared")
    
    def get_pipeline_info(self) -> Dict:
        """Get information about the pipeline"""
        return {
            'name': 'Advanced Text Analysis Pipeline',
            'version': '1.0.0',
            'components': [
                'FeatureExtractor (30 features)',
                'DistilBERT (sentiment classification)',
                'Random Forest (feature-based detection)',
                'Ensemble (weighted combination)',
                'Gemini (explanation generation)'
            ],
            'weights': {
                'ML Score': 0.6,
                'Feature Score': 0.4
            },
            'ensemble_weights': {
                'DistilBERT': 0.4,
                'Random Forest': 0.6
            },
            'features_extracted': len(self.feature_extractor.feature_names),
            'cache_enabled': True
        }


# Global pipeline instance
_pipeline = None


def get_pipeline() -> AdvancedTextAnalysisPipeline:
    """Get or create global pipeline instance"""
    global _pipeline
    if _pipeline is None:
        _pipeline = AdvancedTextAnalysisPipeline()
    return _pipeline


async def analyze_text(text: str, **kwargs) -> Dict:
    """Convenience function to analyze text using global pipeline"""
    pipeline = get_pipeline()
    return await pipeline.analyze(text, **kwargs)


def analyze_text_sync(text: str, **kwargs) -> Dict:
    """Synchronous version of analyze_text"""
    pipeline = get_pipeline()
    return pipeline.analyze_sync(text, **kwargs)
