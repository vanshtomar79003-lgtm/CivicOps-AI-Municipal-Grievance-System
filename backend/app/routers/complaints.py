from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from app.ai.workflow import run_grievance_pipeline
from app.config import settings
from app.database import get_db
from app.models import (
    AIAgentLog,
    Assignment,
    Complaint,
    ComplaintStatusHistory,
    Department,
    DuplicateComplaint,
    Feedback,
    Notification,
    Officer,
    User,
)
from app.schemas import ComplaintOut, FeedbackCreate
from app.security import get_current_user, get_current_user_optional, save_validated_image
from app.tools.complaint_db_tool import ComplaintDatabaseTool
from app.tools.escalation_tool import is_complaint_overdue

router = APIRouter(prefix="/api/complaints", tags=["Complaints"])


def serialize_complaint(c: Complaint, db: Session, include_citizen_name: bool = True) -> Dict[str, Any]:
    curr_assign = (
        db.query(Assignment)
        .filter(Assignment.complaint_id == c.id, Assignment.is_current == True)
        .order_by(Assignment.assigned_at.desc())
        .first()
    )
    officer_id = curr_assign.officer_id if curr_assign else None
    officer_name = None
    if curr_assign and curr_assign.officer and curr_assign.officer.user:
        officer_name = curr_assign.officer.user.full_name

    dup_of_code = None
    if c.duplicate_of_id:
        orig = db.query(Complaint).filter(Complaint.id == c.duplicate_of_id).first()
        dup_of_code = orig.complaint_code if orig else None

    history = (
        db.query(ComplaintStatusHistory)
        .filter(ComplaintStatusHistory.complaint_id == c.id)
        .order_by(ComplaintStatusHistory.created_at.asc())
        .all()
    )
    fb = db.query(Feedback).filter(Feedback.complaint_id == c.id).first()

    return {
        "id": c.id,
        "complaint_code": c.complaint_code,
        "citizen_id": c.citizen_id,
        "citizen_name": (c.citizen.full_name if (include_citizen_name and c.citizen) else None),
        "title": c.title,
        "description": c.redacted_description,
        "pii_warning": c.pii_warning,
        "language": c.language,
        "category": c.category,
        "ai_suggested_category": c.ai_suggested_category,
        "ai_confidence": round(float(c.ai_confidence or 0.0), 2),
        "location_text": c.location_text,
        "ward": c.ward,
        "landmark": c.landmark,
        "image_path": f"/api/complaints/uploads/{c.image_path}" if c.image_path else None,
        "department_id": c.department_id,
        "department_name": c.department.name if c.department else None,
        "assigned_officer_id": officer_id,
        "assigned_officer_name": officer_name,
        "priority": c.priority,
        "sla_hours": c.sla_hours,
        "sla_deadline": c.sla_deadline.isoformat() if c.sla_deadline else None,
        "is_overdue": is_complaint_overdue(c),
        "status": c.status,
        "is_duplicate": c.is_duplicate,
        "duplicate_of_id": c.duplicate_of_id,
        "duplicate_of_code": dup_of_code,
        "human_approval_required": c.human_approval_required,
        "human_approval_status": c.human_approval_status,
        "human_approval_reason": c.human_approval_reason,
        "ai_explanation": c.ai_explanation,
        "ai_mode": c.ai_mode,
        "escalation_level": c.escalation_level,
        "is_demo_data": c.is_demo_data,
        "resolution_notes": c.resolution_notes,
        "resolved_at": c.resolved_at.isoformat() if c.resolved_at else None,
        "created_at": c.created_at.isoformat() if c.created_at else None,
        "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        "status_history": [
            {
                "id": h.id,
                "old_status": h.old_status,
                "new_status": h.new_status,
                "changed_by_role": h.changed_by_role,
                "remarks": h.remarks,
                "created_at": h.created_at.isoformat() if h.created_at else None,
            }
            for h in history
        ],
        "feedback": (
            {
                "id": fb.id,
                "rating": fb.rating,
                "comment": fb.comment,
                "created_at": fb.created_at.isoformat() if fb.created_at else None,
            }
            if fb
            else None
        ),
    }


