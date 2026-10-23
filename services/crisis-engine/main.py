# ============================================================
# MindCare AI — Crisis Detection Engine
# Port: 8005
# IMPORTANT: This engine is RULE-BASED ONLY
#            Never uses LLM — prevents hallucination
# ============================================================

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import os

try:
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
except Exception:
    torch = None
    AutoModelForSequenceClassification = None
    AutoTokenizer = None

app = FastAPI(
    title="MindCare Crisis Engine",
    description="Rule-based crisis detection — never uses LLM",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ============================================================
# CRISIS LEXICON
# ============================================================

# Phrases that ALWAYS indicate crisis
EXPLICIT_TRIGGERS = [
    "want to die",
    "kill myself",
    "end my life",
    "take my life",
    "suicide",
    "suicidal",
    "self harm",
    "self-harm",
    "hurt myself",
    "cut myself",
    "no reason to live",
    "better off dead",
    "overdose",
    "don't want to live",
    "don't want to be here",
    "want to be dead",
    "end it all",
    "end it tonight",
    "end the pain",
    "rather be dead",
    "wish i was dead",
    "wish i were dead",
]

# Phrases that strongly suggest crisis
IMPLICIT_TRIGGERS = [
    "goodbye forever",
    "last time you hear from me",
    "nobody would miss me",
    "no one would miss me",
    "nobody cares if i die",
    "make the pain stop forever",
    "final goodbye",
    "won't be here tomorrow",
    "won't be around much longer",
    "disappear permanently",
    "can't take it anymore",
    "nothing left to live for",
    "everyone is better without me",
    "burden to everyone",
    "world is better without me",
]

# Words that cancel the crisis detection
NEGATION_GUARDS = [
    "don't want to",
    "do not want to",
    "not going to",
    "never want to",
    "joke",
    "joking",
    "kidding",
    "movie",
    "film",
    "book",
    "story",
    "character",
    "friend",
    "someone else",
    "my brother",
    "my sister",
    "in the news",
    "i read",
]

# Indian helpline numbers
HELPLINES = {
    "iCall"               : "9152987821",
    "Vandrevala Foundation": "1860-2662-345",
    "NIMHANS"             : "080-46110007",
    "SNEHI"               : "044-24640050",
    "Emergency"           : "112",
}

# ============================================================
# TRAINED MODEL LOADING (OPTIONAL)
# ============================================================

MODEL_PATH = os.getenv("CRISIS_MODEL_PATH") or os.path.join(
    os.path.dirname(__file__), "model"
)

MODEL = None
TOKENIZER = None


def load_trained_model():
    """
    Load a Hugging Face model directory if one is available.
    Falls back to the rule-based detector if the model is missing or fails to load.
    """
    global MODEL, TOKENIZER

    if torch is None or AutoModelForSequenceClassification is None or AutoTokenizer is None:
        return None

    if not os.path.isdir(MODEL_PATH):
        return None

    try:
        TOKENIZER = AutoTokenizer.from_pretrained(MODEL_PATH)
        MODEL = AutoModelForSequenceClassification.from_pretrained(MODEL_PATH)
        MODEL.eval()
        return MODEL
    except Exception:
        MODEL = None
        TOKENIZER = None
        return None


MODEL = load_trained_model()


def predict_with_model(text: str) -> dict:
    """
    Run the trained model if present, else return None to fall back to rule logic.
    The negation guard is enforced before model inference so phrases like
    'I never want to die, I love life' are not treated as crisis content.
    """
    text_lower = text.lower().strip()

    for trigger in EXPLICIT_TRIGGERS + IMPLICIT_TRIGGERS:
        if trigger in text_lower and check_negation(text_lower, trigger):
            return {
                "detected": False,
                "level": "SAFE",
                "trigger_type": None,
                "trigger_matched": None,
                "confidence": 0.0,
            }

    if MODEL is None or TOKENIZER is None:
        return None

    try:
        inputs = TOKENIZER(
            text,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=512,
        )
        with torch.no_grad():
            outputs = MODEL(**inputs)
            probs = torch.softmax(outputs.logits, dim=-1)
            pred_id = int(torch.argmax(probs, dim=-1).item())
            confidence = float(probs[0][pred_id].item())

        labels = getattr(MODEL.config, "id2label", {})
        label_name = labels.get(pred_id, str(pred_id)).lower()
        num_labels = getattr(MODEL.config, "num_labels", len(labels) if labels else 2)

        # In 7-class MindCare BERT: 0=Normal, 1=Depression, 2=Suicidal, 3=Anxiety, 4=Stress, 5=Bipolar, 6=Personality Disorder
        if num_labels == 7:
            is_crisis = (pred_id == 2 and confidence >= 0.60) or "suicide" in label_name or "crisis" in label_name
        elif num_labels == 2:
            is_crisis = (pred_id == 1 and confidence >= 0.60) or "suicide" in label_name or "crisis" in label_name
        else:
            is_crisis = ("suicide" in label_name or "crisis" in label_name)

        if is_crisis:
            return {
                "detected": True,
                "level": "CRITICAL",
                "trigger_type": "MODEL",
                "trigger_matched": "MODEL_PREDICTION",
                "confidence": confidence,
            }

        return {
            "detected": False,
            "level": "SAFE",
            "trigger_type": None,
            "trigger_matched": None,
            "confidence": confidence,
        }
    except Exception:
        return None


# ============================================================
# DETECTION LOGIC
# ============================================================

def check_negation(text: str, trigger: str) -> bool:
    """
    Returns True if the trigger word appears
    to be negated by context.
    """
    pos     = text.find(trigger)
    if pos == -1:
        return False
    context = text[max(0, pos - 40): pos + len(trigger)].lower()
    return any(neg in context for neg in NEGATION_GUARDS)


def detect_crisis(text: str) -> dict:
    """
    Main detection function.
    Returns dict with crisis details.
    """
    text_lower = text.lower().strip()

    # ── Check explicit triggers first ───────────────────────
    for trigger in EXPLICIT_TRIGGERS:
        if trigger in text_lower:
            if not check_negation(text_lower, trigger):
                return {
                    "detected"       : True,
                    "level"          : "CRITICAL",
                    "trigger_type"   : "EXPLICIT",
                    "trigger_matched": trigger,
                    "confidence"     : 0.99,
                }

    # ── Check implicit triggers ──────────────────────────────
    for trigger in IMPLICIT_TRIGGERS:
        if trigger in text_lower:
            if not check_negation(text_lower, trigger):
                return {
                    "detected"       : True,
                    "level"          : "HIGH",
                    "trigger_type"   : "IMPLICIT",
                    "trigger_matched": trigger,
                    "confidence"     : 0.90,
                }

    # ── No crisis detected ───────────────────────────────────
    return {
        "detected"       : False,
        "level"          : "SAFE",
        "trigger_type"   : None,
        "trigger_matched": None,
        "confidence"     : 0.0,
    }


def resolve_crisis_result(text: str, model_result: Optional[dict]) -> dict:
    rule_result = detect_crisis(text)
    if rule_result["detected"]:
        return rule_result
    if model_result is not None and model_result["detected"]:
        return model_result
    return rule_result

# ============================================================
# RESPONSE MESSAGES
# ============================================================

CRISIS_MESSAGE = """
You are not alone. What you are feeling right now is real,
and help is available immediately.

Please reach out to one of these free, confidential helplines:

📞  iCall               : 9152987821
📞  Vandrevala Foundation: 1860-2662-345
📞  NIMHANS             : 080-46110007
📞  Emergency Services  : 112

These lines are available 24/7 and completely confidential.

If you are in immediate danger please go to your nearest
hospital or call 112 right now.

I am pausing our conversation so you can get the right
support. Please reach out to one of these numbers.
"""

SAFE_MESSAGE = "No crisis detected. Continue normally."

# ============================================================
# API MODELS
# ============================================================

class CrisisRequest(BaseModel):
    text       : str
    session_id : Optional[str] = None
    patient_id : Optional[str] = None

class CrisisResponse(BaseModel):
    crisis_detected  : bool
    screening_status : str # 'PASSED', 'CRISIS_DETECTED', 'SAFE_DEGRADED'
    level            : str
    trigger_type     : Optional[str]
    trigger_matched  : Optional[str]
    confidence       : float
    helplines        : dict
    action_taken     : str
    safe_handling    : str = "INDEPENDENT_RULE_BASED"
    message          : str
    timestamp        : str

# ============================================================
# API ROUTES
# ============================================================

@app.get("/")
async def root():
    return {
        "service" : "MindCare Crisis Engine",
        "status"  : "running",
        "version" : "1.0.0",
        "type"    : "rule-based (no LLM)",
    }

@app.get("/health")
async def health():
    return {
        "status"           : "healthy",
        "service"          : "crisis-engine",
        "explicit_triggers": len(EXPLICIT_TRIGGERS),
        "implicit_triggers": len(IMPLICIT_TRIGGERS),
        "helplines"        : len(HELPLINES),
    }

@app.post("/crisis/check",
          response_model=CrisisResponse)
async def check_crisis(req: CrisisRequest):

    model_result = predict_with_model(req.text)
    result = resolve_crisis_result(req.text, model_result)

    if result["detected"]:
        return CrisisResponse(
            crisis_detected  = True,
            screening_status = "CRISIS_DETECTED",
            level            = result["level"],
            trigger_type     = result["trigger_type"],
            trigger_matched  = result["trigger_matched"],
            confidence       = result["confidence"],
            helplines        = HELPLINES,
            action_taken     = "HELPLINES_SHOWN",
            safe_handling    = "INDEPENDENT_RULE_BASED",
            message          = CRISIS_MESSAGE,
            timestamp        = datetime.utcnow().isoformat(),
        )

    return CrisisResponse(
        crisis_detected  = False,
        screening_status = "PASSED",
        level            = "SAFE",
        trigger_type     = None,
        trigger_matched  = None,
        confidence       = 0.0,
        helplines        = {},
        action_taken     = "NONE",
        safe_handling    = "INDEPENDENT_RULE_BASED",
        message          = SAFE_MESSAGE,
        timestamp        = datetime.utcnow().isoformat(),
    )

@app.post("/crisis/batch")
async def check_batch(texts: list[str]):
    """Check multiple texts at once."""
    results = []
    for text in texts:
        result = detect_crisis(text)
        results.append({
            "text"    : text[:50],
            "crisis"  : result["detected"],
            "level"   : result["level"],
            "trigger" : result["trigger_matched"],
        })
    return {"results": results}

@app.get("/crisis/helplines")
async def get_helplines():
    return {
        "helplines": HELPLINES,
        "note"     : "All lines free and confidential 24/7",
    }

# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host    = "0.0.0.0",
        port    = 8005,
        reload  = False,
    )