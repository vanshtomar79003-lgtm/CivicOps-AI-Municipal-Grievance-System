"""LangGraph 6-Agent Municipal Grievance Orchestration Workflow with MemorySaver & RAG."""
import re
import time
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from langgraph.graph import END, StateGraph
from langgraph.checkpoint.memory import MemorySaver

from app.ai.llm_client import call_gemini_json
from app.ai.state import GrievanceState
from app.security import detect_and_redact_pii
from app.tools.department_tool import DepartmentDirectoryTool
from app.tools.duplicate_tool import DuplicateDetectionTool
from app.tools.escalation_tool import EscalationCheckTool
from app.tools.rag_tool import KnowledgeRAGTool
from app.tools.sla_tool import SLACalculatorTool


# Bilingual keyword map for transparent classification fallback (English + Hindi + Hinglish)
CATEGORY_KEYWORDS: Dict[str, List[str]] = {
    "potholes": [
        "pothole", "potholes", "pit", "crater", "broken road", "damaged road", "manhole",
        "footpath", "asphalt", "gadda", "gaddha", "sadak", "road broken", "गड्ढा", "सड़क",
    ],
    "garbage": [
        "garbage", "trash", "waste", "dustbin", "bin", "litter", "sweeping", "smell", "stink",
        "rotting", "kachra", "kooda", "gandagi", "safai", "कचरा", "कूड़ा", "गंदगी",
    ],
    "streetlights": [
        "streetlight", "street light", "lamp", "light pole", "dark", "bulb", "flicker",
        "electric pole", "live wire", "sparking", "bijli", "andhera", "khamba", "light",
        "स्ट्रीट लाइट", "बिजली", "अंधेरा", "खंभा",
    ],
    "drainage": [
        "drain", "drainage", "sewer", "gutter", "waterlogging", "clogged", "blocked drain",
        "overflow", "stagnant", "flooding", "nali", "naala", "sewage", "नाली", "गटर", "जलभराव",
    ],
    "water_supply": [
        "water supply", "drinking water", "pipeline", "pipe burst", "water leak", "low pressure",
        "no water", "dirty water", "contaminated water", "muddy water", "tap water", "paani",
        "pani", "ganda paani", "पानी", "पाइप", "पेयजल",
    ],
    "illegal_dumping": [
        "illegal dump", "dumping", "construction debris", "debris", "rubble", "malba",
        "encroach", "waste burning", "open burning", "vacant plot", "ट्रक", "मलबा", "अवैध",
    ],
}

# Location hint words for detecting location inside free-text descriptions (EN & HI)
LOCATION_HINTS = [
    "road", "street", "lane", "ward", "sector", "colony", "nagar", "chowk", "cross",
    "signal", "park", "market", "school", "hospital", "near", "opposite", "gate", "plot",
    "marg", "bazaar", "station", "metro", "रोड", "वार्ड", "नगर", "चौक", "बाजार", "पास", "सामने",
]

# Detect gibberish / invalid non-civic input
VALID_WORD_RE = re.compile(r"[a-zA-Z\u0900-\u097F]{2,}")


def _detect_language(text: str, preferred: str = "en") -> str:
    if re.search(r"[\u0900-\u097F]", text or ""):
        return "hi"
    hinglish_markers = ["hai", "hain", "nahi", "bahut", "paani", "kachra", "gadda", "sadak", "nali", "mere", "hamare", "karo"]
    lower = (text or "").lower()
    if sum(1 for m in hinglish_markers if re.search(rf"\b{m}\b", lower)) >= 2:
        return "hi"
    return preferred if preferred in ("en", "hi") else "en"


def _is_gibberish(text: str) -> bool:
    cleaned = (text or "").strip()
    if len(cleaned) < 5:
        return True
    words = VALID_WORD_RE.findall(cleaned)
    if len(words) < 2:
        return True
    # Reject repeated single char / keyboard smash like "asdfasdfasdf" or "aaaaaa"
    unique_chars = set(re.sub(r"\s+", "", cleaned.lower()))
    if len(unique_chars) <= 3:
        return True
    return False


