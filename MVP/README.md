# ScamShield AI — Text Analysis Pipeline

Production-ready DistilBERT + Random Forest ensemble for scam/phishing text
detection, with red-flag extraction and Gemini-powered explanations.

## Files

| File | Purpose |
|---|---|
| `feature_extractor.py` | Hand-crafted features (urgency, threats, URLs, etc.) + red-flag detector |
| `rf_classifier.py` | Random Forest model with a built-in 50-sample seed dataset (auto-trains on first run) |
| `bert_classifier.py` | DistilBERT wrapper. Uses real transformer inference if `torch`/`transformers` are installed; otherwise falls back to a calibrated heuristic scorer so the app still works without GPU/heavy deps |
| `model_manager.py` | Combines RF (60%) + BERT (40%) into the final risk score, generates explanations (Gemini if `GEMINI_API_KEY` is set, else template-based) |
| `text_analysis_router.py` | FastAPI router exposing `POST /analyze/text` and `GET /analyze/text/diagnostics` |
| `test_server.py` | Standalone FastAPI app to test the pipeline before merging into your main backend |
| `requirements.txt` | Dependencies |

## How the ensemble works

```
text → extract_features() ─────────────┐
                                        ▼
                              RandomForestClassifier → P(scam)_rf
text → BertScamClassifier ─────────────┐
                                        ▼
                              DistilBERT/fallback   → P(scam)_bert

risk_score = (P(scam)_rf * 0.6 + P(scam)_bert * 0.4) * 100

risk_score > 70  → HIGH
risk_score > 30  → MEDIUM
else             → LOW
```

## Quick start (standalone test)

```bash
pip install -r requirements.txt
uvicorn test_server:app --reload --port 8001
```

Visit `http://localhost:8001/docs` and try:

```json
POST /analyze/text
{
  "text": "Your bank account will be blocked unless you verify immediately at: https://fake-bank-verify.xyz"
}
```

Expected response shape:

```json
{
  "risk_score": 75.1,
  "risk_level": "HIGH",
  "red_flags": [
    "Urgency language pressuring immediate action",
    "Threat of account suspension or legal action",
    "Suspicious URL with unusual domain extension"
  ],
  "recommendations": [
    "Do NOT click any links or download attachments in this message",
    "..."
  ],
  "explanation": "This message scores 75.1/100, indicating a very high likelihood of being a scam...",
  "confidence_score": 0.8,
  "model_breakdown": {
    "random_forest_score": 80.0,
    "distilbert_score": 67.6,
    "bert_mode": "fallback",
    "ensemble_weights": {"random_forest": 0.6, "distilbert": 0.4}
  },
  "response_time_ms": 12.4
}
```

## Integrating into your existing backend

You already have `main.py`, `routers/analyze.py`, etc. To wire this in:

1. Copy these 5 files into your backend project root (or a `ml/` subfolder,
   adjusting imports accordingly):
   `feature_extractor.py`, `rf_classifier.py`, `bert_classifier.py`,
   `model_manager.py`, `text_analysis_router.py`

2. In your `main.py`, replace/merge your current text endpoint:

   ```python
   from text_analysis_router import router as text_router
   app.include_router(text_router)
   ```

   If you already have a `/analyze/text` route in `routers/analyze.py`,
   either remove that one or change this router's prefix to avoid a clash.

3. (Optional) Enable real DistilBERT inference:

   ```bash
   pip install torch transformers
   ```

   Without this, the BERT component automatically uses a calibrated
   keyword/heuristic fallback — the app still works, just with the
   semantic-understanding boost disabled.

4. (Optional) Enable Gemini explanations:

   ```bash
   pip install google-generativeai
   export GEMINI_API_KEY=your_key_here
   ```

   Without this, explanations are generated from a clear template instead.

5. To persist the trained RF model across restarts, the model auto-saves to
   `./models/rf_model.pkl` on first run and loads from there afterward.
   Delete that file to force retraining (e.g. after editing `SEED_DATA`).

## Improving accuracy before the demo

The RF model ships with ~50 labelled examples so it works immediately, but
accuracy will improve a lot if you add more real examples. Just append to
`SEED_DATA` in `rf_classifier.py`:

```python
SEED_DATA.append(("your scam text here", 1))   # 1 = scam
SEED_DATA.append(("your legit text here", 0))  # 0 = legitimate
```

Then delete `models/rf_model.pkl` and restart — it retrains automatically.
Aim for at least 100-200 examples (balanced between scam/legit) for solid
hackathon-demo accuracy.

## Notes

- `confidence_score` reflects how decisively the ensemble leaned toward its
  predicted class (closer to 1.0 = more confident).
- `model_breakdown` is included so you can show judges that the system is a
  genuine ensemble — both models' scores plus their weights are exposed.
- Everything runs on CPU; no GPU required, even with real DistilBERT loaded.
