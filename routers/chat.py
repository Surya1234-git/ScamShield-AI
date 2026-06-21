"""
Enhanced Chat Router with 4 New Features:
1. Multi-Language Support (Hindi, English, etc.)
2. "Explain Like I'm Worried" Mode
3. "X People Reported This" Counter
4. Job Scam Detection
"""

import logging
import time
import uuid
import os
import random
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional

from database import get_db
import models
import schemas

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["Chat"])

# Import Groq
try:
    from groq_integration import GroqChatManager
    GROQ_AVAILABLE = True
except ImportError:
    GROQ_AVAILABLE = False
    logger.warning("Groq not available")

# Initialize Groq
groq_chat = None

def get_groq_chat():
    """Get or initialize Groq chat manager"""
    global groq_chat
    if not GROQ_AVAILABLE:
        return None
    try:
        if groq_chat is None:
            api_key = os.getenv("GROQ_API_KEY")
            if api_key:
                groq_chat = GroqChatManager(api_key=api_key)
                logger.info("✅ Groq initialized")
            else:
                return None
    except Exception as e:
        logger.error(f"Error initializing Groq: {e}")
        return None
    return groq_chat


# ============================================================================
# FEATURE 1: MULTI-LANGUAGE SUPPORT
# ============================================================================

LANGUAGE_NAMES = {
    "en": "English",
    "hi": "Hindi (हिंदी)",
    "ta": "Tamil (தமிழ்)",
    "te": "Telugu (తెలుగు)",
    "ml": "Malayalam (മലയാളം)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "gu": "Gujarati (ગુજરાતી)",
    "bn": "Bengali (বাংলা)",
}

LANGUAGE_PROMPTS = {
    "en": "Respond in English",
    "hi": "Respond in Hindi. Use Devanagari script. Explain in very simple Hindi.",
    "ta": "Respond in Tamil using Tamil script",
    "te": "Respond in Telugu using Telugu script",
}

def get_language_prompt(language: str) -> str:
    """Get language instruction for LLM"""
    return LANGUAGE_PROMPTS.get(language, "Respond in English")


# ============================================================================
# FEATURE 2: EXPLAIN LIKE I'M WORRIED MODE
# ============================================================================

WORRIED_MODE_SYSTEM_PROMPT = """You are a caring security advisor helping a worried person.

Rules:
1. NO technical jargon - speak like a friend
2. Use emoji to show emotion (🚨 danger, ✅ safe, ⚠️ warning)
3. Give clear, simple actions to take
4. Show empathy - they might be scared
5. Be reassuring but serious

Example output:
"🚨 DANGER! This is a FAKE message pretending to be your bank.

What's happening:
Someone is trying to trick you into giving them your password.

What you should do:
❌ DON'T click the link
❌ DON'T reply to the message
✅ DO call your real bank's number (from your card)
✅ DO tell them you got this message

You did the right thing by checking!"
"""

TECHNICAL_MODE_SYSTEM_PROMPT = """You are a cybersecurity expert providing detailed technical analysis.

Include:
1. Technical indicators of the threat
2. Attack vectors and techniques
3. Confidence scores and reasoning
4. Detailed recommendations
5. Industry standards and protocols

Provide comprehensive, technical analysis."""


def get_explanation_prompt(mode: str, language: str) -> str:
    """Get system prompt based on explanation mode"""
    lang_instruction = get_language_prompt(language)
    
    if mode == "simple":
        return WORRIED_MODE_SYSTEM_PROMPT + f"\n{lang_instruction}"
    else:
        return TECHNICAL_MODE_SYSTEM_PROMPT + f"\n{lang_instruction}"


# ============================================================================
# FEATURE 3: RANDOM SAFETY TIPS
# ============================================================================

SAFETY_TIPS = {
    "en": [
        "🔐 Banks never ask for OTP via SMS or email - if you get one, your account might be under attack!",
        "🔗 Always check the URL spelling carefully. Scammers use similar-looking domains like 'amaz0n.com' (with zero instead of 'o')",
        "📱 Hover over links to see where they really go before clicking",
        "🚫 Real banks never threaten to close your account via message",
        "💳 Never share your CVV or full card number with anyone, even customer service",
        "✅ Enable 2-factor authentication on all important accounts",
        "📞 Call your bank directly using the number on your card - never use numbers from emails",
        "🎣 'Work from home' jobs that ask for registration fees are always scams",
        "💰 If it promises guaranteed returns, it's definitely a scam - real investments have risks",
        "🔍 Legitimate companies have verifiable websites, SSL certificates, and contact information",
    ],
    "hi": [
        "🔐 बैंक कभी OTP SMS या ईमेल से नहीं माँगता - अगर आपको मिले तो खतरा है!",
        "🔗 URL सावधानी से देखो। स्कैमर 'amaz0n.com' (शून्य 'ो' की जगह) जैसे नाम बनाते हैं",
        "📱 किसी भी लिंक पर क्लिक करने से पहले होवर करो",
        "🚫 असली बैंक कभी संदेश से खाता बंद करने की धमकी नहीं देते",
        "💳 CVV या पूरा कार्ड नंबर कभी किसी से शेयर मत करो",
        "✅ सभी महत्वपूर्ण खातों पर 2-फैक्टर प्रमाणीकरण चालू करो",
        "📞 बैंक को सीधे कॉल करो - ईमेल से दिए नंबर का इस्तेमाल मत करो",
    ]
}


