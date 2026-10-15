# ============================================================
# MindCare AI — NLP Engine
# Port : 8002
# Models: spaCy (Model 2) + VADER (Model 3)
# ============================================================

import warnings
warnings.filterwarnings("ignore")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import re
import unicodedata
from datetime import datetime

# ── VADER ───────────────────────────────────────────────────
from vaderSentiment.vaderSentiment import (
    SentimentIntensityAnalyzer
)

# ── NLTK ────────────────────────────────────────────────────
import nltk
nltk.download("stopwords",    quiet=True)
nltk.download("wordnet",      quiet=True)
nltk.download("punkt",        quiet=True)
nltk.download("punkt_tab",    quiet=True)

# ── spaCy ───────────────────────────────────────────────────
import spacy

try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    import subprocess
    subprocess.run(
        ["python", "-m", "spacy",
         "download", "en_core_web_sm"],
        check=True
    )
    nlp = spacy.load("en_core_web_sm")

vader = SentimentIntensityAnalyzer()

# ============================================================
# FastAPI App
# ============================================================

app = FastAPI(
    title       = "MindCare NLP Engine",
    description = "spaCy + VADER text processing pipeline",
    version     = "1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins  = ["*"],
    allow_methods  = ["*"],
    allow_headers  = ["*"],
)

# ============================================================
# CLINICAL KNOWLEDGE BASE
# ============================================================

# Symptoms related to mental health
SYMPTOM_TERMS = [
    "insomnia", "fatigue", "hopeless", "hopelessness",
    "panic", "depersonalization", "derealization",
    "racing heart", "chest tight", "chest pain",
    "dizzy", "dizziness", "nausea", "trembling",
    "sweating", "brain fog", "numb", "numbness",
    "worthless", "empty", "lonely", "isolated",
    "crying", "tearful", "anger", "irritable",
    "exhausted", "restless", "withdrawn",
    "concentration", "memory", "appetite",
    "weight loss", "weight gain", "headache",
]

# Risk behaviors
RISK_BEHAVIORS = [
    "drinking more", "alcohol", "drugs",
    "stopped eating", "not eating", "overeating",
    "isolating", "avoiding everyone", "quit job",
    "stopped sleeping", "sleeping too much",
    "self medicating", "stopped medication",
]

# Reassurance seeking patterns
REASSURANCE_PATTERNS = [
    "am i okay", "is this normal",
    "will i be okay", "is this serious",
    "am i going crazy", "is this anxiety",
    "can anxiety cause", "i googled",
    "i looked up", "checked symptoms",
    "went to doctor again", "went to er",
    "called doctor", "checked my heart",
    "checked my pulse", "took my blood pressure",
]

# Second flash patterns
SECOND_FLASH_PATTERNS = [
    "what if i faint", "what if i die",
    "what if i lose control",
    "what if something is wrong",
    "need to escape", "have to leave",
    "need to get out", "make it stop",
    "tried to stop it", "fought it",
    "tried to breathe through",
    "tried to calm down",
]

# Safety behavior patterns
SAFETY_BEHAVIOR_PATTERNS = [
    "sit near exit", "near the door",
    "always carry", "never go alone",
    "need someone with me",
    "won't go without", "avoid",
    "checking my", "monitor my",
    "keep checking",
]

# Five F reaction patterns
FIVE_F_PATTERNS = {
    "FIGHT" : [
        "fought it", "fight the anxiety",
        "battle the panic", "push through",
        "force myself",
    ],
    "FLIGHT": [
        "had to leave", "ran away",
        "escaped", "got out of there",
        "left immediately",
    ],
    "FREEZE": [
        "froze", "couldn't move",
        "paralyzed", "stuck", "frozen",
    ],
    "FAWN"  : [
        "called for help", "needed someone",
        "couldn't be alone", "called mom",
        "called partner",
    ],
    "FIX"   : [
        "tried breathing", "used technique",
        "tried grounding", "took pill",
        "used my tools",
    ],
}

