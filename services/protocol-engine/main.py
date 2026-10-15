# ============================================================
# MindCare AI — Protocol Engine Service
# Port : 8004
# Role : CBT / DBT / Polyvagal & ByeByePanic Response Generation
# ============================================================

import os
from typing import Dict, Any, List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from engine import ProtocolEngine, HAS_LIVE_OPENAI
from protocols import (
    get_cbt_thought_record,
    get_behavioral_activation,
    get_cognitive_reframing,
    get_tipp_skills,
    get_stop_skill,
    get_radical_acceptance,
    get_physiological_sigh,
    get_478_breathing,
    get_54321_grounding,
    get_orienting_exercise,
    get_ventral_maintenance,
    get_reassurance_interruption,
    get_second_flash_disarmament,
    get_safety_behavior_reduction,
)

from byebyepanic import (
    BYEBYEPANIC_RESOURCES,
    get_byebyepanic_second_flash_guide,
    get_byebyepanic_fix_response_guide,
    get_byebyepanic_life_participation_guide,
)

# Initialize FastAPI App
app = FastAPI(
    title="MindCare Protocol Engine",
    description="CBT / DBT / Polyvagal & ByeByePanic (Shaan Kassam) therapeutic response generation",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = ProtocolEngine()

# ============================================================
# PYDANTIC SCHEMAS
# ============================================================
class ProtocolRequest(BaseModel):
    patient_message     : str = Field(..., description="Latest utterance from the patient")
    condition           : str = Field("Normal", description="Condition from ML Classifier (Depression, Anxiety, Stress, etc.)")
    severity            : str = Field("MILD", description="Estimated clinical severity (NORMAL, MILD, MODERATE, SEVERE, CRITICAL)")
    polyvagal_state     : str = Field("VENTRAL_VAGAL", description="Autonomic nervous system state (SYMPATHETIC, DORSAL_VAGAL, VENTRAL_VAGAL)")
    intent              : Optional[str] = Field("GENERAL", description="Intent from NLP engine (VENTING, HELP_SEEKING, CHECK_IN, etc.)")
    symptoms            : Optional[List[str]] = Field(default_factory=list, description="Clinical symptoms detected by NLP engine")
    patterns            : Optional[List[str]] = Field(default_factory=list, description="Behavioral patterns (REASSURANCE_SEEKING, SECOND_FLASH, FIVE_F_FIX, etc.)")
    sentiment_score     : Optional[float] = Field(0.0, description="VADER sentiment polarity (-1.0 to 1.0)")
    session_id          : Optional[str] = Field(None, description="Active session UUID")
    patient_id          : Optional[str] = Field(None, description="Patient UUID")
    conversation_history: Optional[List[Dict[str, str]]] = Field(default_factory=list, description="Prior conversation messages")

class ProtocolResponse(BaseModel):
    response_text       : str
    framework_used      : str
    intervention_type   : str
    exercise            : Dict[str, Any]
    recommended_video   : Optional[Dict[str, Any]] = None
    polyvagal_target    : str
    generated_by        : str
    is_crisis           : bool
    processed_at        : str

class ExerciseRequest(BaseModel):
    exercise_name       : str = Field(..., description="Name of exercise (e.g., thought_record, 478_breathing, tipp, 54321, second_flash, byebyepanic)")

# ============================================================
# API ROUTES
# ============================================================
@app.get("/")
async def root():
    return {
        "service": "MindCare Protocol Engine",
        "port": 8004,
        "status": "running",
        "supported_frameworks": [
            "CBT",
            "DBT",
            "Polyvagal Theory",
            "ByeByePanic (Shaan Kassam Desensitization)",
            "Motivational Interviewing",
            "Crisis Protocol"
        ],
        "byebyepanic_integrated": True,
        "llm_enabled": HAS_LIVE_OPENAI,
    }

@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "protocol-engine",
        "port": 8004,
        "llm_available": HAS_LIVE_OPENAI,
        "clinical_protocols_ready": True,
        "byebyepanic_resources_count": len(BYEBYEPANIC_RESOURCES),
    }

@app.get("/protocol/frameworks")
async def get_frameworks():
    return {
        "frameworks": [
            {
                "name": "ByeByePanic Nervous System Retraining (Shaan Kassam)",
                "focus": "First vs Second Flash disarming, stopping the 'Fix' response trap, behavioral proof, and increasing life participation.",
                "target_conditions": ["Anxiety", "Panic Attacks", "Agoraphobia", "Health Anxiety", "Depersonalization"]
            },
            {
                "name": "Cognitive Behavioral Therapy (CBT)",
                "focus": "Identifying and restructuring cognitive distortions, behavioral activation, and decatastrophizing.",
                "target_conditions": ["Depression", "Anxiety", "Stress"]
            },
            {
                "name": "Dialectical Behavior Therapy (DBT)",
                "focus": "Distress tolerance (TIPP, STOP skills), radical acceptance, and emotion regulation.",
                "target_conditions": ["Personality Disorder", "Bipolar", "Acute Dysregulation"]
            },
            {
                "name": "Polyvagal & Somatic Regulation",
                "focus": "Autonomic nervous system recalibration (Physiological Sigh, 4-7-8 breathing, 5-4-3-2-1 sensory grounding).",
                "target_conditions": ["Panic", "Dissociation", "Dorsal Shutdown", "Sympathetic Hyperarousal"]
            },
            {
                "name": "Crisis Safety Protocol",
                "focus": "Non-judgmental pause, emergency helpline display, clinician escalation.",
                "target_conditions": ["Suicidal", "Critical Self-Harm Risk"]
            }
        ]
    }