def _rule_classify(text: str) -> tuple[str, float, List[str]]:
    lower = (text or "").lower()
    scores: Dict[str, List[str]] = {}
    for cat, kws in CATEGORY_KEYWORDS.items():
        hits = [kw for kw in kws if kw in lower]
        if hits:
            scores[cat] = hits

    if not scores:
        return "other", 0.35, []

    best_cat, best_hits = max(scores.items(), key=lambda kv: len(kv[1]))
    confidence = min(0.95, 0.58 + 0.12 * len(best_hits))
    return best_cat, round(confidence, 2), best_hits


def _extract_location_hint(text: str, explicit_loc: str, ward: str) -> str:
    if explicit_loc and len(explicit_loc.strip()) >= 3:
        return explicit_loc.strip()
    # Try regex phrases like "near ...", "at ...", "on ..."
    m = re.search(r"(?i)\b(?:near|at|on|opposite|in|ke paas|ke samne)\s+([A-Za-z0-9\s,\-]{4,55})", text or "")
    if m:
        candidate = m.group(1).strip(" .,;:")
        if len(candidate) >= 4:
            return candidate
    if ward and len(ward.strip()) >= 2:
        return ward.strip()
    return ""


def _log_entry(
    agent_name: str,
    step_order: int,
    input_summary: str,
    output_json: Dict[str, Any],
    explanation: str,
    tool_calls: List[Dict[str, Any]],
    rag_sources: List[Dict[str, Any]],
    ai_mode: str,
    started_at: float,
    status: str = "success",
) -> Dict[str, Any]:
    return {
        "agent_name": agent_name,
        "step_order": step_order,
        "input_summary": (input_summary or "")[:300],
        "output_json": output_json,
        "explanation": explanation,
        "tool_calls": tool_calls,
        "rag_sources": rag_sources,
        "ai_mode": ai_mode,
        "latency_ms": max(1, int((time.perf_counter() - started_at) * 1000)),
        "status": status,
    }


