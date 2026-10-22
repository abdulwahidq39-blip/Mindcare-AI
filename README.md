# MindCare AI — Clinical Mental Health Intelligence & Psychotherapy Companion

> ### ⚠️ Mandatory Clinical & Medical Safety Disclaimer
> **MindCare AI is an experimental AI research, educational, and supportive self-reflection platform. It is NOT a medical device, diagnostic tool, or replacement for professional clinical care.**
> * **No Diagnosis:** Outputs produced by the BERT classifier, NLP engine, or self-assessments (PHQ-9/GAD-7) do not constitute a medical diagnosis, clinical prognosis, or clinical treatment recommendation.
> * **No Clinical Trials:** This system has not undergone prospective clinical validation or peer-reviewed clinical trial testing.
> * **Heuristic Safety:** The crisis screening engine utilizes automated keyword matching and pattern heuristics; **it cannot guarantee the detection of acute self-harm, suicidal ideation, or psychiatric emergencies.**
> * **In an Emergency:** If you or someone you know is in crisis, call **112** (India), **988** (US/Canada), or your local emergency services immediately. For full terms, read [CLINICAL_DISCLAIMER.md](CLINICAL_DISCLAIMER.md).

---

## Architecture Overview

MindCare AI is a distributed microservices platform combining natural language processing, deep learning transformer classification (BERT), autonomic polyvagal analysis, and evidence-based psychotherapy protocols (CBT, DBT, Somatic Experiencing, and Shaan Kassam's ByeByePanic framework).

```
mindcare-ai/
├── frontend/                    # Vite + Modern Vanilla UI (Chat, Assessments, Dashboards)
├── services/
│   ├── input-service/           # Central API Gateway & Session Orchestrator (Port 8001)
│   ├── nlp-engine/              # Symptom Extraction & Sentiment Engine (Port 8002)
│   ├── ml-classifier/           # Fine-tuned BERT 7-Condition Classifier (Port 8003)
│   ├── protocol-engine/         # CBT, DBT, Polyvagal, & ByeByePanic Protocol Library (Port 8004)
│   ├── crisis-engine/           # Rule-based Emergency & Crisis Safety Screening (Port 8005)
│   └── dashboard-service/       # Longitudinal Analytics & Therapist Triage (Port 8006)
├── database/
│   └── schema.sql               # PostgreSQL Schema with pgcrypto encryption
├── nginx/                       # Unified Reverse Proxy (Port 80)
└── tests/                       # Integration & Regression Test Suite
```

---

## Core Features

1. **Conversational Psychotherapy Engine (`frontend/`)**:
   - Real-time diagnostic condition badges, confidence metrics, and severity categorization.
   - 3-Zone Autonomic Polyvagal State gauge (`Ventral Vagal`, `Sympathetic`, `Dorsal Vagal`).
   - Interactive coping exercise cards with step-by-step checklists and reflection prompts.
   - Curated somatic desensitization video cards (Shaan Kassam `@byebyepanic`).
   - Physiological Sigh breathing guide with an animated multi-ring glowing orb.

2. **Standardized Clinical Questionnaires**:
   - Interactive 9-question PHQ-9 (Depression) and 7-question GAD-7 (Anxiety) scoring modals.
   - Real-time score tallying, severity classification, and local profile metric updates.

3. **Patient Mood Tracker & Therapist Portal**:
   - 7-Day longitudinal sentiment polarity curve ($-1.0$ to $+1.0$).
   - Progress tracking toward the clinically significant $\ge 5$ point drop milestone.
   - Risk-stratified therapist triage table (`Critical`, `Severe`, `Moderate`, `Mild`, `Normal`).
   - Print-ready clinical report formatting (`@media print`).

4. **Safety & Emergency Protocols**:
   - Flashing emergency alert beacon and sticky alert banner.
   - Dedicated 24/7 helpline modal with one-click direct calling (`iCall: 9152987821`, `Vandrevala: 1860-2662-345`, `112`).

---

## Quickstart

### 1. Frontend Development Server
```bash
cd frontend
npm install
npm run dev
# Open http://localhost:5173
```

### 2. Running Microservices (Python)
```bash
# Central Gateway
python services/input-service/main.py

# Dashboard Service
python services/dashboard-service/main.py
```

---

## License & Ethics
Distributed for academic research, evaluation, and educational exploration. For clinical limitations, see [CLINICAL_DISCLAIMER.md](CLINICAL_DISCLAIMER.md).
