from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, EmailStr, Field, field_validator


VALID_CATEGORIES = [
    "potholes",
    "garbage",
    "streetlights",
    "drainage",
    "water_supply",
    "illegal_dumping",
    "other",
]

VALID_STATUSES = [
    "submitted",
    "under_review",
    "assigned",
    "in_progress",
    "pending_info",
    "escalated",
    "resolved",
    "rejected",
    "duplicate",
]

VALID_PRIORITIES = ["low", "medium", "high", "critical"]


# --- Auth ---
class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: Optional[str] = Field(default=None, max_length=20)
    password: str = Field(..., min_length=8, max_length=100)
    ward: Optional[str] = Field(default=None, max_length=80)
    preferred_language: str = Field(default="en", pattern="^(en|hi)$")


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=100)


class UserOut(BaseModel):
    id: int
    full_name: str
    email: str
    phone: Optional[str] = None
    role: str
    ward: Optional[str] = None
    preferred_language: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Departments & Officers ---
class DepartmentCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=120)
    code: str = Field(..., min_length=2, max_length=30)
    description: str = Field(..., min_length=5, max_length=1000)
    categories_handled: List[str] = Field(default_factory=list)
    default_sla_hours: int = Field(default=72, ge=1, le=720)
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None


class DepartmentOut(BaseModel):
    id: int
    name: str
    code: str
    description: str
    categories_handled: List[str]
    default_sla_hours: int
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    is_active: bool

    model_config = {"from_attributes": True}


class OfficerCreate(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=100)
    department_id: int
    badge_number: str = Field(..., min_length=3, max_length=40)
    designation: str = Field(..., min_length=2, max_length=100)
    assigned_ward: Optional[str] = Field(default=None, max_length=80)


class OfficerOut(BaseModel):
    id: int
    user_id: int
    full_name: str
    email: str
    department_id: int
    department_name: str
    badge_number: str
    designation: str
    assigned_ward: Optional[str] = None
    is_available: bool
    active_load: int


# --- Complaints ---
class ComplaintSubmitRequest(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    description: str = Field(..., min_length=1, max_length=3000)
    category: Optional[str] = Field(default="auto")
    location_text: str = Field(default="", max_length=255)
    ward: Optional[str] = Field(default=None, max_length=80)
    landmark: Optional[str] = Field(default=None, max_length=180)
    language: str = Field(default="en", pattern="^(en|hi)$")
    confirm_submit_despite_duplicate: bool = False

    @field_validator("description")
    @classmethod
    def check_description_not_blank(cls, v: str) -> str:
        stripped = v.strip()
        if not stripped:
            raise ValueError("Complaint description cannot be empty.")
        return stripped


class StatusUpdateRequest(BaseModel):
    new_status: str
    remarks: str = Field(default="", max_length=1000)
    confirm_resolution: bool = False

    @field_validator("new_status")
    @classmethod
    def validate_status(cls, v: str) -> str:
        if v not in VALID_STATUSES:
            raise ValueError(f"Invalid status '{v}'. Must be one of {VALID_STATUSES}.")
        return v


class AssignmentRequest(BaseModel):
    department_id: int
    officer_id: Optional[int] = None
    notes: str = Field(default="", max_length=500)


class DuplicateReviewRequest(BaseModel):
    decision: str = Field(..., pattern="^(confirmed|rejected)$")
    remarks: str = Field(default="", max_length=500)


class HumanApprovalRequest(BaseModel):
    decision: str = Field(..., pattern="^(approved|overridden)$")
    override_department_id: Optional[int] = None
    override_priority: Optional[str] = None
    remarks: str = Field(default="", max_length=500)


class FeedbackCreate(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=1000)


class AgentLogOut(BaseModel):
    id: int
    agent_name: str
    step_order: int
    input_summary: Optional[str] = None
    output_json: Optional[Dict[str, Any]] = None
    explanation: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    rag_sources: Optional[List[Dict[str, Any]]] = None
    ai_mode: str
    latency_ms: int
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class StatusHistoryOut(BaseModel):
    id: int
    old_status: Optional[str] = None
    new_status: str
    changed_by_role: str
    remarks: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class FeedbackOut(BaseModel):
    id: int
    rating: int
    comment: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class ComplaintOut(BaseModel):
    id: int
    complaint_code: str
    citizen_id: int
    citizen_name: Optional[str] = None
    title: str
    description: str
    pii_warning: bool
    language: str
    category: str
    ai_suggested_category: Optional[str] = None
    ai_confidence: Optional[float] = 0.0
    location_text: str
    ward: Optional[str] = None
    landmark: Optional[str] = None
    image_path: Optional[str] = None
    department_id: Optional[int] = None
    department_name: Optional[str] = None
    assigned_officer_id: Optional[int] = None
    assigned_officer_name: Optional[str] = None
    priority: str
    sla_hours: int
    sla_deadline: Optional[datetime] = None
    is_overdue: bool = False
    status: str
    is_duplicate: bool
    duplicate_of_id: Optional[int] = None
    duplicate_of_code: Optional[str] = None
    human_approval_required: bool
    human_approval_status: str
    human_approval_reason: Optional[str] = None
    ai_explanation: Optional[str] = None
    ai_mode: str
    escalation_level: int
    is_demo_data: bool
    resolution_notes: Optional[str] = None
    resolved_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    status_history: List[StatusHistoryOut] = Field(default_factory=list)
    feedback: Optional[FeedbackOut] = None


# --- Chat ---
class ChatMessageRequest(BaseModel):
    session_id: Optional[str] = None
    message: str = Field(..., min_length=1, max_length=2000)
    language: str = Field(default="en", pattern="^(en|hi)$")
    confirm_submit: bool = False


class KnowledgeDocCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    doc_type: str = Field(..., pattern="^(municipal_rule|department_info|sla_policy|guideline)$")
    department_code: Optional[str] = None
    content: str = Field(..., min_length=10, max_length=5000)
    tags: List[str] = Field(default_factory=list)
    version: str = Field(default="1.0", max_length=20)
    last_verified_date: Optional[str] = None
