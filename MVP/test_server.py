"""
ScamShield AI - Standalone test server for the Text Analysis Pipeline.

This lets you verify the ML pipeline works BEFORE wiring it into your
existing main FastAPI app. Run it on its own port:

    pip install -r requirements.txt
    uvicorn test_server:app --reload --port 8001

Then visit http://localhost:8001/docs and try POST /analyze/text.

Once confirmed working, copy text_analysis_router.py, model_manager.py,
rf_classifier.py, bert_classifier.py, and feature_extractor.py into your
existing backend folder and include the router in your main.py:

    from text_analysis_router import router as text_router
    app.include_router(text_router)
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from text_analysis_router import router as text_router

app = FastAPI(title="ScamShield AI - Text Analysis Pipeline (standalone test)")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(text_router)


@app.get("/")
async def root():
    return {"status": "ok", "service": "ScamShield AI Text Analysis Pipeline"}
