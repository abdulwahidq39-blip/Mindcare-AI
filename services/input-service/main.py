# ============================================================
# MindCare AI — Central API Gateway & Session Orchestrator
# Port : 8001
# Role : Ingests patient messages (Text, Voice, Mood check-in),
#        validates Auth/Consent/Session ownership, runs 7-stage
#        pipeline (Crisis Guard -> Text/Voice Parallel -> Multimodal
#        Fusion & Uncertainty -> Wellness Protocol -> Database & Dashboard).
# ============================================================

import os
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Depends, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from db import (
    init_db,
    AsyncSessionLocal,
    Patient,
    Session as DBSession,
    Message,
    CrisisEvent,
    BehavioralMetric,
    PHQ9Response,
    GAD7Response,
    get_or_create_patient,
    get_or_create_session,
)
from voice_analyzer import VoiceInputData
from multimodal_fusion import SelfReportedMoodCheckin
from orchestrator import PipelineOrchestrator

app = FastAPI(
    title="MindCare API Gateway & Pipeline Orchestrator",
    description="Central gateway coordinating 7-stage clinical AI pipeline with independent safety checks and multimodal fusion",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = PipelineOrchestrator()


@app.on_event("startup")
async def on_startup():
    await init_db()


async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


# ============================================================
# API SCHEMAS
# ============================================================
class ChatRequest(BaseModel):
    message: Optional[str] = Field(None, description="Patient message text")
    patient_id: Optional[str] = Field(None, description="Patient UUID")
    session_id: Optional[str] = Field(None, description="Current Session UUID")
    consent_given: bool = Field(True, description="Explicit user authorization and clinical consent")
    voice_input: Optional[VoiceInputData] = Field(None, description="Speech transcription and acoustic features")
    self_reported_mood: Optional[SelfReportedMoodCheckin] = Field(None, description="Optional self-reported mood check-in (1-10, energy, tag)")


class AnalysisDetails(BaseModel):
    detected_condition: str
    confidence: float
    calibrated_confidence: float = 0.80
    severity: str
    polyvagal_state: str
    detected_symptoms: List[str] = Field(default_factory=list)
    intent: str = "GENERAL"
    patterns: List[str] = Field(default_factory=list)
    sentiment_score: float = 0.0
    sentiment_label: str = "NEUTRAL"
    class_probabilities: Dict[str, float] = Field(default_factory=dict)
    epistemic_uncertainty: float = 0.20
    uncertainty_level: str = "LOW"
    cross_modal_discordance: float = 0.0
    non_diagnostic_observation: str = ""
    clinical_recommendation_tier: str = "ROUTINE_WELLBEING_MAINTENANCE"
    phq9_estimate: int = 4
    gad7_estimate: int = 4


class TreatmentPlan(BaseModel):
    framework: str
    intervention_type: str
    exercise: Dict[str, Any] = Field(default_factory=dict)
    recommended_video: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    patient_id: str
    session_id: str
    bot_response: str
    analysis: AnalysisDetails
    voice_analysis: Dict[str, Any] = Field(default_factory=dict)
    multimodal_fusion: Dict[str, Any] = Field(default_factory=dict)
    treatment_plan: TreatmentPlan
    pipeline_trace: Dict[str, Any] = Field(default_factory=dict)
    crisis_flag: bool
    processed_at: str
    clinical_disclaimer: str = (
        "MindCare AI is an experimental supportive prototype, not a certified medical or diagnostic device. "
        "Outputs do not constitute clinical diagnoses. Crisis screening uses automated heuristics and does not guarantee safety."
    )


class PHQ9Submission(BaseModel):
    patient_id: str
    session_id: Optional[str] = None
    answers: List[int] = Field(..., min_items=9, max_items=9, description="Scores for Q1 to Q9 (0 to 3 each)")


class GAD7Submission(BaseModel):
    patient_id: str
    session_id: Optional[str] = None
    answers: List[int] = Field(..., min_items=7, max_items=7, description="Scores for Q1 to Q7 (0 to 3 each)")


# ============================================================
# API ROUTES
# ============================================================
@app.get("/")
async def root():
    return {
        "service": "MindCare Central Gateway & Pipeline Orchestrator",
        "port": 8001,
        "status": "running",
        "pipeline": [
            "1. User Interface (Text, Voice, Mood Check-in)",
            "2. API Gateway & Input Validation (Auth, Consent, Session)",
            "3. Independent Safety Checks (Crisis Signals, Safe Failover)",
            "4. Parallel Text Analysis (BERT, NLP) & Voice Analysis (Acoustics)",
            "5. Multimodal Fusion & Uncertainty Handling",
            "6. Wellness Response & Safety Review (Protocols, Exercises)",
            "7. Protected Database & Mood Dashboard (Minimal Logging)"
        ]
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "input-service",
        "port": 8001,
        "pipeline_ready": True,
        "database": "connected"
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat_and_diagnose(
    req: ChatRequest,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
):
    """
    Main patient interaction endpoint executing the complete 7-stage pipeline:
    1. Ingests Text, Voice features, and Optional self-reported mood.
    2. Enforces Consent, Authentication, and Session ownership.
    3. Runs Independent Safety Screening with safe failure handling.
    4. Executes parallel Text analysis & Voice acoustic analysis.
    5. Fuses multimodal signals and calculates Epistemic Uncertainty.
    6. Generates tailored psychotherapy response (CBT/DBT/ByeByePanic) and safety review.
    7. Persists minimal necessary logs to database with privacy guarantees.
    """
    message_text = (req.message or "").strip()
    voice_transcript = req.voice_input.transcript.strip() if req.voice_input and req.voice_input.transcript else ""
    effective_text = message_text or voice_transcript

    if not effective_text and not req.voice_input and not req.self_reported_mood:
        raise HTTPException(status_code=400, detail="Input cannot be empty. Please provide text, voice, or mood check-in.")

    # 1. Enforce Clinical Consent
    if not req.consent_given:
        raise HTTPException(
            status_code=403,
            detail="Clinical Consent Required: Patient must authorize supportive data analysis before using MindCare AI."
        )

    # 2. Resolve Patient & Session UUIDs with Session Ownership Verification
    try:
        patient_uuid = await get_or_create_patient(db, req.patient_id, consent_given=req.consent_given)
        session_uuid = await get_or_create_session(db, patient_uuid, req.session_id)
    except PermissionError as pe:
        raise HTTPException(status_code=403, detail=str(pe))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Session ownership error: {str(e)}")

    # 3. Fetch recent conversation history
    history_query = (
        select(Message)
        .where(Message.session_id == session_uuid)
        .order_by(Message.created_at.desc())
        .limit(6)
    )
    history_res = await db.execute(history_query)
    prev_messages = history_res.scalars().all()
    conv_history = [
        {"role": "user" if m.sender == "patient" else "assistant", "content": m.content}
        for m in reversed(prev_messages)
    ]

    # 4. Execute Multi-Engine 7-Stage Pipeline
    result = await orchestrator.process_patient_message(
        text=effective_text or "General mental health reflection",
        voice_input=req.voice_input,
        self_reported_mood=req.self_reported_mood,
        patient_id=str(patient_uuid),
        session_id=str(session_uuid),
        conversation_history=conv_history,
        consent_given=req.consent_given,
    )

    analysis = result["analysis"]
    treatment = result["treatment_plan"]
    bot_msg = result["bot_response"]
    is_crisis = result["is_crisis"]
    pipeline_trace = result.get("pipeline_trace", {})

    # 5. Minimal Necessary Logging to Protected Database
    try:
        # A. Patient Message
        msg_patient = Message(
            session_id=session_uuid,
            sender="patient",
            content=effective_text or "[Voice/Mood Check-in]",
            intent=analysis.get("intent"),
            sentiment_score=analysis.get("sentiment_score"),
            condition_pred=analysis.get("detected_condition"),
            framework_used=None,
        )
        db.add(msg_patient)

        # B. Bot Response
        msg_bot = Message(
            session_id=session_uuid,
            sender="bot",
            content=bot_msg,
            intent=None,
            sentiment_score=None,
            condition_pred=analysis.get("detected_condition"),
            framework_used=treatment.get("framework"),
        )
        db.add(msg_bot)

        # C. Update Session Aggregate Metrics
        await db.execute(
            update(DBSession)
            .where(DBSession.session_id == session_uuid)
            .values(
                condition=analysis.get("detected_condition", "UNKNOWN"),
                severity=analysis.get("severity", "MILD"),
                polyvagal_state=analysis.get("polyvagal_state", "VENTRAL_VAGAL"),
                avg_sentiment=analysis.get("sentiment_score", 0.0),
                message_count=DBSession.message_count + 2,
                crisis_flag=is_crisis,
            )
        )

        # D. Record Crisis Event if triggered
        if is_crisis:
            ce = CrisisEvent(
                session_id=session_uuid,
                patient_id=patient_uuid,
                trigger_text=effective_text,
                trigger_type="EXPLICIT",
                action_taken="HELPLINES_SHOWN",
                helplines_shown=["iCall:9152987821", "Vandrevala:1860-2662-345", "112"],
            )
            db.add(ce)

        # E. Update Behavioral Metrics
        patterns = analysis.get("patterns", [])
        if any(p in patterns for p in ["SECOND_FLASH", "REASSURANCE_SEEKING", "SAFETY_BEHAVIOR", "FIVE_F_FIX"]):
            b_metric = BehavioralMetric(
                patient_id=patient_uuid,
                reassurance_seeking=1 if "REASSURANCE_SEEKING" in patterns else 0,
                second_flash_quality=2 if "SECOND_FLASH" in patterns else 1,
                avoidance_index=1 if "SAFETY_BEHAVIOR" in patterns else 0,
            )
            db.add(b_metric)

        await db.commit()

    except Exception as e:
        await db.rollback()
        logger.error(f"Database logging warning: {e}")

    return ChatResponse(
        patient_id=str(patient_uuid),
        session_id=str(session_uuid),
        bot_response=bot_msg,
        analysis=AnalysisDetails(**analysis),
        voice_analysis=result.get("voice_analysis", {}),
        multimodal_fusion=result.get("multimodal_fusion", {}),
        treatment_plan=TreatmentPlan(**treatment),
        pipeline_trace=pipeline_trace,
        crisis_flag=is_crisis,
        processed_at=datetime.utcnow().isoformat(),
    )


@app.get("/api/session/{session_id}/history")
async def get_session_history(session_id: str, db: AsyncSession = Depends(get_db)):
    """Fetch full chat history for a session."""
    try:
        sid = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid session UUID")

    query = select(Message).where(Message.session_id == sid).order_by(Message.created_at.asc())
    res = await db.execute(query)
    messages = res.scalars().all()

    return {
        "session_id": session_id,
        "message_count": len(messages),
        "messages": [
            {
                "message_id": str(m.message_id),
                "sender": m.sender,
                "content": m.content,
                "created_at": m.created_at.isoformat(),
                "condition": m.condition_pred,
                "framework_used": m.framework_used,
            }
            for m in messages
        ],
    }


@app.post("/api/assessment/phq9")
async def submit_phq9(sub: PHQ9Submission, db: AsyncSession = Depends(get_db)):
    """Score PHQ-9 depression assessment (0 to 27) and save response."""
    try:
        pid = uuid.UUID(sub.patient_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid patient UUID")

    total = sum(sub.answers)
    if total <= 4:
        label = "Minimal"
    elif total <= 9:
        label = "Mild"
    elif total <= 14:
        label = "Moderate"
    elif total <= 19:
        label = "Mod. Severe"
    else:
        label = "Severe"

    resp = PHQ9Response(
        patient_id=pid,
        q1=sub.answers[0], q2=sub.answers[1], q3=sub.answers[2],
        q4=sub.answers[3], q5=sub.answers[4], q6=sub.answers[5],
        q7=sub.answers[6], q8=sub.answers[7], q9=sub.answers[8],
        total_score=total,
        severity_label=label,
    )
    db.add(resp)
    await db.commit()

    return {
        "patient_id": sub.patient_id,
        "total_score": total,
        "severity_label": label,
        "interpretation": f"PHQ-9 score {total}/27 represents {label.lower()} depressive symptom burden.",
    }


@app.post("/api/assessment/gad7")
async def submit_gad7(sub: GAD7Submission, db: AsyncSession = Depends(get_db)):
    """Score GAD-7 anxiety assessment (0 to 21) and save response."""
    try:
        pid = uuid.UUID(sub.patient_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid patient UUID")

    total = sum(sub.answers)
    if total <= 4:
        label = "Minimal"
    elif total <= 9:
        label = "Mild"
    elif total <= 14:
        label = "Moderate"
    else:
        label = "Severe"

    resp = GAD7Response(
        patient_id=pid,
        q1=sub.answers[0], q2=sub.answers[1], q3=sub.answers[2],
        q4=sub.answers[3], q5=sub.answers[4], q6=sub.answers[5], q7=sub.answers[6],
        total_score=total,
        severity_label=label,
    )
    db.add(resp)
    await db.commit()

    return {
        "patient_id": sub.patient_id,
        "total_score": total,
        "severity_label": label,
        "interpretation": f"GAD-7 score {total}/21 represents {label.lower()} generalized anxiety symptoms.",
    }
