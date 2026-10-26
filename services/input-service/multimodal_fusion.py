# ============================================================
# MindCare AI — Multimodal Fusion & Uncertainty Handling Engine
# Stage 5: Combine Available Signals, Account for Missing Inputs,
#          and Avoid Unsupported Clinical Claims
# ============================================================

import math
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

from voice_analyzer import VoiceAnalysisResult


class SelfReportedMoodCheckin(BaseModel):
    mood_score: Optional[int] = Field(None, ge=1, le=10, description="Self-reported mood on 1-10 scale")
    energy_level: Optional[str] = Field("MEDIUM", description="Self-reported energy: LOW, MEDIUM, HIGH")
    primary_tag: Optional[str] = Field(None, description="Optional focus tag (e.g. Work Stress, Panic Surge)")


class TriModalComparativeAnalysis(BaseModel):
    text_only: Dict[str, Any]
    audio_only: Dict[str, Any]
    combined: Dict[str, Any]
    cross_modal_discordance: float
    discordance_explanation: str
    epistemic_uncertainty: float
    uncertainty_signal_disclaimer: str = (
        "Acoustic features are treated as uncertain physiological signals rather than conclusive proof of someone's emotional or clinical state."
    )


class MultimodalFusionResult(BaseModel):
    fused_condition: str
    fused_severity: str
    fused_polyvagal_state: str
    raw_confidence: float
    calibrated_confidence: float
    epistemic_uncertainty: float
    uncertainty_level: str # 'LOW', 'MODERATE', 'HIGH'
    modalities_present: List[str]
    missing_modalities: List[str]
    modality_weights: Dict[str, float]
    cross_modal_discordance: float
    entropy_score: float
    non_diagnostic_observation: str
    clinical_recommendation_tier: str
    disclaimer: str
    tri_modal_comparison: Optional[TriModalComparativeAnalysis] = None


def compute_shannon_entropy(probabilities: Dict[str, float]) -> float:
    """Computes normalized Shannon entropy H(p) / log2(N) in [0, 1]."""
    if not probabilities:
        return 0.5
    probs = [max(1e-6, p) for p in probabilities.values() if p > 0]
    total = sum(probs)
    probs = [p / total for p in probs]
    h = -sum(p * math.log2(p) for p in probs)
    max_h = math.log2(len(probabilities)) if len(probabilities) > 1 else 1.0
    return round(min(1.0, max(0.0, h / max_h)), 4)


