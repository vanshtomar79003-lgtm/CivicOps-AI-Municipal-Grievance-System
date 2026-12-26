from typing import Any, Dict, List, Optional, TypedDict


class GrievanceState(TypedDict, total=False):
    # Input fields
    session_id: str
    title: str
    description: str
    redacted_description: str
    location_text: str
    ward: str
    landmark: str
    language: str
    requested_category: str
    exclude_complaint_id: Optional[int]

    # Safety & validation
    pii_warning: bool
    pii_types: List[str]
    is_valid_input: bool
    validation_error: Optional[str]
    needs_clarification: bool
    clarification_questions: List[str]

    # Agent 1: Understanding
    issue_summary: str
    detected_language: str
    extracted_location: str
    severity_cues: List[str]

    # Agent 2: Classification
    category: str
    ai_suggested_category: str
    ai_confidence: float
    classification_explanation: str

    # Agent 3: Department Routing
    department_id: Optional[int]
    department_code: str
    department_name: str
    suggested_officer_id: Optional[int]
    suggested_officer_name: Optional[str]
    routing_explanation: str

    # Agent 4: Duplicate Detection
    is_duplicate: bool
    duplicate_matches: List[Dict[str, Any]]
    best_duplicate: Optional[Dict[str, Any]]
    duplicate_reason: str

    # Agent 5: Priority & SLA
    priority: str
    sla_hours: int
    sla_deadline: str
    sla_reason: str

    # Agent 6: Resolution & Escalation
    initial_status: str
    escalation_level: int
    escalation_recommendation: str
    citizen_notification_draft: str
    human_approval_required: bool
    human_approval_status: str
    human_approval_reason: str

    # Execution metadata
    ai_mode: str
    ai_notice: str
    rag_sources: List[Dict[str, Any]]
    agent_logs: List[Dict[str, Any]]
    final_explanation: str
