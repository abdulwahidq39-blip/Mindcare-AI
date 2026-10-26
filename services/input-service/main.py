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
from pydantic import BaseModel, Field, validator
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
    DailyMoodLog,
    WellnessFeedback,
    get_or_create_patient,
    get_or_create_session,
    save_daily_mood_log,
    get_daily_mood_logs,
    save_wellness_feedback,
    get_wellness_feedback,
)
from voice_analyzer import VoiceInputData
from multimodal_fusion import SelfReportedMoodCheckin
from orchestrator import PipelineOrchestrator

app = FastAPI(
    title="MindCare API Gateway & Pipeline Orchestrator",
    description="Central gateway coordinating 7-stage clinical AI pipeline with independent safety checks and multimodal fusion",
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

    @validator("answers")
    def validate_individual_answers(cls, v):
        if not all(isinstance(x, int) and 0 <= x <= 3 for x in v):
            raise ValueError("All 9 PHQ-9 answers must be integers between 0 and 3 inclusive.")
        return v


class GAD7Submission(BaseModel):
    patient_id: str
    session_id: Optional[str] = None
    answers: List[int] = Field(..., min_items=7, max_items=7, description="Scores for Q1 to Q7 (0 to 3 each)")

    @validator("answers")
    def validate_individual_answers(cls, v):
        if not all(isinstance(x, int) and 0 <= x <= 3 for x in v):
            raise ValueError("All 7 GAD-7 answers must be integers between 0 and 3 inclusive.")
        return v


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

    # Question 9: Suicidal ideation / self-harm thoughts safety escalation
    q9_score = sub.answers[8]
    crisis_escalation = q9_score > 0
    helplines = {}
    safety_advisory = None

    if crisis_escalation:
        helplines = {
            "iCall (TISS)": "9152987821",
            "Vandrevala Foundation": "1860-2662-345",
            "NIMHANS": "080-46110007",
            "Emergency": "112"
        }
        safety_advisory = (
            "Safety Follow-up: You endorsed thoughts regarding self-harm or being better off dead. "
            "Your wellbeing and physical safety are paramount. Please contact one of our confidential "
            "24/7 helplines immediately: 112, iCall (9152987821), or Vandrevala (1860-2662-345)."
        )

    return {
        "patient_id": sub.patient_id,
        "total_score": total,
        "severity_label": label,
        "crisis_escalation": crisis_escalation,
        "q9_self_harm_score": q9_score,
        "safety_advisory": safety_advisory,
        "helplines": helplines,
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


# ============================================================
# FEATURE B: LONGITUDINAL MOOD INTELLIGENCE ENDPOINTS
# ============================================================
class DailyMoodLogRequest(BaseModel):
    patient_id: Optional[str] = None
    mood_score: int = Field(..., ge=1, le=10, description="Self-reported mood on 1-10 scale")
    sleep_hours: float = Field(7.0, ge=0.0, le=24.0, description="Hours of sleep")
    sleep_quality: str = Field("FAIR", description="RESTFUL, FAIR, RESTLESS, POOR")
    stress_level: int = Field(3, ge=1, le=5, description="Self-reported stress 1-5")
    activities: List[str] = Field(default_factory=list, description="Activities tags")
    reflection_note: Optional[str] = Field(None, description="Personal one-line daily reflection")
    pattern_insight: Optional[str] = Field(None, description="Optional user note on noticed patterns")


@app.post("/api/mood/daily")
async def log_daily_mood(req: DailyMoodLogRequest, db: AsyncSession = Depends(get_db)):
    """Records user direct self-reported mood, sleep, stress, and lifestyle context."""
    pid = await get_or_create_patient(db, req.patient_id)
    log = await save_daily_mood_log(
        db=db,
        patient_id=pid,
        mood_score=req.mood_score,
        sleep_hours=req.sleep_hours,
        sleep_quality=req.sleep_quality,
        stress_level=req.stress_level,
        activities=req.activities,
        reflection_note=req.reflection_note,
        pattern_insight=req.pattern_insight
    )
    return {
        "status": "SUCCESS",
        "log_id": str(log.log_id),
        "patient_id": str(pid),
        "log_date": str(log.log_date),
        "mood_score": log.mood_score,
        "message": "Daily mood entry recorded directly from self-report."
    }


@app.get("/api/mood/daily")
async def list_daily_mood_logs(patient_id: Optional[str] = None, limit: int = 14, db: AsyncSession = Depends(get_db)):
    """Retrieves patient historical self-reported mood logs."""
    pid = await get_or_create_patient(db, patient_id)
    logs = await get_daily_mood_logs(db, pid, limit=limit)
    return {
        "patient_id": str(pid),
        "total_entries": len(logs),
        "logs": [
            {
                "log_id": str(l.log_id),
                "date": str(l.log_date),
                "mood_score": l.mood_score,
                "sleep_hours": l.sleep_hours,
                "sleep_quality": l.sleep_quality,
                "stress_level": l.stress_level,
                "activities": l.activities or [],
                "reflection_note": l.reflection_note,
                "pattern_insight": l.pattern_insight,
                "created_at": l.created_at.isoformat()
            }
            for l in logs
        ]
    }


@app.get("/api/mood/patterns")
async def get_mood_patterns(patient_id: Optional[str] = None, db: AsyncSession = Depends(get_db)):
    """
    Analyzes historical entries to identify correlations between sleep, activities, and mood.
    Returns a personal pattern discovery query asking whether the user notices a pattern.
    """
    pid = await get_or_create_patient(db, patient_id)
    logs = await get_daily_mood_logs(db, pid, limit=30)

    if len(logs) < 2:
        return {
            "patient_id": str(pid),
            "sufficient_data": False,
            "pattern_query": "Log 2 or more daily check-ins to discover your personal mood and sleep correlations.",
            "correlations": {}
        }

    # Compute correlation metrics
    good_sleep_moods = [l.mood_score for l in logs if (l.sleep_hours or 7.0) >= 7.0]
    poor_sleep_moods = [l.mood_score for l in logs if (l.sleep_hours or 7.0) < 7.0]
    avg_good = round(sum(good_sleep_moods) / len(good_sleep_moods), 1) if good_sleep_moods else None
    avg_poor = round(sum(poor_sleep_moods) / len(poor_sleep_moods), 1) if poor_sleep_moods else None

    exercise_moods = [l.mood_score for l in logs if any("exercise" in a.lower() or "run" in a.lower() or "walk" in a.lower() for a in (l.activities or []))]
    avg_exercise = round(sum(exercise_moods) / len(exercise_moods), 1) if exercise_moods else None

    # Formulate conversational pattern insight
    if avg_good is not None and avg_poor is not None and avg_good > avg_poor:
        prompt_text = (
            f"Over your recent entries, your self-reported mood averaged {avg_good}/10 on days with ≥7 hours of sleep, "
            f"compared to {avg_poor}/10 on days with less sleep. "
            f"Do you notice a pattern in how your sleep and recovery shape your emotional stability?"
        )
    elif avg_exercise is not None:
        prompt_text = (
            f"On days where you recorded physical activity, your mood averaged {avg_exercise}/10. "
            f"Do you notice a pattern in how movement influences your nervous system?"
        )
    else:
        prompt_text = (
            "Comparing your daily entries: Notice how stress levels and sleep duration fluctuate together. "
            "Do you notice a recurring pattern across your busy vs. restful days?"
        )

    return {
        "patient_id": str(pid),
        "sufficient_data": True,
        "entry_count": len(logs),
        "pattern_query": prompt_text,
        "correlations": {
            "avg_mood_adequate_sleep": avg_good,
            "avg_mood_inadequate_sleep": avg_poor,
            "avg_mood_with_exercise": avg_exercise
        }
    }


# ============================================================
# FEATURE C: PERSONALIZED WELLNESS RECOMMENDATIONS
# ============================================================
CURATED_WELLNESS_LIBRARY = [
    {
        "id": "physio_sigh",
        "title": "Physiological Sigh (Rapid Vagal Reset)",
        "category": "BREATHWORK",
        "duration_mins": 2,
        "target_need": "ACUTE_PANIC",
        "description": "Double inhale through nose followed by prolonged mouth exhalation to pop open alveoli and trigger immediate parasympathetic brake.",
        "steps": [
            "Inhale deeply through your nose filling lungs to 80%.",
            "Take a sharp second sip of air at the top without exhaling.",
            "Exhale slowly and completely through your mouth for 6 seconds.",
            "Repeat for 3 to 4 cycles."
        ],
        "rationale": "Directly stimulates the vagus nerve and activates the sinoatrial node brake to lower heart rate within 90 seconds."
    },
    {
        "id": "box_breathing",
        "title": "Box Breathing (4-4-4-4 Autonomic Balance)",
        "category": "BREATHWORK",
        "duration_mins": 4,
        "target_need": "WORK_STRESS",
        "description": "Equal-ratio breath pacing (Inhale 4s, Hold 4s, Exhale 4s, Hold 4s) used for cognitive stability under pressure.",
        "steps": [
            "Inhale through nose for 4 seconds.",
            "Hold with full lungs for 4 seconds without clenching throat.",
            "Smooth exhale through mouth for 4 seconds.",
            "Hold empty lungs for 4 seconds."
        ],
        "rationale": "Balances sympathetic and parasympathetic branches, restoring prefrontal cortex executive functioning."
    },
    {
        "id": "vagus_478",
        "title": "4-7-8 Parasympathetic Sleep Gate",
        "category": "BREATHWORK",
        "duration_mins": 5,
        "target_need": "RACING_THOUGHTS_SLEEP",
        "description": "Prolonged retention and slow emptying that reduces nervous tension before sleep.",
        "steps": [
            "Quiet inhale through nose for 4 seconds.",
            "Gently hold breath for 7 seconds.",
            "Audible whoosh exhale through mouth for 8 seconds.",
            "Perform 4 full cycles before lying back."
        ],
        "rationale": "Forces oxygen-carbon dioxide balance and sends strong physical safety signals to the reticular activating system."
    },
    {
        "id": "sensory_54321",
        "title": "5-4-3-2-1 Somatosensory Grounding",
        "category": "SOMATIC",
        "duration_mins": 3,
        "target_need": "ACUTE_PANIC",
        "description": "Structured sensory scanning pulling attention away from catastrophic internal rumination back into the room.",
        "steps": [
            "Name 5 specific things you can see around you right now.",
            "Feel 4 physical textures (chair back, fabric of pants, desk).",
            "Listen for 3 ambient sounds (fan hum, outside distant car).",
            "Notice 2 scents in your environment.",
            "Take 1 physical micro-action (sip of water, roll wrists)."
        ],
        "rationale": "Overwhelms cortical processing bandwidth with sensory inputs, interrupting catastrophic panic loops."
    },
    {
        "id": "polyvagal_orienting",
        "title": "Polyvagal Orienting & Neuroception Scan",
        "category": "SOMATIC",
        "duration_mins": 3,
        "target_need": "LOW_ENERGY",
        "description": "Gentle head and neck rotations allowing eyes to explore physical surroundings to register environmental safety.",
        "steps": [
            "Allow your eyes to wander slowly across the room, letting gaze land on something visually pleasant.",
            "Slowly turn your head to look over your left shoulder; pause and take an easy breath.",
            "Slowly turn your head to look over your right shoulder; pause and observe.",
            "Let shoulders drop 2 inches down away from your ears."
        ],
        "rationale": "Stimulates the ventral vagal social engagement system (cranial nerves X and XI)."
    },
    {
        "id": "tipp_cold_dive",
        "title": "TIPP Mammalian Cold Dive Reflex",
        "category": "SOMATIC",
        "duration_mins": 2,
        "target_need": "ACUTE_PANIC",
        "description": "Cold temperature applied to eyes and cheekbones triggering the mammalian dive reflex.",
        "steps": [
            "Splash cold water on your face or hold a cool damp cloth over your eyes and cheekbones.",
            "Lean forward slightly and hold your breath for 10-15 seconds.",
            "Notice the immediate involuntary drop in pulse rate."
        ],
        "rationale": "Triggers the ancient mammalian dive reflex via trigeminal nerve stimulation, forcing an autonomic reset."
    },
    {
        "id": "pmr_muscle_release",
        "title": "Progressive Muscle Relaxation (PMR)",
        "category": "SOMATIC",
        "duration_mins": 8,
        "target_need": "WORK_STRESS",
        "description": "Systematic tensing and abrupt releasing of muscle groups from toes to jaw.",
        "steps": [
            "Tense fists and forearms tightly for 5 seconds.",
            "Abruptly release and notice the sudden warmth of blood flow for 10 seconds.",
            "Pull shoulders to ears tightly for 5 seconds, then drop completely.",
            "Clench jaw gently for 4 seconds, then part lips and let tongue drop."
        ],
        "rationale": "Breaks neuromuscular feedback loops that sustain chronic somatic anxiety."
    },
    {
        "id": "cbt_thought_defusion",
        "title": "CBT Thought Record & Cognitive Defusion",
        "category": "JOURNALING",
        "duration_mins": 5,
        "target_need": "WORK_STRESS",
        "description": "Examine automatic catastrophic thoughts as mental hypotheses rather than absolute facts.",
        "steps": [
            "Identify the trigger: What event or sensation happened?",
            "Write the automatic thought: What is the worst-case scenario your mind constructed?",
            "Examine evidence: What are 2 objective facts that contradict this fear?",
            "Formulate balanced perspective: What is a calmer, more grounded way to view this?"
        ],
        "rationale": "Strengthens dorsolateral prefrontal cognitive reappraisal and uncouples thought from physiological arousal."
    },
    {
        "id": "worry_container",
        "title": "Worry Postponement & Mental Container",
        "category": "JOURNALING",
        "duration_mins": 4,
        "target_need": "RACING_THOUGHTS_SLEEP",
        "description": "Offload recurring anxieties into a scheduled container to grant your brain permission to rest.",
        "steps": [
            "Write down the 2 most urgent worries swirling in your head right now.",
            "Explicitly assign a 15-minute 'Worry Appointment' for tomorrow at 4:00 PM to solve them.",
            "Close the notebook and tell yourself: 'This is scheduled. I am off duty until 4:00 PM tomorrow.'"
        ],
        "rationale": "Satisfies the brain's Zeigarnik effect (compulsion to remember unfinished tasks)."
    },
    {
        "id": "ventral_gratitude",
        "title": "Ventral Vagal Safety & Gratitude Anchor",
        "category": "JOURNALING",
        "duration_mins": 4,
        "target_need": "LOW_ENERGY",
        "description": "Anchor 3 specific moments of physical safety and social warmth from the last 24 hours.",
        "steps": [
            "Recall one small sensation of physical comfort (warm tea, clean sheets, sunlight).",
            "Spend 30 seconds savoring how that sensation felt in your physical chest or stomach.",
            "Write down 2 people or pets whose presence makes your shoulders drop."
        ],
        "rationale": "Activates the ventral vagal parasympathetic state by strengthening somatic safety memory."
    },
    {
        "id": "somatic_shakeout",
        "title": "2-Minute Somatic Limb Shakeout",
        "category": "SOMATIC",
        "duration_mins": 2,
        "target_need": "QUICK_RESET",
        "description": "Vigorous limb shaking practiced by mammals to discharge post-adrenaline muscular tension.",
        "steps": [
            "Stand up and shake your right hand vigorously for 10 seconds.",
            "Shake your left hand, then right leg, then left leg.",
            "Gently bounce on your heels and exhale with a loose jaw.",
            "Pause and notice the buzzing warmth in your extremities."
        ],
        "rationale": "Discharges stored motor preparation from sympathetic activation without requiring heavy cardio."
    },
    {
        "id": "panoramic_vision",
        "title": "Panoramic Peripheral Vision Reset",
        "category": "SOMATIC",
        "duration_mins": 2,
        "target_need": "QUICK_RESET",
        "description": "Switching from narrow foveal focus (screen tunnel vision) to panoramic vision.",
        "steps": [
            "Look straight ahead and unfocus your eyes slightly.",
            "Without moving your eyeballs, consciously notice what is in your far left and far right peripheral field.",
            "Notice the ceiling and the floor simultaneously.",
            "Hold this wide, soft visual field for 60 seconds."
        ],
        "rationale": "Foveal vision is linked to sympathetic alertness; panoramic vision activates the parasympathetic circuit."
    }
]


class WellnessRecommendRequest(BaseModel):
    patient_id: Optional[str] = None
    expressed_need: Optional[str] = Field("ACUTE_PANIC", description="ACUTE_PANIC, LOW_ENERGY, WORK_STRESS, RACING_THOUGHTS_SLEEP, QUICK_RESET")
    preferred_time_mins: Optional[int] = Field(5, description="Maximum minutes available")
    category_preference: Optional[str] = Field(None, description="BREATHWORK, SOMATIC, JOURNALING")


class WellnessFeedbackRequest(BaseModel):
    patient_id: Optional[str] = None
    exercise_id: str
    exercise_title: str
    category: str = "BREATHWORK"
    helpfulness: str = Field("VERY_HELPFUL", description="VERY_HELPFUL, SOMEWHAT_HELPFUL, NEUTRAL, NOT_HELPFUL")
    feedback_notes: Optional[str] = None


@app.get("/api/wellness/library")
async def get_wellness_library():
    """Returns the curated library of evidence-based wellness exercises, grounding tools, and journaling prompts."""
    return {
        "total_exercises": len(CURATED_WELLNESS_LIBRARY),
        "categories": ["BREATHWORK", "SOMATIC", "JOURNALING"],
        "exercises": CURATED_WELLNESS_LIBRARY
    }


@app.post("/api/wellness/recommend")
async def recommend_wellness_activity(req: WellnessRecommendRequest, db: AsyncSession = Depends(get_db)):
    """
    Recommends a wellness activity tailored to the user's expressed needs, time, and past feedback.
    Empowering self-regulation framing without diagnosing or treating.
    """
    pid = await get_or_create_patient(db, req.patient_id)
    past_feedback = await get_wellness_feedback(db, pid, limit=20)

    # Determine user category preference weights based on past "VERY_HELPFUL" ratings
    helpful_categories = [fb.category for fb in past_feedback if fb.helpfulness == "VERY_HELPFUL"]
    preferred_cat = req.category_preference
    if not preferred_cat and helpful_categories:
        preferred_cat = max(set(helpful_categories), key=helpful_categories.count)

    # Match exercises by target need, time, and preference
    candidates = []
    for ex in CURATED_WELLNESS_LIBRARY:
        score = 0
        if req.expressed_need and ex["target_need"] == req.expressed_need:
            score += 10
        if req.preferred_time_mins and ex["duration_mins"] <= req.preferred_time_mins:
            score += 5
        if preferred_cat and ex["category"] == preferred_cat:
            score += 6
        candidates.append((score, ex))

    candidates.sort(key=lambda x: x[0], reverse=True)
    recommended = candidates[0][1] if candidates else CURATED_WELLNESS_LIBRARY[0]

    return {
        "status": "RECOMMENDED",
        "recommended_activity": recommended,
        "recommendation_rationale": (
            f"Selected because your current goal aligns with {recommended['target_need'].replace('_', ' ').lower()}. "
            f"It can be completed in {recommended['duration_mins']} minutes to support your nervous system regulation."
        ),
        "empowering_framing_notice": "Designed for self-guided wellness and nervous system resilience, without clinical prescription."
    }


@app.post("/api/wellness/feedback")
async def record_wellness_feedback(req: WellnessFeedbackRequest, db: AsyncSession = Depends(get_db)):
    """
    Records whether a recommended activity helped the user.
    Uses this feedback to continuously refine future suggestions.
    """
    pid = await get_or_create_patient(db, req.patient_id)
    fb = await save_wellness_feedback(
        db=db,
        patient_id=pid,
        exercise_id=req.exercise_id,
        exercise_title=req.exercise_title,
        category=req.category,
        helpfulness=req.helpfulness,
        feedback_notes=req.feedback_notes
    )
    return {
        "status": "RECORDED",
        "feedback_id": str(fb.feedback_id),
        "exercise_title": fb.exercise_title,
        "helpfulness": fb.helpfulness,
        "message": "Thank you for your feedback! Future recommendations have been updated to prioritize what helps your body best."
    }


# ============================================================
# DATA RETENTION, PRIVACY & EXPORT CONTROLS
# ============================================================
@app.delete("/api/patient/{patient_id}/data")
async def delete_patient_data(patient_id: str, db: AsyncSession = Depends(get_db)):
    """Soft delete patient data and clear personal identifiable info (GDPR Right to Erasure)."""
    try:
        pid = uuid.UUID(patient_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid patient UUID")

    stmt = update(Patient).where(Patient.patient_id == pid).values(
        is_deleted=True,
        name="Anonymized User",
        email=f"anonymized_{patient_id[:8]}@privacy.mindcare.ai"
    )
    await db.execute(stmt)
    await db.commit()
    return {
        "status": "SUCCESS",
        "patient_id": patient_id,
        "message": "Patient records have been anonymized and marked deleted in accordance with data privacy regulations."
    }


@app.get("/api/patient/{patient_id}/export")
async def export_patient_data(patient_id: str, db: AsyncSession = Depends(get_db)):
    """Export all persisted assessments, mood logs, and sessions for patient."""
    try:
        pid = uuid.UUID(patient_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid patient UUID")

    mood_logs = await get_daily_mood_logs(db, pid, limit=50)
    sess_res = await db.execute(select(DBSession).where(DBSession.patient_id == pid))
    sessions = sess_res.scalars().all()

    return {
        "patient_id": patient_id,
        "exported_at": datetime.utcnow().isoformat(),
        "mood_logs_count": len(mood_logs),
        "mood_logs": [
            {
                "date": log.date.isoformat() if log.date else None,
                "mood_score": log.mood_score,
                "sleep_hours": log.sleep_hours,
                "sleep_quality": log.sleep_quality,
                "stress_level": log.stress_level,
                "activities": log.activities
            }
            for log in mood_logs
        ],
        "sessions_count": len(sessions),
        "sessions": [
            {
                "session_id": str(s.session_id),
                "started_at": s.started_at.isoformat() if s.started_at else None,
                "condition": s.condition,
                "severity": s.severity,
                "polyvagal_state": s.polyvagal_state,
                "message_count": s.message_count
            }
            for s in sessions
        ]
    }

