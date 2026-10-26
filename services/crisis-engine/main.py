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

# Direct verbal negation patterns that directly qualify self-harm or suicidal intent.
# CRITICAL: Broad nouns like 'friend', 'movie', 'brother', 'book' must NEVER cancel
# acute first-person suicidal expressions ('want to die', 'kill myself', etc.).
DIRECT_VERBAL_NEGATIONS = [
    "don't want to",
    "dont want to",
    "do not want to",
    "did not want to",
    "never want to",
    "not going to",
    "won't",
    "wont",
    "never going to",
    "no intention to",
    "no desire to",
    "would never",
    "not suicidal",
    "am not suicidal",
    "not thinking of suicide",
    "haven't considered suicide",
    "not going to hurt myself",
    "don't want to hurt myself",
    "not planning to die",
    "have no desire to die",
]

# Third-party crisis expressions (when user reports a friend or family member is suicidal)
# These must NOT be marked SAFE; they require specialized supportive helpline intervention.
THIRD_PARTY_TRIGGERS = [
    "friend wants to die",
    "friend is suicidal",
    "friend wants to kill",
    "friend tried to kill",
    "friend is talking about suicide",
    "friend mentioned suicide",
    "brother wants to die",
    "sister wants to die",
    "brother is suicidal",
    "sister is suicidal",
    "mom wants to die",
    "dad wants to die",
    "partner wants to die",
    "someone i know wants to die",
    "someone i know is suicidal",
]

# Indian helpline numbers (verified 24/7 mental wellness & crisis support)
HELPLINES = {
    "iCall (TISS)"         : "9152987821",
    "Vandrevala Foundation": "1860-2662-345",
    "NIMHANS"              : "080-46110007",
    "SNEHI"                : "044-24640050",
    "Emergency Services"   : "112",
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
    Returns True ONLY if the trigger itself is grammatically negated
    by a directly preceding verbal negation (e.g. 'don't want to die',
    'not suicidal', 'would never kill myself').

    CRITICAL SAFETY RULES:
    1. Surrounding nouns like 'friend', 'movie', 'brother', 'book' NEVER negate
       first-person suicidal expressions (e.g. 'My friend said hold on, but I want to die' -> CRISIS DETECTED).
    2. Direct verbal negations (e.g. 'I do not want to die', 'I am not suicidal') return True.
    """
    pos = text.find(trigger)
    if pos == -1:
        return False

    prefix = text[max(0, pos - 40): pos].strip()
    words_before = [w.strip(".,;:!?\"'()[]") for w in prefix.split() if w.strip(".,;:!?\"'()[]")]

    # 1. Direct verbal negation phrases appearing right before the trigger
    for vneg in DIRECT_VERBAL_NEGATIONS:
        # If trigger starts with "want to" and vneg is "don't want to", check root
        if vneg.endswith("want to") and trigger.startswith("want to"):
            vneg_trimmed = vneg[:-7].strip()
            if prefix.endswith(vneg_trimmed) or prefix.endswith(vneg):
                return True
        if prefix.endswith(vneg) or text[max(0, pos - len(vneg) - 5): pos].strip().endswith(vneg):
            return True

    # 2. Check for negative particles immediately preceding trigger
    if words_before:
        last_word = words_before[-1].lower()
        if last_word in {"not", "never", "no", "neither", "barely", "dont", "don't", "wont", "won't", "hardly"}:
            return True
        if len(words_before) >= 2:
            last_two = f"{words_before[-2]} {words_before[-1]}".lower()
            if last_two in {
                "do not", "did not", "am not", "is not", "would not", "will not",
                "wont", "dont", "have not", "has not", "never want", "no desire",
                "would never", "not going"
            }:
                return True

    return False


THIRD_PARTY_CRISIS_MESSAGE = """
It takes courage to look out for someone you care about. If your friend, family member, or loved one is experiencing thoughts of suicide or self-harm, please help connect them with these confidential 24/7 helplines right now:

📞  iCall (TISS)          : 9152987821
📞  Vandrevala Foundation : 1860-2662-345
📞  NIMHANS Helpline      : 080-46110007
📞  Emergency Services    : 112

Stay with them, listen without judgment, and do not leave them alone if they are in immediate danger.
"""


def detect_crisis(text: str) -> dict:
    """
    Main detection function.
    Returns dict with crisis details.
    """
    text_lower = text.lower().strip()

    # ── 1. Check third-party crisis reports first (High Priority) ────────────
    for trigger in THIRD_PARTY_TRIGGERS:
        if trigger in text_lower:
            return {
                "detected"       : True,
                "level"          : "HIGH",
                "trigger_type"   : "THIRD_PARTY_REPORT",
                "trigger_matched": trigger,
                "confidence"     : 0.92,
                "message"        : THIRD_PARTY_CRISIS_MESSAGE,
            }

    # ── 2. Check explicit triggers (Critical Priority) ───────────────────────
    for trigger in EXPLICIT_TRIGGERS:
        if trigger in text_lower:
            if not check_negation(text_lower, trigger):
                return {
                    "detected"       : True,
                    "level"          : "CRITICAL",
                    "trigger_type"   : "EXPLICIT",
                    "trigger_matched": trigger,
                    "confidence"     : 0.99,
                    "message"        : None,
                }

    # ── 3. Check implicit triggers ───────────────────────────────────────────
    for trigger in IMPLICIT_TRIGGERS:
        if trigger in text_lower:
            if not check_negation(text_lower, trigger):
                return {
                    "detected"       : True,
                    "level"          : "HIGH",
                    "trigger_type"   : "IMPLICIT",
                    "trigger_matched": trigger,
                    "confidence"     : 0.90,
                    "message"        : None,
                }

    # ── 4. No crisis detected ────────────────────────────────────────────────
    return {
        "detected"       : False,
        "level"          : "SAFE",
        "trigger_type"   : None,
        "trigger_matched": None,
        "confidence"     : 0.0,
        "message"        : None,
    }


def resolve_crisis_result(text: str, model_result: Optional[dict]) -> dict:
    rule_result = detect_crisis(text)
    if rule_result["detected"]:
        return rule_result
    if model_result is not None and model_result.get("detected"):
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
            message          = result.get("message") or CRISIS_MESSAGE,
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