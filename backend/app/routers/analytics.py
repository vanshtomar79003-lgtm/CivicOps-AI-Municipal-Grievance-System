import csv
import io
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Complaint, Department, Feedback, User
from app.security import require_roles
from app.tools.escalation_tool import is_complaint_overdue

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])
require_staff = require_roles("admin", "officer")


@router.get("/summary")
def analytics_summary(
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    complaints = db.query(Complaint).all()
    depts = {d.id: d.name for d in db.query(Department).all()}
    feedbacks = db.query(Feedback).all()

    by_category = Counter(c.category for c in complaints)
    by_status = Counter(c.status for c in complaints)
    by_priority = Counter(c.priority for c in complaints)
    by_dept = Counter(depts.get(c.department_id, "Unassigned") for c in complaints)
    by_ai_mode = Counter(c.ai_mode for c in complaints)

    overdue_count = sum(1 for c in complaints if is_complaint_overdue(c))
    resolved_count = sum(1 for c in complaints if c.status == "resolved")
    avg_rating = round(sum(f.rating for f in feedbacks) / len(feedbacks), 2) if feedbacks else 0.0

    # Last 7 days trend
    now = datetime.now(timezone.utc)
    trend = []
    for offset in range(6, -1, -1):
        day = (now - timedelta(days=offset)).date()
        label = day.strftime("%b %d")
        submitted_d = sum(1 for c in complaints if c.created_at and c.created_at.date() == day)
        resolved_d = sum(1 for c in complaints if c.resolved_at and c.resolved_at.date() == day)
        trend.append({"day": label, "submitted": submitted_d, "resolved": resolved_d})

    return {
        "kpis": {
            "total": len(complaints),
            "resolved": resolved_count,
            "open": len(complaints) - resolved_count,
            "overdue": overdue_count,
            "duplicates": sum(1 for c in complaints if c.is_duplicate),
            "resolution_rate": round((resolved_count / len(complaints)) * 100, 1) if complaints else 0.0,
            "avg_rating": avg_rating,
            "feedback_count": len(feedbacks),
            "demo_data_count": sum(1 for c in complaints if c.is_demo_data),
        },
        "by_category": [{"name": k.replace("_", " ").title(), "value": v} for k, v in by_category.items()],
        "by_status": [{"name": k.replace("_", " ").title(), "value": v} for k, v in by_status.items()],
        "by_priority": [{"name": k.title(), "value": v} for k, v in by_priority.items()],
        "by_department": [{"name": k, "count": v} for k, v in by_dept.items()],
        "by_ai_mode": [{"name": k, "value": v} for k, v in by_ai_mode.items()],
        "trend": trend,
    }


@router.get("/export-csv")
def export_csv(
    current_user: User = Depends(require_staff),
    db: Session = Depends(get_db),
):
    complaints = db.query(Complaint).order_by(Complaint.created_at.desc()).all()
    depts = {d.id: d.name for d in db.query(Department).all()}

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Complaint Code", "Title", "Category", "Priority", "Status",
        "Department", "Ward", "Location", "SLA Hours", "Overdue",
        "Duplicate", "AI Mode", "Demo Data", "Created At",
    ])
    for c in complaints:
        writer.writerow([
            c.complaint_code, c.title, c.category, c.priority, c.status,
            depts.get(c.department_id, "Unassigned"), c.ward or "", c.location_text,
            c.sla_hours, "Yes" if is_complaint_overdue(c) else "No",
            "Yes" if c.is_duplicate else "No", c.ai_mode,
            "Yes" if c.is_demo_data else "No",
            c.created_at.isoformat() if c.created_at else "",
        ])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=civicops_complaints_report.csv"},
    )
