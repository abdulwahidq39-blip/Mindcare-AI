# ============================================================
# MindCare AI — Analytics & Clinical Dashboard Service
# Port : 8006
# Role : Aggregates longitudinal sentiment curves, PHQ-9 / GAD-7
#        clinical improvement metrics, and therapist risk triage.
# ============================================================

import os
import uuid
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("dashboard-service")

app = FastAPI(
    title="MindCare Analytics & Clinical Dashboard Service",
    description="Microservice providing patient mood trajectories, clinical improvement tracking, and therapist risk triage",
    version="2.0.0",
)

CORS_ORIGINS_RAW = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000")
ALLOWED_ORIGINS = [orig.strip() for orig in CORS_ORIGINS_RAW.split(",") if orig.strip()]
if "*" in ALLOWED_ORIGINS:
    ALLOWED_ORIGINS = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Database Connection setup
DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL or "localhost:5432" in DATABASE_URL:
    input_svc_db = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "input-service", "mindcare.db"))
    local_db = os.path.abspath(os.path.join(os.path.dirname(__file__), "mindcare.db"))
    db_file = input_svc_db if os.path.exists(input_svc_db) else local_db
    DATABASE_URL = f"sqlite+aiosqlite:///{db_file}"
    logger.info(f"Dashboard Service using SQLite database at: {db_file}")
else:
    if DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
    elif DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+asyncpg://", 1)

connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
engine = create_async_engine(DATABASE_URL, echo=False, connect_args=connect_args)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


# ── Schemas ─────────────────────────────────────────────────
class MoodDataPoint(BaseModel):
    date: str
    day: str
    sentiment_polarity: float
    polyvagal_state: str
    phq9_score: Optional[int] = None
    gad7_score: Optional[int] = None
    sleep_hours: Optional[float] = None
    stress_level: Optional[int] = None


class PatientDashboardResponse(BaseModel):
    patient_id: str
    weekly_trajectory: List[MoodDataPoint]
    current_phq9: Optional[int] = None
    current_gad7: Optional[int] = None
    phq9_baseline: Optional[int] = None
    phq9_drop: int = 0
    clinical_improvement_milestone: bool = False
    somatic_streak_days: int = 0
    dominant_polyvagal_state: str = "PENDING_CHECKIN"
    is_empty_state: bool = False
    empty_state_notice: Optional[str] = None
    is_demo_fixture: bool = False


class TherapistTriageItem(BaseModel):
    patient_id: str
    name: Optional[str] = "Anonymous Patient"
    primary_condition: str
    risk_level: str
    phq9_score: Optional[int] = None
    gad7_score: Optional[int] = None
    polyvagal_state: str
    crisis_flag: bool
    last_active: str
    is_demo_fixture: bool = False


# ── Database Helpers ────────────────────────────────────────
async def query_patient_real_data(patient_id: str):
    """
    Query real persisted daily mood logs and assessment records for the specified patient.
    """
    async with AsyncSessionLocal() as session:
        try:
            # 1. Query daily mood logs
            log_res = await session.execute(
                text("SELECT date, mood_score, sleep_hours, sleep_quality, stress_level FROM daily_mood_logs WHERE patient_id = :pid ORDER BY date DESC LIMIT 14"),
                {"pid": patient_id}
            )
            mood_rows = log_res.fetchall()

            # 2. Query latest PHQ-9 score
            phq_res = await session.execute(
                text("SELECT total_score, created_at FROM phq9_responses WHERE patient_id = :pid ORDER BY created_at DESC LIMIT 2"),
                {"pid": patient_id}
            )
            phq_rows = phq_res.fetchall()

            # 3. Query latest GAD-7 score
            gad_res = await session.execute(
                text("SELECT total_score, created_at FROM gad7_responses WHERE patient_id = :pid ORDER BY created_at DESC LIMIT 1"),
                {"pid": patient_id}
            )
            gad_rows = gad_res.fetchall()

            return {
                "mood_logs": mood_rows,
                "phq_rows": phq_rows,
                "gad_rows": gad_rows
            }
        except Exception as e:
            logger.warning(f"Database query error for patient {patient_id}: {e}")
            return None


# ── API Routes ──────────────────────────────────────────────
@app.get("/")
async def root():
    return {
        "service": "MindCare Dashboard Service",
        "port": 8006,
        "status": "running",
        "database_connected": True,
        "endpoints": [
            "/health",
            "/api/dashboard/patient/{patient_id}/mood-trend",
            "/api/dashboard/therapist/triage",
            "/api/dashboard/therapist/crisis-log",
        ],
    }


