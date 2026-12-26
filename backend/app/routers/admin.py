from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    AIAgentLog,
    Assignment,
    Complaint,
    ComplaintStatusHistory,
    Department,
    DuplicateComplaint,
    KnowledgeDocument,
    Notification,
    Officer,
    User,
)
from app.routers.complaints import serialize_complaint
from app.schemas import (
    AssignmentRequest,
    DepartmentCreate,
    DuplicateReviewRequest,
    HumanApprovalRequest,
    KnowledgeDocCreate,
    OfficerCreate,
    StatusUpdateRequest,
)
from app.security import hash_password, require_roles
from app.tools.escalation_tool import EscalationCheckTool, is_complaint_overdue

router = APIRouter(prefix="/api/admin", tags=["Admin & Operations"])

require_staff = require_roles("admin", "officer")
require_admin_only = require_roles("admin")


@router.get("/overview")
def admin_overview(
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    complaints = db.query(Complaint).all()
    overdue = EscalationCheckTool.find_overdue_complaints(db)
    pending_dups = db.query(DuplicateComplaint).filter(DuplicateComplaint.review_status == "pending").count()
    pending_approvals = db.query(Complaint).filter(
        Complaint.human_approval_required == True,
        Complaint.human_approval_status == "pending",
    ).count()
    return {
        "total_complaints": len(complaints),
        "open_complaints": sum(1 for c in complaints if c.status not in ("resolved", "rejected", "duplicate")),
        "resolved_complaints": sum(1 for c in complaints if c.status == "resolved"),
        "escalated_complaints": sum(1 for c in complaints if c.status == "escalated"),
        "overdue_count": len(overdue),
        "pending_duplicates": pending_dups,
        "pending_approvals": pending_approvals,
        "overdue_items": overdue[:20],
    }


@router.get("/complaints")
def list_all_complaints(
    search: Optional[str] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status"),
    category: Optional[str] = Query(None),
    priority: Optional[str] = Query(None),
    department_id: Optional[int] = Query(None),
    only_overdue: bool = Query(False),
    only_duplicates: bool = Query(False),
    only_pending_approval: bool = Query(False),
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    q = db.query(Complaint)
    if search and search.strip():
        like = f"%{search.strip()}%"
        q = q.filter(or_(
            Complaint.complaint_code.ilike(like),
            Complaint.title.ilike(like),
            Complaint.location_text.ilike(like),
            Complaint.ward.ilike(like),
            Complaint.redacted_description.ilike(like),
        ))
    if status_filter and status_filter != "all":
        q = q.filter(Complaint.status == status_filter)
    if category and category != "all":
        q = q.filter(Complaint.category == category)
    if priority and priority != "all":
        q = q.filter(Complaint.priority == priority)
    if department_id:
        q = q.filter(Complaint.department_id == department_id)
    if only_duplicates:
        q = q.filter(Complaint.is_duplicate == True)
    if only_pending_approval:
        q = q.filter(Complaint.human_approval_required == True, Complaint.human_approval_status == "pending")

    rows = q.order_by(Complaint.created_at.desc()).all()
    if only_overdue:
        rows = [c for c in rows if is_complaint_overdue(c)]

    return {
        "total": len(rows),
        "items": [serialize_complaint(c, db) for c in rows],
    }


@router.post("/complaints/{complaint_id}/assign")
def assign_complaint(
    complaint_id: int,
    payload: AssignmentRequest,
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found.")
    dept = db.query(Department).filter(Department.id == payload.department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")

    officer = None
    if payload.officer_id:
        officer = db.query(Officer).filter(Officer.id == payload.officer_id).first()
        if not officer:
            raise HTTPException(status_code=404, detail="Officer not found.")

    # Mark prior assignments non-current
    db.query(Assignment).filter(Assignment.complaint_id == c.id, Assignment.is_current == True).update({"is_current": False})
    db.add(Assignment(
        complaint_id=c.id,
        department_id=dept.id,
        officer_id=officer.id if officer else None,
        assigned_by_user_id=current_user.id,
        notes=payload.notes.strip() or f"Assigned by {current_user.full_name}.",
        is_current=True,
    ))
    c.department_id = dept.id
    old_status = c.status
    if c.status in ("submitted", "under_review", "pending_info"):
        c.status = "assigned"
    if officer:
        officer.active_load = (officer.active_load or 0) + 1

    db.add(ComplaintStatusHistory(
        complaint_id=c.id,
        old_status=old_status,
        new_status=c.status,
        changed_by_user_id=current_user.id,
        changed_by_role=current_user.role,
        remarks=f"Assigned to {dept.name}" + (f" / Officer {officer.user.full_name}" if officer and officer.user else "") + (f" — {payload.notes}" if payload.notes else ""),
    ))
    db.add(Notification(
        user_id=c.citizen_id,
        complaint_id=c.id,
        title=f"Assigned — {c.complaint_code}",
        message=f"Your complaint has been assigned to {dept.name}." + (f" Officer: {officer.user.full_name}." if officer and officer.user else ""),
        notif_type="assignment",
    ))
    db.commit()
    db.refresh(c)
    return serialize_complaint(c, db)


@router.post("/complaints/{complaint_id}/status")
def update_complaint_status(
    complaint_id: int,
    payload: StatusUpdateRequest,
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    # Rule 9: Never mark a complaint resolved without explicit confirmation / authorized review
    if payload.new_status == "resolved" and not payload.confirm_resolution:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit confirmation (confirm_resolution=true) by an authorized officer/admin is required before marking a complaint as resolved.",
        )

    old_status = c.status
    c.status = payload.new_status
    if payload.new_status == "escalated":
        c.escalation_level = (c.escalation_level or 0) + 1
    if payload.new_status == "resolved":
        c.resolution_notes = payload.remarks.strip() or "Verified and resolved by authorized municipal officer."
        c.resolved_by_user_id = current_user.id
        c.resolved_at = datetime.now(timezone.utc)

    db.add(ComplaintStatusHistory(
        complaint_id=c.id,
        old_status=old_status,
        new_status=payload.new_status,
        changed_by_user_id=current_user.id,
        changed_by_role=current_user.role,
        remarks=payload.remarks.strip() or f"Status updated from {old_status} to {payload.new_status}.",
    ))
    db.add(Notification(
        user_id=c.citizen_id,
        complaint_id=c.id,
        title=f"Status Updated — {c.complaint_code}: {payload.new_status.replace('_', ' ').title()}",
        message=payload.remarks.strip() or f"Your complaint status changed to {payload.new_status.replace('_', ' ')}.",
        notif_type="resolved" if payload.new_status == "resolved" else "status",
    ))
    db.commit()
    db.refresh(c)
    return serialize_complaint(c, db)


@router.post("/complaints/{complaint_id}/approval")
def review_human_approval(
    complaint_id: int,
    payload: HumanApprovalRequest,
    current_user: User = Depends(require_admin_only),
    db: Session = Depends(get_db),
):
    c = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Complaint not found.")

    c.human_approval_status = payload.decision
    if payload.decision == "overridden":
        if payload.override_department_id:
            dept = db.query(Department).filter(Department.id == payload.override_department_id).first()
            if not dept:
                raise HTTPException(status_code=404, detail="Override department not found.")
            c.department_id = dept.id
        if payload.override_priority in ("low", "medium", "high", "critical"):
            c.priority = payload.override_priority

    old_status = c.status
    if c.status == "under_review":
        c.status = "assigned"

    db.add(ComplaintStatusHistory(
        complaint_id=c.id,
        old_status=old_status,
        new_status=c.status,
        changed_by_user_id=current_user.id,
        changed_by_role="admin",
        remarks=f"Human approval {payload.decision.upper()}: {payload.remarks or 'Reviewed by admin.'}",
    ))
    db.add(Notification(
        user_id=c.citizen_id,
        complaint_id=c.id,
        title=f"Complaint Reviewed — {c.complaint_code}",
        message=f"An authorized supervisor has {payload.decision} the AI triage for your complaint.",
        notif_type="status",
    ))
    db.commit()
    db.refresh(c)
    return serialize_complaint(c, db)


@router.get("/duplicates")
def list_duplicates(
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    rows = db.query(DuplicateComplaint).order_by(DuplicateComplaint.created_at.desc()).all()
    items = []
    for d in rows:
        c = db.query(Complaint).filter(Complaint.id == d.complaint_id).first()
        orig = db.query(Complaint).filter(Complaint.id == d.original_complaint_id).first()
        if not c or not orig:
            continue
        items.append({
            "id": d.id,
            "similarity_score": round(d.similarity_score, 3),
            "reason": d.reason,
            "review_status": d.review_status,
            "created_at": d.created_at.isoformat() if d.created_at else None,
            "complaint": {
                "id": c.id,
                "code": c.complaint_code,
                "title": c.title,
                "location": c.location_text,
                "ward": c.ward,
                "status": c.status,
            },
            "original": {
                "id": orig.id,
                "code": orig.complaint_code,
                "title": orig.title,
                "location": orig.location_text,
                "ward": orig.ward,
                "status": orig.status,
            },
        })
    return {"items": items}


@router.post("/duplicates/{dup_id}/review")
def review_duplicate(
    dup_id: int,
    payload: DuplicateReviewRequest,
    current_user: User = Depends(require_admin_only),
    db: Session = Depends(get_db),
):
    dup = db.query(DuplicateComplaint).filter(DuplicateComplaint.id == dup_id).first()
    if not dup:
        raise HTTPException(status_code=404, detail="Duplicate record not found.")
    c = db.query(Complaint).filter(Complaint.id == dup.complaint_id).first()
    orig = db.query(Complaint).filter(Complaint.id == dup.original_complaint_id).first()

    dup.review_status = payload.decision
    dup.reviewed_by_user_id = current_user.id
    dup.reviewed_at = datetime.now(timezone.utc)

    if c:
        old_status = c.status
        if payload.decision == "confirmed":
            c.is_duplicate = True
            c.status = "duplicate"
            c.human_approval_status = "approved"
            remark = f"Confirmed duplicate of {orig.complaint_code if orig else dup.original_complaint_id}. {payload.remarks}"
        else:
            c.is_duplicate = False
            c.duplicate_of_id = None
            c.status = "assigned" if c.department_id else "submitted"
            c.human_approval_status = "overridden"
            remark = f"Marked NOT a duplicate. Proceeding independently. {payload.remarks}"

        db.add(ComplaintStatusHistory(
            complaint_id=c.id,
            old_status=old_status,
            new_status=c.status,
            changed_by_user_id=current_user.id,
            changed_by_role="admin",
            remarks=remark.strip(),
        ))
        db.add(Notification(
            user_id=c.citizen_id,
            complaint_id=c.id,
            title=f"Duplicate Review Completed — {c.complaint_code}",
            message=remark.strip(),
            notif_type="status",
        ))

    db.commit()
    return {"ok": True, "review_status": dup.review_status}


@router.get("/departments")
def list_departments_admin(
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    depts = db.query(Department).order_by(Department.id.asc()).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "code": d.code,
            "description": d.description,
            "categories_handled": d.categories_handled or [],
            "default_sla_hours": d.default_sla_hours,
            "contact_email": d.contact_email,
            "contact_phone": d.contact_phone,
            "is_active": d.is_active,
            "complaint_count": db.query(Complaint).filter(Complaint.department_id == d.id).count(),
            "officer_count": db.query(Officer).filter(Officer.department_id == d.id).count(),
        }
        for d in depts
    ]


@router.post("/departments", status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    current_user: User = Depends(require_admin_only),
    db: Session = Depends(get_db),
):
    code_up = payload.code.strip().upper()
    if db.query(Department).filter(Department.code == code_up).first():
        raise HTTPException(status_code=409, detail=f"Department code '{code_up}' already exists.")
    dept = Department(
        name=payload.name.strip(),
        code=code_up,
        description=payload.description.strip(),
        categories_handled=payload.categories_handled,
        default_sla_hours=payload.default_sla_hours,
        contact_email=payload.contact_email,
        contact_phone=payload.contact_phone,
    )
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return {"id": dept.id, "name": dept.name, "code": dept.code}


@router.get("/officers")
def list_officers(
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    rows = db.query(Officer).all()
    return [
        {
            "id": o.id,
            "user_id": o.user_id,
            "full_name": o.user.full_name if o.user else "",
            "email": o.user.email if o.user else "",
            "department_id": o.department_id,
            "department_name": o.department.name if o.department else "",
            "badge_number": o.badge_number,
            "designation": o.designation,
            "assigned_ward": o.assigned_ward,
            "is_available": o.is_available,
            "active_load": o.active_load,
        }
        for o in rows
    ]


@router.post("/officers", status_code=status.HTTP_201_CREATED)
def create_officer(
    payload: OfficerCreate,
    current_user: User = Depends(require_admin_only),
    db: Session = Depends(get_db),
):
    email_norm = payload.email.lower().strip()
    if db.query(User).filter(User.email == email_norm).first():
        raise HTTPException(status_code=409, detail="Email already registered.")
    if db.query(Officer).filter(Officer.badge_number == payload.badge_number.strip()).first():
        raise HTTPException(status_code=409, detail="Badge number already exists.")
    dept = db.query(Department).filter(Department.id == payload.department_id).first()
    if not dept:
        raise HTTPException(status_code=404, detail="Department not found.")

    user = User(
        full_name=payload.full_name.strip(),
        email=email_norm,
        password_hash=hash_password(payload.password),
        role="officer",
        ward=payload.assigned_ward,
    )
    db.add(user)
    db.flush()
    off = Officer(
        user_id=user.id,
        department_id=dept.id,
        badge_number=payload.badge_number.strip(),
        designation=payload.designation.strip(),
        assigned_ward=payload.assigned_ward,
        is_available=True,
        active_load=0,
    )
    db.add(off)
    db.commit()
    db.refresh(off)
    return {"id": off.id, "full_name": user.full_name, "badge_number": off.badge_number}


@router.get("/agent-logs")
def list_agent_logs(
    limit: int = Query(60, ge=1, le=200),
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    rows = db.query(AIAgentLog).order_by(AIAgentLog.created_at.desc()).limit(limit).all()
    items = []
    for l in rows:
        code = None
        if l.complaint_id:
            c = db.query(Complaint).filter(Complaint.id == l.complaint_id).first()
            code = c.complaint_code if c else None
        items.append({
            "id": l.id,
            "complaint_code": code,
            "agent_name": l.agent_name,
            "step_order": l.step_order,
            "explanation": l.explanation,
            "tool_calls": l.tool_calls or [],
            "rag_sources": l.rag_sources or [],
            "ai_mode": l.ai_mode,
            "latency_ms": l.latency_ms,
            "status": l.status,
            "created_at": l.created_at.isoformat() if l.created_at else None,
        })
    return {"items": items}


@router.get("/knowledge-docs")
def list_knowledge_docs(
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    docs = db.query(KnowledgeDocument).order_by(KnowledgeDocument.id.asc()).all()
    return [
        {
            "id": d.id,
            "title": d.title,
            "doc_type": d.doc_type,
            "department_code": d.department_code,
            "content": d.content,
            "tags": d.tags or [],
            "version": d.version,
            "last_verified_date": d.last_verified_date,
            "is_active": d.is_active,
        }
        for d in docs
    ]


@router.post("/knowledge-docs", status_code=status.HTTP_201_CREATED)
def add_knowledge_doc(
    payload: KnowledgeDocCreate,
    current_user: User = Depends(require_admin_only),
    db: Session = Depends(get_db),
):
    doc = KnowledgeDocument(
        title=payload.title.strip(),
        doc_type=payload.doc_type,
        department_code=payload.department_code,
        content=payload.content.strip(),
        tags=payload.tags,
        version=payload.version,
        last_verified_date=payload.last_verified_date or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return {"id": doc.id, "title": doc.title}
