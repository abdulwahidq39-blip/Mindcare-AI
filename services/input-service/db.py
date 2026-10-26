# ============================================================
# MindCare AI — Database Access Layer (Async SQLAlchemy)
# Universal Driver: PostgreSQL (Production) + SQLite (Resilient Fallback)
# ============================================================

import os
import uuid
import json
import logging
from datetime import datetime
from typing import Optional, List, Dict, Any

from sqlalchemy import (
    Column,
    String,
    Text,
    Float,
    Integer,
    SmallInteger,
    Boolean,
    DateTime,
    Date,
    ForeignKey,
    select,
    update,
    TypeDecorator,
    CHAR,
)
from sqlalchemy.dialects.postgresql import UUID as pg_UUID, ARRAY as pg_ARRAY
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

logger = logging.getLogger("db")

DATABASE_URL = os.getenv("DATABASE_URL", "")

# Fallback to local SQLite if Postgres is not explicitly configured or available
if not DATABASE_URL or "localhost:5432" in DATABASE_URL:
    db_file = os.path.join(os.path.dirname(__file__), "mindcare.db")
    DATABASE_URL = f"sqlite+aiosqlite:///{db_file}"
    logger.info(f"Using resilient SQLite database at: {db_file}")
else:
    if DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
    elif DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+asyncpg://", 1)

