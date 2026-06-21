import logging
import asyncio
from typing import Optional, List, Dict
from config import settings
import time

logger = logging.getLogger(__name__)


class GeminiExplainer:
    """Generate detailed explanations using Google Gemini API"""
    
    def __init__(self):
        self.api_key = settings.gemini_api_key
        self.model_name = "gemini-pro"
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Gemini client if API key is available"""
        if not self.api_key:
            logger.warning("⚠️ Gemini API key not configured. Using fallback explanations.")
            return
        
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self.client = genai.GenerativeModel(self.model_name)
            logger.info("✅ Gemini client initialized")
        except Exception as e:
            logger.warning(f"⚠️ Could not initialize Gemini: {str(e)}")
            self.client = None
    
    async def generate_explanation(
        self,
        text: str,
        risk_score: float,
        risk_level: str,
        red_flags: List[str],
        model_predictions: Dict
    ) -> str:
        """
        Generate detailed explanation using Gemini or fallback method.
        
        Args:
            text: Original text analyzed
            risk_score: Risk score (0-100)
            risk_level: Risk level (LOW, MEDIUM, HIGH)
            red_flags: List of detected red flags
            model_predictions: Predictions from ML models
        
        Returns:
            Detailed explanation string
        """
        try:
            if self.client and self.api_key:
                return await self._generate_with_gemini(
                    text, risk_score, risk_level, red_flags, model_predictions
                )
            else:
                return self._generate_fallback_explanation(
                    text, risk_score, risk_level, red_flags, model_predictions
                )
        except Exception as e:
            logger.error(f"Error generating explanation: {str(e)}")
            return self._generate_fallback_explanation(
                text, risk_score, risk_level, red_flags, model_predictions
            )
    
    async def _generate_with_gemini(
        self,
        text: str,
        risk_score: float,
        risk_level: str,
        red_flags: List[str],
        model_predictions: Dict
    ) -> str:
        """Generate explanation using Gemini API"""
        try:
            prompt = self._create_prompt(
                text, risk_score, risk_level, red_flags, model_predictions
            )
            
            # Call Gemini API
            response = self.client.generate_content(
                prompt,
                generation_config={
                    'temperature': 0.7,
                    'top_p': 0.95,
                    'top_k': 40,
                    'max_output_tokens': 500,
                }
            )
            
            explanation = response.text.strip()
            logger.info(f"✅ Generated explanation with Gemini ({len(explanation)} chars)")
            
            return explanation
        
        except Exception as e:
            logger.error(f"Error calling Gemini API: {str(e)}")
            return self._generate_fallback_explanation(
                text, risk_score, risk_level, red_flags, model_predictions
            )
    
    def _create_prompt(
        self,
        text: str,
        risk_score: float,
        risk_level: str,
        red_flags: List[str],
        model_predictions: Dict
    ) -> str:
        """Create prompt for Gemini"""
        
        red_flags_text = "\n".join([f"- {flag}" for flag in red_flags[:5]])
        
        prompt = f"""Analyze this message and provide a brief, clear explanation of why it's classified as {risk_level} risk (score: {risk_score:.0f}%).

MESSAGE:
"{text[:500]}"

DETECTED ISSUES:
{red_flags_text}

ANALYSIS DETAILS:
- DistilBERT confidence: {model_predictions.get('distilbert_score', 0):.2%}
- Random Forest score: {model_predictions.get('random_forest_score', 0):.2%}
- Top risk features: {', '.join([f['name'] for f in model_predictions.get('top_risk_features', [])[:3]])}

Please provide:
1. A one-sentence summary of the risk
2. Key reasons why this is flagged as {risk_level} risk
3. One recommended action to stay safe

Keep the explanation concise and educational. Avoid technical jargon."""
        
        return prompt
    
    def _generate_fallback_explanation(
        self,
        text: str,
        risk_score: float,
        risk_level: str,
        red_flags: List[str],
        model_predictions: Dict
    ) -> str:
        """Generate explanation without Gemini API"""
        
        explanations = {
            'HIGH': self._explain_high_risk(text, risk_score, red_flags, model_predictions),
            'MEDIUM': self._explain_medium_risk(text, risk_score, red_flags, model_predictions),
            'LOW': self._explain_low_risk(text, risk_score, red_flags, model_predictions)
        }
        
        return explanations.get(risk_level, "Unable to generate explanation")
    
    def _explain_high_risk(
        self,
        text: str,
        risk_score: float,
        red_flags: List[str],
        model_predictions: Dict
    ) -> str:
        """Explain HIGH risk detection"""
        
        feature_summary = self._summarize_features(model_predictions)
        
        explanation = f"""This message has a {risk_score:.0f}% risk score and exhibits multiple characteristics of a phishing or scam attempt.

**Key Risk Factors:**
{self._format_red_flags(red_flags[:3])}

**Analysis:**
The message combines several high-risk elements commonly found in scams:
- Urgent language pressuring immediate action
- Requests for sensitive account or financial information
- Threatening consequences to create panic
- Suspicious links or URLs

{feature_summary}

**Recommended Action:**
DO NOT click any links or provide personal information. Contact the organization directly using official contact information to verify if the message is legitimate."""
        
        return explanation
    
    def _explain_medium_risk(
        self,
        text: str,
        risk_score: float,
        red_flags: List[str],
        model_predictions: Dict
    ) -> str:
        """Explain MEDIUM risk detection"""
        
        feature_summary = self._summarize_features(model_predictions)
        
        explanation = f"""This message has a {risk_score:.0f}% risk score and has some characteristics that warrant caution.

