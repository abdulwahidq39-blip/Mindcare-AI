# ============================================================
# MindCare AI — Voice & Acoustic Analysis Engine
# Stage 4b: Speech Transcription & Acoustic Prosody Features
# ============================================================

from typing import Dict, Any, Optional
from pydantic import BaseModel, Field


class VoiceInputData(BaseModel):
    transcript: Optional[str] = Field(None, description="Transcribed speech text")
    pitch_mean_hz: Optional[float] = Field(None, ge=0, description="Mean fundamental frequency (F0) in Hz")
    pitch_variability: Optional[float] = Field(None, ge=0, description="Standard deviation of F0 in Hz")
    speaking_rate_wpm: Optional[float] = Field(None, ge=0, description="Speaking rate in words per minute")
    energy_rms: Optional[float] = Field(None, ge=0, le=1.0, description="Root mean square volume energy (0-1)")
    pause_ratio: Optional[float] = Field(None, ge=0, le=1.0, description="Ratio of silent pauses to speech (0-1)")
    vocal_tension: Optional[float] = Field(None, ge=0, le=1.0, description="Estimated vocal tension / tremor index (0-1)")
    duration_seconds: Optional[float] = Field(None, ge=0, description="Audio utterance duration in seconds")


class VoiceAnalysisResult(BaseModel):
    available: bool
    status: str
    transcript: Optional[str] = None
    acoustic_affect: str = "UNKNOWN"
    stress_index: float = 0.0
    prosody_summary: str = "No voice input provided"
    metrics: Dict[str, Any] = Field(default_factory=dict)
    polyvagal_vocal_cue: str = "VENTRAL_VAGAL"


def analyze_voice_acoustics(voice_input: Optional[VoiceInputData]) -> VoiceAnalysisResult:
    """
    Performs clinical prosody and acoustic analysis on speech features:
    - Identifies Sympathetic hyperarousal (rapid rate, pitch instability, vocal tension)
    - Identifies Dorsal Vagal flat affect (monotone, psychomotor slowing, elongated pauses)
    - Identifies Ventral Vagal regulated prosody (balanced pitch, normal tempo, low tension)
    """
    if voice_input is None or (
        voice_input.pitch_mean_hz is None and 
        voice_input.speaking_rate_wpm is None and 
        not voice_input.transcript
    ):
        return VoiceAnalysisResult(
            available=False,
            status="OMITTED_INPUT",
            transcript=None,
            acoustic_affect="OMITTED",
            stress_index=0.0,
            prosody_summary="Voice input was not provided for this turn.",
            metrics={},
            polyvagal_vocal_cue="VENTRAL_VAGAL",
        )

    pitch = voice_input.pitch_mean_hz or 160.0
    pitch_var = voice_input.pitch_variability or 25.0
    wpm = voice_input.speaking_rate_wpm or 130.0
    rms = voice_input.energy_rms or 0.35
    pause = voice_input.pause_ratio or 0.15
    tension = voice_input.vocal_tension or 0.20

    # Calculate Acoustic Stress Index (0.0 to 1.0)
    # Elevated by rapid rate (>160), high pitch SD (>45), high tension (>0.5), or low energy + high pause (depressive withdrawal)
    rate_stress = max(0.0, min(1.0, (wpm - 120.0) / 70.0))
    tension_stress = tension
    pitch_instability = max(0.0, min(1.0, (pitch_var - 20.0) / 40.0))
    withdrawal_stress = max(0.0, min(1.0, (pause - 0.25) / 0.4)) * (1.0 - min(1.0, rms * 2.0))

    stress_index = round(min(1.0, 0.35 * rate_stress + 0.35 * tension_stress + 0.20 * pitch_instability + 0.10 * withdrawal_stress), 3)

    # Classify Acoustic Affect & Polyvagal vocal cue
    if wpm >= 165 or (pitch_var >= 45 and tension >= 0.50):
        acoustic_affect = "HYPERAROUSAL"
        polyvagal_cue = "SYMPATHETIC"
        summary = f"Rapid speaking rate ({round(wpm)} WPM) and elevated vocal tension indicate autonomic sympathetic arousal."
    elif (pitch_var <= 14 and pause >= 0.30) or (wpm <= 95 and pause >= 0.35):
        acoustic_affect = "FLAT_AFFECT"
        polyvagal_cue = "DORSAL_VAGAL"
        summary = f"Constricted pitch variability and prolonged silence pauses ({round(pause*100)}%) indicate psychomotor slowing."
    elif stress_index >= 0.65:
        acoustic_affect = "ELEVATED_TENSION"
        polyvagal_cue = "SYMPATHETIC"
        summary = f"Acoustic indicators reflect elevated vocal strain and autonomic activation (stress index: {stress_index})."
    else:
        acoustic_affect = "REGULATED"
        polyvagal_cue = "VENTRAL_VAGAL"
        summary = f"Balanced prosody, steady tempo ({round(wpm)} WPM), and low vocal tension indicate regulated autonomic tone."

    return VoiceAnalysisResult(
        available=True,
        status="PROCESSED",
        transcript=voice_input.transcript,
        acoustic_affect=acoustic_affect,
        stress_index=stress_index,
        prosody_summary=summary,
        metrics={
            "pitch_mean_hz": round(pitch, 1),
            "pitch_variability_hz": round(pitch_var, 1),
            "speaking_rate_wpm": round(wpm, 1),
            "energy_rms": round(rms, 3),
            "pause_ratio": round(pause, 3),
            "vocal_tension": round(tension, 3),
            "duration_sec": voice_input.duration_seconds or 0.0,
        },
        polyvagal_vocal_cue=polyvagal_cue,
    )
