import logging
import time
import hashlib
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
import models
import schemas
from advanced_ml_pipeline import analyze_text_sync, get_pipeline

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/analyze", tags=["Analysis"])


@router.post("/text", response_model=schemas.TextAnalysisResponse)
async def analyze_text_advanced(
    request: schemas.TextAnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    Advanced text analysis using DistilBERT + Random Forest ensemble.
    
    **Analysis includes:**
    - DistilBERT sentiment classification
    - Random Forest feature-based detection
    - 30+ extracted features
    - ML ensemble prediction (40% BERT, 60% RF)
    - Gemini-powered explanations
    - Detailed red flag analysis
    
    **Request:**
    - **text**: The message to analyze (10-5000 characters)
    - **language**: Language code (default: en)
    
    **Returns:**
    - risk_score: 0-100% probability of scam
    - risk_level: LOW, MEDIUM, or HIGH
    - red_flags: Specific indicators detected
    - recommendations: Safety actions to take
    - explanation: Detailed analysis from Gemini
    - confidence_score: Model confidence (0-1)
    - model_breakdown: Individual model scores
    """
    try:
        start_time = time.time()
        
        # Create content hash for deduplication
        content_hash = hashlib.sha256(request.text.encode()).hexdigest()
        
        # Check if we've already analyzed this exact content
        existing = db.query(models.Analysis).filter(
            models.Analysis.content_hash == content_hash,
            models.Analysis.input_type == "text"
        ).first()
        
        if existing and existing.created_at:
            logger.info(f"Using cached analysis for text (hash: {content_hash[:8]})")
            return schemas.TextAnalysisResponse(
                id=existing.id,
                risk_score=existing.risk_score,
                risk_level=existing.risk_level,
                red_flags=existing.red_flags or [],
                recommendations=existing.recommendations or [],
                explanation=existing.explanation or "",
                confidence_score=existing.confidence_score or 0.85,
                response_time_ms=existing.response_time_ms or 0,
            )
        
        # Use advanced ML pipeline
        logger.info(f"Starting advanced text analysis (length: {len(request.text)})")
        pipeline = get_pipeline()
        analysis_result = pipeline.analyze_sync(request.text)
        
        # Extract results
        risk_score = analysis_result.get('risk_score', 50.0)
        risk_level = analysis_result.get('risk_level', 'UNKNOWN')
        red_flags = analysis_result.get('red_flags', [])
        recommendations = analysis_result.get('recommendations', [])
        explanation = analysis_result.get('explanation', '')
        confidence_score = analysis_result.get('confidence_score', 0.5)
        response_time_ms = analysis_result.get('response_time_ms', 0)
        
        logger.info(
            f"Analysis complete: {risk_level} ({risk_score:.1f}%) "
            f"confidence: {confidence_score:.2f} "
            f"time: {response_time_ms}ms"
        )
        
        # Store in database
        db_analysis = models.Analysis(
            input_type="text",
            content_hash=content_hash,
            risk_score=risk_score,
            risk_level=risk_level,
            red_flags=red_flags,
            recommendations=recommendations,
            explanation=explanation,
            content_preview=request.text[:500],
            response_time_ms=response_time_ms,
            confidence_score=confidence_score,
            model_version="advanced-v1.0"
        )
        db.add(db_analysis)
        db.commit()
        db.refresh(db_analysis)
        
        return schemas.TextAnalysisResponse(
            id=db_analysis.id,
            risk_score=risk_score,
            risk_level=risk_level,
            red_flags=red_flags,
            recommendations=recommendations,
            explanation=explanation,
            confidence_score=confidence_score,
            response_time_ms=response_time_ms,
        )
    
    except Exception as e:
        logger.error(f"Error in advanced text analysis: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/pipeline/info")
async def get_pipeline_info():
    """
    Get information about the analysis pipeline.
    
    **Returns:**
    - Pipeline components
    - Model information
    - Feature details
    - Weights and configuration
    """
    try:
        pipeline = get_pipeline()
        info = pipeline.get_pipeline_info()
        cache_info = pipeline.get_cache_info()
        
        return {
            'pipeline': info,
            'cache': cache_info,
            'status': 'operational'
        }
    except Exception as e:
        logger.error(f"Error getting pipeline info: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/pipeline/clear-cache")
async def clear_pipeline_cache():
    """Clear the analysis cache"""
    try:
        pipeline = get_pipeline()
        pipeline.clear_cache()
        return {'status': 'success', 'message': 'Cache cleared'}
    except Exception as e:
        logger.error(f"Error clearing cache: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/text/detailed")
async def analyze_text_detailed(
    request: schemas.TextAnalysisRequest,
    db: Session = Depends(get_db)
):
    """
    Detailed text analysis with model breakdowns and feature importance.
    
    **Additional details provided:**
    - Individual model scores (DistilBERT, Random Forest)
    - Top risk features with explanations
    - Model confidence levels
    - Feature weights and combinations
    """
    try:
        pipeline = get_pipeline()
        analysis_result = pipeline.analyze_sync(request.text)
        
        # Add model breakdown details
        return {
            **analysis_result,
            'analysis_method': 'Advanced ML Ensemble',
            'models': {
                'distilbert': {
                    'score': analysis_result.get('model_breakdown', {}).get('distilbert_score', 0),
                    'weight': 0.4,
                    'description': 'Sentiment classification model'
                },
                'random_forest': {
                    'score': analysis_result.get('model_breakdown', {}).get('random_forest_score', 0),
                    'weight': 0.6,
                    'description': 'Feature-based scam detection'
                }
            },
            'features_analyzed': len(get_pipeline().feature_extractor.feature_names)
        }
    
    except Exception as e:
        logger.error(f"Error in detailed analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/text/batch")
async def analyze_text_batch(
    texts: list[schemas.TextAnalysisRequest],
    db: Session = Depends(get_db)
):
    """
    Analyze multiple texts in batch.
    
    **Useful for:**
    - Scanning multiple messages at once
    - Processing conversations
    - Bulk content review
    
    **Returns:** List of analysis results
    """
    try:
        if len(texts) > 100:
            raise HTTPException(
                status_code=400,
                detail="Batch size limited to 100 items"
            )
        
        pipeline = get_pipeline()
        results = []
        
        for text_request in texts:
            result = pipeline.analyze_sync(text_request.text)
            results.append(result)
        
        return {
            'total': len(results),
            'high_risk_count': sum(1 for r in results if r['risk_level'] == 'HIGH'),
            'medium_risk_count': sum(1 for r in results if r['risk_level'] == 'MEDIUM'),
            'low_risk_count': sum(1 for r in results if r['risk_level'] == 'LOW'),
            'results': results
        }
    
    except Exception as e:
        logger.error(f"Error in batch analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/text/compare")
async def compare_models(
    request: schemas.TextAnalysisRequest
):
    """
    Compare predictions from different models for the same text.
    
    **Shows:**
    - DistilBERT prediction
    - Random Forest prediction
    - Ensemble prediction
    - Model agreement/disagreement
    """
    try:
        from model_manager import (
            get_distilbert_prediction,
            get_random_forest_prediction,
            get_ensemble_prediction
        )
        
        # Get individual predictions
        distilbert_score, distilbert_label = get_distilbert_prediction(request.text)
        rf_score, rf_probs = get_random_forest_prediction(request.text)
        ensemble_score, ensemble_info = get_ensemble_prediction(request.text)
        
        return {
            'models': {
                'distilbert': {
                    'score': float(distilbert_score),
                    'label': distilbert_label,
                    'weight': 0.4
                },
                'random_forest': {
                    'score': float(rf_score),
                    'label': 'high_risk' if rf_score > 0.5 else 'low_risk',
                    'weight': 0.6
                },
                'ensemble': {
                    'score': float(ensemble_score),
                    'label': 'high_risk' if ensemble_score > 0.5 else 'low_risk',
                    'weight': 1.0
                }
            },
            'agreement': {
                'all_agree': (distilbert_score > 0.5) == (rf_score > 0.5),
                'distilbert_rf_agreement': abs(distilbert_score - rf_score) < 0.2,
                'consensus': ensemble_score
            },
            'details': ensemble_info
        }
    
    except Exception as e:
        logger.error(f"Error comparing models: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
