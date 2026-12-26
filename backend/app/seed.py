from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session
from app.models import (
    AIAgentLog,
    Assignment,
    Complaint,
    ComplaintStatusHistory,
    Department,
    DuplicateComplaint,
    Feedback,
    KnowledgeDocument,
    Notification,
    Officer,
    User,
)
from app.security import hash_password


def seed_database(db: Session) -> None:
    """Idempotent seed for demo municipal departments, officers, citizen, RAG knowledge docs & sample complaints."""
    if db.query(Department).count() > 0:
        return

    now = datetime.now(timezone.utc)

    # 1. Departments
    departments_data = [
        {
            "name": "Roads & Infrastructure",
            "code": "ROADS",
            "description": "Responsible for road resurfacing, pothole repair, footpaths, speed breakers, and manhole cover repairs.",
            "categories_handled": ["potholes"],
            "default_sla_hours": 48,
            "contact_email": "roads.demo@civicops.example",
            "contact_phone": "1800-000-101 (Demo)",
        },
        {
            "name": "Sanitation & Solid Waste",
            "code": "SANITATION",
            "description": "Handles daily garbage collection, overflowing bins, street sweeping, dead animal removal, and waste segregation.",
            "categories_handled": ["garbage"],
            "default_sla_hours": 24,
            "contact_email": "sanitation.demo@civicops.example",
            "contact_phone": "1800-000-102 (Demo)",
        },
        {
            "name": "Street Lighting & Electrical",
            "code": "LIGHTING",
            "description": "Maintains LED streetlights, dark zone poles, timer faults, and exposed electrical wiring hazards.",
            "categories_handled": ["streetlights"],
            "default_sla_hours": 36,
            "contact_email": "lighting.demo@civicops.example",
            "contact_phone": "1800-000-103 (Demo)",
        },
        {
            "name": "Stormwater & Drainage",
            "code": "DRAINAGE",
            "description": "Manages blocked storm drains, sewer overflows, waterlogging, open drain slabs, and monsoon desilting.",
            "categories_handled": ["drainage"],
            "default_sla_hours": 24,
            "contact_email": "drainage.demo@civicops.example",
            "contact_phone": "1800-000-104 (Demo)",
        },
        {
            "name": "Water Supply & Sewerage",
            "code": "WATER",
            "description": "Oversees municipal drinking water pipelines, pipe bursts, low pressure, contaminated water, and valve repairs.",
            "categories_handled": ["water_supply"],
            "default_sla_hours": 18,
            "contact_email": "water.demo@civicops.example",
            "contact_phone": "1800-000-105 (Demo)",
        },
        {
            "name": "Enforcement & Anti-Dumping",
            "code": "ENFORCEMENT",
            "description": "Monitors illegal construction debris dumping, unauthorized waste sites, open burning, and public nuisance violations.",
            "categories_handled": ["illegal_dumping", "other"],
            "default_sla_hours": 72,
            "contact_email": "enforcement.demo@civicops.example",
            "contact_phone": "1800-000-106 (Demo)",
        },
    ]

    depts = {}
    for d in departments_data:
        dept = Department(**d)
        db.add(dept)
        db.flush()
        depts[d["code"]] = dept

    # 2. Users (Demo credentials clearly labeled in README and Login page)
    admin = User(
        full_name="Meera Deshmukh (Demo Admin)",
        email="admin@civicops.demo",
        phone="9000000001",
        password_hash=hash_password("Admin@123"),
        role="admin",
        ward="Central Ward 1",
        preferred_language="en",
    )
    citizen1 = User(
        full_name="Aarav Sharma (Demo Citizen)",
        email="citizen@civicops.demo",
        phone="9000000010",
        password_hash=hash_password("Citizen@123"),
        role="citizen",
        ward="Ward 12 - Indiranagar",
        preferred_language="en",
    )
    citizen2 = User(
        full_name="Priya Verma (Demo Citizen)",
        email="priya@civicops.demo",
        phone="9000000011",
        password_hash=hash_password("Citizen@123"),
        role="citizen",
        ward="Ward 8 - Shivaji Nagar",
        preferred_language="hi",
    )
    db.add_all([admin, citizen1, citizen2])
    db.flush()

    officer_specs = [
        ("Rajesh Kulkarni", "officer.roads@civicops.demo", "ROADS", "OFF-RD-01", "Junior Road Engineer", "Ward 12 - Indiranagar"),
        ("Sunita Nair", "officer.sanitation@civicops.demo", "SANITATION", "OFF-SN-02", "Sanitation Inspector", "Ward 8 - Shivaji Nagar"),
        ("Vikram Patel", "officer.lighting@civicops.demo", "LIGHTING", "OFF-LT-03", "Electrical Supervisor", "Ward 4 - Civil Lines"),
        ("Anjali Joshi", "officer.drainage@civicops.demo", "DRAINAGE", "OFF-DR-04", "Drainage Field Officer", "Ward 12 - Indiranagar"),
        ("Farhan Khan", "officer.water@civicops.demo", "WATER", "OFF-WT-05", "Water Supply Engineer", "Ward 6 - Model Town"),
        ("Kavita Rao", "officer.enforcement@civicops.demo", "ENFORCEMENT", "OFF-EN-06", "Enforcement Officer", "Ward 15 - Market Zone"),
    ]

    officers = {}
    for name, email, dept_code, badge, designation, ward in officer_specs:
        u = User(
            full_name=f"{name} (Demo)",
            email=email,
            phone="9000000100",
            password_hash=hash_password("Officer@123"),
            role="officer",
            ward=ward,
            preferred_language="en",
        )
        db.add(u)
        db.flush()
        off = Officer(
            user_id=u.id,
            department_id=depts[dept_code].id,
            badge_number=badge,
            designation=designation,
            assigned_ward=ward,
            is_available=True,
            active_load=1,
        )
        db.add(off)
        db.flush()
        officers[dept_code] = off

    # 3. Knowledge Documents for RAG (municipal rules, department info, SLA policies, guidelines)
    knowledge_docs = [
        {
            "title": "Municipal Pothole & Road Safety SOP (Demo Policy)",
            "doc_type": "municipal_rule",
            "department_code": "ROADS",
            "content": (
                "Standard potholes on residential roads are handled by Roads & Infrastructure (ROADS) with a 48-hour SLA. "
                "Deep potholes, open manholes, road collapses, or craters near schools, hospitals, or major intersections "
                "are elevated to HIGH or CRITICAL priority (6–12 hour SLA) and require immediate barricade and human supervisor approval. "
                "Citizens should provide road name, nearest landmark, and ward for faster dispatch."
            ),
            "tags": ["potholes", "road", "manhole", "crater", "gadda", "sadak", "roads"],
            "version": "2.1",
            "last_verified_date": "2026-10-01",
        },
        {
            "title": "Solid Waste & Garbage Collection Guidelines (Demo Policy)",
            "doc_type": "department_info",
            "department_code": "SANITATION",
            "content": (
                "Sanitation & Solid Waste (SANITATION) handles uncollected household garbage, overflowing public dustbins, "
                "un-swept roads, and rotting organic waste. Normal SLA is 24 hours. Garbage obstructing drains, causing severe "
                "health hazards near hospitals/schools, or involving bio-medical waste is treated as HIGH priority (12-hour SLA). "
                "Hindi keywords: kachra, kooda, gandagi, dustbin, safai."
            ),
            "tags": ["garbage", "waste", "dustbin", "kachra", "kooda", "sanitation", "sweeping"],
            "version": "1.8",
            "last_verified_date": "2026-10-15",
        },
        {
            "title": "Street Lighting & Electrical Hazard Protocol (Demo Policy)",
            "doc_type": "sla_policy",
            "department_code": "LIGHTING",
            "content": (
                "Non-functional LED streetlights, flickering poles, and dark streets fall under Street Lighting & Electrical (LIGHTING) "
                "with a 36-hour SLA. Exposed live electrical wires, sparking poles, fallen electric poles, or electrocution risks "
                "are ALWAYS CRITICAL priority (4-hour emergency SLA) and trigger human escalation approval immediately. "
                "Hindi keywords: streetlight, bijli, andhera, khamba, light band."
            ),
            "tags": ["streetlights", "light", "pole", "wire", "sparking", "dark", "bijli", "andhera"],
            "version": "2.0",
            "last_verified_date": "2026-09-20",
        },
        {
            "title": "Stormwater, Sewer & Drainage SLA Rules (Demo Policy)",
            "doc_type": "sla_policy",
            "department_code": "DRAINAGE",
            "content": (
                "Blocked drains, waterlogging after rain, overflowing sewers, foul smell, and broken drain slabs are managed by "
                "Stormwater & Drainage (DRAINAGE). Standard SLA is 24 hours. Sewage entering homes, main road flooding, or open "
                "drain hazards near children/schools are HIGH or CRITICAL priority (6–12 hour SLA). "
                "Hindi keywords: nali, gutter, naala, pani bhar gaya, waterlogging."
            ),
            "tags": ["drainage", "sewer", "gutter", "waterlogging", "nali", "flooding", "drain"],
            "version": "1.9",
            "last_verified_date": "2026-11-01",
        },
        {
            "title": "Water Supply Pipeline & Contamination Guide (Demo Policy)",
            "doc_type": "municipal_rule",
            "department_code": "WATER",
            "content": (
                "Water Supply & Sewerage (WATER) manages drinking water shortages, low pressure, leaking mains, pipe bursts, "
                "and muddy or contaminated water supply. Standard SLA is 18 hours. Major pipe bursts flooding roads or contaminated "
                "drinking water affecting an entire ward are CRITICAL priority (6-hour SLA) and require officer verification. "
                "Hindi keywords: paani, water, pipeline, leak, ganda paani, supply."
            ),
            "tags": ["water_supply", "water", "pipe", "burst", "leak", "contaminated", "paani"],
            "version": "2.3",
            "last_verified_date": "2026-11-10",
        },
        {
            "title": "Illegal Dumping & Anti-Encroachment Rules (Demo Policy)",
            "doc_type": "guideline",
            "department_code": "ENFORCEMENT",
            "content": (
                "Enforcement & Anti-Dumping (ENFORCEMENT) addresses unauthorized construction debris, commercial waste dumping on "
                "empty plots or footpaths, and illegal waste burning. Default SLA is 72 hours. Active toxic waste dumping or fire/smoke "
                "hazards escalate to HIGH priority (12-hour SLA). Note: repeat complaints for the same site are linked as duplicates "
                "for consolidated enforcement action."
            ),
            "tags": ["illegal_dumping", "dumping", "debris", "malba", "construction", "burning", "enforcement"],
            "version": "1.4",
            "last_verified_date": "2026-08-30",
        },
        {
            "title": "Duplicate Handling, Privacy & Resolution Governance (Demo Policy)",
            "doc_type": "guideline",
            "department_code": None,
            "content": (
                "1) Privacy: Citizens must NEVER be asked for Aadhaar, PAN, bank account, password, or OTP details. Any such values "
                "detected in free text must be redacted automatically. "
                "2) Duplicates: If a complaint matches an open complaint within the same category and locality (>=0.55 similarity), "
                "flag it as a potential duplicate for admin human review. "
                "3) Resolution Gate: No complaint may be marked 'resolved' by AI automatically; authorized officer/admin confirmation "
                "is mandatory. "
                "4) Clarification Rule: Never invent missing location or issue details—ask the citizen politely in English or Hindi."
            ),
            "tags": ["privacy", "duplicate", "resolution", "clarification", "sla", "escalation", "pii"],
            "version": "3.0",
            "last_verified_date": "2026-12-01",
        },
    ]
    for doc in knowledge_docs:
        db.add(KnowledgeDocument(**doc))

    # 4. Realistic Sample Complaints (clearly marked is_demo_data=True)
    demo_complaints = [
        {
            "code": "GRV-2026-1001",
            "citizen": citizen1,
            "title": "Large pothole near Indiranagar 100ft Road signal",
            "description": "A deep pothole about 2 feet wide near the Indiranagar 100ft Road traffic signal is causing two-wheelers to skid daily.",
            "category": "potholes",
            "location": "100ft Road near Metro Signal, Indiranagar",
            "ward": "Ward 12 - Indiranagar",
            "landmark": "Metro Pillar 42",
            "dept": "ROADS",
            "priority": "high",
            "sla_hours": 18,
            "status": "assigned",
            "hours_ago": 8,
            "lang": "en",
            "approval_req": False,
            "approval_status": "not_required",
            "explanation": "Demo seeded record: classified as potholes and routed to Roads & Infrastructure due to road hazard keyword 'pothole' near traffic signal.",
        },
        {
            "code": "GRV-2026-1002",
            "citizen": citizen2,
            "title": "Overflowing garbage bin outside Shivaji Nagar market",
            "description": "Shivaji Nagar sabzi mandi ke bahar kachra bin 3 din se overflow ho raha hai aur bahut badbu aa rahi hai.",
            "category": "garbage",
            "location": "Main Gate, Shivaji Nagar Vegetable Market",
            "ward": "Ward 8 - Shivaji Nagar",
            "landmark": "Market Gate 2",
            "dept": "SANITATION",
            "priority": "medium",
            "sla_hours": 24,
            "status": "in_progress",
            "hours_ago": 30,  # Overdue for SLA demo!
            "lang": "hi",
            "approval_req": False,
            "approval_status": "not_required",
            "explanation": "Demo seeded record (overdue SLA): Hindi/Hinglish garbage complaint routed to Sanitation & Solid Waste.",
        },
        {
            "code": "GRV-2026-1003",
            "citizen": citizen1,
            "title": "Streetlights not working on Civil Lines Park Lane",
            "description": "Four consecutive LED streetlights have been off for a week along Civil Lines Park Lane, making it unsafe at night.",
            "category": "streetlights",
            "location": "Park Lane, Civil Lines",
            "ward": "Ward 4 - Civil Lines",
            "landmark": "Opposite Central Library",
            "dept": "LIGHTING",
            "priority": "medium",
            "sla_hours": 36,
            "status": "resolved",
            "hours_ago": 72,
            "lang": "en",
            "approval_req": False,
            "approval_status": "not_required",
            "explanation": "Demo seeded resolved record: routed to Street Lighting & Electrical. Replaced faulty timer relay and verified working.",
            "resolution_notes": "Faulty feeder timer replaced by Electrical Team B; all 4 poles tested ON at 7:00 PM (Demo).",
        },
        {
            "code": "GRV-2026-1004",
            "citizen": citizen2,
            "title": "Blocked stormwater drain causing waterlogging near school",
            "description": "Stormwater drain is completely clogged with plastic waste outside St. Anne School causing knee-deep waterlogging.",
            "category": "drainage",
            "location": "School Road, Indiranagar",
            "ward": "Ward 12 - Indiranagar",
            "landmark": "St. Anne Primary School Gate",
            "dept": "DRAINAGE",
            "priority": "high",
            "sla_hours": 12,
            "status": "escalated",
            "hours_ago": 20,  # Overdue & escalated!
            "lang": "en",
            "approval_req": True,
            "approval_status": "pending",
            "approval_reason": "SLA breached near a school zone; human supervisor confirmation requested for emergency desilting team.",
            "explanation": "Demo seeded escalated record: high priority drainage blockage near school zone exceeded 12h SLA.",
            "escalation_level": 1,
        },
        {
            "code": "GRV-2026-1005",
            "citizen": citizen1,
            "title": "Major drinking water pipe burst flooding Model Town road",
            "description": "Main drinking water supply pipeline burst early morning near Model Town Cross, wasting thousands of litres of water.",
            "category": "water_supply",
            "location": "Model Town Main Cross",
            "ward": "Ward 6 - Model Town",
            "landmark": "Near Community Water Tank",
            "dept": "WATER",
            "priority": "critical",
            "sla_hours": 6,
            "status": "under_review",
            "hours_ago": 3,
            "lang": "en",
            "approval_req": True,
            "approval_status": "pending",
            "approval_reason": "Critical infrastructure pipe burst requires human approval for emergency shutdown and tanker dispatch.",
            "explanation": "Demo seeded critical complaint: water main burst routed to Water Supply & Sewerage with 6-hour emergency SLA.",
        },
        {
            "code": "GRV-2026-1006",
            "citizen": citizen2,
            "title": "Illegal construction debris dumped on empty plot",
            "description": "Trucks are illegally dumping concrete debris and malba on the vacant municipal plot behind Market Zone Sector B.",
            "category": "illegal_dumping",
            "location": "Sector B Vacant Plot, Market Zone",
            "ward": "Ward 15 - Market Zone",
            "landmark": "Behind Old Bus Stand",
            "dept": "ENFORCEMENT",
            "priority": "medium",
            "sla_hours": 72,
            "status": "submitted",
            "hours_ago": 5,
            "lang": "en",
            "approval_req": False,
            "approval_status": "not_required",
            "explanation": "Demo seeded record: illegal debris dumping routed to Enforcement & Anti-Dumping.",
        },
    ]

    created_complaints = []
    for item in demo_complaints:
        created_at = now - timedelta(hours=item["hours_ago"])
        deadline = created_at + timedelta(hours=item["sla_hours"])
        dept = depts[item["dept"]]
        off = officers[item["dept"]]

        c = Complaint(
            complaint_code=item["code"],
            citizen_id=item["citizen"].id,
            title=item["title"],
            description=item["description"],
            redacted_description=item["description"],
            pii_warning=False,
            language=item["lang"],
            category=item["category"],
            ai_suggested_category=item["category"],
            ai_confidence=0.91,
            location_text=item["location"],
            ward=item["ward"],
            landmark=item["landmark"],
            department_id=dept.id,
            priority=item["priority"],
            sla_hours=item["sla_hours"],
            sla_deadline=deadline,
            status=item["status"],
            is_duplicate=False,
            human_approval_required=item["approval_req"],
            human_approval_status=item["approval_status"],
            human_approval_reason=item.get("approval_reason"),
            ai_explanation=item["explanation"],
            ai_mode="simulated",
            escalation_level=item.get("escalation_level", 0),
            is_demo_data=True,
            resolution_notes=item.get("resolution_notes"),
            resolved_by_user_id=off.user_id if item["status"] == "resolved" else None,
            resolved_at=now - timedelta(hours=10) if item["status"] == "resolved" else None,
            created_at=created_at,
            updated_at=now - timedelta(hours=max(1, item["hours_ago"] - 2)),
        )
        db.add(c)
        db.flush()
        created_complaints.append(c)

        db.add(Assignment(
            complaint_id=c.id,
            department_id=dept.id,
            officer_id=off.id,
            assigned_by_user_id=admin.id,
            notes="Initial demo assignment by LangGraph Routing Agent.",
            is_current=True,
            assigned_at=created_at + timedelta(minutes=5),
        ))
        db.add(ComplaintStatusHistory(
            complaint_id=c.id,
            old_status=None,
            new_status="submitted",
            changed_by_user_id=item["citizen"].id,
            changed_by_role="citizen",
            remarks="Complaint submitted (demo seed data).",
            created_at=created_at,
        ))
        if item["status"] != "submitted":
            db.add(ComplaintStatusHistory(
                complaint_id=c.id,
                old_status="submitted",
                new_status=item["status"],
                changed_by_user_id=off.user_id if item["status"] == "resolved" else admin.id,
                changed_by_role="officer" if item["status"] == "resolved" else "admin",
                remarks=item.get("resolution_notes") or f"Status transitioned to {item['status']} (demo seed).",
                created_at=created_at + timedelta(hours=1),
            ))
        db.add(AIAgentLog(
            complaint_id=c.id,
            agent_name="Department Routing Agent",
            step_order=3,
            input_summary=item["title"],
            output_json={"department_code": item["dept"], "category": item["category"], "priority": item["priority"]},
            explanation=item["explanation"],
            tool_calls=[{"tool": "KnowledgeRAGTool", "hits": 2}, {"tool": "DepartmentDirectoryTool", "matched": item["dept"]}],
            rag_sources=[{"title": f"{item['dept']} Demo Policy"}],
            ai_mode="simulated",
            latency_ms=42,
            status="success",
            created_at=created_at,
        ))

    # Add one demo duplicate complaint referencing GRV-2026-1001
    orig = created_complaints[0]
    dup = Complaint(
        complaint_code="GRV-2026-1007",
        citizen_id=citizen2.id,
        title="Big pothole on Indiranagar 100ft road near metro signal",
        description="There is a huge pothole right beside Metro Pillar 42 on 100ft Road Indiranagar signal causing accidents.",
        redacted_description="There is a huge pothole right beside Metro Pillar 42 on 100ft Road Indiranagar signal causing accidents.",
        pii_warning=False,
        language="en",
        category="potholes",
        ai_suggested_category="potholes",
        ai_confidence=0.89,
        location_text="100ft Road, Indiranagar",
        ward="Ward 12 - Indiranagar",
        landmark="Metro Pillar 42",
        department_id=depts["ROADS"].id,
        priority="high",
        sla_hours=18,
        sla_deadline=now + timedelta(hours=14),
        status="under_review",
        is_duplicate=True,
        duplicate_of_id=orig.id,
        human_approval_required=True,
        human_approval_status="pending",
        human_approval_reason="Potential duplicate of GRV-2026-1001 (similarity 78%). Please review and confirm or unlink.",
        ai_explanation="Flagged by Duplicate Detection Agent as very similar to open complaint GRV-2026-1001 in Ward 12.",
        ai_mode="simulated",
        is_demo_data=True,
        created_at=now - timedelta(hours=4),
        updated_at=now - timedelta(hours=4),
    )
    db.add(dup)
    db.flush()
    db.add(DuplicateComplaint(
        complaint_id=dup.id,
        original_complaint_id=orig.id,
        similarity_score=0.78,
        reason="Same category (potholes), same ward (Ward 12 - Indiranagar), and overlapping keywords (pothole, 100ft, Indiranagar, metro, signal).",
        review_status="pending",
    ))
    db.add(ComplaintStatusHistory(
        complaint_id=dup.id,
        old_status=None,
        new_status="under_review",
        changed_by_user_id=citizen2.id,
        changed_by_role="citizen",
        remarks="Submitted and flagged as potential duplicate of GRV-2026-1001 (demo seed).",
        created_at=now - timedelta(hours=4),
    ))

    # Add demo feedback on resolved complaint GRV-2026-1003
    db.add(Feedback(
        complaint_id=created_complaints[2].id,
        citizen_id=citizen1.id,
        rating=5,
        comment="Quick repair! Park Lane is bright and safe again. (Demo feedback)",
    ))

    # Add demo notifications
    db.add_all([
        Notification(
            user_id=citizen1.id,
            complaint_id=created_complaints[0].id,
            title="Complaint Assigned — GRV-2026-1001",
            message="Your pothole complaint has been routed to Roads & Infrastructure (Demo).",
            notif_type="assignment",
            is_read=False,
        ),
        Notification(
            user_id=citizen1.id,
            complaint_id=created_complaints[2].id,
            title="Complaint Resolved — GRV-2026-1003",
            message="Your streetlight complaint was marked resolved by an authorized officer. Please share feedback! (Demo)",
            notif_type="resolved",
            is_read=True,
        ),
        Notification(
            user_id=admin.id,
            complaint_id=created_complaints[3].id,
            title="Escalation Review Required — GRV-2026-1004",
            message="High-priority drainage complaint near school zone has breached SLA and awaits human approval.",
            notif_type="escalation",
            is_read=False,
        ),
    ])

    db.commit()
