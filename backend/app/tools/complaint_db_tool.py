from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models import Complaint, Department


class ComplaintDatabaseTool:
    """Custom tool for reading and querying complaint records safely from PostgreSQL/SQLite."""

    name = "ComplaintDatabaseTool"
    description = "Queries complaints, generates unique grievance IDs, and summarizes complaint history."

    @staticmethod
    def generate_complaint_code(db: Session) -> str:
        year = datetime.now(timezone.utc).year
        last = db.query(Complaint).order_by(Complaint.id.desc()).first()
        next_num = (last.id + 1001) if last else 1001
        code = f"GRV-{year}-{next_num}"
        # Guarantee uniqueness
        while db.query(Complaint).filter(Complaint.complaint_code == code).first() is not None:
            next_num += 1
            code = f"GRV-{year}-{next_num}"
        return code

    @staticmethod
    def get_open_complaints(
        db: Session,
        category: Optional[str] = None,
        limit: int = 100,
    ) -> List[Dict[str, Any]]:
        query = db.query(Complaint).filter(
            Complaint.status.notin_(["rejected", "duplicate"])
        )
        if category and category != "other":
            query = query.filter(Complaint.category == category)
        rows = query.order_by(Complaint.created_at.desc()).limit(limit).all()
        return [
            {
                "id": c.id,
                "complaint_code": c.complaint_code,
                "title": c.title,
                "description": c.redacted_description,
                "category": c.category,
                "location_text": c.location_text,
                "ward": c.ward or "",
                "landmark": c.landmark or "",
                "status": c.status,
                "priority": c.priority,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in rows
        ]

    @staticmethod
    def get_summary_counts(db: Session) -> Dict[str, Any]:
        total = db.query(Complaint).count()
        resolved = db.query(Complaint).filter(Complaint.status == "resolved").count()
        escalated = db.query(Complaint).filter(Complaint.status == "escalated").count()
        pending = db.query(Complaint).filter(
            Complaint.status.in_(["submitted", "under_review", "assigned", "in_progress", "pending_info"])
        ).count()
        departments = db.query(Department).filter(Department.is_active == True).count()
        return {
            "total": total,
            "resolved": resolved,
            "escalated": escalated,
            "pending": pending,
            "active_departments": departments,
        }
