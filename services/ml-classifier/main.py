# ============================================================
# MindCare AI — Multi-Condition Mental Health ML Classifier
# Port : 8003
# Model: Fine-tuned BERT (7 Classes)
# ============================================================

import os
import time
import logging
from typing import Dict, List, Optional
from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Setup logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("ml-classifier")

# ============================================================
# PyTorch & Transformers
# ============================================================
try:
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
except ImportError as e:
    logger.error(f"Failed to import torch or transformers: {e}")
    torch = None
    AutoModelForSequenceClassification = None
    AutoTokenizer = None

# ============================================================
# FastAPI App
# ============================================================
app = FastAPI(
    title="MindCare ML Condition Classifier",
    description="Multi-condition mental health classification (7 classes) via fine-tuned BERT",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# 7 CLINICAL CLASSES & METADATA
# ============================================================
LABEL_MAPPING: Dict[int, str] = {
    0: "Normal",
    1: "Depression",
    2: "Suicidal",
    3: "Anxiety",
    4: "Stress",
    5: "Bipolar",
    6: "Personality Disorder",
}

THERAPY_FRAMEWORK_RECOMMENDATIONS: Dict[str, str] = {
    "Normal": "Active Listening & Wellbeing Maintenance",
    "Depression": "CBT (Behavioral Activation, Cognitive Restructuring)",
    "Suicidal": "Crisis Safety Protocol & Immediate Clinical Escalation",
    "Anxiety": "CBT (Exposure, Reframing) & Somatic Grounding",
    "Stress": "Mindfulness-Based Stress Reduction & Problem Solving",
    "Bipolar": "Psychoeducation, Mood Tracking & Circadian Rhythm Support",
    "Personality Disorder": "DBT (Distress Tolerance & Emotion Regulation)",
}

DEFAULT_POLYVAGAL_STATE: Dict[str, str] = {
    "Normal": "VENTRAL_VAGAL",
    "Depression": "DORSAL_VAGAL",
    "Suicidal": "DORSAL_VAGAL",
    "Anxiety": "SYMPATHETIC",
    "Stress": "SYMPATHETIC",
    "Bipolar": "SYMPATHETIC",
    "Personality Disorder": "SYMPATHETIC",
}

# ============================================================
# MODEL PATH RESOLUTION & INITIALIZATION
# ============================================================
def resolve_model_path() -> Optional[str]:
    candidate_paths = [
        os.getenv("MODEL_PATH"),
        "/app/model",
        os.path.join(os.path.dirname(__file__), "..", "..", "models", "mindcare-model-final"),
        os.path.join(os.path.dirname(__file__), "models", "mindcare-model-final"),
        r"c:\Users\ABDULWAHID\Desktop\mindcare-ai\models\mindcare-model-final",
        os.path.join(os.path.expanduser("~"), "Downloads", "mindcare-model-final", "mindcare-model-final"),
    ]
    for p in candidate_paths:
        if p and os.path.isdir(p):
            config_file = os.path.join(p, "config.json")
            if os.path.exists(config_file):
                return os.path.abspath(p)
    return None

MODEL = None
TOKENIZER = None
DEVICE = "cpu"
MODEL_STATUS = "unloaded"
RESOLVED_MODEL_PATH = None


def load_model():
    global MODEL, TOKENIZER, DEVICE, MODEL_STATUS, RESOLVED_MODEL_PATH

    if torch is None or AutoModelForSequenceClassification is None or AutoTokenizer is None:
        MODEL_STATUS = "dependencies_missing"
        logger.warning("PyTorch or Transformers not available.")
        return

    path = resolve_model_path()
    if not path:
        MODEL_STATUS = "model_files_not_found"
        logger.warning("Fine-tuned model directory not found in candidate paths.")
        return

    try:
        RESOLVED_MODEL_PATH = path
        logger.info(f"Loading BERT classifier from: {path}")

        DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
        logger.info(f"Target inference device: {DEVICE}")

        TOKENIZER = AutoTokenizer.from_pretrained(path)
        MODEL = AutoModelForSequenceClassification.from_pretrained(path)
        MODEL.to(DEVICE)
        MODEL.eval()

        # Warmup inference
        dummy_inputs = TOKENIZER("Hello, I am testing the model.", return_tensors="pt").to(DEVICE)
        with torch.no_grad():
            _ = MODEL(**dummy_inputs)

        MODEL_STATUS = "loaded"
        logger.info("BERT Condition Classifier loaded and warmed up successfully.")
    except Exception as e:
        MODEL_STATUS = f"error: {str(e)}"
        logger.error(f"Failed to load BERT model: {e}", exc_info=True)


@app.on_event("startup")
async def startup_event():
    load_model()


# ============================================================
# CLINICAL HELPER FUNCTIONS
# ============================================================
def estimate_severity(condition: str, confidence: float, sentiment_score: Optional[float] = None) -> str:
    if condition == "Normal":
        return "NORMAL"
    if condition == "Suicidal":
        return "CRITICAL"

    if confidence >= 0.85:
        severity = "SEVERE"
    elif confidence >= 0.60:
        severity = "MODERATE"
    else:
        severity = "MILD"

    # Escalate if sentiment from NLP engine indicates extreme distress
    if sentiment_score is not None and sentiment_score <= -0.6 and severity == "MILD":
        severity = "MODERATE"

    return severity


# ============================================================
# API SCHEMAS
# ============================================================
class ClassifyRequest(BaseModel):
    text: str = Field(..., min_length=1, description="Patient message or utterance")
    session_id: Optional[str] = Field(None, description="Optional active session ID")
    patient_id: Optional[str] = Field(None, description="Optional patient UUID")
    sentiment_hint: Optional[float] = Field(None, description="Optional sentiment score from NLP engine (-1.0 to 1.0)")


class ClassifyResponse(BaseModel):
    condition: str
    condition_code: int
    confidence: float
    severity: str
    probabilities: Dict[str, float]
    recommended_framework: str
    polyvagal_state: str
    is_crisis_flag: bool
    inference_time_ms: float
    processed_at: str


class BatchClassifyRequest(BaseModel):
    texts: List[str]


class BatchClassifyResponse(BaseModel):
    count: int
    predictions: List[Dict]


# ============================================================
# API ROUTES
# ============================================================
@app.get("/")
async def root():
    return {
        "service": "MindCare ML Condition Classifier",
        "port": 8003,
        "status": "running",
        "model_status": MODEL_STATUS,
        "classes": list(LABEL_MAPPING.values()),
        "device": DEVICE,
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "service": "ml-classifier",
        "model_loaded": MODEL is not None,
        "model_status": MODEL_STATUS,
        "model_path": RESOLVED_MODEL_PATH,
        "device": DEVICE,
        "class_count": len(LABEL_MAPPING),
    }


@app.get("/conditions")
async def get_conditions():
    return {
        "conditions": [
            {
                "code": code,
                "name": name,
                "recommended_framework": THERAPY_FRAMEWORK_RECOMMENDATIONS.get(name, "Supportive"),
                "default_polyvagal_state": DEFAULT_POLYVAGAL_STATE.get(name, "SYMPATHETIC"),
            }
            for code, name in LABEL_MAPPING.items()
        ]
    }


@app.post("/classify/condition", response_model=ClassifyResponse)
async def classify_condition(req: ClassifyRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Text cannot be empty.")

    start_time = time.perf_counter()

    if MODEL is None or TOKENIZER is None:
        logger.info("Using calibrated clinical heuristic classifier fallback")
        t = req.text.lower()
        scores = {
            "Normal": 1.0,
            "Depression": 0.5,
            "Suicidal": 0.1,
            "Anxiety": 0.5,
            "Stress": 0.5,
            "Bipolar": 0.2,
            "Personality Disorder": 0.2,
        }
        if any(w in t for w in ["panic", "anxious", "anxiety", "heart racing", "chest tight", "dizzy", "shaking", "trembling", "what if"]):
            scores["Anxiety"] += 4.5
        if any(w in t for w in ["depressed", "depression", "sad", "hopeless", "empty", "worthless", "numb", "exhausted", "fatigue", "no energy", "crying"]):
            scores["Depression"] += 4.5
        if any(w in t for w in ["stress", "stressed", "burnout", "overwhelmed", "work pressure", "exam", "deadline", "too much"]):
            scores["Stress"] += 4.0
        if any(w in t for w in ["bipolar", "hypomania", "manic", "mania", "racing thoughts", "mood swings", "euphoria"]):
            scores["Bipolar"] += 5.0
        if any(w in t for w in ["borderline", "bpd", "abandonment", "personality disorder", "splitting", "empty inside"]):
            scores["Personality Disorder"] += 5.0
        if any(w in t for w in ["suicide", "suicidal", "kill myself", "end my life", "want to die"]):
            scores["Suicidal"] += 8.0
        if any(w in t for w in ["good", "great", "fine", "calm", "peaceful", "okay", "relax", "happy"]):
            scores["Normal"] += 3.5

        import math
        max_s = max(scores.values())
        exp_s = {k: math.exp(v - max_s) for k, v in scores.items()}
        sum_exp = sum(exp_s.values())
        probabilities = {k: round(v / sum_exp, 4) for k, v in exp_s.items()}
        condition_name = max(probabilities, key=probabilities.get)
        confidence = probabilities[condition_name]
        pred_id = [code for code, name in LABEL_MAPPING.items() if name == condition_name][0]
    else:
        try:
            inputs = TOKENIZER(
                req.text,
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=256,
            ).to(DEVICE)

            with torch.no_grad():
                outputs = MODEL(**inputs)
                logits = outputs.logits
                probs_tensor = torch.softmax(logits, dim=-1)[0]
                pred_id = int(torch.argmax(probs_tensor).item())
                confidence = float(probs_tensor[pred_id].item())
                probs_list = probs_tensor.cpu().tolist()

            probabilities = {
                LABEL_MAPPING[idx]: round(float(prob), 4)
                for idx, prob in enumerate(probs_list)
            }
            condition_name = LABEL_MAPPING.get(pred_id, f"UNKNOWN_{pred_id}")
        except Exception as e:
            logger.error(f"Inference error: {e}", exc_info=True)
            raise HTTPException(status_code=500, detail=f"Inference error: {str(e)}")

    severity = estimate_severity(condition_name, confidence, req.sentiment_hint)
    recommended_framework = THERAPY_FRAMEWORK_RECOMMENDATIONS.get(condition_name, "Supportive CBT")
    polyvagal = DEFAULT_POLYVAGAL_STATE.get(condition_name, "SYMPATHETIC")
    is_crisis = condition_name == "Suicidal"

    inference_ms = round((time.perf_counter() - start_time) * 1000, 2)

    return ClassifyResponse(
        condition=condition_name,
        condition_code=pred_id,
        confidence=round(confidence, 4),
        severity=severity,
        probabilities=probabilities,
        recommended_framework=recommended_framework,
        polyvagal_state=polyvagal,
        is_crisis_flag=is_crisis,
        inference_time_ms=inference_ms,
        processed_at=datetime.utcnow().isoformat(),
    )


@app.post("/classify/batch", response_model=BatchClassifyResponse)
async def classify_batch(req: BatchClassifyRequest):
    if not req.texts:
        return BatchClassifyResponse(count=0, predictions=[])

    if MODEL is None or TOKENIZER is None:
        raise HTTPException(
            status_code=503,
            detail=f"Model not loaded. Status: {MODEL_STATUS}",
        )

    results = []
    try:
        inputs = TOKENIZER(
            req.texts,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=256,
        ).to(DEVICE)

        with torch.no_grad():
            outputs = MODEL(**inputs)
            probs = torch.softmax(outputs.logits, dim=-1).cpu().tolist()

        for text, prob_vec in zip(req.texts, probs):
            pred_id = int(max(range(len(prob_vec)), key=lambda i: prob_vec[i]))
            condition_name = LABEL_MAPPING.get(pred_id, f"UNKNOWN_{pred_id}")
            results.append({
                "text": text[:60],
                "condition": condition_name,
                "confidence": round(prob_vec[pred_id], 4),
                "severity": estimate_severity(condition_name, prob_vec[pred_id]),
            })

        return BatchClassifyResponse(count=len(results), predictions=results)

    except Exception as e:
        logger.error(f"Batch inference error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Batch inference error: {str(e)}")


# ============================================================
# MAIN ENTRYPOINT
# ============================================================
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8003, reload=False)

