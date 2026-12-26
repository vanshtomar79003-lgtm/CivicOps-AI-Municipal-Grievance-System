from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from app.models import Department, Officer


CATEGORY_TO_DEPT_CODE = {
    "potholes": "ROADS",
    "garbage": "SANITATION",
    "streetlights": "LIGHTING",
    "drainage": "DRAINAGE",
    "water_supply": "WATER",
    "illegal_dumping": "ENFORCEMENT",
    "other": "ENFORCEMENT",
}


class DepartmentDirectoryTool:
    """Custom tool for looking up municipal departments and selecting the best available officer."""

    name = "DepartmentDirectoryTool"
    description = "Matches complaint categories to active municipal departments and least-loaded ward officers."

    @classmethod
    def route_department(cls, db: Session, category: str) -> Optional[Dict[str, Any]]:
        depts = db.query(Department).filter(Department.is_active == True).all()
        if not depts:
            return None

        target_dept = None
        for d in depts:
            if category in (d.categories_handled or []):
                target_dept = d
                break

        if not target_dept:
            preferred_code = CATEGORY_TO_DEPT_CODE.get(category, "ENFORCEMENT")
            target_dept = next((d for d in depts if d.code == preferred_code), depts[0])

        # Find least-loaded available officer
        officers: List[Officer] = (
            db.query(Officer)
            .filter(Officer.department_id == target_dept.id, Officer.is_available == True)
            .order_by(Officer.active_load.asc())
            .all()
        )
        best_officer = officers[0] if officers else None

        return {
            "department_id": target_dept.id,
            "department_code": target_dept.code,
            "department_name": target_dept.name,
            "default_sla_hours": target_dept.default_sla_hours,
            "description": target_dept.description,
            "suggested_officer_id": best_officer.id if best_officer else None,
            "suggested_officer_name": best_officer.user.full_name if (best_officer and best_officer.user) else None,
        }
