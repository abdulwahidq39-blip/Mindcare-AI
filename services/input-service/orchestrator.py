# ============================================================
# MindCare AI — Multi-Engine Orchestrator
# Coordinates Crisis -> NLP -> ML Classifier -> Protocol Engine
# ============================================================

import os
import asyncio
import logging
from typing import Dict, Any, List, Optional
import httpx

logger = logging.getLogger("orchestrator")

CRISIS_URL = os.getenv("CRISIS_SERVICE_URL", "http://localhost:8005")
NLP_URL = os.getenv("NLP_SERVICE_URL", "http://localhost:8002")
CLASSIFIER_URL = os.getenv("CLASSIFIER_SERVICE_URL", "http://localhost:8003")
PROTOCOL_URL = os.getenv("PROTOCOL_SERVICE_URL", "http://localhost:8004")

TIMEOUT = httpx.Timeout(10.0, connect=3.0)


async def call_service_post(url: str, endpoint: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    full_url = f"{url.rstrip('/')}/{endpoint.lstrip('/')}"
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT) as client:
            resp = await client.post(full_url, json=payload)
            if resp.status_code == 200:
                return resp.json()
            else:
                logger.error(f"Error {resp.status_code} from {full_url}: {resp.text}")
    except Exception as e:
        logger.warning(f"Failed to connect to {full_url}: {e}")
    return None


class PipelineOrchestrator:
    """
    Executes the clinical processing pipeline:
    1. Crisis Safety Check (always first)
    2. Parallel NLP symptom & behavioral feature extraction + BERT 7-class condition classification
    3. Condition-specific CBT/DBT/ByeByePanic protocol generation
    """

    async def process_patient_message(
        self,
        text: str,
        patient_id: Optional[str] = None,
        session_id: Optional[str] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:

        # ----------------------------------------------------
        # STAGE 1: CRISIS CHECK (Immediate triage)
        # ----------------------------------------------------
        crisis_data = await call_service_post(
            CRISIS_URL, "/crisis/check", {"text": text, "session_id": session_id}
        )

        if crisis_data and crisis_data.get("crisis_detected"):
            logger.warning(f"CRISIS DETECTED for session {session_id}")
            return {
                "crisis_flag": True,
                "bot_response": crisis_data.get("message", "Crisis detected. Please call 112 or 9152987821."),
                "analysis": {
                    "detected_condition": "Suicidal",
                    "confidence": crisis_data.get("confidence", 0.99),
                    "severity": "CRITICAL",
                    "polyvagal_state": "DORSAL_VAGAL",
                    "detected_symptoms": ["crisis_ideation"],
                    "intent": "CRISIS_SIGNAL",
                    "patterns": ["SUICIDAL_TRIGGER"],
                    "sentiment_score": -0.9,
                    "sentiment_label": "NEGATIVE",
                },
                "treatment_plan": {
                    "framework": "Emergency Crisis Protocol",
                    "intervention_type": "EMERGENCY_DEESCALATION",
                    "exercise": {
                        "title": "Immediate Safety & Helpline Contact",
                        "steps": [
                            "1. Pause conversation for physical safety.",
                            "2. Call iCall: 9152987821 or Vandrevala: 1860-2662-345.",
                            "3. Call 112 for emergency services."
                        ]
                    },
                    "recommended_video": None,
                },
                "helplines": crisis_data.get("helplines", {}),
                "is_crisis": True,
            }

        # ----------------------------------------------------
        # STAGE 2: PARALLEL NLP & BERT CONDITION CLASSIFICATION
        # ----------------------------------------------------
        nlp_task = call_service_post(NLP_URL, "/nlp/analyze", {"text": text})
        classifier_task = call_service_post(CLASSIFIER_URL, "/classify/condition", {"text": text})

        nlp_res, cls_res = await asyncio.gather(nlp_task, classifier_task, return_exceptions=True)

        if isinstance(nlp_res, Exception) or nlp_res is None:
            logger.warning(f"NLP Engine unavailable, using defaults: {nlp_res}")
            nlp_res = {
                "symptoms": [],
                "intent": "GENERAL",
                "patterns_detected": [],
                "polyvagal_hint": "SYMPATHETIC",
                "sentiment_vader": 0.0,
                "sentiment_label": "NEUTRAL",
            }

        if isinstance(cls_res, Exception) or cls_res is None:
            logger.warning(f"ML Classifier unavailable, using heuristic fallback: {cls_res}")
            cls_res = {
                "condition": "Anxiety" if "panic" in text.lower() or "anxious" in text.lower() else "Depression" if "sad" in text.lower() or "hopeless" in text.lower() else "Normal",
                "confidence": 0.70,
                "severity": "MODERATE",
                "polyvagal_state": nlp_res.get("polyvagal_hint", "SYMPATHETIC"),
                "recommended_framework": "CBT",
                "probabilities": {}
            }

        detected_condition = cls_res.get("condition", "Normal")
        confidence = cls_res.get("confidence", 0.80)
        severity = cls_res.get("severity", "MILD")
        polyvagal_state = nlp_res.get("polyvagal_hint") or cls_res.get("polyvagal_state", "VENTRAL_VAGAL")
        symptoms = nlp_res.get("symptoms", [])
        patterns = nlp_res.get("patterns_detected", [])
        intent = nlp_res.get("intent", "GENERAL")
        sentiment = nlp_res.get("sentiment_vader", 0.0)

        # ----------------------------------------------------
        # STAGE 3: CONDITION-SPECIFIC THERAPEUTIC RESPONSE (Protocol Engine)
        # ----------------------------------------------------
        protocol_payload = {
            "patient_message": text,
            "condition": detected_condition,
            "severity": severity,
            "polyvagal_state": polyvagal_state,
            "intent": intent,
            "symptoms": symptoms,
            "patterns": patterns,
            "sentiment_score": sentiment,
            "session_id": session_id,
            "patient_id": patient_id,
            "conversation_history": conversation_history or [],
        }

        proto_res = await call_service_post(PROTOCOL_URL, "/protocol/generate", protocol_payload)

        if not proto_res:
            logger.warning("Protocol Engine unavailable, using fallback message")
            proto_res = {
                "response_text": (
                    f"I hear what you are going through. Based on what you shared, you may be experiencing symptoms of {detected_condition}. "
                    "Let's take a slow breath together. Inhale for 4 seconds, and exhale slowly for 6 seconds. "
                    "Can you share how your body feels right now?"
                ),
                "framework_used": "Supportive CBT",
                "intervention_type": "GENERAL_SUPPORT",
                "exercise": {"title": "Paced Breathing", "steps": ["Inhale 4s, exhale 6s"]},
                "recommended_video": None,
                "is_crisis": False
            }

        return {
            "crisis_flag": False,
            "bot_response": proto_res.get("response_text"),
            "analysis": {
                "detected_condition": detected_condition,
                "confidence": confidence,
                "severity": severity,
                "polyvagal_state": polyvagal_state,
                "detected_symptoms": symptoms,
                "intent": intent,
                "patterns": patterns,
                "sentiment_score": sentiment,
                "sentiment_label": nlp_res.get("sentiment_label", "NEUTRAL"),
                "class_probabilities": cls_res.get("probabilities", {}),
            },
            "treatment_plan": {
                "framework": proto_res.get("framework_used"),
                "intervention_type": proto_res.get("intervention_type"),
                "exercise": proto_res.get("exercise", {}),
                "recommended_video": proto_res.get("recommended_video"),
            },
            "is_crisis": False,
        }