**Potential Concerns:**
{self._format_red_flags(red_flags[:3])}

**Analysis:**
While not definitely malicious, this message has characteristics that could indicate:
- Phishing or social engineering attempt
- Scam offer or fraudulent request
- Impersonation of legitimate organization

{feature_summary}

**Recommended Action:**
Proceed with caution. Verify any requests through official channels before providing information or clicking links. Contact the organization directly using the phone number or website on their official documentation."""
        
        return explanation
    
    def _explain_low_risk(
        self,
        text: str,
        risk_score: float,
        red_flags: List[str],
        model_predictions: Dict
    ) -> str:
        """Explain LOW risk detection"""
        
        explanation = f"""This message has a {risk_score:.0f}% risk score and appears to be legitimate.

**Analysis:**
The message does not exhibit typical scam characteristics. It appears to be genuine communication from a legitimate source.

**Best Practices:**
Even with low-risk messages, maintain security awareness:
- Never share passwords or OTPs via message
- Always verify important requests through official channels
- Keep software and security systems updated
- Enable two-factor authentication on important accounts

You can likely proceed safely, but remember that scammers are constantly evolving their tactics."""
        
        return explanation
    
    def _format_red_flags(self, red_flags: List[str]) -> str:
        """Format red flags for display"""
        if not red_flags:
            return "- No specific red flags detected"
        return "\n".join([f"- {flag}" for flag in red_flags[:5]])
    
    def _summarize_features(self, model_predictions: Dict) -> str:
        """Summarize key features from model predictions"""
        
        features = model_predictions.get('top_risk_features', [])
        if not features:
            return ""
        
        summary = "**ML Model Analysis:**\n"
        for feature in features[:2]:
            summary += f"- {feature.get('explanation', 'N/A')}\n"
        
        # Add model confidence
        db_score = model_predictions.get('distilbert_score', 0)
        rf_score = model_predictions.get('random_forest_score', 0)
        
        summary += f"\nModel Confidence: DistilBERT {db_score:.0%} | Random Forest {rf_score:.0%}"
        
        return summary


def create_explanation_cache():
    """Create a simple in-memory cache for explanations"""
    return {}


_explanation_cache = create_explanation_cache()
_cache_max_size = 1000


async def get_or_generate_explanation(
    text_hash: str,
    text: str,
    risk_score: float,
    risk_level: str,
    red_flags: List[str],
    model_predictions: Dict,
    force_regenerate: bool = False
) -> str:
    """
    Get explanation from cache or generate new one.
    
    Args:
        text_hash: Hash of the text (for caching)
        text: Original text
        risk_score: Risk score
        risk_level: Risk level
        red_flags: Red flags list
        model_predictions: Model predictions
        force_regenerate: Force regeneration even if cached
    
    Returns:
        Explanation string
    """
    
    # Check cache
    if not force_regenerate and text_hash in _explanation_cache:
        logger.debug(f"Using cached explanation for {text_hash[:8]}")
        return _explanation_cache[text_hash]
    
    # Generate new explanation
    explainer = GeminiExplainer()
    explanation = await explainer.generate_explanation(
        text, risk_score, risk_level, red_flags, model_predictions
    )
    
    # Cache it
    if len(_explanation_cache) < _cache_max_size:
        _explanation_cache[text_hash] = explanation
    else:
        # Clear oldest entries if cache is full
        if _explanation_cache:
            oldest_key = next(iter(_explanation_cache))
            del _explanation_cache[oldest_key]
        _explanation_cache[text_hash] = explanation
    
    return explanation


def clear_explanation_cache():
    """Clear the explanation cache"""
    global _explanation_cache
    _explanation_cache.clear()
    logger.info("✅ Explanation cache cleared")


def get_cache_stats() -> dict:
    """Get cache statistics"""
    return {
        'size': len(_explanation_cache),
        'max_size': _cache_max_size,
        'hit_rate': 'N/A'  # Could track hits/misses if needed
    }


# Fallback explanation templates for when Gemini is unavailable

SCAM_INDICATORS = {
    'urgent_language': "Uses urgent language ('immediately', 'urgent', 'ASAP') to pressure you",
    'verify_request': "Requests account verification or sensitive information",
    'threat': "Contains threats ('account blocked', 'legal action')",
    'generic_greeting': "Uses generic greeting instead of your name",
    'suspicious_url': "Contains suspicious or shortened URLs",
    'financial_request': "Requests payment or financial information",
}


def get_simple_explanation(risk_level: str, red_flags: List[str]) -> str:
    """Get simple explanation for when detailed generation fails"""
    
    if risk_level == 'HIGH':
        return (
            "This message has multiple characteristics of a phishing or scam attempt. "
            "Do not click links or provide personal information. "
            "Contact the organization directly using official contact information."
        )
    elif risk_level == 'MEDIUM':
        return (
            "This message has some suspicious characteristics. "
            "Verify any requests through official channels before responding. "
            "Be cautious about clicking links or sharing information."
        )
    else:
        return (
            "This message appears to be legitimate. "
            "However, always maintain security awareness and verify important requests. "
            "Never share passwords or OTPs via message."
        )