@app.get("/byebyepanic/resources")
async def get_byebyepanic_resources():
    """Returns curated Shaan Kassam (@byebyepanic) video resources and core takeaways."""
    return {
        "creator": "Shaan Kassam",
        "channel": "@byebyepanic",
        "channel_url": "https://www.youtube.com/@byebyepanic",
        "featured_video": "How I Healed My Anxiety Forever (My Emotional Story)",
        "resources": BYEBYEPANIC_RESOURCES
    }

@app.get("/byebyepanic/guide/{topic}")
async def get_byebyepanic_guide(topic: str):
    """Retrieve specific ByeByePanic clinical guides: second_flash, fix_response, life_participation."""
    topic_clean = topic.lower().replace("-", "_")
    guides = {
        "second_flash": get_byebyepanic_second_flash_guide,
        "first_flash": get_byebyepanic_second_flash_guide,
        "fix_response": get_byebyepanic_fix_response_guide,
        "fix": get_byebyepanic_fix_response_guide,
        "five_fs": get_byebyepanic_fix_response_guide,
        "life_participation": get_byebyepanic_life_participation_guide,
        "avoidance": get_byebyepanic_life_participation_guide,
    }

    if topic_clean not in guides:
        raise HTTPException(
            status_code=404,
            detail=f"Topic '{topic}' not found. Available: {list(guides.keys())}"
        )

    return guides[topic_clean]()

@app.post("/protocol/generate", response_model=ProtocolResponse)
async def generate_therapeutic_response(req: ProtocolRequest):
    if not req.patient_message.strip():
        raise HTTPException(status_code=400, detail="Patient message cannot be empty.")

    try:
        result = engine.generate_response(
            patient_message=req.patient_message,
            condition=req.condition,
            severity=req.severity,
            polyvagal_state=req.polyvagal_state,
            intent=req.intent or "GENERAL",
            patterns=req.patterns or [],
            symptoms=req.symptoms or [],
            sentiment_score=req.sentiment_score or 0.0,
            conversation_history=req.conversation_history
        )

        return ProtocolResponse(
            response_text=result["response_text"],
            framework_used=result["framework_used"],
            intervention_type=result["intervention_type"],
            exercise=result["exercise"],
            recommended_video=result.get("recommended_video"),
            polyvagal_target=result["polyvagal_target"],
            generated_by=result["generated_by"],
            is_crisis=result["is_crisis"],
            processed_at=datetime.utcnow().isoformat()
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Protocol generation error: {str(e)}")

@app.post("/protocol/exercise")
async def fetch_exercise(req: ExerciseRequest):
    name = req.exercise_name.lower().replace("-", "_").replace(" ", "_")
    exercises = {
        "thought_record": get_cbt_thought_record,
        "cbt_thought_record": get_cbt_thought_record,
        "behavioral_activation": get_behavioral_activation,
        "cognitive_reframing": get_cognitive_reframing,
        "tipp": get_tipp_skills,
        "tipp_skills": get_tipp_skills,
        "stop": get_stop_skill,
        "stop_skill": get_stop_skill,
        "radical_acceptance": get_radical_acceptance,
        "physiological_sigh": get_physiological_sigh,
        "478_breathing": get_478_breathing,
        "54321_grounding": get_54321_grounding,
        "orienting": get_orienting_exercise,
        "ventral_maintenance": get_ventral_maintenance,
        "reassurance_interruption": get_reassurance_interruption,
        "second_flash": get_byebyepanic_second_flash_guide,
        "byebyepanic_second_flash": get_byebyepanic_second_flash_guide,
        "byebyepanic_fix": get_byebyepanic_fix_response_guide,
        "byebyepanic_life_participation": get_byebyepanic_life_participation_guide,
        "safety_behavior": get_safety_behavior_reduction,
    }

    if name not in exercises:
        raise HTTPException(
            status_code=404,
            detail=f"Exercise '{req.exercise_name}' not found. Available: {list(exercises.keys())}"
        )

    return exercises[name]()

# ============================================================
# MAIN ENTRYPOINT
# ============================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8004, reload=False)
