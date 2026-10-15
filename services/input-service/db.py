# ============================================================
# MindCare AI — Database Access Layer (Async SQLAlchemy)
# ============================================================

import os
import uuid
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
    ARRAY,
    ForeignKey,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://mindcare:mindcare123@localhost:5432/mindcaredb"
)

# Convert standard postgres:// or postgresql:// to postgresql+asyncpg://
if DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
elif DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+asyncpg://", 1)

engine = create_async_engine(DATABASE_URL, echo=False, pool_size=10, max_overflow=20)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

Base = declarative_base()


class Patient(Base):
    __tablename__ = "patients"

    patient_id    = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name          = Column(String(100), nullable=True)
    email         = Column(String(150), unique=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    age           = Column(SmallInteger, nullable=True)
    language      = Column(String(10), default="en")
    consent_given = Column(Boolean, default=True)
    created_at    = Column(DateTime(timezone=True), default=datetime.utcnow)
    last_active   = Column(DateTime(timezone=True), default=datetime.utcnow)
    is_deleted    = Column(Boolean, default=False)


class Session(Base):
    __tablename__ = "sessions"

    session_id      = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id      = Column(UUID(as_uuid=True), ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
    started_at      = Column(DateTime(timezone=True), default=datetime.utcnow)
    ended_at        = Column(DateTime(timezone=True), nullable=True)
    polyvagal_state = Column(String(20), default="SYMPATHETIC")
    condition       = Column(String(30), default="UNKNOWN")
    severity        = Column(String(10), default="MILD")
    frameworks_used = Column(ARRAY(Text), default=list)
    phq9_score      = Column(SmallInteger, nullable=True)
    gad7_score      = Column(SmallInteger, nullable=True)
    avg_sentiment   = Column(Float, default=0.0)
    message_count   = Column(SmallInteger, default=0)
    crisis_flag     = Column(Boolean, default=False)


class Message(Base):
    __tablename__ = "messages"

    message_id      = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id      = Column(UUID(as_uuid=True), ForeignKey("sessions.session_id", ondelete="CASCADE"), nullable=False)
    sender          = Column(String(10), nullable=False) # 'patient' or 'bot'
    content         = Column(Text, nullable=False)
    intent          = Column(String(30), nullable=True)
    sentiment_score = Column(Float, nullable=True)
    condition_pred  = Column(String(30), nullable=True)
    framework_used  = Column(String(60), nullable=True)
    created_at      = Column(DateTime(timezone=True), default=datetime.utcnow)


class CrisisEvent(Base):
    __tablename__ = "crisis_events"

    event_id        = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    session_id      = Column(UUID(as_uuid=True), ForeignKey("sessions.session_id", ondelete="CASCADE"), nullable=False)
    patient_id      = Column(UUID(as_uuid=True), ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
    trigger_text    = Column(Text, nullable=False)
    trigger_type    = Column(String(20), nullable=True) # 'EXPLICIT', 'IMPLICIT'
    action_taken    = Column(String(60), default="HELPLINES_SHOWN")
    helplines_shown = Column(ARRAY(Text), default=list)
    alert_sent_at   = Column(DateTime(timezone=True), default=datetime.utcnow)
    acknowledged    = Column(Boolean, default=False)


class BehavioralMetric(Base):
    __tablename__ = "behavioral_metrics"

    metric_id            = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id           = Column(UUID(as_uuid=True), ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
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

    response_id    = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id     = Column(UUID(as_uuid=True), ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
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
    taken_at       = Column(DateTime(timezone=True), default=datetime.utcnow)


class GAD7Response(Base):
    __tablename__ = "gad7_responses"

    response_id    = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id     = Column(UUID(as_uuid=True), ForeignKey("patients.patient_id", ondelete="CASCADE"), nullable=False)
    q1 = Column(SmallInteger)
    q2 = Column(SmallInteger)
    q3 = Column(SmallInteger)
    q4 = Column(SmallInteger)
    q5 = Column(SmallInteger)
    q6 = Column(SmallInteger)
    q7 = Column(SmallInteger)
    total_score    = Column(SmallInteger)
    severity_label = Column(String(10))
    taken_at       = Column(DateTime(timezone=True), default=datetime.utcnow)


# Helper functions
async def get_or_create_patient(db: AsyncSession, patient_id_str: Optional[str] = None) -> uuid.UUID:
    if patient_id_str:
        try:
            pid = uuid.UUID(patient_id_str)
            res = await db.execute(select(Patient).where(Patient.patient_id == pid))
            if res.scalar_one_or_none():
                return pid
        except ValueError:
            pass

    # Create anonymous/default patient
    new_pid = uuid.uuid4()
    patient = Patient(
        patient_id=new_pid,
        name="Guest Patient",
        email=f"guest_{new_pid.hex[:8]}@mindcare.ai",
        hashed_password="guest_session_pwd",
        consent_given=True
    )
    db.add(patient)
    await db.commit()
    return new_pid


async def get_or_create_session(db: AsyncSession, patient_id: uuid.UUID, session_id_str: Optional[str] = None) -> uuid.UUID:
    if session_id_str:
        try:
            sid = uuid.UUID(session_id_str)
            res = await db.execute(select(Session).where(Session.session_id == sid))
            if res.scalar_one_or_none():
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