# Intent patterns
INTENT_PATTERNS = {
    "CRISIS_SIGNAL": [
        "want to die", "kill myself",
        "end my life", "suicide",
        "self harm", "hurt myself",
        "no reason to live",
    ],
    "REASSURANCE_SEEKING": REASSURANCE_PATTERNS,
    "SECOND_FLASH"       : SECOND_FLASH_PATTERNS,
    "SAFETY_BEHAVIOR"    : SAFETY_BEHAVIOR_PATTERNS,
    "VENTING"            : [
        "i feel", "i'm so", "feeling",
        "can't cope", "struggling",
        "overwhelmed", "exhausted",
        "can't take",
    ],
    "HELP_SEEKING": [
        "what should i do", "how do i",
        "please help", "can you help",
        "need advice", "what can i",
    ],
    "CHECK_IN": [
        "feeling better", "good day",
        "slept well", "less anxious",
        "doing okay", "improved",
        "had a good",
    ],
    "QUESTIONNAIRE": [
        "phq", "questionnaire",
        "assessment", "check my score",
        "mental health test", "gad",
    ],
}

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def normalize_text(text: str) -> str:
    """Stage 1: Normalize unicode and whitespace."""
    text = unicodedata.normalize("NFKD", text)
    text = text.lower().strip()
    text = re.sub(r"\s+", " ", text)
    return text


def classify_intent(text_lower: str) -> str:
    """Stage 6: Classify message intent."""
    for intent, patterns in INTENT_PATTERNS.items():
        if any(p in text_lower for p in patterns):
            return intent
    return "GENERAL"


def detect_patterns(text_lower: str) -> list:
    """Detect all behavioral patterns."""
    found = []

    if any(p in text_lower
           for p in REASSURANCE_PATTERNS):
        found.append("REASSURANCE_SEEKING")

    if any(p in text_lower
           for p in SECOND_FLASH_PATTERNS):
        found.append("SECOND_FLASH")

    if any(p in text_lower
           for p in SAFETY_BEHAVIOR_PATTERNS):
        found.append("SAFETY_BEHAVIOR")

    for f_type, patterns in FIVE_F_PATTERNS.items():
        if any(p in text_lower for p in patterns):
            found.append(f"FIVE_F_{f_type}")

    return found


def extract_symptoms(text_lower: str) -> list:
    """Extract clinical symptom terms."""
    return [
        s for s in SYMPTOM_TERMS
        if s in text_lower
    ]


def extract_risk_behaviors(text_lower: str) -> list:
    """Extract risk behavior terms."""
    return [
        r for r in RISK_BEHAVIORS
        if r in text_lower
    ]


def get_severity_hint(
    sentiment: float,
    symptoms: list,
    risk_behaviors: list
) -> str:
    """Estimate severity from text features."""
    score = 0

    # Sentiment contribution
    if sentiment < -0.6:
        score += 3
    elif sentiment < -0.3:
        score += 2
    elif sentiment < 0:
        score += 1

    # Symptoms contribution
    score += min(len(symptoms), 3)

    # Risk behaviors
    score += min(len(risk_behaviors) * 2, 4)

    if score >= 7:
        return "SEVERE"
    elif score >= 4:
        return "MODERATE"
    elif score >= 1:
        return "MILD"
    else:
        return "NORMAL"


def detect_polyvagal_hint(text_lower: str) -> str:
    """Estimate polyvagal state from text."""
    dorsal_signals = [
        "feel nothing", "shut down", "numb",
        "disconnected", "frozen", "empty",
        "dissociated", "can't move",
        "nothing matters", "unreal",
        "depersonalization", "derealization",
    ]
    ventral_signals = [
        "feeling better", "calm", "connected",
        "laughed", "present", "good day",
        "peaceful", "relaxed", "grateful",
        "happy", "content",
    ]

    if any(s in text_lower for s in dorsal_signals):
        return "DORSAL_VAGAL"
    if any(s in text_lower for s in ventral_signals):
        return "VENTRAL_VAGAL"
    return "SYMPATHETIC"

# ============================================================
# API MODELS
# ============================================================