def fuse_multimodal_signals(
    text_condition: str,
    text_confidence: float,
    class_probabilities: Dict[str, float],
    sentiment_score: float,
    detected_symptoms: List[str],
    intent: str,
    voice_result: VoiceAnalysisResult,
    self_report: Optional[SelfReportedMoodCheckin] = None,
) -> MultimodalFusionResult:
    """
    Executes Stage 5 Multimodal Fusion:
    1. Combines available signals (text condition & sentiment, voice acoustics, self-reported check-in).
    2. Accounts for missing inputs gracefully with dynamic weighting.
    3. Quantifies cross-modal dissonance & epistemic uncertainty.
    4. Applies non-diagnostic framing to avoid unsupported clinical claims.
    """

    # 1. Determine Present vs. Missing Modalities
    present: List[str] = ["text"]
    missing: List[str] = []

    has_voice = voice_result.available
    if has_voice:
        present.append("voice_acoustics")
    else:
        missing.append("voice_acoustics")

    has_self_report = self_report is not None and self_report.mood_score is not None
    if has_self_report:
        present.append("self_reported_mood")
    else:
        missing.append("self_reported_mood")

    # 2. Dynamic Modality Weight Allocation
    if has_voice and has_self_report:
        weights = {"text": 0.50, "voice_acoustics": 0.25, "self_reported_mood": 0.25}
    elif has_self_report:
        weights = {"text": 0.65, "self_reported_mood": 0.35}
    elif has_voice:
        weights = {"text": 0.65, "voice_acoustics": 0.35}
    else:
        weights = {"text": 1.00}

    # 3. Calculate Cross-Modal Discordance D in [0, 1]
    discordance = 0.0

    # Discordance component A: Text sentiment vs. Self-reported mood
    if has_self_report:
        # Map 1-10 mood to valence in [-1.0, 1.0]: 1 -> -1.0, 5.5 -> 0.0, 10 -> +1.0
        self_valence = (self_report.mood_score - 5.5) / 4.5
        valence_diff = abs(sentiment_score - self_valence) / 2.0  # normalized [0, 1]
        discordance += 0.5 * valence_diff

    # Discordance component B: Voice acoustic stress vs. Text sentiment/condition
    if has_voice:
        voice_stress = voice_result.stress_index
        # If text condition is "Normal" but voice stress is high (>0.7), elevated conflict
        if text_condition == "Normal" and voice_stress >= 0.65:
            discordance += 0.35
        # If text is Anxiety but voice is completely relaxed (stress < 0.2)
        elif text_condition in ["Anxiety", "Suicidal"] and voice_stress <= 0.20:
            discordance += 0.25
        else:
            # Low discordance when acoustic state aligns with text
            discordance += 0.10 * abs(voice_stress - (1.0 if text_condition in ["Anxiety", "Stress"] else 0.5))

    discordance = round(min(1.0, discordance), 4)

    # 4. Epistemic Uncertainty Calculation
    entropy_norm = compute_shannon_entropy(class_probabilities)
    missing_penalty = 0.15 if len(missing) == 2 else 0.08 if len(missing) == 1 else 0.0

    # U = 0.45 * Entropy + 0.35 * Discordance + Missing Penalty
    uncertainty = round(min(1.0, (0.45 * entropy_norm) + (0.35 * discordance) + missing_penalty), 3)

    if uncertainty < 0.25:
        uncertainty_level = "LOW"
    elif uncertainty <= 0.52:
        uncertainty_level = "MODERATE"
    else:
        uncertainty_level = "HIGH"

    # Calibrate confidence using uncertainty
    calibrated_confidence = max(0.18, round(text_confidence * (1.0 - 0.42 * uncertainty), 3))

    # 5. Multimodal Condition & Polyvagal State Synthesis
    fused_condition = text_condition
    fused_polyvagal = "SYMPATHETIC"

    # Incorporate Voice Acoustic cues
    if has_voice:
        if voice_result.polyvagal_vocal_cue == "DORSAL_VAGAL" and fused_condition == "Depression":
            fused_polyvagal = "DORSAL_VAGAL"
        elif voice_result.polyvagal_vocal_cue == "SYMPATHETIC":
            fused_polyvagal = "SYMPATHETIC"
        elif voice_result.polyvagal_vocal_cue == "VENTRAL_VAGAL" and fused_condition == "Normal":
            fused_polyvagal = "VENTRAL_VAGAL"

    # Incorporate Self-Reported Check-in
    if has_self_report:
        mood = self_report.mood_score
        energy = (self_report.energy_level or "MEDIUM").upper()

        if mood <= 3:
            if energy == "LOW" and fused_condition in ["Depression", "Stress", "Normal"]:
                fused_condition = "Depression"
                fused_polyvagal = "DORSAL_VAGAL"
            elif energy == "HIGH" and fused_condition in ["Anxiety", "Normal"]:
                fused_condition = "Anxiety"
                fused_polyvagal = "SYMPATHETIC"
        elif mood >= 8 and len(detected_symptoms) == 0 and text_condition != "Suicidal":
            fused_condition = "Normal"
            fused_polyvagal = "VENTRAL_VAGAL"

    # Determine Severity Tier
    if fused_condition == "Normal":
        fused_severity = "NORMAL"
    elif fused_condition == "Suicidal":
        fused_severity = "CRITICAL"
    elif has_self_report and self_report.mood_score <= 2:
        fused_severity = "SEVERE"
    elif calibrated_confidence >= 0.80 or len(detected_symptoms) >= 3:
        fused_severity = "SEVERE"
    elif calibrated_confidence >= 0.55 or len(detected_symptoms) >= 1:
        fused_severity = "MODERATE"
    else:
        fused_severity = "MILD"

    # 6. Non-Diagnostic Framing (Avoid Unsupported Clinical Claims)
    if uncertainty_level == "LOW":
        evidence_tag = "Consistent behavioral patterns across available signals"
    elif uncertainty_level == "MODERATE":
        evidence_tag = "Tentative pattern observations with moderate cross-signal variability"
    else:
        evidence_tag = "Elevated signal divergence; observations are strictly exploratory"

    observation = (
        f"Observable linguistic patterns, acoustic features, and self-reported check-in markers "
        f"align with symptoms of {fused_condition} ({fused_severity}). "
        f"[{evidence_tag}]. "
        f"This evaluation represents supportive algorithmic pattern tracking and NOT a clinical or medical diagnosis."
    )

    if fused_severity in ["SEVERE", "CRITICAL"] or uncertainty_level == "HIGH":
        recommendation_tier = "PROFESSIONAL_CONSULTATION_RECOMMENDED"
    elif fused_severity == "MODERATE":
        recommendation_tier = "GUIDED_SELF_REFLECTION_&_MONITORING"
    else:
        recommendation_tier = "ROUTINE_WELLBEING_MAINTENANCE"

    disclaimer = (
        "Mandatory Medical Disclaimer: MindCare AI is an experimental supportive prototype, "
        "not a certified medical or diagnostic device. Outputs do not constitute clinical diagnoses. "
        "In a crisis, immediately contact emergency services (112) or professional helplines."
    )

    # 7. Tri-Modal Comparative Analysis (Research Contribution: Text-Only vs. Audio-Only vs. Combined Fused)
    if has_voice:
        audio_affect = voice_result.acoustic_affect
        stress = voice_result.stress_index
        pitch_f0 = voice_result.metrics.get("pitch_f0_mean_hz", 0.0) if voice_result.metrics else 0.0
        tempo_wpm = voice_result.metrics.get("speaking_rate_wpm", 0.0) if voice_result.metrics else 0.0

        if audio_affect == "HYPERAROUSAL" or stress >= 0.65:
            audio_pred_cond = "Anxiety / Panic Surge"
            audio_conf = round(min(0.92, 0.55 + stress * 0.35), 2)
            audio_probs = {"Anxiety": audio_conf, "Stress": round(audio_conf * 0.7, 2), "Normal": round(max(0.05, 1.0 - audio_conf), 2)}
        elif audio_affect == "FLAT_AFFECT" or (pitch_f0 > 0 and pitch_f0 < 130 and tempo_wpm < 105):
            audio_pred_cond = "Depressive Psychomotor Slowing"
            audio_conf = 0.75
            audio_probs = {"Depression": 0.75, "Stress": 0.15, "Normal": 0.10}
        else:
            audio_pred_cond = "Regulated Baseline (Normal)"
            audio_conf = 0.82
            audio_probs = {"Normal": 0.82, "Anxiety": 0.10, "Depression": 0.08}

        audio_only_data = {
            "status": "AVAILABLE",
            "inferred_condition": audio_pred_cond,
            "confidence": audio_conf,
            "acoustic_affect": audio_affect,
            "stress_index": stress,
            "pitch_f0_mean_hz": pitch_f0,
            "speaking_rate_wpm": tempo_wpm,
            "probabilities": audio_probs,
            "autonomic_state": voice_result.polyvagal_vocal_cue,
        }
    else:
        audio_only_data = {
            "status": "OMITTED_INPUT",
            "inferred_condition": "Awaiting Voice Audio",
            "confidence": 0.0,
            "acoustic_affect": "OMITTED",
            "stress_index": 0.0,
            "probabilities": {},
            "autonomic_state": "UNKNOWN",
        }

    text_only_data = {
        "status": "AVAILABLE",
        "condition": text_condition,
        "confidence": round(text_confidence, 3),
        "sentiment_score": sentiment_score,
        "intent": intent,
        "detected_symptoms": detected_symptoms,
        "class_probabilities": class_probabilities or {text_condition: round(text_confidence, 2)},
    }

    combined_data = {
        "status": "FUSED",
        "fused_condition": fused_condition,
        "calibrated_confidence": calibrated_confidence,
        "fused_severity": fused_severity,
        "fused_polyvagal_state": fused_polyvagal,
        "modality_weights": weights,
    }

    if not has_voice:
        discordance_desc = "Single-modality baseline (text only). Cross-modal discordance is zero."
    elif discordance < 0.20:
        discordance_desc = f"High cross-modal concordance: Text linguistic cues ({text_condition}) directly align with vocal acoustic affect ({voice_result.acoustic_affect})."
    elif discordance < 0.45:
        discordance_desc = f"Moderate cross-modal divergence: Acoustic features reflect {voice_result.acoustic_affect} with tension {voice_result.stress_index}, partially modulating text condition {text_condition}."
    else:
        discordance_desc = f"High cross-modal discordance: Notable gap between linguistic content ({text_condition}) and acoustic prosodic state ({voice_result.acoustic_affect}). Epistemic uncertainty is elevated."

    tri_modal = TriModalComparativeAnalysis(
        text_only=text_only_data,
        audio_only=audio_only_data,
        combined=combined_data,
        cross_modal_discordance=discordance,
        discordance_explanation=discordance_desc,
        epistemic_uncertainty=uncertainty,
        uncertainty_signal_disclaimer="Acoustic features are treated as uncertain physiological signals rather than conclusive proof of someone's emotional or clinical state."
    )

    return MultimodalFusionResult(
        fused_condition=fused_condition,
        fused_severity=fused_severity,
        fused_polyvagal_state=fused_polyvagal,
        raw_confidence=round(text_confidence, 4),
        calibrated_confidence=calibrated_confidence,
        epistemic_uncertainty=uncertainty,
        uncertainty_level=uncertainty_level,
        modalities_present=present,
        missing_modalities=missing,
        modality_weights=weights,
        cross_modal_discordance=discordance,
        entropy_score=entropy_norm,
        non_diagnostic_observation=observation,
        clinical_recommendation_tier=recommendation_tier,
        disclaimer=disclaimer,
        tri_modal_comparison=tri_modal,
    )
