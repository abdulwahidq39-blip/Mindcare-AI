# ============================================================
# MindCare AI — Protocol Engine Core Orchestrator
# Generates clinically grounded CBT/DBT/Polyvagal responses
# Enhanced with Shaan Kassam (@byebyepanic) Nervous System Retraining
# ============================================================

import os
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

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
    get_five_f_intervention,
)

from byebyepanic import (
    get_byebyepanic_video_recommendation,
    get_byebyepanic_second_flash_guide,
    get_byebyepanic_fix_response_guide,
    get_byebyepanic_life_participation_guide,
    BYEBYEPANIC_RESOURCES,
)

logger = logging.getLogger("protocol-engine")

# Optional OpenAI integration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
HAS_LIVE_OPENAI = bool(OPENAI_API_KEY and not OPENAI_API_KEY.startswith("sk-put-your") and len(OPENAI_API_KEY) > 20)

client = None
if HAS_LIVE_OPENAI:
    try:
        from openai import OpenAI
        client = OpenAI(api_key=OPENAI_API_KEY)
        logger.info("OpenAI client initialized for LLM-augmented protocol generation.")
    except Exception as e:
        logger.warning(f"Could not initialize OpenAI client: {e}")
        client = None


class ProtocolEngine:
    """
    Selects clinical protocols and synthesizes therapeutic responses based on
    patient emotional state, detected mental health condition, severity, and polyvagal state.
    """

    def select_intervention(
        self,
        condition: str,
        severity: str,
        polyvagal_state: str,
        intent: str,
        patterns: List[str],
        symptoms: List[str]
    ) -> Dict[str, Any]:
        """Determine primary therapeutic framework and specific coping exercise."""

        # 1. Behavioral pattern priority interventions (Shaan Kassam / ByeByePanic desensitization)
        for pat in patterns:
            if pat == "REASSURANCE_SEEKING":
                return {
                    "framework": "CBT / ERP (Exposure & Response Prevention)",
                    "intervention_type": "REASSURANCE_INTERRUPT",
                    "exercise": get_reassurance_interruption(),
                    "recommended_video": get_byebyepanic_video_recommendation("reassurance"),
                    "rationale": "Patient seeks external certainty; interrupt safety reassurance loop to build distress tolerance."
                }
            if pat == "SECOND_FLASH":
                return {
                    "framework": "ByeByePanic Nervous System Retraining (Dr. Claire Weekes / Shaan Kassam)",
                    "intervention_type": "SECOND_FLASH_DISARM",
                    "exercise": get_byebyepanic_second_flash_guide(),
                    "recommended_video": get_byebyepanic_video_recommendation("second flash"),
                    "rationale": "Patient is adding fear of fear (second flash) to biological sensations; disarm fear escalation."
                }
            if pat == "SAFETY_BEHAVIOR":
                return {
                    "framework": "ByeByePanic Behavioral Proof & Exposure",
                    "intervention_type": "SAFETY_BEHAVIOR_REDUCTION",
                    "exercise": get_byebyepanic_life_participation_guide(),
                    "recommended_video": get_byebyepanic_video_recommendation("avoidance"),
                    "rationale": "Address reliance on avoidance, safety behaviors, and low life participation."
                }
            if pat == "FIVE_F_FIX":
                return {
                    "framework": "ByeByePanic Non-Reaction & Desensitization",
                    "intervention_type": "FIVE_F_FIX",
                    "exercise": get_byebyepanic_fix_response_guide(),
                    "recommended_video": get_byebyepanic_video_recommendation("fix"),
                    "rationale": "Patient is frantically using techniques to force anxiety to stop; shift to non-doing and willing allowance."
                }
            if pat.startswith("FIVE_F_"):
                f_type = pat.replace("FIVE_F_", "")
                return {
                    "framework": "Polyvagal Autonomic Regulation",
                    "intervention_type": f"FIVE_F_{f_type}",
                    "exercise": get_five_f_intervention(f_type),
                    "recommended_video": get_byebyepanic_video_recommendation(f_type),
                    "rationale": f"Address patient autonomic {f_type} survival reaction with targeted somatic de-escalation."
                }

        # 2. Condition & Polyvagal state driven selection
        if condition == "Suicidal" or severity == "CRITICAL":
            return {
                "framework": "Crisis Protocol",
                "intervention_type": "CRISIS_SAFETY_PLAN",
                "exercise": {
                    "title": "Emergency Safety De-escalation",
                    "steps": [
                        "1. Immediate Pause: We are pausing therapeutic exploration to prioritize your physical safety.",
                        "2. Professional Contact: Connect immediately with free confidential support: iCall (9152987821) or Emergency Services (112).",
                        "3. Environmental Safety: Remove any items that could cause harm and stay with a trusted person."
                    ]
                },
                "recommended_video": None,
                "rationale": "High-risk crisis expression requires immediate safety protocol."
            }

        if condition == "Depression":
            if polyvagal_state == "DORSAL_VAGAL" or "numb" in symptoms or "empty" in symptoms:
                return {
                    "framework": "Polyvagal + CBT Behavioral Activation",
                    "intervention_type": "DORSAL_REGULATION_ACTIVATION",
                    "exercise": get_54321_grounding(),
                    "secondary_exercise": get_behavioral_activation(),
                    "recommended_video": get_byebyepanic_video_recommendation("depersonalization"),
                    "rationale": "Patient is in dorsal vagal shutdown/numbness. Begin with gentle sensory grounding, then micro-step activation."
                }
            else:
                return {
                    "framework": "CBT Thought Restructuring",
                    "intervention_type": "CBT_THOUGHT_RECORD",
                    "exercise": get_cbt_thought_record(),
                    "recommended_video": get_byebyepanic_video_recommendation("panic"),
                    "rationale": "Target depressogenic cognitive distortions with structured evidence testing."
                }

        elif condition == "Anxiety":
            if polyvagal_state == "SYMPATHETIC" or any(s in symptoms for s in ["racing heart", "panic", "chest tight", "trembling"]):
                return {
                    "framework": "ByeByePanic Somatic Desensitization & Polyvagal Regulation",
                    "intervention_type": "PHYSIOLOGICAL_SIGH",
                    "exercise": get_physiological_sigh(),
                    "secondary_exercise": get_byebyepanic_second_flash_guide(),
                    "recommended_video": get_byebyepanic_video_recommendation("heart"),
                    "rationale": "Acute sympathetic surge requires immediate physiological down-regulation before cognitive restructuring."
                }
            else:
                return {
                    "framework": "CBT Cognitive Reframing",
                    "intervention_type": "COGNITIVE_REFRAMING",
                    "exercise": get_cognitive_reframing("Anxious Anticipation"),
                    "recommended_video": get_byebyepanic_video_recommendation("second flash"),
                    "rationale": "Cognitive reframing to dismantle anxious catastrophic predictions."
                }

        elif condition == "Stress":
            return {
                "framework": "CBT & Polyvagal Regulation",
                "intervention_type": "478_BREATHING",
                "exercise": get_478_breathing(),
                "secondary_exercise": get_stop_skill(),
                "recommended_video": get_byebyepanic_video_recommendation("fix"),
                "rationale": "Provide rapid parasympathetic vagal reset paired with DBT STOP skill to prevent burnout."
            }

        elif condition == "Bipolar":
            return {
                "framework": "Psychoeducation & DBT Radical Acceptance",
                "intervention_type": "RADICAL_ACCEPTANCE",
                "exercise": get_radical_acceptance(),
                "recommended_video": None,
                "rationale": "Help patient regulate affective volatility and ground within reality without impulsive escalation."
            }

        elif condition == "Personality Disorder":
            return {
                "framework": "DBT Distress Tolerance",
                "intervention_type": "DBT_TIPP_SKILLS",
                "exercise": get_tipp_skills(),
                "secondary_exercise": get_stop_skill(),
                "recommended_video": None,
                "rationale": "Provide fast somatic temperature and paced breathing regulation for intense emotional dysregulation."
            }

        # Normal / Healthy state
        return {
            "framework": "Polyvagal / Positive Reinforcement",
            "intervention_type": "VENTRAL_MAINTENANCE",
            "exercise": get_ventral_maintenance(),
            "recommended_video": BYEBYEPANIC_RESOURCES[0],
            "rationale": "Support healthy ventral vagal functioning, resilience building, and gratitude."
        }

    def generate_response(
        self,
        patient_message: str,
        condition: str,
        severity: str,
        polyvagal_state: str,
        intent: str,
        patterns: List[str],
        symptoms: List[str],
        sentiment_score: float = 0.0,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Generate complete therapeutic response with empathy, psychoeducation,
        exercise steps, ByeByePanic video resource, and check-in prompt.
        """
        intervention = self.select_intervention(
            condition, severity, polyvagal_state, intent, patterns, symptoms
        )

        exercise = intervention["exercise"]
        framework = intervention["framework"]
        video_rec = intervention.get("recommended_video")

        # Crisis shortcut
        if condition == "Suicidal" or severity == "CRITICAL":
            crisis_msg = (
                "I hear how overwhelming things feel right now, and I care deeply about your safety. "
                "Because your wellbeing is the absolute priority, please connect directly with our emergency support lines:\n\n"
                "📞 iCall Helpline: 9152987821\n"
                "📞 Vandrevala Foundation: 1860-2662-345\n"
                "📞 National Emergency: 112\n\n"
                "You do not have to carry this alone. Please reach out to one of these services right now."
            )
            return {
                "response_text": crisis_msg,
                "framework_used": "Crisis Safety Protocol",
                "intervention_type": "CRISIS_SAFETY_PLAN",
                "exercise": exercise,
                "recommended_video": None,
                "polyvagal_target": "SAFETY_ANCHOR",
                "generated_by": "rule_engine",
                "is_crisis": True
            }

        # If live OpenAI client is available, generate LLM response informed by the protocol
        if client is not None:
            try:
                llm_response = self._generate_with_llm(
                    patient_message=patient_message,
                    condition=condition,
                    severity=severity,
                    polyvagal_state=polyvagal_state,
                    framework=framework,
                    exercise=exercise,
                    video_rec=video_rec,
                    conversation_history=conversation_history
                )
                if llm_response:
                    return {
                        "response_text": llm_response,
                        "framework_used": framework,
                        "intervention_type": intervention["intervention_type"],
                        "exercise": exercise,
                        "recommended_video": video_rec,
                        "polyvagal_target": polyvagal_state,
                        "generated_by": "openai_llm",
                        "is_crisis": False
                    }
            except Exception as e:
                logger.warning(f"LLM generation failed, using deterministic clinical engine: {e}")

        # Deterministic Clinical Response Assembly
        response_text = self._assemble_clinical_response(
            patient_message=patient_message,
            condition=condition,
            severity=severity,
            polyvagal_state=polyvagal_state,
            intent=intent,
            symptoms=symptoms,
            patterns=patterns,
            framework=framework,
            exercise=exercise,
            video_rec=video_rec
        )

        return {
            "response_text": response_text,
            "framework_used": framework,
            "intervention_type": intervention["intervention_type"],
            "exercise": exercise,
            "recommended_video": video_rec,
            "polyvagal_target": polyvagal_state,
            "generated_by": "clinical_rule_engine",
            "is_crisis": False
        }

    def _assemble_clinical_response(
        self,
        patient_message: str,
        condition: str,
        severity: str,
        polyvagal_state: str,
        intent: str,
        symptoms: List[str],
        patterns: List[str],
        framework: str,
        exercise: Dict[str, Any],
        video_rec: Optional[Dict[str, Any]] = None
    ) -> str:
        """Assembles structured therapeutic response following clinical communication guidelines."""

        # 1. Validation & Empathic Reflection
        if "SECOND_FLASH" in patterns:
            validation = (
                "I hear how intense that sudden fear feels. It makes total sense that your mind immediately jumps to 'What if?'"
            )
            psychoeducation = (
                "Remember what Shaan Kassam teaches on ByeByePanic: the 'First Flash' is just biology—adrenaline doing its job. "
                "The 'Second Flash' is when we add fear to the fear ('What if I lose control?'). "
                "The First Flash is harmless physical energy; the Second Flash is the only thing keeping panic alive."
            )
        elif "FIVE_F_FIX" in patterns:
            validation = (
                "I understand how exhausting it is to constantly try every technique under the sun to make this stop."
            )
            psychoeducation = (
                "You are caught in what ByeByePanic calls the 'FIX' response trap. Frantically doing exercises to force anxiety to vanish "
                "signals to your amygdala that there is a genuine emergency. Recovery happens not by fighting or fixing, but through non-reaction."
            )
        elif "racing heart" in symptoms or "panic" in symptoms or polyvagal_state == "SYMPATHETIC":
            validation = (
                "I hear how intense and overwhelming that physical sensation feels right now. "
                "When your heart races or chest tightens, it is completely understandable that your alarm system activates."
            )
            psychoeducation = (
                "What you are feeling is your autonomic nervous system firing a sympathetic fight-or-flight surge. "
                "Your body is releasing adrenaline to protect you, but this physical surge is not dangerous—it is an alarm going off in an empty room."
            )
        elif polyvagal_state == "DORSAL_VAGAL" or "numb" in symptoms or condition == "Depression":
            validation = (
                "Thank you for sharing that with me. Carrying that weight and feeling exhausted or disconnected "
                "takes a tremendous toll, and your experience is completely valid."
            )
            psychoeducation = (
                "When severe stress persists, the nervous system often drops into a dorsal vagal state—a protective shutdown "
                "where motivation feels flat and the world seems distant. You aren't lazy or broken; your system is resting in safe mode."
            )
        elif "REASSURANCE_SEEKING" in patterns:
            validation = (
                "I notice how deeply you are wanting certainty right now that everything is going to be alright. "
                "That pull to ask for reassurance is so painful and convincing."
            )
            psychoeducation = (
                "While hearing 'you're fine' gives temporary relief for 5 minutes, it accidentally teaches the brain that uncertainty is dangerous. "
                "As Shaan Kassam emphasizes, real recovery comes from proving to yourself that you can tolerate uncertainty."
            )
        else:
            validation = "I appreciate you opening up about what is going on for you today."
            psychoeducation = f"Using {framework}, we can take this step by step so you don't have to carry this alone."

        # 2. Coping Exercise Steps
        exercise_title = exercise.get("title", "Grounded Coping Exercise")
        steps = exercise.get("steps", [])
        steps_formatted = "\n".join([f"  • {s}" for s in steps]) if steps else ""
        guidance = exercise.get("philosophy", "") or exercise.get("guidance", "")
        if guidance:
            guidance = f"\n\n{guidance}"

        reflection_prompt = exercise.get(
            "reflection_prompt",
            "How does your body feel as you read through this?"
        )

        # 3. Optional Curated Video Resource
        video_block = ""
        if video_rec:
            video_block = (
                f"\n\n🎥 **Recommended Guide from {video_rec['channel']}:**\n"
                f"[{video_rec['title']}]({video_rec['url']})\n"
                f"*Key Insight: {video_rec['key_takeaway']}*"
            )

        # 4. Assemble complete message
        response = (
            f"{validation}\n\n"
            f"{psychoeducation}{guidance}\n\n"
            f"Here is a grounding practice we can try together right now:\n"
            f"**{exercise_title}**\n"
            f"{steps_formatted}{video_block}\n\n"
            f"{reflection_prompt}"
        )

        return response.strip()

    def _generate_with_llm(
        self,
        patient_message: str,
        condition: str,
        severity: str,
        polyvagal_state: str,
        framework: str,
        exercise: Dict[str, Any],
        video_rec: Optional[Dict[str, Any]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Optional[str]:
        """Calls OpenAI to generate nuanced, empathetic response constrained by clinical instructions."""
        video_info = f"Recommended Video: {video_rec['title']} ({video_rec['url']})" if video_rec else "None"
        system_prompt = (
            f"You are MindCare AI, a clinically grounded, empathetic mental health companion.\n"
            f"The patient is currently assessed with: Condition={condition}, Severity={severity}, Polyvagal State={polyvagal_state}.\n"
            f"Your active therapeutic framework is: {framework} (incorporating Shaan Kassam / ByeByePanic desensitization principles).\n"
            f"Recommended Coping Exercise: {exercise.get('title')}\n"
            f"Exercise Steps: {exercise.get('steps')}\n"
            f"{video_info}\n\n"
            f"CLINICAL GUIDELINES:\n"
            f"1. Tone: Warm, empathetic, non-judgmental, clinically responsible.\n"
            f"2. Validation: Acknowledge the patient's emotional pain without toxic positivity.\n"
            f"3. Psychoeducation: Demystify what their nervous system or thoughts are doing (first flash vs second flash, behavioral proof).\n"
            f"4. Action: Walk them through the recommended exercise gently and reference the video guide if helpful.\n"
            f"5. End with a compassionate, open-ended reflection question.\n"
            f"6. NEVER diagnose or claim to replace a human psychiatrist."
        )

        messages = [{"role": "system", "content": system_prompt}]
        if conversation_history:
            for turn in conversation_history[-4:]:
                messages.append({"role": turn.get("role", "user"), "content": turn.get("content", "")})
        messages.append({"role": "user", "content": patient_message})

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0.7,
            max_tokens=500,
        )
        return response.choices[0].message.content.strip()
