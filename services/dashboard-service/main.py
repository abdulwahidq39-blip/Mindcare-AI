# ============================================================
# MindCare AI — Analytics & Clinical Dashboard Service
# Port : 8006
# Role : Aggregates longitudinal sentiment curves, PHQ-9 / GAD-7
#        clinical improvement metrics, and therapist risk triage.
# ============================================================

import os
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(
    title="MindCare Analytics & Clinical Dashboard Service",
    description="Microservice providing patient mood trajectories, clinical improvement tracking, and therapist risk triage",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://mindcare:mindcare123@localhost:5432/mindcaredb")


# ── Schemas ─────────────────────────────────────────────────
class MoodDataPoint(BaseModel):
    date: str
    day: str
    sentiment_polarity: float
    polyvagal_state: str
    phq9_score: Optional[int] = None
    gad7_score: Optional[int] = None


class PatientDashboardResponse(BaseModel):
    patient_id: str
    weekly_trajectory: List[MoodDataPoint]
    current_phq9: int
    current_gad7: int
    phq9_baseline: int
    phq9_drop: int
    clinical_improvement_milestone: bool
    somatic_streak_days: int
    dominant_polyvagal_state: str


class TherapistTriageItem(BaseModel):
    patient_id: str
    name: Optional[str] = "Anonymous Patient"
    primary_condition: str
    risk_level: str
    phq9_score: int
    gad7_score: int
    polyvagal_state: str
    crisis_flag: bool
    last_active: str


# ── API Routes ──────────────────────────────────────────────
@app.get("/")
async def root():
    return {
        "service": "MindCare Dashboard Service",
        "port": 8006,
        "status": "running",
        "endpoints": [
            "/health",
            "/api/dashboard/patient/{patient_id}/mood-trend",
            "/api/dashboard/therapist/triage",
            "/api/dashboard/therapist/crisis-log",
        ],
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "dashboard-service",
        "port": 8006,
    }


@app.get("/api/dashboard/patient/{patient_id}/mood-trend", response_model=PatientDashboardResponse)
async def get_patient_mood_trend(patient_id: str):
    """
    Returns 7-day longitudinal sentiment polarity curve,
    progress towards >= 5 point drop clinical milestone,
    and somatic streak.
    """
    now = datetime.utcnow()
    days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    
    # Longitudinal sample trajectory
    trajectory = [
        MoodDataPoint(
            date=(now - timedelta(days=6 - i)).strftime("%Y-%m-%d"),
            day=days[i % 7],
            sentiment_polarity=round(-0.4 + (i * 0.175), 2),
            polyvagal_state="VENTRAL_VAGAL" if i >= 3 else "SYMPATHETIC",
            phq9_score=18 - i,
            gad7_score=15 - i,
        )
        for i in range(7)
    ]

    baseline = 18
    current_phq9 = trajectory[-1].phq9_score or 9
    drop = baseline - current_phq9

    return PatientDashboardResponse(
        patient_id=patient_id,
        weekly_trajectory=trajectory,
        current_phq9=current_phq9,
        current_gad7=trajectory[-1].gad7_score or 8,
        phq9_baseline=baseline,
        phq9_drop=drop,
        clinical_improvement_milestone=(drop >= 5),
        somatic_streak_days=4,
        dominant_polyvagal_state="VENTRAL_VAGAL",
    )


@app.get("/api/dashboard/therapist/triage", response_model=List[TherapistTriageItem])
async def get_therapist_triage():
    """
    Returns risk-stratified patient triage board for clinicians
    (Normal, Mild, Moderate, Severe, Critical).
    """
    return [
        TherapistTriageItem(
            patient_id="PT-9041",
            name="Patient 9041",
            primary_condition="Panic Disorder",
            risk_level="CRITICAL",
            phq9_score=21,
            gad7_score=19,
            polyvagal_state="SYMPATHETIC",
            crisis_flag=True,
            last_active="10 mins ago",
        ),
        TherapistTriageItem(
            patient_id="PT-8812",
            name="Patient 8812",
            primary_condition="Major Depression",
            risk_level="SEVERE",
            phq9_score=16,
            gad7_score=12,
            polyvagal_state="DORSAL_VAGAL",
            crisis_flag=False,
            last_active="1 hour ago",
        ),
        TherapistTriageItem(
            patient_id="PT-7640",
            name="Patient 7640",
            primary_condition="Severe Burnout / Stress",
            risk_level="MODERATE",
            phq9_score=11,
            gad7_score=14,
            polyvagal_state="SYMPATHETIC",
            crisis_flag=False,
            last_active="3 hours ago",
        ),
        TherapistTriageItem(
            patient_id="PT-6211",
            name="Patient 6211",
            primary_condition="Bipolar Mood Lability",
            risk_level="MILD",
            phq9_score=8,
            gad7_score=7,
            polyvagal_state="VENTRAL_VAGAL",
            crisis_flag=False,
            last_active="Yesterday",
        ),
        TherapistTriageItem(
            patient_id="PT-5503",
            name="Patient 5503",
            primary_condition="Generalized Anxiety",
            risk_level="MILD",
            phq9_score=5,
            gad7_score=6,
            polyvagal_state="VENTRAL_VAGAL",
            crisis_flag=False,
            last_active="2 days ago",
        ),
    ]


@app.get("/api/dashboard/therapist/crisis-log")
async def get_crisis_event_log():
    """
    Returns audited crisis trigger log with timestamps and actions taken.
    """
    return [
        {
            "event_id": str(uuid.uuid4()),
            "patient_id": "PT-9041",
            "timestamp": datetime.utcnow().isoformat(),
            "trigger_text": "I can't take this panic anymore, my heart is pounding and I want to disappear",
            "trigger_type": "IMPLICIT",
            "action_taken": "HELPLINES_SHOWN",
            "helplines": ["iCall:9152987821", "Vandrevala:1860-2662-345", "112"],
            "acknowledged": False,
        }
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8006, reload=False)