def persist_complaint_from_pipeline(
    db: Session,
    user: User,
    ai_state: Dict[str, Any],
    *,
    title: Optional[str],
    raw_description: str,
    location_text: str,
    ward: Optional[str],
    landmark: Optional[str],
    image_filename: Optional[str] = None,
    session_id: str = "web-form",
) -> Complaint:
    code = ComplaintDatabaseTool.generate_complaint_code(db)
    final_title = (title or "").strip() or (ai_state.get("issue_summary") or raw_description[:90]).strip()
    if len(final_title) > 195:
        final_title = final_title[:195] + "..."

    sla_deadline_str = ai_state.get("sla_deadline")
    sla_deadline = None
    if sla_deadline_str:
        try:
            sla_deadline = datetime.fromisoformat(sla_deadline_str)
        except Exception:
            sla_deadline = None

    best_dup = ai_state.get("best_duplicate")
    final_location = (location_text or ai_state.get("extracted_location") or ward or "Location pending clarification").strip()

    complaint = Complaint(
        complaint_code=code,
        citizen_id=user.id,
        title=final_title,
        description=ai_state.get("redacted_description", raw_description),  # store redacted text for privacy!
        redacted_description=ai_state.get("redacted_description", raw_description),
        pii_warning=bool(ai_state.get("pii_warning")),
        language=ai_state.get("detected_language", "en"),
        category=ai_state.get("category", "other"),
        ai_suggested_category=ai_state.get("ai_suggested_category", "other"),
        ai_confidence=float(ai_state.get("ai_confidence") or 0.0),
        location_text=final_location,
        ward=ward.strip() if ward else None,
        landmark=landmark.strip() if landmark else None,
        image_path=image_filename,
        department_id=ai_state.get("department_id"),
        priority=ai_state.get("priority", "medium"),
        sla_hours=int(ai_state.get("sla_hours") or 72),
        sla_deadline=sla_deadline,
        status=ai_state.get("initial_status", "submitted"),
        is_duplicate=bool(ai_state.get("is_duplicate")),
        duplicate_of_id=best_dup["complaint_id"] if best_dup else None,
        human_approval_required=bool(ai_state.get("human_approval_required")),
        human_approval_status=ai_state.get("human_approval_status", "not_required"),
        human_approval_reason=ai_state.get("human_approval_reason") or None,
        ai_explanation=ai_state.get("final_explanation", ""),
        ai_mode=ai_state.get("ai_mode", "simulated"),
        escalation_level=int(ai_state.get("escalation_level") or 0),
        is_demo_data=False,
    )
    db.add(complaint)
    db.flush()

    # Initial status history
    db.add(ComplaintStatusHistory(
        complaint_id=complaint.id,
        old_status=None,
        new_status=complaint.status,
        changed_by_user_id=user.id,
        changed_by_role="citizen",
        remarks=(
            f"Submitted via web portal. AI pipeline ({complaint.ai_mode}) routed to "
            f"{ai_state.get('department_name', 'Unassigned')} with {complaint.priority.upper()} priority."
        ),
    ))

    # Auto-assign record if department routed
    if complaint.department_id:
        officer_id = ai_state.get("suggested_officer_id")
        db.add(Assignment(
            complaint_id=complaint.id,
            department_id=complaint.department_id,
            officer_id=officer_id,
            assigned_by_user_id=None,
            notes="Auto-assigned by LangGraph Department Routing Agent.",
            is_current=True,
        ))
        if officer_id:
            off = db.query(Officer).filter(Officer.id == officer_id).first()
            if off:
                off.active_load = (off.active_load or 0) + 1

    # Duplicate link record for admin review
    if best_dup:
        db.add(DuplicateComplaint(
            complaint_id=complaint.id,
            original_complaint_id=best_dup["complaint_id"],
            similarity_score=float(best_dup["similarity_score"]),
            reason=ai_state.get("duplicate_reason", ""),
            review_status="pending",
        ))

    # Persist all 6 AI agent logs
    for entry in (ai_state.get("agent_logs") or []):
        db.add(AIAgentLog(
            complaint_id=complaint.id,
            session_id=session_id,
            agent_name=entry["agent_name"],
            step_order=entry["step_order"],
            input_summary=entry.get("input_summary"),
            output_json=entry.get("output_json"),
            explanation=entry.get("explanation"),
            tool_calls=entry.get("tool_calls"),
            rag_sources=entry.get("rag_sources"),
            ai_mode=entry.get("ai_mode", "simulated"),
            latency_ms=entry.get("latency_ms", 0),
            status=entry.get("status", "success"),
        ))

    # Citizen notification
    db.add(Notification(
        user_id=user.id,
        complaint_id=complaint.id,
        title=f"Complaint Registered — {complaint.complaint_code}",
        message=ai_state.get("citizen_notification_draft") or f"Your complaint {complaint.complaint_code} has been submitted.",
        notif_type="submission",
    ))

    # Notify admins if human approval required
    if complaint.human_approval_required:
        admins = db.query(User).filter(User.role == "admin", User.is_active == True).all()
        for adm in admins:
            db.add(Notification(
                user_id=adm.id,
                complaint_id=complaint.id,
                title=f"Approval Required — {complaint.complaint_code}",
                message=complaint.human_approval_reason or "High-priority/duplicate complaint requires human review.",
                notif_type="approval",
            ))

    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("/departments")
