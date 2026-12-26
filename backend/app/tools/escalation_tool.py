from datetime import datetime, timezone
from typing import Any, Dict, List
from sqlalchemy.orm import Session
from app.models import Complaint


def is_complaint_overdue(c: Complaint) -> bool:
    if c.status in ("resolved", "rejected", "duplicate"):
        return False
    if not c.sla_deadline:
        return False
    deadline = c.sla_deadline
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    return datetime.now(timezone.utc) > deadline


class EscalationCheckTool:
    """Custom tool for monitoring delayed/SLA-breached complaints and recommending escalations."""

    name = "EscalationCheckTool"
    description = "Identifies overdue complaints whose SLA deadline has elapsed and recommends human-approved escalation."

    @staticmethod
    def find_overdue_complaints(db: Session) -> List[Dict[str, Any]]:
        open_items = (
            db.query(Complaint)
            .filter(Complaint.status.notin_(["resolved", "rejected", "duplicate"]))
            .all()
        )
        now = datetime.now(timezone.utc)
        overdue = []
        for c in open_items:
            if not c.sla_deadline:
                continue
            dl = c.sla_deadline if c.sla_deadline.tzinfo else c.sla_deadline.replace(tzinfo=timezone.utc)
            if now > dl:
                hours_late = round((now - dl).total_seconds() / 3600.0, 1)
                overdue.append({
                    "id": c.id,
                    "complaint_code": c.complaint_code,
                    "title": c.title,
                    "category": c.category,
                    "priority": c.priority,
                    "status": c.status,
                    "department_name": c.department.name if c.department else "Unassigned",
                    "hours_overdue": hours_late,
                    "escalation_level": c.escalation_level,
                    "recommended_action": (
                        "Escalate to Municipal Commissioner / Zone Head (Human Approval Required)"
                        if hours_late > 24 or c.priority == "critical"
                        else "Escalate to Department Supervisor for expedited crew dispatch"
                    ),
                })
        overdue.sort(key=lambda x: x["hours_overdue"], reverse=True)
        return overdue
