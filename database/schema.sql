-- ============================================================
-- MindCare AI — Complete Database Schema
-- ============================================================

-- Enable encryption extension
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- ── Table 1: Therapists ─────────────────────────────────────
CREATE TABLE IF NOT EXISTS therapists (
    therapist_id    UUID PRIMARY KEY
                    DEFAULT gen_random_uuid(),
    name            VARCHAR(100) NOT NULL,
    email           VARCHAR(150) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    created_at      TIMESTAMPTZ  DEFAULT NOW()
);

-- ── Table 2: Patients ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS patients (
    patient_id      UUID PRIMARY KEY
                    DEFAULT gen_random_uuid(),
    name            VARCHAR(100),
    email           VARCHAR(150) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    age             SMALLINT,
    language        VARCHAR(10)  DEFAULT 'en',
    therapist_id    UUID         REFERENCES therapists(therapist_id)
                                 ON DELETE SET NULL,
    consent_given   BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at      TIMESTAMPTZ  DEFAULT NOW(),
    last_active     TIMESTAMPTZ,
    is_deleted      BOOLEAN      DEFAULT FALSE
);

-- ── Table 3: Sessions ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS sessions (
    session_id       UUID PRIMARY KEY
                     DEFAULT gen_random_uuid(),
    patient_id       UUID NOT NULL
                     REFERENCES patients(patient_id)
                     ON DELETE CASCADE,
    started_at       TIMESTAMPTZ  DEFAULT NOW(),
    ended_at         TIMESTAMPTZ,
    polyvagal_state  VARCHAR(20)  DEFAULT 'SYMPATHETIC',
    condition        VARCHAR(30)  DEFAULT 'UNKNOWN',
    severity         VARCHAR(10)  DEFAULT 'MILD',
    frameworks_used  TEXT[]       DEFAULT '{}',
    phq9_score       SMALLINT     CHECK (
                         phq9_score BETWEEN 0 AND 27),
    gad7_score       SMALLINT     CHECK (
                         gad7_score BETWEEN 0 AND 21),
    avg_sentiment    FLOAT        DEFAULT 0.0,
    message_count    SMALLINT     DEFAULT 0,
    crisis_flag      BOOLEAN      DEFAULT FALSE
);

-- ── Table 4: Messages ───────────────────────────────────────
CREATE TABLE IF NOT EXISTS messages (
    message_id      UUID PRIMARY KEY
                    DEFAULT gen_random_uuid(),
    session_id      UUID NOT NULL
                    REFERENCES sessions(session_id)
                    ON DELETE CASCADE,
    sender          VARCHAR(10)
                    CHECK (sender IN ('patient','bot')),
    content         TEXT         NOT NULL,
    intent          VARCHAR(30),
    sentiment_score FLOAT,
    condition_pred  VARCHAR(30),
    framework_used  VARCHAR(60),
    created_at      TIMESTAMPTZ  DEFAULT NOW()
);

-- ── Table 5: PHQ9 Responses ─────────────────────────────────
CREATE TABLE IF NOT EXISTS phq9_responses (
    response_id     UUID PRIMARY KEY
                    DEFAULT gen_random_uuid(),
    patient_id      UUID NOT NULL
                    REFERENCES patients(patient_id)
                    ON DELETE CASCADE,
    q1  SMALLINT    CHECK (q1  BETWEEN 0 AND 3),
    q2  SMALLINT    CHECK (q2  BETWEEN 0 AND 3),
    q3  SMALLINT    CHECK (q3  BETWEEN 0 AND 3),
    q4  SMALLINT    CHECK (q4  BETWEEN 0 AND 3),
    q5  SMALLINT    CHECK (q5  BETWEEN 0 AND 3),
    q6  SMALLINT    CHECK (q6  BETWEEN 0 AND 3),
    q7  SMALLINT    CHECK (q7  BETWEEN 0 AND 3),
    q8  SMALLINT    CHECK (q8  BETWEEN 0 AND 3),
    q9  SMALLINT    CHECK (q9  BETWEEN 0 AND 3),
    total_score     SMALLINT,
    severity_label  VARCHAR(10),
    taken_at        TIMESTAMPTZ  DEFAULT NOW()
);

