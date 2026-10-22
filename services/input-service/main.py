# ============================================================
# MindCare AI — Central API Gateway & Session Orchestrator
# Port : 8001
# Role : Ingests patient messages, executes complete diagnostic
#        pipeline (Crisis -> NLP -> BERT Classifier -> Protocol Engine),
#        and records clinical metrics to PostgreSQL.
# ============================================================

import os
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from db import (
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
from orchestrator import PipelineOrchestrator

app = FastAPI(
    title="MindCare API Gateway & Treatment Orchestrator",
    description="Central gateway coordinating AI/ML diagnosis and evidence-based psychotherapy protocols",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = PipelineOrchestrator()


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
    message: str = Field(..., min_length=1, description="Patient message describing sensations, thoughts, or symptoms")
    patient_id: Optional[str] = Field(None, description="Patient UUID")
    session_id: Optional[str] = Field(None, description="Current Session UUID")


class AnalysisDetails(BaseModel):
    detected_condition: str
    confidence: float
    severity: str
    polyvagal_state: str
    detected_symptoms: List[str] = Field(default_factory=list)
    intent: str = "GENERAL"
    patterns: List[str] = Field(default_factory=list)
    sentiment_score: float = 0.0
    sentiment_label: str = "NEUTRAL"
    class_probabilities: Dict[str, float] = Field(default_factory=dict)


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
    treatment_plan: TreatmentPlan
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
        "service": "MindCare Central Gateway",
        "port": 8001,
        "status": "running",
        "pipeline": "Input -> Crisis Guard (8005) -> NLP Engine (8002) + BERT Classifier (8003) -> Protocol Engine (8004) -> PostgreSQL (5432)"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "input-service",
        "port": 8001,
        "database": "connected"
    }


@app.post("/api/chat", response_model=ChatResponse)
async def chat_and_diagnose(req: ChatRequest, db: AsyncSession = Depends(get_db)):
    """
    Main patient interaction endpoint.
    1. Analyzes condition & symptoms accurately using BERT Classifier & NLP Engine.
    2. Runs crisis safety screening.
    3. Generates targeted evidence-based treatment (CBT/DBT/ByeByePanic).
    4. Records session history and clinical metrics to PostgreSQL.
    """
    if not req.message.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty.")

    # 1. Resolve Patient & Session UUIDs
    try:
        patient_uuid = await get_or_create_patient(db, req.patient_id)
        session_uuid = await get_or_create_session(db, patient_uuid, req.session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database session error: {str(e)}")

    # 2. Fetch recent conversation history for context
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

    # 3. Execute Multi-Service Pipeline
    result = await orchestrator.process_patient_message(
        text=req.message,
        patient_id=str(patient_uuid),
        session_id=str(session_uuid),
        conversation_history=conv_history,
    )

    analysis = result["analysis"]
    treatment = result["treatment_plan"]
    bot_msg = result["bot_response"]
    is_crisis = result["is_crisis"]

    # 4. Save to Database
    try:
        # A. Record Patient Message
        msg_patient = Message(
            session_id=session_uuid,
            sender="patient",
            content=req.message,
            intent=analysis.get("intent"),
            sentiment_score=analysis.get("sentiment_score"),
            condition_pred=analysis.get("detected_condition"),
            framework_used=None,
        )
        db.add(msg_patient)

        # B. Record Bot Response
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

        # C. Update Session Stats
        framework_name = treatment.get("framework", "Supportive")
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
                trigger_text=req.message,
                trigger_type="EXPLICIT",
                action_taken="HELPLINES_SHOWN",
                helplines_shown=["iCall:9152987821", "Vandrevala:1860-2662-345", "112"],
            )
            db.add(ce)

        # E. Update Behavioral Metrics (Table 8)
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
        raise HTTPException(status_code=500, detail=f"Database recording error: {str(e)}")

    return ChatResponse(
        patient_id=str(patient_uuid),
        session_id=str(session_uuid),
        bot_response=bot_msg,
        analysis=AnalysisDetails(**analysis),
        treatment_plan=TreatmentPlan(**treatment),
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
        label = "MINIMAL"
    elif total <= 9:
        label = "MILD"
    elif total <= 14:
        label = "MODERATE"
    elif total <= 19:
        label = "MOD_SEVERE"
    else:
        label = "SEVERE"

    resp = PHQ9Response(
        patient_id=pid,
        q1=sub.answers[0], q2=sub.answers[1], q3=sub.answers[2],
        q4=sub.answers[3], q5=sub.answers[4], q6=sub.answers[5],
        q7=sub.answers[6], q8=sub.answers[7], q9=sub.answers[8],
        total_score=total,
        severity_label=label,
    )
    db.add(resp)

    if sub.session_id:
        try:
            sid = uuid.UUID(sub.session_id)
            await db.execute(update(DBSession).where(DBSession.session_id == sid).values(phq9_score=total))
        except ValueError:
            pass

    await db.commit()
    return {"total_score": total, "severity_label": label, "clinical_interpretation": f"PHQ-9 score of {total} indicates {label} depression."}


@app.post("/api/assessment/gad7")
async def submit_gad7(sub: GAD7Submission, db: AsyncSession = Depends(get_db)):
    """Score GAD-7 anxiety assessment (0 to 21) and save response."""
    try:
        pid = uuid.UUID(sub.patient_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid patient UUID")

    total = sum(sub.answers)
    if total <= 4:
        label = "MINIMAL"
    elif total <= 9:
        label = "MILD"
    elif total <= 14:
        label = "MODERATE"
    else:
        label = "SEVERE"

    resp = GAD7Response(
        patient_id=pid,
        q1=sub.answers[0], q2=sub.answers[1], q3=sub.answers[2],
        q4=sub.answers[3], q5=sub.answers[4], q6=sub.answers[5],
        q7=sub.answers[6],
        total_score=total,
        severity_label=label,
    )
    db.add(resp)

    if sub.session_id:
        try:
            sid = uuid.UUID(sub.session_id)
            await db.execute(update(DBSession).where(DBSession.session_id == sid).values(gad7_score=total))
        except ValueError:
            pass

    await db.commit()
    return {"total_score": total, "severity_label": label, "clinical_interpretation": f"GAD-7 score of {total} indicates {label} anxiety."}


# ============================================================
# MAIN ENTRYPOINT
# ============================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=False)