def list_public_departments(db: Session = Depends(get_db)):
    depts = db.query(Department).filter(Department.is_active == True).order_by(Department.name.asc()).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "code": d.code,
            "description": d.description,
            "categories_handled": d.categories_handled or [],
            "default_sla_hours": d.default_sla_hours,
        }
        for d in depts
    ]


@router.post("/analyze")
def analyze_preview(
    description: str = Form(...),
    title: str = Form(""),
    location_text: str = Form(""),
    ward: str = Form(""),
    language: str = Form("en"),
    category: str = Form("auto"),
    db: Session = Depends(get_db),
):
    """Run the 6-agent LangGraph preview without saving — shows AI reasoning, duplicates, PII check & clarifications."""
    state = run_grievance_pipeline(
        db,
        title=title,
        description=description,
        location_text=location_text,
        ward=ward,
        language=language,
        requested_category=category,
        session_id=f"preview-{uuid.uuid4().hex[:8]}",
    )
    if not state.get("is_valid_input", True):
        raise HTTPException(status_code=400, detail=state.get("validation_error", "Invalid complaint description."))
    return state


@router.post("", status_code=status.HTTP_201_CREATED)
async def submit_complaint(
    description: str = Form(...),
    title: str = Form(""),
    category: str = Form("auto"),
    location_text: str = Form(""),
    ward: str = Form(""),
    landmark: str = Form(""),
    language: str = Form("en"),
    confirm_submit_despite_missing: bool = Form(False),
    image: Optional[UploadFile] = File(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not description or not description.strip():
        raise HTTPException(status_code=400, detail="Complaint description cannot be empty.")

    session_id = f"submit-{uuid.uuid4().hex[:10]}"
    state = run_grievance_pipeline(
        db,
        title=title,
        description=description.strip(),
        location_text=location_text.strip(),
        ward=ward.strip(),
        landmark=landmark.strip(),
        language=language,
        requested_category=category,
        session_id=session_id,
    )

    if not state.get("is_valid_input", True):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "message": state.get("validation_error", "Invalid complaint input."),
                "pii_warning": state.get("pii_warning", False),
                "pii_types": state.get("pii_types", []),
            },
        )

    # Scenario 3: Ask for clarification when critical location/details are missing
    if state.get("needs_clarification") and not confirm_submit_despite_missing:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "needs_clarification": True,
                "questions": state.get("clarification_questions", []),
                "pii_warning": state.get("pii_warning", False),
                "pii_types": state.get("pii_types", []),
                "agent_logs": state.get("agent_logs", []),
                "ai_mode": state.get("ai_mode", "simulated"),
                "message": (
                    "More details are required before routing this complaint."
                    if state.get("detected_language") != "hi"
                    else "इस शिकायत को सही विभाग तक भेजने के लिए कृपया थोड़ी और जानकारी दें।"
                ),
            },
        )

    saved_image = None
    if image and image.filename:
        saved_image = await save_validated_image(image)

    complaint = persist_complaint_from_pipeline(
        db,
        current_user,
        state,
        title=title,
        raw_description=description.strip(),
        location_text=location_text.strip(),
        ward=ward.strip(),
        landmark=landmark.strip(),
        image_filename=saved_image,
        session_id=session_id,
    )

    return {
        "needs_clarification": False,
        "complaint": serialize_complaint(complaint, db),
        "pii_warning": bool(state.get("pii_warning")),
        "pii_types": state.get("pii_types", []),
        "duplicate_matches": state.get("duplicate_matches", []),
        "agent_logs": state.get("agent_logs", []),
        "ai_mode": state.get("ai_mode", "simulated"),
        "ai_notice": state.get("ai_notice", ""),
    }


