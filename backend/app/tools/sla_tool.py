from datetime import datetime, timedelta, timezone
from typing import Any, Dict


BASE_SLA_HOURS = {
    "potholes": 48,
    "garbage": 24,
    "streetlights": 36,
    "drainage": 24,
    "water_supply": 18,
    "illegal_dumping": 72,
    "other": 72,
}

CRITICAL_KEYWORDS = [
    "live wire", "electrocution", "sparking", "open manhole", "fallen pole", "gas leak",
    "pipe burst", "main burst", "flooding house", "collapsed", "fire", "hospital blocked",
    "ambulance", "contaminated water", "ganda paani", "tar khula", "khula manhole",
    "sewage inside", "child fell", "major accident",
]

HIGH_KEYWORDS = [
    "school", "hospital", "highway", "main road", "accident", "skid", "injury", "injured",
    "urgent", "emergency", "dangerous", "severe", "knee deep", "waterlogging", "overflowing",
    "no water", "3 days", "4 days", "week", "toxic", "burning", "khatarnak", "dughatna",
]

LOW_KEYWORDS = [
    "minor", "small", "cosmetic", "faded", "slight", "chhota", "halka",
]


class SLACalculatorTool:
    """Custom tool that assigns grievance priority and calculates SLA deadlines."""

    name = "SLACalculatorTool"
    description = "Calculates municipal priority level, SLA duration in hours, and target resolution deadline."

    @classmethod
    def calculate(cls, category: str, text: str, base_dept_sla: int | None = None) -> Dict[str, Any]:
        lower = (text or "").lower()
        base_hours = base_dept_sla or BASE_SLA_HOURS.get(category, 72)

        matched_critical = [k for k in CRITICAL_KEYWORDS if k in lower]
        matched_high = [k for k in HIGH_KEYWORDS if k in lower]
        matched_low = [k for k in LOW_KEYWORDS if k in lower]

        if matched_critical:
            priority = "critical"
            sla_hours = min(6, max(4, base_hours // 6))
            reason = f"Critical safety hazard detected ({', '.join(matched_critical[:3])}). Escalated to emergency {sla_hours}h SLA."
            needs_approval = True
            approval_reason = f"Critical priority triggered by safety hazard cues ({', '.join(matched_critical[:3])}). Requires human supervisor approval."
        elif matched_high:
            priority = "high"
            sla_hours = max(12, min(24, base_hours // 2))
            reason = f"High-impact cues detected ({', '.join(matched_high[:3])}). SLA tightened from {base_hours}h to {sla_hours}h."
            needs_approval = False
            approval_reason = ""
        elif matched_low:
            priority = "low"
            sla_hours = min(120, int(base_hours * 1.5))
            reason = f"Low-severity indicators detected ({', '.join(matched_low[:2])}). Standard extended SLA of {sla_hours}h applied."
            needs_approval = False
            approval_reason = ""
        else:
            priority = "medium"
            sla_hours = base_hours
            reason = f"Standard {category.replace('_', ' ')} grievance. Default policy SLA of {sla_hours}h applied."
            needs_approval = False
            approval_reason = ""

        deadline = datetime.now(timezone.utc) + timedelta(hours=sla_hours)
        return {
            "priority": priority,
            "sla_hours": sla_hours,
            "sla_deadline": deadline.isoformat(),
            "reason": reason,
            "needs_human_approval": needs_approval,
            "approval_reason": approval_reason,
            "triggers": matched_critical or matched_high or matched_low,
        }
