from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(180), nullable=False, unique=True, index=True)
    phone = Column(String(20), nullable=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="citizen")  # citizen | officer | admin
    ward = Column(String(80), nullable=True)
    preferred_language = Column(String(10), nullable=False, default="en")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    complaints = relationship("Complaint", back_populates="citizen", foreign_keys="Complaint.citizen_id")
    officer_profile = relationship("Officer", back_populates="user", uselist=False)
    notifications = relationship("Notification", back_populates="user")


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, unique=True)
    code = Column(String(30), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=False)
    categories_handled = Column(JSON, nullable=False, default=list)
    default_sla_hours = Column(Integer, nullable=False, default=72)
    contact_email = Column(String(180), nullable=True)
    contact_phone = Column(String(40), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    officers = relationship("Officer", back_populates="department")
    complaints = relationship("Complaint", back_populates="department")


class Officer(Base):
    __tablename__ = "officers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False)
    badge_number = Column(String(40), nullable=False, unique=True)
    designation = Column(String(100), nullable=False)
    assigned_ward = Column(String(80), nullable=True)
    is_available = Column(Boolean, nullable=False, default=True)
    active_load = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    user = relationship("User", back_populates="officer_profile")
    department = relationship("Department", back_populates="officers")
    assignments = relationship("Assignment", back_populates="officer")


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    complaint_code = Column(String(32), nullable=False, unique=True, index=True)
    citizen_id = Column(Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    redacted_description = Column(Text, nullable=False)
    pii_warning = Column(Boolean, nullable=False, default=False)
    language = Column(String(10), nullable=False, default="en")
    category = Column(String(40), nullable=False, default="other", index=True)
    ai_suggested_category = Column(String(40), nullable=True)
    ai_confidence = Column(Float, nullable=True, default=0.0)
    location_text = Column(String(255), nullable=False)
    ward = Column(String(80), nullable=True)
    landmark = Column(String(180), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    image_path = Column(String(255), nullable=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="SET NULL"), nullable=True, index=True)
    priority = Column(String(20), nullable=False, default="medium", index=True)
    sla_hours = Column(Integer, nullable=False, default=72)
    sla_deadline = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(30), nullable=False, default="submitted", index=True)
    is_duplicate = Column(Boolean, nullable=False, default=False)
    duplicate_of_id = Column(Integer, ForeignKey("complaints.id", ondelete="SET NULL"), nullable=True)
    human_approval_required = Column(Boolean, nullable=False, default=False)
    human_approval_status = Column(String(20), nullable=False, default="not_required")
    human_approval_reason = Column(Text, nullable=True)
    ai_explanation = Column(Text, nullable=True)
    ai_mode = Column(String(20), nullable=False, default="simulated")
    escalation_level = Column(Integer, nullable=False, default=0)
    is_demo_data = Column(Boolean, nullable=False, default=False)
    resolution_notes = Column(Text, nullable=True)
    resolved_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    citizen = relationship("User", back_populates="complaints", foreign_keys=[citizen_id])
    department = relationship("Department", back_populates="complaints")
    assignments = relationship("Assignment", back_populates="complaint", cascade="all, delete-orphan")
    status_history = relationship("ComplaintStatusHistory", back_populates="complaint", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="complaint", uselist=False, cascade="all, delete-orphan")
    agent_logs = relationship("AIAgentLog", back_populates="complaint", cascade="all, delete-orphan")


class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    department_id = Column(Integer, ForeignKey("departments.id", ondelete="RESTRICT"), nullable=False)
    officer_id = Column(Integer, ForeignKey("officers.id", ondelete="SET NULL"), nullable=True)
    assigned_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    notes = Column(Text, nullable=True)
    is_current = Column(Boolean, nullable=False, default=True)
    assigned_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    complaint = relationship("Complaint", back_populates="assignments")
    officer = relationship("Officer", back_populates="assignments")
    department = relationship("Department")


class ComplaintStatusHistory(Base):
    __tablename__ = "complaint_status_history"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    old_status = Column(String(30), nullable=True)
    new_status = Column(String(30), nullable=False)
    changed_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    changed_by_role = Column(String(30), nullable=False, default="system")
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    complaint = relationship("Complaint", back_populates="status_history")


class DuplicateComplaint(Base):
    __tablename__ = "duplicate_complaints"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    original_complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False)
    similarity_score = Column(Float, nullable=False)
    reason = Column(Text, nullable=True)
    review_status = Column(String(20), nullable=False, default="pending", index=True)
    reviewed_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, unique=True)
    citizen_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    rating = Column(Integer, nullable=False)
    comment = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    complaint = relationship("Complaint", back_populates="feedback")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=True)
    title = Column(String(160), nullable=False)
    message = Column(Text, nullable=False)
    notif_type = Column(String(30), nullable=False, default="status")
    is_read = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    user = relationship("User", back_populates="notifications")


class AIAgentLog(Base):
    __tablename__ = "ai_agent_logs"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=True, index=True)
    session_id = Column(String(80), nullable=True, index=True)
    agent_name = Column(String(80), nullable=False)
    step_order = Column(Integer, nullable=False, default=1)
    input_summary = Column(Text, nullable=True)
    output_json = Column(JSON, nullable=True)
    explanation = Column(Text, nullable=True)
    tool_calls = Column(JSON, nullable=True)
    rag_sources = Column(JSON, nullable=True)
    ai_mode = Column(String(20), nullable=False, default="simulated")
    latency_ms = Column(Integer, nullable=False, default=0)
    status = Column(String(20), nullable=False, default="success")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    complaint = relationship("Complaint", back_populates="agent_logs")


class KnowledgeDocument(Base):
    __tablename__ = "knowledge_documents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    doc_type = Column(String(40), nullable=False)  # municipal_rule | department_info | sla_policy | guideline
    department_code = Column(String(30), nullable=True)
    content = Column(Text, nullable=False)
    tags = Column(JSON, nullable=False, default=list)
    version = Column(String(20), nullable=False, default="1.0")
    last_verified_date = Column(String(20), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(80), nullable=False, unique=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    language = Column(String(10), nullable=False, default="en")
    messages = Column(JSON, nullable=False, default=list)
    draft_state = Column(JSON, nullable=False, default=dict)
    submitted_complaint_code = Column(String(32), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
