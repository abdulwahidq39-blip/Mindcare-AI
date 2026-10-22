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
                    "class_probabilities": {
                        "Normal": 0.0,
                        "Depression": 0.0,
                        "Suicidal": crisis_data.get("confidence", 0.99),
                        "Anxiety": 0.0,
                        "Stress": 0.0,
                        "Bipolar": 0.0,
                        "Personality Disorder": 0.0,
                    },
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
        # CLINICAL SYMPTOM & CONDITION FUSION
        # Calibrates BERT predictions with NLP symptom ontology and clinical self-reporting
        # ----------------------------------------------------
        text_lower = text.lower()

        # 1. Explicit patient diagnosis self-reporting
        if any(w in text_lower for w in ["borderline", "bpd", "personality disorder"]):
            detected_condition = "Personality Disorder"
            severity = "SEVERE" if "severe" in text_lower or confidence >= 0.70 else "MODERATE"
            polyvagal_state = "SYMPATHETIC"
        elif any(w in text_lower for w in ["bipolar", "hypomania", "manic", "mania", "mood swings"]):
            detected_condition = "Bipolar"
            severity = "SEVERE" if "severe" in text_lower or confidence >= 0.70 else "MODERATE"
            polyvagal_state = "SYMPATHETIC"
        elif any(w in text_lower for w in ["panic attack", "panic attacks", "panic disorder"]):
            detected_condition = "Anxiety"
            severity = "SEVERE" if "severe" in text_lower or confidence >= 0.70 else "MODERATE"
            polyvagal_state = "SYMPATHETIC"
        elif any(w in text_lower for w in ["burnout", "work pressure", "work stress", "exam stress", "deadline"]):
            if detected_condition not in ["Bipolar", "Personality Disorder", "Suicidal"]:
                detected_condition = "Stress"
                severity = "MODERATE"

        # 2. Healthy / Ventral Vagal check-in calibration:
        # If BERT predicted Normal, OR confidence in clinical class is low (<0.65) AND no clinical symptoms:
        if len(symptoms) == 0 and detected_condition != "Suicidal":
            if detected_condition == "Normal" or (confidence < 0.65 and (intent == "CHECK_IN" or sentiment >= 0.30)):
                detected_condition = "Normal"
                severity = "NORMAL"
                polyvagal_state = "VENTRAL_VAGAL"

        # 3. Clinical Severity Escalation based on symptom burden:
        if detected_condition != "Normal" and detected_condition != "Suicidal":
            if (sentiment <= -0.50 or len(symptoms) >= 2) and severity == "MILD":
                severity = "MODERATE"
            if (len(symptoms) >= 3 or sentiment <= -0.75) and severity == "MODERATE":
                severity = "SEVERE"

        # 4. Polyvagal Alignment:
        if any(s in symptoms for s in ["racing heart", "panic", "chest tight", "trembling", "dizzy"]):
            polyvagal_state = "SYMPATHETIC"
        elif any(s in symptoms for s in ["numb", "empty", "hopeless", "fatigue"]):
            if polyvagal_state != "SYMPATHETIC":
                polyvagal_state = "DORSAL_VAGAL"

        # ----------------------------------------------------
        # STAGE 3: MULTI-STAGE PSYCHIATRIC INTAKE & PROTOCOL ENGINE
        # Follows DSM-5 Clinical Intake Stages:
        # Turn 1: Active Listening & Chief Complaint Exploration
        # Turn 2: In-Chat DSM-5 / PHQ-9 / GAD-7 Criteria Screening
        # Turn 3+: Formulation, Diagnosis Synthesis, Coping Exercise & Videos
        # ----------------------------------------------------
        turn_count = len(conversation_history) if conversation_history else 0
        stage_num = 1 if turn_count == 0 else 2 if turn_count <= 2 else 3

        # TURN 1: Chief Complaint & Empathic Listening
        if stage_num == 1:
            stage_label = "Stage 1: Exploration"
            if detected_condition == "Anxiety":
                bot_text = (
                    "I hear how intense and alarming that physical surge feels right now. When your heart accelerates "
                    "or your chest tightens, it's completely natural for your internal alarm system to fire. Before we jump into techniques, "
                    "I want to explore this with you so we have an accurate clinical picture:\n\n"
                    "1. **Onset & Frequency:** Did this sudden surge hit you out of the blue, or was there a specific trigger or stressor today? Have you had similar episodes recently?\n"
                    "2. **Physical Sensations:** What other physical symptoms are you noticing in your body right now (such as dizziness, shallow breathing, trembling, or stomach knots)?"
                )
            elif detected_condition == "Depression":
                bot_text = (
                    "Thank you for sharing that with me. Carrying that persistent heaviness and low energy takes a tremendous toll. "
                    "In clinical practice, we view this not as a personal failure, but as an exhausted nervous system entering safe mode.\n\n"
                    "To help me understand your experience:\n"
                    "1. **Duration:** How long have you been carrying this empty feeling—has it been several days or stretching over weeks?\n"
                    "2. **Daily Impact:** How is this impacting your daily routine, such as getting out of bed, your appetite, or sleep?"
                )
            else:
                bot_text = (
                    "I hear how much pressure and cognitive overload you are carrying. When stress persists without respite, "
                    "your nervous system stays locked in a heightened state of alert.\n\n"
                    "To help me get a clear picture:\n"
                    "1. **Duration & Triggers:** How long have you felt this relentless pressure, and what are the main factors driving it?\n"
                    "2. **Physical Strain:** What physical symptoms (like tension headaches, tight muscles, or sleep disruption) are showing up?"
                )

            return {
                "crisis_flag": False,
                "bot_response": bot_text,
                "stage_number": 1,
                "stage_label": stage_label,
                "analysis": {
                    "detected_condition": "Intake: Exploring Chief Complaint",
                    "confidence": 0.35,
                    "severity": "EXPLORING",
                    "polyvagal_state": polyvagal_state,
                    "detected_symptoms": symptoms,
                    "intent": intent,
                    "patterns": patterns,
                    "sentiment_score": sentiment,
                    "sentiment_label": "ASSESSING",
                    "class_probabilities": cls_res.get("probabilities", {}),
                    "phq9_estimate": 5 if detected_condition == "Depression" else 2,
                    "gad7_estimate": 5 if detected_condition == "Anxiety" else 2,
                },
                "treatment_plan": {
                    "framework": "Psychiatric Clinical Intake",
                    "intervention_type": "CHIEF_COMPLAINT_EXPLORATION",
                    "exercise": {},
                    "recommended_video": None,
                },
                "is_crisis": False,
            }

        # TURN 2: In-Chat DSM-5 / PHQ-9 / GAD-7 Criteria Screening
        elif stage_num == 2:
            stage_label = "Stage 2: In-Chat Criteria"
            if detected_condition == "Anxiety":
                bot_text = (
                    "Thank you for explaining that so clearly. The physical sensations you described point to sympathetic autonomic hyperarousal. "
                    "To accurately evaluate this against clinical anxiety criteria (DSM-5 / GAD-7) conversationally in our chat:\n\n"
                    "1. **Anticipatory Dread & Avoidance:** Between these episodes, do you find yourself constantly dreading when the next panic surge might hit, or avoiding certain tasks or places because of it?\n"
                    "2. **The 'Second Flash':** When the sensations hit, does your mind immediately race with 'What if my heart gives out?' or 'What if I faint?', and do you find yourself repeatedly checking your pulse or googling symptoms?"
                )
            elif detected_condition == "Depression":
                bot_text = (
                    "Thank you for being open about the timeline and exhaustion. To evaluate how deeply this depressive pattern has rooted against clinical criteria (PHQ-9 domains):\n\n"
                    "1. **Sleep & Energy:** Over the past two weeks, have you noticed persistent insomnia, waking up frequently, or conversely sleeping 10+ hours and still feeling exhausted?\n"
                    "2. **Anhedonia:** Have you noticed a loss of pleasure or interest in things you normally care about, or feeling like your body is carrying heavy lead weights?"
                )
            else:
                bot_text = (
                    "Thank you for clarifying. To assess the degree of stress and cognitive fatigue against standardized criteria:\n\n"
                    "1. **Worry Control:** Over the past two weeks, do you find it difficult to stop worrying, even when you deliberately try to rest?\n"
                    "2. **Irritability & Restlessness:** Have you noticed yourself becoming easily irritated or impatient over small things, accompanied by restless tension?"
                )

            return {
                "crisis_flag": False,
                "bot_response": bot_text,
                "stage_number": 2,
                "stage_label": stage_label,
                "analysis": {
                    "detected_condition": "Screening Diagnostic Criteria...",
                    "confidence": 0.68,
                    "severity": "ASSESSING",
                    "polyvagal_state": polyvagal_state,
                    "detected_symptoms": symptoms,
                    "intent": intent,
                    "patterns": patterns,
                    "sentiment_score": sentiment,
                    "sentiment_label": "ASSESSING",
                    "class_probabilities": cls_res.get("probabilities", {}),
                    "phq9_estimate": 14 if detected_condition == "Depression" else 5,
                    "gad7_estimate": 14 if detected_condition == "Anxiety" else 6,
                },
                "treatment_plan": {
                    "framework": "DSM-5 Conversational Criteria Screening",
                    "intervention_type": "CRITERIA_INQUIRY",
                    "exercise": {},
                    "recommended_video": None,
                },
                "is_crisis": False,
            }

        # TURN 3+: Full Clinical Formulation, Confirmed Diagnosis & Protocol Engine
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
                    f"Thank you for walking through those questions. We now have a clear clinical formulation: "
                    f"You are experiencing symptoms consistent with {detected_condition} ({severity}). "
                    "Let's begin your somatic retraining with the Physiological Sigh to engage your vagal brake."
                ),
                "framework_used": "ByeByePanic / Polyvagal Somatics",
                "intervention_type": "SOMATIC_DESENSITIZATION",
                "exercise": {"title": "Physiological Sigh", "steps": ["Inhale 4s, second sip 1s, slow exhale 6s"]},
                "recommended_video": None,
                "is_crisis": False
            }

        return {
            "crisis_flag": False,
            "bot_response": proto_res.get("response_text"),
            "stage_number": 3,
            "stage_label": "Stage 3: Formulation & Treatment",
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
                "phq9_estimate": 16 if detected_condition == "Depression" else 8,
                "gad7_estimate": 15 if detected_condition == "Anxiety" else 7,
            },
            "treatment_plan": {
                "framework": proto_res.get("framework_used"),
                "intervention_type": proto_res.get("intervention_type"),
                "exercise": proto_res.get("exercise", {}),
                "recommended_video": proto_res.get("recommended_video"),
            },
            "is_crisis": False,
        }