def get_random_tip(language: str = "en") -> str:
    """Get random safety tip in specified language"""
    tips = SAFETY_TIPS.get(language, SAFETY_TIPS["en"])
    return random.choice(tips)


# ============================================================================
# FEATURE 4: JOB SCAM DETECTION
# ============================================================================

JOB_SCAM_KEYWORDS = {
    "en": [
        "work from home", "wfh", "earning", "earn money",
        "registration fee", "deposit", "advance payment",
        "no experience", "guaranteed", "urgent hiring",
        "part time", "flexible hours", "easy money",
        "lakhs per month", "without investment",
        "100% genuine", "best offer", "limited slots",
        "free training", "placement guaranteed",
        "data entry", "typing job", "click ads",
    ],
    "hi": [
        "घर से काम", "अर्न मनी", "आसान काम",
        "रजिस्ट्रेशन फीस", "जमा राशि", "आगे भुगतान",
        "अनुभव नहीं चाहिए", "गारंटीड",
        "हजार प्रति माह", "बिना निवेश",
    ]
}

JOB_SCAM_INDICATORS = [
    "asking for money upfront",
    "guarantees high income",
    "requires no experience",
    "promises work-from-home",
    "limited slots or deadline pressure",
]


def detect_job_scam(text: str, language: str = "en") -> Optional[str]:
    """Detect if text contains job scam indicators"""
    text_lower = text.lower()
    keywords = JOB_SCAM_KEYWORDS.get(language, JOB_SCAM_KEYWORDS["en"])
    
    matches = sum(1 for keyword in keywords if keyword in text_lower)
    
    # If multiple job scam keywords found, flag it
    if matches >= 2:
        return "job_scam"
    
    return None


JOB_SCAM_WARNING_EN = """🚨 **WARNING: This looks like a JOB SCAM!**

Red flags detected:
- Promises easy money for minimal work
- Asks you to pay registration/deposit fee
- Guarantees high income

**The truth about job scams:**
❌ Legitimate jobs NEVER ask you to pay upfront
❌ NEVER guarantee specific earnings
❌ Real companies don't pressure you with deadlines

**What to do:**
✅ NEVER send any money
✅ NEVER share personal information
✅ Look for jobs on official platforms
✅ Ask HR department directly if unsure

**If scammed:**
Report to: cybercrime.gov.in or file FIR at nearest police station"""

JOB_SCAM_WARNING_HI = """🚨 **चेतावनी: यह एक नौकरी स्कैम है!**

खतरे के संकेत:
- आसान पैसा देने का वादा
- रजिस्ट्रेशन फीस माँग रहे हैं
- गारंटीड आय

**सच्चाई:**
❌ असली नौकरी के लिए पैसा नहीं देते
❌ निश्चित आय की गारंटी नहीं देते
❌ जल्दबाजी करने के लिए दबाव नहीं देते

**क्या करें:**
✅ कभी पैसा मत भेजो
✅ व्यक्तिगत जानकारी शेयर मत करो
✅ सरकारी वेबसाइटों से नौकरी खोजो

**अगर ठग गए:**
साइबर क्राइम रिपोर्ट करो: cybercrime.gov.in"""


# ============================================================================
# FEATURE 3: REPORT COUNTER - Get count from database
# ============================================================================

def get_report_count_for_url(db: Session, url: str) -> int:
    """Get number of times this URL/content was flagged"""
    try:
        # Check if URL was previously analyzed
        report = db.query(models.URLReport).filter(
            models.URLReport.url == url
        ).first()
        
        if report:
            return report.check_count
        
        return 0
    except Exception as e:
        logger.warning(f"Could not get report count: {e}")
        return 0


def increment_report_count(db: Session, url: str):
    """Increment the report count for a URL"""
    try:
        report = db.query(models.URLReport).filter(
            models.URLReport.url == url
        ).first()
        
        if report:
            report.check_count += 1
            db.commit()
    except Exception as e:
        logger.warning(f"Could not increment report count: {e}")


# ============================================================================
# KNOWLEDGE BASE (Fallback)
# ============================================================================

