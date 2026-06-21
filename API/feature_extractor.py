import re
import logging
from typing import Dict, List, Tuple
from collections import Counter
import numpy as np

logger = logging.getLogger(__name__)


class FeatureExtractor:
    """Extract advanced features from text for ML models"""
    
    # Scam indicators and their weights
    URGENCY_KEYWORDS = {
        'immediately': 3.0, 'urgent': 2.5, 'asap': 2.5, 'quickly': 2.0,
        'now': 1.5, 'right now': 3.0, 'immediately!': 3.5, 'hurry': 2.0,
        'do not delay': 2.5, 'act now': 2.5, 'limited time': 2.0,
        'expires': 2.0, 'deadline': 1.5
    }
    
    VERIFY_KEYWORDS = {
        'verify': 2.5, 'confirm': 2.0, 'validate': 2.5, 'authenticate': 2.5,
        'password': 3.0, 'pin': 3.0, 'otp': 3.5, 'confirmation code': 3.0,
        'account information': 2.5, 'personal information': 3.0,
        'credit card': 3.5, 'cvv': 3.5, 'ssn': 3.5
    }
    
    THREAT_KEYWORDS = {
        'blocked': 2.5, 'suspended': 2.5, 'locked': 2.5, 'closed': 2.0,
        'restricted': 2.0, 'disabled': 2.0, 'deactivated': 2.0,
        'limited access': 2.5, 'unauthorized': 2.0, 'fraud': 1.5,
        'legal action': 3.0, 'arrest': 3.5, 'lawsuit': 3.0
    }
    
    FINANCIAL_KEYWORDS = {
        'payment': 1.5, 'refund': 1.5, 'reward': 1.5, 'prize': 2.5,
        'won': 2.5, 'claim': 2.0, 'money': 1.0, 'bank': 0.5,
        'credit card': 2.0, 'account': 0.5, 'transfer': 1.5,
        'wire': 2.0, 'bitcoin': 2.5, 'gift card': 2.5
    }
    
    IMPERSONATION_KEYWORDS = {
        'amazon': 0.5, 'apple': 0.5, 'microsoft': 0.5, 'google': 0.5,
        'paypal': 0.5, 'bank': 0.5, 'irs': 2.0, 'facebook': 0.5,
        'netflix': 0.5, 'uber': 0.5, 'fedex': 0.5, 'ups': 0.5,
        'your bank': 2.0, 'your account': 1.0
    }
    
    GENERIC_GREETINGS = [
        'dear customer', 'dear user', 'dear member', 'dear valued',
        'hello there', 'greetings', 'attention', 'important notice'
    ]
    
    SUSPICIOUS_PATTERNS = {
        'misspelled_domain': 2.5,  # phishing.co vs phishing.com
        'repeated_punctuation': 1.5,  # !!!
        'all_caps': 1.0,  # TOO MUCH CAPS
        'short_url': 2.0,  # bit.ly, tinyurl
        'url_mismatch': 2.5,  # text says one thing, link goes elsewhere
    }

    def __init__(self):
        self.feature_names = self._get_feature_names()
    
    def _get_feature_names(self) -> List[str]:
        """Get list of all feature names"""
        return [
            # Keyword features
            'urgency_score', 'verify_score', 'threat_score',
            'financial_score', 'impersonation_score',
            
            # Linguistic features
            'has_generic_greeting', 'has_url', 'url_count',
            'exclamation_count', 'question_count', 'all_caps_ratio',
            'repeated_punctuation', 'suspicious_words_count',
            
            # Statistical features
            'text_length', 'word_count', 'avg_word_length',
            'sentence_count', 'avg_sentence_length',
            'unique_word_ratio', 'noun_ratio', 'verb_ratio',
            
            # Structural features
            'has_link_button', 'has_suspicious_link',
            'grammatical_errors_score', 'typo_score',
            
            # Contextual features
            'financial_urgency_combination', 'verification_urgency_combination',
            'threat_urgency_combination'
        ]
    
    def extract_features(self, text: str) -> Dict[str, float]:
        """Extract all features from text"""
        features = {}
        text_lower = text.lower()
        
        # Keyword-based features
        features['urgency_score'] = self._calculate_keyword_score(
            text_lower, self.URGENCY_KEYWORDS
        )
        features['verify_score'] = self._calculate_keyword_score(
            text_lower, self.VERIFY_KEYWORDS
        )
        features['threat_score'] = self._calculate_keyword_score(
            text_lower, self.THREAT_KEYWORDS
        )
        features['financial_score'] = self._calculate_keyword_score(
            text_lower, self.FINANCIAL_KEYWORDS
        )
        features['impersonation_score'] = self._calculate_keyword_score(
            text_lower, self.IMPERSONATION_KEYWORDS
        )
        
        # Linguistic features
        features['has_generic_greeting'] = float(
            any(g in text_lower for g in self.GENERIC_GREETINGS)
        )
        
        # URL features
        urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', text)
        features['has_url'] = float(bool(urls))
        features['url_count'] = float(len(urls))
        
        # Punctuation features
        features['exclamation_count'] = float(text.count('!'))
        features['question_count'] = float(text.count('?'))
        
        # Case features
        total_chars = sum(1 for c in text if c.isalpha())
        caps_chars = sum(1 for c in text if c.isupper())
        features['all_caps_ratio'] = caps_chars / total_chars if total_chars > 0 else 0
        
        # Punctuation repetition
        features['repeated_punctuation'] = float(
            bool(re.search(r'[!?]{2,}', text))
        )
        
        # Suspicious patterns
        features['suspicious_words_count'] = float(
            len([w for w in text_lower.split() 
                 if len(w) <= 3 and w in ['otp', 'atm', 'pin', 'cvv', 'ssn']])
        )
        
        # Statistical features
        features['text_length'] = float(len(text))
        words = text.split()
        features['word_count'] = float(len(words))
        features['avg_word_length'] = np.mean([len(w) for w in words]) if words else 0
        
        # Sentence features
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        features['sentence_count'] = float(len(sentences))
        if sentences:
            features['avg_sentence_length'] = np.mean([len(s.split()) for s in sentences])
        else:
            features['avg_sentence_length'] = 0
        
        # Vocabulary features
        unique_words = set(w.lower() for w in words)
        features['unique_word_ratio'] = len(unique_words) / len(words) if words else 0
        
        # POS approximation (simplified)
        common_nouns = ['account', 'email', 'password', 'code', 'link', 'message']
        common_verbs = ['click', 'verify', 'confirm', 'update', 'check', 'validate']
        
        noun_count = sum(1 for w in words if w.lower() in common_nouns)
        verb_count = sum(1 for w in words if w.lower() in common_verbs)
        
        features['noun_ratio'] = noun_count / len(words) if words else 0
        features['verb_ratio'] = verb_count / len(words) if words else 0
        
        # Structural features
        features['has_link_button'] = float(
            bool(re.search(r'click|tap|here|link', text_lower))
        )
        features['has_suspicious_link'] = float(
            bool(re.search(r'http://|bit\.ly|tinyurl', text_lower))
        )
        
        # Grammar and typo score (simplified)
        features['grammatical_errors_score'] = self._estimate_grammar_errors(text)
        features['typo_score'] = self._estimate_typos(text)
        
        # Contextual combinations (most important for scams)
        features['financial_urgency_combination'] = (
            features['financial_score'] * features['urgency_score'] / 10.0
        )
        features['verification_urgency_combination'] = (
            features['verify_score'] * features['urgency_score'] / 10.0
        )
        features['threat_urgency_combination'] = (
            features['threat_score'] * features['urgency_score'] / 10.0
        )
        
        # Normalize features to 0-1 range
        features = self._normalize_features(features)
        
        return features
    
    def _calculate_keyword_score(self, text: str, keywords: Dict[str, float]) -> float:
        """Calculate score based on keyword presence and weights"""
        score = 0.0
        for keyword, weight in keywords.items():
            if keyword in text:
                # Count occurrences
                count = text.count(keyword)
                score += weight * min(count, 3)  # Cap at 3 occurrences
        
        # Normalize to 0-10 scale
        return min(score / 3.0, 10.0)
    
    def _estimate_grammar_errors(self, text: str) -> float:
        """Estimate grammatical errors (simplified)"""
        errors = 0
        total_words = len(text.split())
        
        # Common grammar issues
        if re.search(r'\byour\s+are\b|\byour\s+is\b', text.lower()):
            errors += 1
        if re.search(r'\sit\'s\s+about\b', text.lower()):
            errors += 1
        if re.search(r'\bthier\b|\breciever\b|\boccured\b', text.lower()):
            errors += 1
        
        # Multiple spaces
        if re.search(r'  +', text):
            errors += 1
        
        return min(errors / total_words if total_words > 0 else 0, 1.0)
    
    def _estimate_typos(self, text: str) -> float:
        """Estimate number of typos (simplified)"""
        typos = 0
        words = text.split()
        
        # Common typo patterns
        typo_patterns = [
            r'\breciever\b', r'\boccured\b', r'\bthier\b',
            r'\bwiht\b', r'\bwhihc\b', r'\bverifty\b'
        ]
        
        for pattern in typo_patterns:
            typos += len(re.findall(pattern, text.lower()))
        
        return min(typos / len(words) if words else 0, 1.0)
    
    def _normalize_features(self, features: Dict[str, float]) -> Dict[str, float]:
        """Normalize features to 0-1 range"""
        normalized = {}
        
        # Define min-max ranges for normalization
        ranges = {
            'urgency_score': (0, 10),
            'verify_score': (0, 10),
            'threat_score': (0, 10),
            'financial_score': (0, 10),
            'impersonation_score': (0, 10),
            'text_length': (0, 2000),
            'word_count': (0, 500),
            'avg_word_length': (0, 20),
            'sentence_count': (0, 50),
            'avg_sentence_length': (0, 30),
            'financial_urgency_combination': (0, 100),
            'verification_urgency_combination': (0, 100),
            'threat_urgency_combination': (0, 100),
        }
        
        for key, value in features.items():
            if key in ranges:
                min_val, max_val = ranges[key]
                # Min-max normalization
                normalized[key] = (value - min_val) / (max_val - min_val)
                normalized[key] = max(0, min(1, normalized[key]))
            else:
                # Already in 0-1 range
                normalized[key] = value
        
        return normalized
    
    def extract_features_array(self, text: str) -> np.ndarray:
        """Extract features and return as numpy array (for sklearn)"""
        features_dict = self.extract_features(text)
        feature_array = np.array([
            features_dict.get(name, 0.0) for name in self.feature_names
        ])
        return feature_array.reshape(1, -1)
    
    def get_feature_importance_names(self) -> List[str]:
        """Get feature names for importance analysis"""
        return self.feature_names
    
    def explain_high_risk_features(self, text: str, features: Dict[str, float]) -> List[Tuple[str, str, float]]:
        """
        Identify which features contributed to high risk score.
        Returns list of (feature_name, explanation, score)
        """
        explanations = []
        
        # Check each high-scoring feature
        if features.get('urgency_score', 0) > 0.5:
            explanations.append((
                'urgency_score',
                'Contains urgent language (immediately, urgent, ASAP, etc.)',
                features['urgency_score']
            ))
        
        if features.get('verify_score', 0) > 0.5:
            explanations.append((
                'verify_score',
                'Requests account verification or sensitive information',
                features['verify_score']
            ))
        
        if features.get('threat_score', 0) > 0.5:
            explanations.append((
                'threat_score',
                'Contains threats (account blocked, legal action, etc.)',
                features['threat_score']
            ))
        
        if features.get('financial_urgency_combination', 0) > 0.5:
            explanations.append((
                'financial_urgency_combination',
                'Combines financial requests with urgent language',
                features['financial_urgency_combination']
            ))
        
        if features.get('has_generic_greeting', 0) > 0.5:
            explanations.append((
                'generic_greeting',
                'Uses generic greeting instead of personalized address',
                features['has_generic_greeting']
            ))
        
        if features.get('url_count', 0) > 0.5:
            explanations.append((
                'url_count',
                f'Contains {int(features["url_count"])} URL(s)',
                features['url_count']
            ))
        
        if features.get('all_caps_ratio', 0) > 0.3:
            explanations.append((
                'all_caps_ratio',
                'Contains excessive capital letters',
                features['all_caps_ratio']
            ))
        
        if features.get('grammatical_errors_score', 0) > 0.3:
            explanations.append((
                'grammatical_errors',
                'Contains grammar errors typical of phishing',
                features['grammatical_errors_score']
            ))
        
        # Sort by score
        explanations.sort(key=lambda x: x[2], reverse=True)
        
        return explanations[:5]  # Return top 5 features