# Universal GUID TypeDecorator for cross-database UUID compatibility
class GUID(TypeDecorator):
    impl = CHAR(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(pg_UUID(as_uuid=True))
        return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if not isinstance(value, uuid.UUID):
            try:
                return uuid.UUID(str(value))
            except ValueError:
                return value
        return value


# Universal StringList TypeDecorator for ARRAY / JSON cross-database compatibility
class StringList(TypeDecorator):
    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(pg_ARRAY(Text))
        return dialect.type_descriptor(Text)

    def process_bind_param(self, value, dialect):
        if value is None:
            return [] if dialect.name == "postgresql" else "[]"
        if dialect.name == "postgresql":
            return list(value)
        return json.dumps(list(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return []
        if dialect.name == "postgresql":
            return list(value)
        try:
            return json.loads(value)
        except Exception:
            return []


# Engine & Session setup
connect_args = {"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
engine = create_async_engine(DATABASE_URL, echo=False, connect_args=connect_args)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

Base = declarative_base()


class Patient(Base):
    __tablename__ = "patients"

    patient_id    = Column(GUID, primary_key=True, default=uuid.uuid4)
    name          = Column(String(100), nullable=True)
    email         = Column(String(150), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    age           = Column(SmallInteger, nullable=True)
    language      = Column(String(10), default="en")
    consent_given = Column(Boolean, default=False)
    created_at    = Column(DateTime, default=datetime.utcnow)
    last_active   = Column(DateTime, default=datetime.utcnow)
    is_deleted    = Column(Boolean, default=False)


class Session(Base):
    __tablename__ = "sessions"

    session_id      = Column(GUID, primary_key=True, default=uuid.uuid4)
    patient_id      = Column(GUID, ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
    started_at      = Column(DateTime, default=datetime.utcnow)
    ended_at        = Column(DateTime, nullable=True)
    polyvagal_state = Column(String(20), default="SYMPATHETIC")
    condition       = Column(String(30), default="UNKNOWN")
    severity        = Column(String(10), default="MILD")
    frameworks_used = Column(StringList, default=list)
    phq9_score      = Column(SmallInteger, nullable=True)
    gad7_score      = Column(SmallInteger, nullable=True)
    avg_sentiment   = Column(Float, default=0.0)
    message_count   = Column(SmallInteger, default=0)
    crisis_flag     = Column(Boolean, default=False)


class Message(Base):
    __tablename__ = "messages"

    message_id      = Column(GUID, primary_key=True, default=uuid.uuid4)
    session_id      = Column(GUID, ForeignKey("sessions.session_id", ondelete="CASCADE"), nullable=False)
    sender          = Column(String(10), nullable=False) # 'patient' or 'bot'
    content         = Column(Text, nullable=False)
    intent          = Column(String(30), nullable=True)
    sentiment_score = Column(Float, nullable=True)
    condition_pred  = Column(String(30), nullable=True)
    framework_used  = Column(String(60), nullable=True)
    created_at      = Column(DateTime, default=datetime.utcnow)


class CrisisEvent(Base):
    __tablename__ = "crisis_events"

    event_id        = Column(GUID, primary_key=True, default=uuid.uuid4)
    session_id      = Column(GUID, ForeignKey("sessions.session_id", ondelete="CASCADE"), nullable=False)
    patient_id      = Column(GUID, ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
    trigger_text    = Column(Text, nullable=False)
    trigger_type    = Column(String(20), nullable=True) # 'EXPLICIT', 'IMPLICIT'
    action_taken    = Column(String(60), default="HELPLINES_SHOWN")
    helplines_shown = Column(StringList, default=list)
    alert_sent_at   = Column(DateTime, default=datetime.utcnow)
    acknowledged    = Column(Boolean, default=False)


class BehavioralMetric(Base):
    __tablename__ = "behavioral_metrics"

    metric_id            = Column(GUID, primary_key=True, default=uuid.uuid4)
    patient_id           = Column(GUID, ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
    recorded_date        = Column(Date, default=datetime.utcnow().date)
    avoidance_index      = Column(SmallInteger, default=0)
    reassurance_seeking  = Column(SmallInteger, default=0)
    second_flash_quality = Column(SmallInteger, default=1)
    life_participation   = Column(SmallInteger, default=0)
    sleep_quality        = Column(SmallInteger, default=5)
    breathwork_sessions  = Column(SmallInteger, default=0)
    gratitude_practice   = Column(Boolean, default=False)
    values_action        = Column(Boolean, default=False)


class PHQ9Response(Base):
    __tablename__ = "phq9_responses"

    response_id    = Column(GUID, primary_key=True, default=uuid.uuid4)
    patient_id     = Column(GUID, ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
    q1 = Column(SmallInteger)
    q2 = Column(SmallInteger)
    q3 = Column(SmallInteger)
    q4 = Column(SmallInteger)
    q5 = Column(SmallInteger)
    q6 = Column(SmallInteger)
    q7 = Column(SmallInteger)
    q8 = Column(SmallInteger)
    q9 = Column(SmallInteger)
    total_score    = Column(SmallInteger)
    severity_label = Column(String(10))
    taken_at       = Column(DateTime, default=datetime.utcnow)


class GAD7Response(Base):
    __tablename__ = "gad7_responses"

    response_id    = Column(GUID, primary_key=True, default=uuid.uuid4)
    patient_id     = Column(GUID, ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
    q1 = Column(SmallInteger)
    q2 = Column(SmallInteger)
    q3 = Column(SmallInteger)
    q4 = Column(SmallInteger)
    q5 = Column(SmallInteger)
    q6 = Column(SmallInteger)
    q7 = Column(SmallInteger)
    total_score    = Column(SmallInteger)
    severity_label = Column(String(10))
    taken_at       = Column(DateTime, default=datetime.utcnow)


class DailyMoodLog(Base):
    __tablename__ = "daily_mood_logs"

    log_id          = Column(GUID, primary_key=True, default=uuid.uuid4)
    patient_id      = Column(GUID, ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
    log_date        = Column(Date, default=datetime.utcnow().date)
    mood_score      = Column(SmallInteger, nullable=False) # 1-10
    sleep_hours     = Column(Float, default=7.0)
    sleep_quality   = Column(String(30), default="FAIR") # RESTFUL, FAIR, RESTLESS, POOR
    stress_level    = Column(SmallInteger, default=3) # 1-5
    activities      = Column(StringList, default=list) # ["Exercise", "Work", "Outdoors", ...]
    reflection_note = Column(Text, nullable=True)
    pattern_insight = Column(Text, nullable=True)
    created_at      = Column(DateTime, default=datetime.utcnow)


class WellnessFeedback(Base):
    __tablename__ = "wellness_feedback"

    feedback_id     = Column(GUID, primary_key=True, default=uuid.uuid4)
    patient_id      = Column(GUID, ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
    exercise_id     = Column(String(50), nullable=False)
    exercise_title  = Column(String(100), nullable=False)
    category        = Column(String(30), default="BREATHWORK")
    helpfulness     = Column(String(30), default="VERY_HELPFUL") # VERY_HELPFUL, SOMEWHAT_HELPFUL, NEUTRAL, NOT_HELPFUL
    feedback_notes  = Column(Text, nullable=True)
    created_at      = Column(DateTime, default=datetime.utcnow)


async def init_db():
    """Initializes schema tables automatically on startup."""
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database schema validated and ready.")
    except Exception as e:
        logger.error(f"Database schema initialization warning: {e}")


# Helper functions
async def get_or_create_patient(db: AsyncSession, patient_id_str: Optional[str] = None, consent_given: bool = True) -> uuid.UUID:
    if patient_id_str:
        try:
            pid = uuid.UUID(patient_id_str)
            res = await db.execute(select(Patient).where(Patient.patient_id == pid))
            existing = res.scalar_one_or_none()
            if existing:
                if consent_given and not existing.consent_given:
                    existing.consent_given = True
                    await db.commit()
                return pid
        except ValueError:
            pass

    # Create authorized patient record
    new_pid = uuid.uuid4()
    patient = Patient(
        patient_id=new_pid,
        name="Guest Patient",
        email=f"guest_{new_pid.hex[:8]}@mindcare.ai",
        hashed_password="guest_session_pwd",
        consent_given=consent_given
    )
    db.add(patient)
    await db.commit()
    return new_pid


async def get_or_create_session(db: AsyncSession, patient_id: uuid.UUID, session_id_str: Optional[str] = None) -> uuid.UUID:
    if session_id_str:
        try:
            sid = uuid.UUID(session_id_str)
            res = await db.execute(select(Session).where(Session.session_id == sid))
            existing = res.scalar_one_or_none()
            if existing:
                # Verify session ownership: session must belong to patient
                if existing.patient_id != patient_id:
                    raise PermissionError("Session ownership mismatch: session does not belong to patient.")
                return sid
        except ValueError:
            pass

    new_sid = uuid.uuid4()
    sess = Session(
        session_id=new_sid,
        patient_id=patient_id,
        polyvagal_state="VENTRAL_VAGAL",
        condition="UNKNOWN",
        severity="MILD"
    )
    db.add(sess)
    await db.commit()
    return new_sid


async def save_daily_mood_log(
    db: AsyncSession,
    patient_id: uuid.UUID,
    mood_score: int,
    sleep_hours: float = 7.0,
    sleep_quality: str = "FAIR",
    stress_level: int = 3,
    activities: Optional[List[str]] = None,
    reflection_note: Optional[str] = None,
    pattern_insight: Optional[str] = None
) -> DailyMoodLog:
    log = DailyMoodLog(
        patient_id=patient_id,
        mood_score=mood_score,
        sleep_hours=sleep_hours,
        sleep_quality=sleep_quality,
        stress_level=stress_level,
        activities=activities or [],
        reflection_note=reflection_note,
        pattern_insight=pattern_insight
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)
    return log


async def get_daily_mood_logs(db: AsyncSession, patient_id: uuid.UUID, limit: int = 14) -> List[DailyMoodLog]:
    res = await db.execute(
        select(DailyMoodLog)
        .where(DailyMoodLog.patient_id == patient_id)
        .order_by(DailyMoodLog.created_at.desc())
        .limit(limit)
    )
    return list(res.scalars().all())


async def save_wellness_feedback(
    db: AsyncSession,
    patient_id: uuid.UUID,
    exercise_id: str,
    exercise_title: str,
    category: str = "BREATHWORK",
    helpfulness: str = "VERY_HELPFUL",
    feedback_notes: Optional[str] = None
) -> WellnessFeedback:
    fb = WellnessFeedback(
        patient_id=patient_id,
        exercise_id=exercise_id,
        exercise_title=exercise_title,
        category=category,
        helpfulness=helpfulness,
        feedback_notes=feedback_notes
    )
    db.add(fb)
    await db.commit()
    await db.refresh(fb)
    return fb


async def get_wellness_feedback(db: AsyncSession, patient_id: uuid.UUID, limit: int = 20) -> List[WellnessFeedback]:
    res = await db.execute(
        select(WellnessFeedback)
        .where(WellnessFeedback.patient_id == patient_id)
        .order_by(WellnessFeedback.created_at.desc())
        .limit(limit)
    )
    return list(res.scalars().all())