def _build_workflow(db: Session):
    """Build the 6-agent LangGraph StateGraph bound to the active DB session."""

    def agent_1_understand(state: GrievanceState) -> GrievanceState:
        t0 = time.perf_counter()
        raw_desc = (state.get("description") or "").strip()
        raw_title = (state.get("title") or "").strip()
        combined_raw = f"{raw_title} {raw_desc}".strip()

        pii = detect_and_redact_pii(combined_raw)
        desc_pii = detect_and_redact_pii(raw_desc)
        redacted_desc = str(desc_pii["redacted_text"])

        lang = _detect_language(combined_raw, state.get("language", "en"))
        logs = list(state.get("agent_logs") or [])

        # Validate input (Scenario 4: invalid input)
        if _is_gibberish(redacted_desc):
            err_msg = (
                "कृपया अपनी शिकायत का स्पष्ट विवरण लिखें (कम से कम 2 अर्थपूर्ण शब्द)।"
                if lang == "hi"
                else "Please provide a clear, meaningful civic issue description (at least a few words describing the problem)."
            )
            logs.append(_log_entry(
                "Complaint Understanding Agent", 1, raw_desc,
                {"valid": False, "pii_detected": pii["detected_types"]},
                err_msg, [{"tool": "PIIGuard", "flagged": pii["has_pii"]}],
                [], "rule_guard", t0, status="validation_error",
            ))
            return {
                "is_valid_input": False,
                "validation_error": err_msg,
                "redacted_description": redacted_desc,
                "pii_warning": bool(pii["has_pii"]),
                "pii_types": list(pii["detected_types"]),
                "detected_language": lang,
                "agent_logs": logs,
                "ai_mode": "simulated",
            }

        extracted_loc = _extract_location_hint(
            redacted_desc,
            state.get("location_text", ""),
            state.get("ward", ""),
        )

        # Call Gemini for natural-language understanding when available
        llm_res = call_gemini_json(
            system_prompt=(
                "You are the Complaint Understanding Agent for a municipal civic grievance system. "
                "Analyze the citizen's complaint (English or Hindi/Hinglish) and return JSON with keys: "
                "summary (short 1-sentence English summary), language ('en' or 'hi'), "
                "location_found (string or empty), missing_info (list of strings: e.g. 'location', 'issue_details'), "
                "severity_cues (list of strings)."
            ),
            user_prompt=(
                f"Title: {raw_title}\nDescription: {redacted_desc}\n"
                f"Provided Location: {state.get('location_text', '')}\nWard: {state.get('ward', '')}"
            ),
        )

        ai_mode = llm_res["ai_mode"]
        ai_notice = llm_res["error"] or ""
        missing_questions: List[str] = []

        if llm_res["ok"] and isinstance(llm_res["data"], dict):
            data = llm_res["data"]
            issue_summary = str(data.get("summary") or raw_title or redacted_desc[:90])
            lang = str(data.get("language") or lang)
            extracted_loc = str(data.get("location_found") or extracted_loc).strip()
            severity_cues = [str(x) for x in (data.get("severity_cues") or [])][:5]
        else:
            issue_summary = raw_title if len(raw_title) >= 5 else redacted_desc[:100].rstrip(".")
            lower = redacted_desc.lower()
            severity_cues = [
                kw for kw in ["burst", "live wire", "open manhole", "accident", "school", "hospital", "overflow", "flooding", "contaminated"]
                if kw in lower
            ]

        # Check for missing critical information (Scenario 3: never invent missing location/details!)
        has_enough_detail = len(VALID_WORD_RE.findall(redacted_desc)) >= 4
        if not extracted_loc:
            missing_questions.append(
                "कृपया सटीक स्थान, सड़क का नाम, नज़दीकी लैंडमार्क या वार्ड नंबर बताएं।"
                if lang == "hi"
                else "Please share the exact street/location, nearest landmark, or ward number so we can route this accurately."
            )
        if not has_enough_detail:
            missing_questions.append(
                "कृपया समस्या का थोड़ा और विवरण दें (जैसे यह कब से है और कितनी गंभीर है)।"
                if lang == "hi"
                else "Could you share a bit more detail about the issue (e.g., severity, size, or how long it has been occurring)?"
            )

        needs_clarification = len(missing_questions) > 0
        explanation = (
            f"Parsed complaint in {'Hindi' if lang == 'hi' else 'English'}. "
            + (f"Detected & redacted sensitive PII ({', '.join(pii['detected_types'])}). " if pii["has_pii"] else "")
            + (f"Location identified: '{extracted_loc}'. " if extracted_loc else "Location missing — requesting clarification. ")
            + (f"Severity cues: {', '.join(severity_cues)}." if severity_cues else "No extreme hazard keywords detected yet.")
        )

        logs.append(_log_entry(
            "Complaint Understanding Agent", 1, redacted_desc,
            {
                "summary": issue_summary,
                "language": lang,
                "extracted_location": extracted_loc,
                "needs_clarification": needs_clarification,
                "pii_redacted": list(pii["detected_types"]),
            },
            explanation,
            [{"tool": "PIIGuard", "flagged": pii["has_pii"]}],
            [],
            ai_mode,
            t0,
        ))

        return {
            "is_valid_input": True,
            "redacted_description": redacted_desc,
            "pii_warning": bool(pii["has_pii"]),
            "pii_types": list(pii["detected_types"]),
            "detected_language": lang,
            "issue_summary": issue_summary,
            "extracted_location": extracted_loc,
            "severity_cues": severity_cues,
            "needs_clarification": needs_clarification,
            "clarification_questions": missing_questions,
            "ai_mode": ai_mode,
            "ai_notice": ai_notice,
            "agent_logs": logs,
        }

    def agent_2_classify(state: GrievanceState) -> GrievanceState:
        t0 = time.perf_counter()
        logs = list(state.get("agent_logs") or [])
        text = f"{state.get('issue_summary', '')} {state.get('redacted_description', '')}".strip()

        # Retrieve RAG guidelines for classification
        rag_docs = KnowledgeRAGTool.retrieve(db, text, top_k=2)
        rag_context = "\n".join([f"- {d['title']} (v{d['version']}): {d['excerpt']}" for d in rag_docs])

        requested_cat = (state.get("requested_category") or "auto").strip().lower()
        rule_cat, rule_conf, matched_kws = _rule_classify(text)

        ai_mode = state.get("ai_mode", "simulated")
        llm_res = call_gemini_json(
            system_prompt=(
                "You are the Complaint Classification Agent for a municipal civic system. "
                "Classify the complaint into EXACTLY ONE category from: "
                "potholes, garbage, streetlights, drainage, water_supply, illegal_dumping, other. "
                "Return JSON: {category, confidence (0.0-1.0), reason}."
            ),
            user_prompt=f"Complaint: {text}\n\nRelevant Municipal Guidelines (RAG):\n{rag_context}",
        )

        valid_cats = {"potholes", "garbage", "streetlights", "drainage", "water_supply", "illegal_dumping", "other"}
        if llm_res["ok"] and isinstance(llm_res["data"], dict) and llm_res["data"].get("category") in valid_cats:
            ai_cat = llm_res["data"]["category"]
            ai_conf = float(llm_res["data"].get("confidence", 0.85))
            reason = str(llm_res["data"].get("reason") or f"Classified by Gemini as {ai_cat} using RAG guidelines.")
            ai_mode = "gemini"
        else:
            ai_cat = rule_cat
            ai_conf = rule_conf
            mode_label = "fallback rules (AI unavailable)" if llm_res["ai_mode"] == "simulated_fallback" else "simulated rules"
            reason = (
                f"Classified as '{ai_cat.replace('_', ' ')}' ({int(ai_conf * 100)}% confidence) via {mode_label}"
                + (f" matching terms: {', '.join(matched_kws[:4])}." if matched_kws else " (no strong category keywords matched).")
            )

        final_cat = requested_cat if (requested_cat in valid_cats and requested_cat != "auto") else ai_cat
        if requested_cat != "auto" and requested_cat != ai_cat and requested_cat in valid_cats:
            reason += f" Citizen selected '{requested_cat}'; AI suggestion '{ai_cat}' retained for officer review."

        outdated_sources = [d["title"] for d in rag_docs if d.get("is_outdated")]
        if outdated_sources:
            reason += f" Note: Referenced policy may need review (older verification date): {', '.join(outdated_sources)}."

        logs.append(_log_entry(
            "Complaint Classification Agent", 2, text,
            {"category": final_cat, "ai_suggested_category": ai_cat, "confidence": ai_conf, "matched_keywords": matched_kws},
            reason,
            [{"tool": "KnowledgeRAGTool", "docs_retrieved": len(rag_docs)}],
            [{"title": d["title"], "doc_type": d["doc_type"], "score": d["score"], "is_outdated": d["is_outdated"]} for d in rag_docs],
            ai_mode,
            t0,
        ))

        return {
            "category": final_cat,
            "ai_suggested_category": ai_cat,
            "ai_confidence": ai_conf,
            "classification_explanation": reason,
            "rag_sources": list(state.get("rag_sources") or []) + rag_docs,
            "ai_mode": ai_mode,
            "agent_logs": logs,
        }

    def agent_3_route_department(state: GrievanceState) -> GrievanceState:
        t0 = time.perf_counter()
        logs = list(state.get("agent_logs") or [])
        cat = state.get("category", "other")

        dept_info = DepartmentDirectoryTool.route_department(db, cat)
        rag_docs = KnowledgeRAGTool.retrieve(db, f"{cat} department responsibility SLA", top_k=2)

        if dept_info:
            explanation = (
                f"Routed to '{dept_info['department_name']}' ({dept_info['department_code']}) "
                f"because this department handles '{cat.replace('_', ' ')}' complaints. "
                + (f"Suggested least-loaded officer: {dept_info['suggested_officer_name']}." if dept_info.get("suggested_officer_name") else "No officer currently available; queued for department head.")
            )
            output = dept_info
        else:
            explanation = "No active municipal department configured; complaint queued for admin triage."
            output = {"department_id": None, "department_code": "UNASSIGNED", "department_name": "Unassigned"}

        logs.append(_log_entry(
            "Department Routing Agent", 3, f"category={cat}",
            output,
            explanation,
            [{"tool": "DepartmentDirectoryTool", "matched": output.get("department_code")},
             {"tool": "KnowledgeRAGTool", "docs_retrieved": len(rag_docs)}],
            [{"title": d["title"], "score": d["score"]} for d in rag_docs],
            state.get("ai_mode", "simulated"),
            t0,
        ))

        return {
            "department_id": output.get("department_id"),
            "department_code": output.get("department_code", "UNASSIGNED"),
            "department_name": output.get("department_name", "Unassigned"),
            "suggested_officer_id": output.get("suggested_officer_id"),
            "suggested_officer_name": output.get("suggested_officer_name"),
            "routing_explanation": explanation,
            "agent_logs": logs,
        }

    def agent_4_detect_duplicates(state: GrievanceState) -> GrievanceState:
        t0 = time.perf_counter()
        logs = list(state.get("agent_logs") or [])

        dup_result = DuplicateDetectionTool.find_duplicates(
            db=db,
            title=state.get("title") or state.get("issue_summary", ""),
            description=state.get("redacted_description", ""),
            category=state.get("category", "other"),
            location_text=state.get("extracted_location") or state.get("location_text", ""),
            ward=state.get("ward", ""),
            exclude_complaint_id=state.get("exclude_complaint_id"),
        )

        logs.append(_log_entry(
            "Duplicate Detection Agent", 4, state.get("extracted_location", ""),
            {
                "is_duplicate": dup_result["is_duplicate"],
                "matches_found": len(dup_result["matches"]),
                "best_match": dup_result["best_match"],
            },
            dup_result["reason"],
            [{"tool": "DuplicateDetectionTool", "threshold": dup_result["threshold"], "matches": len(dup_result["matches"])}],
            [],
            state.get("ai_mode", "simulated"),
            t0,
        ))

        return {
            "is_duplicate": dup_result["is_duplicate"],
            "duplicate_matches": dup_result["matches"],
            "best_duplicate": dup_result["best_match"],
            "duplicate_reason": dup_result["reason"],
            "agent_logs": logs,
        }

    def agent_5_priority_sla(state: GrievanceState) -> GrievanceState:
        t0 = time.perf_counter()
        logs = list(state.get("agent_logs") or [])

        cat = state.get("category", "other")
        text = f"{state.get('issue_summary', '')} {state.get('redacted_description', '')}"
        sla_res = SLACalculatorTool.calculate(cat, text)
        rag_docs = KnowledgeRAGTool.retrieve(db, f"{cat} {sla_res['priority']} SLA policy deadline", top_k=1, doc_type="sla_policy")

        logs.append(_log_entry(
            "Priority and SLA Agent", 5, f"category={cat}, text_len={len(text)}",
            sla_res,
            sla_res["reason"],
            [{"tool": "SLACalculatorTool", "priority": sla_res["priority"], "sla_hours": sla_res["sla_hours"]}],
            [{"title": d["title"], "score": d["score"]} for d in rag_docs],
            state.get("ai_mode", "simulated"),
            t0,
        ))

        approval_req = bool(state.get("human_approval_required") or sla_res["needs_human_approval"])
        approval_reason = state.get("human_approval_reason") or ""
        if sla_res["approval_reason"]:
            approval_reason = (approval_reason + " " + sla_res["approval_reason"]).strip()

        return {
            "priority": sla_res["priority"],
            "sla_hours": sla_res["sla_hours"],
            "sla_deadline": sla_res["sla_deadline"],
            "sla_reason": sla_res["reason"],
            "human_approval_required": approval_req,
            "human_approval_reason": approval_reason,
            "agent_logs": logs,
        }

    def agent_6_resolution_escalation(state: GrievanceState) -> GrievanceState:
        t0 = time.perf_counter()
        logs = list(state.get("agent_logs") or [])

        overdue_items = EscalationCheckTool.find_overdue_complaints(db)
        is_dup = bool(state.get("is_duplicate"))
        needs_approval = bool(state.get("human_approval_required"))
        approval_reason = state.get("human_approval_reason") or ""
        conf = float(state.get("ai_confidence") or 0.0)

        if is_dup and state.get("best_duplicate"):
            needs_approval = True
            bm = state["best_duplicate"]
            dup_note = (
                f"Potential duplicate of {bm['complaint_code']} ({int(bm['similarity_score'] * 100)}% match). "
                "Human review requested before merging or closing."
            )
            approval_reason = (approval_reason + " " + dup_note).strip()

        if conf < 0.55:
            needs_approval = True
            approval_reason = (
                approval_reason
                + f" Low AI classification confidence ({int(conf * 100)}%); officer verification recommended."
            ).strip()

        if state.get("needs_clarification"):
            initial_status = "pending_info"
        elif is_dup or needs_approval:
            initial_status = "under_review"
        elif state.get("department_id"):
            initial_status = "assigned"
        else:
            initial_status = "submitted"

        esc_level = 1 if state.get("priority") == "critical" else 0
        esc_rec = (
            f"Priority is CRITICAL: notify supervisor immediately. Currently {len(overdue_items)} existing complaints in queue are overdue."
            if state.get("priority") == "critical"
            else f"Monitor against {state.get('sla_hours', 72)}h SLA deadline. Currently {len(overdue_items)} open complaints are overdue. Never auto-resolve without authorized officer confirmation."
        )

        lang = state.get("detected_language", "en")
        if lang == "hi":
            notif_draft = (
                f"आपकी शिकायत '{state.get('department_name', 'Municipal Team')}' को भेजी गई है "
                f"(प्राथमिकता: {state.get('priority', 'medium').upper()}, अनुमानित SLA: {state.get('sla_hours', 72)} घंटे)।"
            )
        else:
            notif_draft = (
                f"Your complaint has been routed to {state.get('department_name', 'Municipal Team')} "
                f"with {state.get('priority', 'medium').upper()} priority (target SLA: {state.get('sla_hours', 72)} hours)."
            )

        final_explanation = (
            f"{state.get('classification_explanation', '')} "
            f"{state.get('routing_explanation', '')} "
            f"{state.get('duplicate_reason', '')} "
            f"{state.get('sla_reason', '')}"
        ).strip()

        logs.append(_log_entry(
            "Resolution and Escalation Agent", 6,
            f"priority={state.get('priority')}, is_duplicate={is_dup}",
            {
                "initial_status": initial_status,
                "escalation_level": esc_level,
                "human_approval_required": needs_approval,
                "overdue_queue_count": len(overdue_items),
            },
            esc_rec,
            [{"tool": "EscalationCheckTool", "overdue_count": len(overdue_items)}],
            [],
            state.get("ai_mode", "simulated"),
            t0,
        ))

        return {
            "initial_status": initial_status,
            "escalation_level": esc_level,
            "escalation_recommendation": esc_rec,
            "citizen_notification_draft": notif_draft,
            "human_approval_required": needs_approval,
            "human_approval_status": "pending" if needs_approval else "not_required",
            "human_approval_reason": approval_reason,
            "final_explanation": final_explanation,
            "agent_logs": logs,
        }

    def route_after_understanding(state: GrievanceState) -> str:
        if not state.get("is_valid_input", True):
            return END
        return "classify"

    graph = StateGraph(GrievanceState)
    graph.add_node("understand", agent_1_understand)
    graph.add_node("classify", agent_2_classify)
    graph.add_node("route_department", agent_3_route_department)
    graph.add_node("detect_duplicates", agent_4_detect_duplicates)
    graph.add_node("priority_sla", agent_5_priority_sla)
    graph.add_node("resolution_escalation", agent_6_resolution_escalation)

    graph.set_entry_point("understand")
    graph.add_conditional_edges("understand", route_after_understanding, {END: END, "classify": "classify"})
    graph.add_edge("classify", "route_department")
    graph.add_edge("route_department", "detect_duplicates")
    graph.add_edge("detect_duplicates", "priority_sla")
    graph.add_edge("priority_sla", "resolution_escalation")
    graph.add_edge("resolution_escalation", END)

    memory = MemorySaver()
    return graph.compile(checkpointer=memory)


def run_grievance_pipeline(
    db: Session,
    *,
    title: str,
    description: str,
    location_text: str = "",
    ward: str = "",
    landmark: str = "",
    language: str = "en",
    requested_category: str = "auto",
    session_id: str = "default",
    exclude_complaint_id: Optional[int] = None,
) -> GrievanceState:
    """Execute the 6-agent LangGraph pipeline and return full structured state + trace logs."""
    app = _build_workflow(db)
    initial_state: GrievanceState = {
        "session_id": session_id,
        "title": title,
        "description": description,
        "location_text": location_text,
        "ward": ward,
        "landmark": landmark,
        "language": language,
        "requested_category": requested_category,
        "exclude_complaint_id": exclude_complaint_id,
        "agent_logs": [],
        "rag_sources": [],
    }
    config = {"configurable": {"thread_id": session_id}}
    result = app.invoke(initial_state, config=config)
    return result