-- ── Table 6: GAD7 Responses ─────────────────────────────────
CREATE TABLE IF NOT EXISTS gad7_responses (
    response_id     UUID PRIMARY KEY
                    DEFAULT gen_random_uuid(),
    patient_id      UUID NOT NULL
                    REFERENCES patients(patient_id)
                    ON DELETE CASCADE,
    q1  SMALLINT    CHECK (q1  BETWEEN 0 AND 3),
    q2  SMALLINT    CHECK (q2  BETWEEN 0 AND 3),
    q3  SMALLINT    CHECK (q3  BETWEEN 0 AND 3),
    q4  SMALLINT    CHECK (q4  BETWEEN 0 AND 3),
    q5  SMALLINT    CHECK (q5  BETWEEN 0 AND 3),
    q6  SMALLINT    CHECK (q6  BETWEEN 0 AND 3),
    q7  SMALLINT    CHECK (q7  BETWEEN 0 AND 3),
    total_score     SMALLINT,
    severity_label  VARCHAR(10),
    taken_at        TIMESTAMPTZ  DEFAULT NOW()
);

-- ── Table 7: Crisis Events ───────────────────────────────────
CREATE TABLE IF NOT EXISTS crisis_events (
    event_id        UUID PRIMARY KEY
                    DEFAULT gen_random_uuid(),
    session_id      UUID NOT NULL
                    REFERENCES sessions(session_id)
                    ON DELETE CASCADE,
    patient_id      UUID NOT NULL
                    REFERENCES patients(patient_id)
                    ON DELETE CASCADE,
    trigger_text    TEXT         NOT NULL,
    trigger_type    VARCHAR(20)
                    CHECK (trigger_type IN
                    ('EXPLICIT','IMPLICIT')),
    action_taken    VARCHAR(60),
    helplines_shown TEXT[]       DEFAULT '{}',
    alert_sent_at   TIMESTAMPTZ  DEFAULT NOW(),
    acknowledged    BOOLEAN      DEFAULT FALSE
);

-- ── Table 8: Behavioral Metrics ─────────────────────────────
CREATE TABLE IF NOT EXISTS behavioral_metrics (
    metric_id               UUID PRIMARY KEY
                            DEFAULT gen_random_uuid(),
    patient_id              UUID NOT NULL
                            REFERENCES patients(patient_id)
                            ON DELETE CASCADE,
    recorded_date           DATE         DEFAULT CURRENT_DATE,
    avoidance_index         SMALLINT     DEFAULT 0,
    reassurance_seeking     SMALLINT     DEFAULT 0,
    second_flash_quality    SMALLINT     DEFAULT 1,
    life_participation      SMALLINT     DEFAULT 0,
    sleep_quality           SMALLINT     DEFAULT 5,
    breathwork_sessions     SMALLINT     DEFAULT 0,
    gratitude_practice      BOOLEAN      DEFAULT FALSE,
    values_action           BOOLEAN      DEFAULT FALSE
);

-- ── Table 9: Therapist Notes ────────────────────────────────
CREATE TABLE IF NOT EXISTS therapist_notes (
    note_id         UUID PRIMARY KEY
                    DEFAULT gen_random_uuid(),
    session_id      UUID NOT NULL
                    REFERENCES sessions(session_id)
                    ON DELETE CASCADE,
    therapist_id    UUID NOT NULL
                    REFERENCES therapists(therapist_id)
                    ON DELETE CASCADE,
    note_content    TEXT         NOT NULL,
    created_at      TIMESTAMPTZ  DEFAULT NOW()
);

-- ── Indexes for fast queries ─────────────────────────────────
CREATE INDEX IF NOT EXISTS idx_sessions_patient
    ON sessions(patient_id);
CREATE INDEX IF NOT EXISTS idx_messages_session
    ON messages(session_id);
CREATE INDEX IF NOT EXISTS idx_crisis_patient
    ON crisis_events(patient_id);
CREATE INDEX IF NOT EXISTS idx_phq9_patient
    ON phq9_responses(patient_id);
CREATE INDEX IF NOT EXISTS idx_metrics_patient
    ON behavioral_metrics(patient_id);

-- ── Test data (optional — remove in production) ─────────────
INSERT INTO therapists (name, email, hashed_password)
VALUES (
    'Prof. Amruta Talwar',
    'amruta@vsmit.edu',
    '$2b$12$placeholder_hash_replace_in_production'
) ON CONFLICT (email) DO NOTHING;

SELECT 'MindCare AI Database Ready ✅' AS status;