@router.get("/my")
def list_my_complaints(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Complaint).filter(Complaint.citizen_id == current_user.id)
    if status_filter and status_filter != "all":
        q = q.filter(Complaint.status == status_filter)
    rows = q.order_by(Complaint.created_at.desc()).all()
    return {
        "items": [serialize_complaint(c, db) for c in rows],
        "counts": {
            "total": len(rows),
            "pending": sum(1 for c in rows if c.status not in ("resolved", "rejected", "duplicate")),
            "resolved": sum(1 for c in rows if c.status == "resolved"),
            "escalated": sum(1 for c in rows if c.status == "escalated"),
        },
    }


@router.get("/track/{complaint_code}")
def track_complaint(
    complaint_code: str,
    current_user: Optional[User] = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    code_clean = complaint_code.strip().upper()
    complaint = db.query(Complaint).filter(Complaint.complaint_code == code_clean).first()
    if not complaint:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No complaint found with tracking ID '{code_clean}'.",
        )

    is_privileged = bool(
        current_user and (current_user.role in ("admin", "officer") or current_user.id == complaint.citizen_id)
    )
    data = serialize_complaint(complaint, db, include_citizen_name=is_privileged)
    logs = (
        db.query(AIAgentLog)
        .filter(AIAgentLog.complaint_id == complaint.id)
        .order_by(AIAgentLog.step_order.asc())
        .all()
    )
    data["agent_logs"] = [
        {
            "id": l.id,
            "agent_name": l.agent_name,
            "step_order": l.step_order,
            "explanation": l.explanation,
            "tool_calls": l.tool_calls or [],
            "rag_sources": l.rag_sources or [],
            "ai_mode": l.ai_mode,
            "latency_ms": l.latency_ms,
            "status": l.status,
        }
        for l in logs
    ]
    data["can_submit_feedback"] = bool(
        current_user and current_user.id == complaint.citizen_id and complaint.status == "resolved" and not data["feedback"]
    )
    return data


@router.post("/{complaint_code}/feedback", status_code=status.HTTP_201_CREATED)
def submit_feedback(
    complaint_code: str,
    payload: FeedbackCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    complaint = db.query(Complaint).filter(Complaint.complaint_code == complaint_code.strip().upper()).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    if complaint.citizen_id != current_user.id:
        raise HTTPException(status_code=403, detail="Only the complaint submitter can leave feedback.")
    if complaint.status != "resolved":
        raise HTTPException(status_code=400, detail="Feedback can only be submitted after the complaint is resolved.")
    if db.query(Feedback).filter(Feedback.complaint_id == complaint.id).first():
        raise HTTPException(status_code=409, detail="Feedback has already been submitted for this complaint.")

    fb = Feedback(
        complaint_id=complaint.id,
        citizen_id=current_user.id,
        rating=payload.rating,
        comment=payload.comment.strip() if payload.comment else None,
    )
    db.add(fb)
    db.commit()
    db.refresh(fb)
    return {"id": fb.id, "rating": fb.rating, "comment": fb.comment, "message": "Thank you for your feedback!"}


@router.get("/uploads/{filename}")
def serve_uploaded_image(filename: str):
    # Prevent path traversal strictly
    safe_name = filename.replace("\\", "/").split("/")[-1]
    target = (settings.upload_path / safe_name).resolve()
    if not str(target).startswith(str(settings.upload_path.resolve())) or not target.exists():
        raise HTTPException(status_code=404, detail="Image not found.")
    return FileResponse(target)