@app.get("/health")
async def health():
    db_ok = False
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            db_ok = True
    except Exception as e:
        logger.warning(f"Health DB check failed: {e}")

    return {
        "status": "healthy" if db_ok else "degraded",
        "service": "dashboard-service",
        "port": 8006,
        "database_connected": db_ok,
    }


@app.get("/api/dashboard/patient/{patient_id}/mood-trend", response_model=PatientDashboardResponse)
async def get_patient_mood_trend(
    patient_id: str,
    demo_fixture: bool = Query(False, description="Explicitly load synthetic development fixtures")
):
    """
    Returns authentic 7-day longitudinal sentiment polarity curve,
    progress towards clinical improvement milestone, and somatic streak from real persisted data.
    If no data exists, renders a transparent empty state rather than fabricated numbers.
    """
    real_data = await query_patient_real_data(patient_id)

    if real_data and (real_data["mood_logs"] or real_data["phq_rows"]):
        # Build authentic trajectory from real records
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        trajectory: List[MoodDataPoint] = []
        for row in reversed(real_data["mood_logs"][:7]):
            d_str = str(row[0])
            try:
                d_obj = datetime.strptime(d_str[:10], "%Y-%m-%d")
                day_name = days[d_obj.weekday()]
            except Exception:
                day_name = "Day"
            
            # Mood score 1-10 mapped to polarity -1.0 to 1.0
            mood_val = row[1] or 5
            polarity = round((mood_val - 5.5) / 4.5, 2)
            poly_state = "VENTRAL_VAGAL" if mood_val >= 6 else "SYMPATHETIC" if (row[4] or 1) >= 3 else "DORSAL_VAGAL"
            
            trajectory.append(MoodDataPoint(
                date=d_str[:10],
                day=day_name,
                sentiment_polarity=polarity,
                polyvagal_state=poly_state,
                sleep_hours=row[2],
                stress_level=row[4]
            ))

        # PHQ-9 Baseline & Drop
        current_phq9 = real_data["phq_rows"][0][0] if real_data["phq_rows"] else None
        baseline_phq9 = real_data["phq_rows"][-1][0] if len(real_data["phq_rows"]) > 1 else current_phq9
        phq9_drop = (baseline_phq9 - current_phq9) if (baseline_phq9 is not None and current_phq9 is not None) else 0

        current_gad7 = real_data["gad_rows"][0][0] if real_data["gad_rows"] else None

        return PatientDashboardResponse(
            patient_id=patient_id,
            weekly_trajectory=trajectory,
            current_phq9=current_phq9,
            current_gad7=current_gad7,
            phq9_baseline=baseline_phq9,
            phq9_drop=phq9_drop,
            clinical_improvement_milestone=(phq9_drop >= 5),
            somatic_streak_days=len(trajectory),
            dominant_polyvagal_state=trajectory[-1].polyvagal_state if trajectory else "VENTRAL_VAGAL",
            is_empty_state=False,
            is_demo_fixture=False
        )

    # If demo fixture explicitly requested for dev demonstration
    if demo_fixture:
        now = datetime.utcnow()
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        trajectory = [
            MoodDataPoint(
                date=(now - timedelta(days=6 - i)).strftime("%Y-%m-%d"),
                day=days[i % 7],
                sentiment_polarity=round(-0.4 + (i * 0.175), 2),
                polyvagal_state="VENTRAL_VAGAL" if i >= 3 else "SYMPATHETIC",
                phq9_score=18 - i,
                gad7_score=15 - i,
                sleep_hours=6.0 + (i * 0.25),
                stress_level=max(1, 4 - (i // 2))
            )
            for i in range(7)
        ]
        return PatientDashboardResponse(
            patient_id=patient_id,
            weekly_trajectory=trajectory,
            current_phq9=12,
            current_gad7=9,
            phq9_baseline=18,
            phq9_drop=6,
            clinical_improvement_milestone=True,
            somatic_streak_days=4,
            dominant_polyvagal_state="VENTRAL_VAGAL",
            is_empty_state=False,
            is_demo_fixture=True,
            empty_state_notice="Displaying seeded development fixture for interface demonstration."
        )

    # Truthful Transparent Empty State
    return PatientDashboardResponse(
        patient_id=patient_id,
        weekly_trajectory=[],
        current_phq9=None,
        current_gad7=None,
        phq9_baseline=None,
        phq9_drop=0,
        clinical_improvement_milestone=False,
        somatic_streak_days=0,
        dominant_polyvagal_state="AWAITING_INPUT",
        is_empty_state=True,
        empty_state_notice="No mood check-ins or assessment scores recorded yet for this patient. Please complete a daily check-in or assessment to view your longitudinal trajectory.",
        is_demo_fixture=False
    )


@app.get("/api/dashboard/therapist/triage", response_model=List[TherapistTriageItem])
async def get_therapist_triage(
    demo_fixtures: bool = Query(False, description="Set True to load clearly labelled development fixtures")
):
    """
    Returns risk-stratified patient triage board for clinicians
    (Critical, Severe, Moderate, Mild, Normal).
    """
    real_items: List[TherapistTriageItem] = []

    try:
        async with AsyncSessionLocal() as session:
            # Query recent sessions with severity or crisis flags
            res = await session.execute(
                text("""
                    SELECT s.patient_id, s.condition, s.severity, s.polyvagal_state, s.crisis_flag, s.started_at,
                           p.name
                    FROM sessions s
                    LEFT JOIN patients p ON s.patient_id = p.patient_id
                    WHERE s.started_at IS NOT NULL
                    ORDER BY s.started_at DESC LIMIT 10
                """)
            )
            rows = res.fetchall()
            for r in rows:
                real_items.append(TherapistTriageItem(
                    patient_id=str(r[0]),
                    name=r[6] or f"Patient {str(r[0])[:6]}",
                    primary_condition=r[1] or "Clinical Ingestion",
                    risk_level=r[2] or "MILD",
                    polyvagal_state=r[3] or "SYMPATHETIC",
                    crisis_flag=bool(r[4]),
                    last_active="Active recently",
                    is_demo_fixture=False
                ))
    except Exception as e:
        logger.warning(f"Error querying therapist triage: {e}")

    if real_items:
        return real_items

    if not demo_fixtures:
        return []

    # Clearly labelled development fixtures
    return [
        TherapistTriageItem(
            patient_id="PT-9041 [DEV_FIXTURE]",
            name="Simulated Patient 9041",
            primary_condition="Panic Disorder",
            risk_level="CRITICAL",
            phq9_score=21,
            gad7_score=19,
            polyvagal_state="SYMPATHETIC",
            crisis_flag=True,
            last_active="10 mins ago",
            is_demo_fixture=True
        ),
        TherapistTriageItem(
            patient_id="PT-8812 [DEV_FIXTURE]",
            name="Simulated Patient 8812",
            primary_condition="Major Depression",
            risk_level="SEVERE",
            phq9_score=16,
            gad7_score=12,
            polyvagal_state="DORSAL_VAGAL",
            crisis_flag=False,
            last_active="1 hour ago",
            is_demo_fixture=True
        ),
        TherapistTriageItem(
            patient_id="PT-7640 [DEV_FIXTURE]",
            name="Simulated Patient 7640",
            primary_condition="Severe Burnout / Stress",
            risk_level="MODERATE",
            phq9_score=11,
            gad7_score=14,
            polyvagal_state="SYMPATHETIC",
            crisis_flag=False,
            last_active="3 hours ago",
            is_demo_fixture=True
        )
    ]


@app.get("/api/dashboard/therapist/crisis-log")
async def get_crisis_event_log():
    """
    Returns audited crisis trigger log with timestamps and actions taken from database.
    """
    events = []
    try:
        async with AsyncSessionLocal() as session:
            res = await session.execute(
                text("SELECT event_id, patient_id, timestamp, trigger_text, trigger_type, action_taken, acknowledged FROM crisis_events ORDER BY timestamp DESC LIMIT 20")
            )
            rows = res.fetchall()
            for r in rows:
                events.append({
                    "event_id": str(r[0]),
                    "patient_id": str(r[1]),
                    "timestamp": r[2].isoformat() if hasattr(r[2], "isoformat") else str(r[2]),
                    "trigger_text": r[3],
                    "trigger_type": r[4],
                    "action_taken": r[5],
                    "acknowledged": bool(r[6]),
                })
    except Exception as e:
        logger.warning(f"Error querying crisis events: {e}")

    return events


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8006, reload=False)