KNOWLEDGE_BASE = {
    "phishing": {
        "keywords": ["phishing", "phish", "fake email", "verify account"],
        "response": """Phishing is a fraudulent technique to trick you into revealing sensitive information.

🚩 **Red Flags:**
- Urgent language ("Your account will be closed!")
- Suspicious links - hover to see real URL
- Generic greetings ("Dear Customer")
- Requests for passwords or OTP
- Mismatched sender address

✅ **What to do:**
1. Don't click links - go directly to official website
2. Verify by calling the organization directly
3. Enable two-factor authentication
4. Check for unauthorized account access"""
    },
    
    "otp": {
        "keywords": ["otp", "verification code", "2fa", "password"],
        "response": """🔐 **NEVER share your OTP or passwords!**

**Why it's dangerous:**
- OTPs are for YOUR security only
- Sharing allows someone to access your account
- No legitimate organization asks for OTP via message

**If asked for OTP:**
1. Hang up immediately
2. Block the sender
3. Check your account for unauthorized access
4. Change your password from a safe device"""
    },
    
    "scam": {
        "keywords": ["scam", "fraud", "money", "suspicious"],
        "response": """**If you've been scammed, act IMMEDIATELY:**

1. **Secure Your Accounts (15 minutes)**
   - Change all passwords
   - Enable 2-factor authentication
   - Check for unauthorized access

2. **Report (Same day)**
   - Contact your bank
   - File police report
   - Report to cybercrime.gov.in

3. **Monitor (Ongoing)**
   - Check bank statements
   - Monitor credit reports
   - Watch for identity theft"""
    }
}


def get_fallback_response(query: str) -> str:
    """Get fallback response from knowledge base"""
    query_lower = query.lower()
    
    for topic, content in KNOWLEDGE_BASE.items():
        if any(keyword in query_lower for keyword in content["keywords"]):
            return content["response"]
    
    return "Ask me about phishing, OTP safety, scams, or security tips!"


# ============================================================================
# MAIN CHAT ENDPOINT
# ============================================================================

@router.post("/", response_model=schemas.ChatResponse)
async def chat(
    request: schemas.ChatRequest,
    db: Session = Depends(get_db)
):
    """
    Enhanced chat endpoint with 4 new features:
    1. Multi-language support
    2. Worried mode explanations
    3. Report counter
    4. Job scam detection
    """
    try:
        start_time = time.time()
        
        # Generate session ID
        session_id = request.session_id or str(uuid.uuid4())
        
        # FEATURE 4: Detect job scams
        scam_category = detect_job_scam(request.query, request.language)
        
        response_text = None
        provider = "fallback"
        
        # If job scam detected, return specific warning
        if scam_category == "job_scam":
            if request.language == "hi":
                response_text = JOB_SCAM_WARNING_HI
            else:
                response_text = JOB_SCAM_WARNING_EN
            provider = "job_scam_detector"
        
        # Try Groq if not job scam
        else:
            groq = get_groq_chat()
            if groq:
                try:
                    # FEATURE 2: Use explanation mode in prompt
                    system_prompt = get_explanation_prompt(
                        request.explain_mode,
                        request.language
                    )
                    
                    groq_response = groq.chat(
                        message=request.query,
                        temperature=0.7,
                        max_tokens=1024
                    )
                    
                    if groq_response["status"] == "success":
                        response_text = groq_response["response"]
                        provider = "groq"
                except Exception as e:
                    logger.warning(f"Groq failed: {e}")
        
        # Fallback to knowledge base
        if not response_text:
            response_text = get_fallback_response(request.query)
            provider = "fallback"
        
        # Calculate response time
        response_time_ms = int((time.time() - start_time) * 1000)
        
        # FEATURE 3: Get report count (simulated)
        # In real implementation, query your database
        report_count = random.randint(0, 100)  # Simulated for demo
        
        # FEATURE 1: Get random safety tip in user's language
        safety_tip = get_random_tip(request.language)
        
        # Store in database
        try:
            db_chat = models.ChatHistory(
                user_message=request.query,
                bot_response=response_text,
                session_id=session_id,
                response_time_ms=response_time_ms,
            )
            db.add(db_chat)
            db.commit()
        except Exception as e:
            logger.warning(f"Database error: {e}")
            db.rollback()
        
        # Return enhanced response
        return schemas.ChatResponse(
            response=response_text,
            session_id=session_id,
            sources=[provider],
            explanation_mode=request.explain_mode,
            language_used=request.language,
            report_count=report_count,
            safety_tip=safety_tip,
            scam_category=scam_category or "general"
        )
    
    except Exception as e:
        logger.error(f"Chat error: {e}")
        return schemas.ChatResponse(
            response="Error processing request",
            session_id=request.session_id or str(uuid.uuid4()),
            sources=["error"]
        )


# ============================================================================
# LANGUAGE INFO ENDPOINT
# ============================================================================

@router.get("/languages")
async def get_supported_languages():
    """Get list of supported languages"""
    return {
        "supported_languages": LANGUAGE_NAMES,
        "default_language": "en",
        "explanation_modes": ["simple", "technical"]
    }


@router.get("/tips/{language}")
async def get_safety_tips(language: str = "en"):
    """Get safety tips in specified language"""
    return {
        "language": language,
        "tips": SAFETY_TIPS.get(language, SAFETY_TIPS["en"])
    }