class NLPRequest(BaseModel):
    text       : str
    session_id : Optional[str] = None

class NLPResponse(BaseModel):
    original_text    : str
    normalized_text  : str
    tokens           : list
    entities         : list
    symptoms         : list
    risk_behaviors   : list
    intent           : str
    patterns_detected: list
    polyvagal_hint   : str
    severity_hint    : str
    sentiment_vader  : float
    sentiment_label  : str
    sentiment_detail : dict
    word_count       : int
    processed_at     : str

# ============================================================
# API ROUTES
# ============================================================

@app.get("/")
async def root():
    return {
        "service": "MindCare NLP Engine",
        "models" : ["spaCy en_core_web_sm",
                    "VADER SentimentAnalyzer"],
        "status" : "running",
    }


@app.get("/health")
async def health():
    return {
        "status"         : "healthy",
        "service"        : "nlp-engine",
        "spacy_model"    : "en_core_web_sm",
        "vader"          : "ready",
        "symptom_terms"  : len(SYMPTOM_TERMS),
        "intent_classes" : len(INTENT_PATTERNS),
    }


@app.post("/nlp/analyze",
          response_model=NLPResponse)
async def analyze(req: NLPRequest):

    text = req.text

    # ── Stage 1: Normalize ──────────────────────────────────
    normalized = normalize_text(text)

    # ── Stage 2-4: spaCy pipeline ───────────────────────────
    doc    = nlp(normalized)
    tokens = [
        token.lemma_
        for token in doc
        if not token.is_stop
        and not token.is_punct
        and len(token.text) > 2
    ]

    # ── Stage 5: Named Entity Recognition ──────────────────
    entities = [
        {"text": ent.text, "label": ent.label_}
        for ent in doc.ents
    ]

    # ── Clinical extractions ─────────────────────────────────
    symptoms       = extract_symptoms(normalized)
    risk_behaviors = extract_risk_behaviors(normalized)

    # ── Stage 6: Intent ──────────────────────────────────────
    intent = classify_intent(normalized)

    # ── Stage 7: Behavioral patterns ─────────────────────────
    patterns = detect_patterns(normalized)

    # ── VADER Sentiment ──────────────────────────────────────
    vs       = vader.polarity_scores(text)
    compound = round(vs["compound"], 4)

    if compound >= 0.05:
        label = "POSITIVE"
    elif compound <= -0.05:
        label = "NEGATIVE"
    else:
        label = "NEUTRAL"

    # ── Polyvagal hint ───────────────────────────────────────
    pv_hint = detect_polyvagal_hint(normalized)

    # ── Severity hint ────────────────────────────────────────
    sev_hint = get_severity_hint(
        compound, symptoms, risk_behaviors
    )

    return NLPResponse(
        original_text     = text,
        normalized_text   = normalized,
        tokens            = tokens[:20],
        entities          = entities,
        symptoms          = symptoms,
        risk_behaviors    = risk_behaviors,
        intent            = intent,
        patterns_detected = patterns,
        polyvagal_hint    = pv_hint,
        severity_hint     = sev_hint,
        sentiment_vader   = compound,
        sentiment_label   = label,
        sentiment_detail  = {
            "positive": round(vs["pos"], 4),
            "negative": round(vs["neg"], 4),
            "neutral" : round(vs["neu"], 4),
            "compound": compound,
        },
        word_count        = len(text.split()),
        processed_at      = datetime.utcnow().isoformat(),
    )


@app.post("/nlp/batch")
async def batch_analyze(texts: list[str]):
    """Analyze multiple texts at once."""
    results = []
    for text in texts:
        normalized = normalize_text(text)
        vs         = vader.polarity_scores(text)
        compound   = round(vs["compound"], 4)
        intent     = classify_intent(normalized)
        symptoms   = extract_symptoms(normalized)

        results.append({
            "text"     : text[:60],
            "intent"   : intent,
            "sentiment": compound,
            "symptoms" : symptoms,
        })
    return {"results": results, "count": len(results)}

# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host   = "0.0.0.0",
        port   = 8002,
        reload = False,
    )