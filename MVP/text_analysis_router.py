"""
ScamShield AI - Text Analysis Router
Drop this into your existing FastAPI backend's routers/ folder
(replacing or merging with your current analyze.py text endpoint).

Usage in main.py:
    from routers.text_analysis import router as text_router
    app.include_router(text_router)
"""

import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from model_manager import get_model_manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/analyze", tags=["text-analysis"])


# ─── Request / response schemas ──────────────────────────────────────────────

class TextAnalysisRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000, description="Message text to analyze")


class ModelBreakdown(BaseModel):
    random_forest_score: float
    distilbert_score: float
    bert_mode: str
    ensemble_weights: dict


class TextAnalysisResponse(BaseModel):
    risk_score: float
    risk_level: str
    red_flags: list[str]
    recommendations: list[str]
    explanation: str
    confidence_score: float
    model_breakdown: ModelBreakdown
    response_time_ms: float


# ─── Endpoint ─────────────────────────────────────────────────────────────────

@router.post("/text", response_model=TextAnalysisResponse)
async def analyze_text(request: TextAnalysisRequest):
    """
    Analyze a suspicious text message using the DistilBERT + Random Forest
    ensemble, returning a risk score, red flags, and recommendations.
    """
    try:
        manager = get_model_manager()
        result = manager.analyze_text(request.text)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Text analysis failed")
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@router.get("/text/diagnostics")
async def diagnostics():
    """Returns current model status — useful for debugging during the hackathon demo."""
    manager = get_model_manager()
    return manager.get_diagnostics()
