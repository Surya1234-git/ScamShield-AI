from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/report", tags=["reporting"])

class ScamReport(BaseModel):
    text: str
    risk_score: float
    red_flags: list
    user_email: str
    timestamp: str

# Mock database (in production, use PostgreSQL)
scam_reports = []

@router.post("/scam")
async def report_scam(report: ScamReport):
    """
    Endpoint to receive scam reports from frontend
    """
    try:
        # Save report
        scam_reports.append({
            "id": len(scam_reports) + 1,
            "text": report.text,
            "risk_score": report.risk_score,
            "red_flags": report.red_flags,
            "user_email": report.user_email,
            "timestamp": datetime.now().isoformat(),
            "status": "reported"
        })
        
        # In production: Send to authorities API, email, database, etc.
        print(f"Scam reported: {report.text[:50]}...")
        
        return {
            "success": True,
            "message": "✅ Scam reported successfully! Thank you for helping others.",
            "report_id": scam_reports[-1]["id"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/stats")
async def get_report_stats():
    """Get scam report statistics"""
    return {
        "total_reports": len(scam_reports),
        "high_risk_reports": len([r for r in scam_reports if r["risk_score"] > 70]),
        "recent_reports": scam_reports[-5:]
    }