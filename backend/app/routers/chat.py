import uuid
from typing import Any, Dict, List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.ai.workflow import run_grievance_pipeline
from app.database import get_db
from app.models import ChatSession, User
from app.routers.complaints import persist_complaint_from_pipeline, serialize_complaint
from app.schemas import ChatMessageRequest
from app.security import get_current_user_optional

router = APIRouter(prefix="/api/chat", tags=["AI Chatbot"])


def _get_or_create_session(db: Session, session_id: str | None, user: User | None, lang: str) -> ChatSession:
    sid = session_id or f"chat-{uuid.uuid4().hex[:12]}"
    sess = db.query(ChatSession).filter(ChatSession.session_id == sid).first()
    if not sess:
        sess = ChatSession(
            session_id=sid,
            user_id=user.id if user else None,
            language=lang,
            messages=[],
            draft_state={},
        )
        db.add(sess)
        db.commit()
        db.refresh(sess)
    return sess


@router.get("/session/{session_id}")
def get_chat_session(
    session_id: str,
    db: Session = Depends(get_db),
):
    sess = db.query(ChatSession).filter(ChatSession.session_id == session_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Chat session not found.")
    return {
        "session_id": sess.session_id,
        "language": sess.language,
        "messages": sess.messages or [],
        "draft_state": sess.draft_state or {},
        "submitted_complaint_code": sess.submitted_complaint_code,
    }


@router.post("/message")
def chat_message(
    payload: ChatMessageRequest,
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    sess = _get_or_create_session(db, payload.session_id, current_user, payload.language)
    history: List[Dict[str, Any]] = list(sess.messages or [])
    draft: Dict[str, Any] = dict(sess.draft_state or {})
    user_text = payload.message.strip()
    lang = payload.language

    # Append user message
    history.append({"role": "user", "text": user_text, "language": lang})

    # If user explicitly confirmed submission of a ready draft
    confirm_words = {"yes", "confirm", "submit", "haan", "ha", "हाँ", "दर्ज", "भेज दो", "ok submit"}
    is_confirm = payload.confirm_submit or (
        draft.get("ready_to_submit") and user_text.lower().strip(" .!") in confirm_words
    )

    if is_confirm and draft.get("ready_to_submit") and draft.get("description"):
        if not current_user:
            reply = (
                "शिकायत दर्ज करने के लिए कृपया पहले लॉग इन करें या रजिस्टर करें।"
                if lang == "hi"
                else "Please log in or register first so we can securely submit this complaint and send you status updates."
            )
            history.append({"role": "assistant", "text": reply, "requires_login": True})
            sess.messages = history
            db.commit()
            return {
                "session_id": sess.session_id,
                "reply": reply,
                "requires_login": True,
                "draft": draft,
                "messages": history,
            }

        ai_state = run_grievance_pipeline(
            db,
            title=draft.get("title", ""),
            description=draft["description"],
            location_text=draft.get("location_text", ""),
            ward=draft.get("ward", ""),
            language=lang,
            requested_category=draft.get("category", "auto"),
            session_id=sess.session_id,
        )
        complaint = persist_complaint_from_pipeline(
            db,
            current_user,
            ai_state,
            title=draft.get("title"),
            raw_description=draft["description"],
            location_text=draft.get("location_text", ""),
            ward=draft.get("ward"),
            landmark=None,
            session_id=sess.session_id,
        )
        sess.submitted_complaint_code = complaint.complaint_code
        sess.draft_state = {}
        reply = (
            f"आपकी शिकायत सफलतापूर्वक दर्ज हो गई है!\n"
            f"शिकायत ID: {complaint.complaint_code}\n"
            f"विभाग: {complaint.department.name if complaint.department else 'Assigned Team'}\n"
            f"प्राथमिकता: {complaint.priority.upper()} (अनुमानित SLA: {complaint.sla_hours} घंटे)\n"
            f"आप इसे Track Complaint पेज पर ट्रैक कर सकते हैं।"
            if lang == "hi"
            else (
                f"Your complaint has been registered successfully!\n"
                f"Tracking ID: {complaint.complaint_code}\n"
                f"Department: {complaint.department.name if complaint.department else 'Pending Triage'}\n"
                f"Priority: {complaint.priority.upper()} (Target SLA: {complaint.sla_hours} hours)\n"
                f"Status: {complaint.status.replace('_', ' ').title()}."
            )
        )
        history.append({
            "role": "assistant",
            "text": reply,
            "submitted_complaint_code": complaint.complaint_code,
            "agent_logs": ai_state.get("agent_logs", []),
            "ai_mode": ai_state.get("ai_mode", "simulated"),
        })
        sess.messages = history
        db.commit()
        return {
            "session_id": sess.session_id,
            "reply": reply,
            "submitted_complaint": serialize_complaint(complaint, db),
            "agent_logs": ai_state.get("agent_logs", []),
            "ai_mode": ai_state.get("ai_mode", "simulated"),
            "draft": {},
            "messages": history,
        }

    # Combine prior incomplete description with follow-up reply (conversation memory!)
    if draft.get("description") and not draft.get("ready_to_submit"):
        combined_desc = f"{draft['description']} | Additional detail: {user_text}"
        # Treat short follow-up as location if location was missing
        prev_loc = draft.get("location_text", "")
        loc_guess = prev_loc if prev_loc else user_text
    else:
        combined_desc = user_text
        loc_guess = draft.get("location_text", "")

    ai_state = run_grievance_pipeline(
        db,
        title="",
        description=combined_desc,
        location_text=loc_guess,
        ward=current_user.ward if (current_user and current_user.ward) else "",
        language=lang,
        requested_category="auto",
        session_id=sess.session_id,
    )

    if not ai_state.get("is_valid_input", True):
        reply = ai_state.get("validation_error") or (
            "कृपया अपनी समस्या का स्पष्ट विवरण लिखें।"
            if lang == "hi"
            else "I couldn't understand that as a civic complaint. Could you describe the issue (e.g., pothole, garbage, streetlight, water leak) and location?"
        )
        history.append({"role": "assistant", "text": reply, "agent_logs": ai_state.get("agent_logs", [])})
        sess.messages = history
        db.commit()
        return {
            "session_id": sess.session_id,
            "reply": reply,
            "draft": draft,
            "agent_logs": ai_state.get("agent_logs", []),
            "ai_mode": ai_state.get("ai_mode", "simulated"),
            "messages": history,
        }

    effective_lang = ai_state.get("detected_language", lang)
    pii_note = ""
    if ai_state.get("pii_warning"):
        pii_note = (
            f"\n\nगोपनीयता सूचना: आपने संवेदनशील जानकारी ({', '.join(ai_state.get('pii_types', []))}) साझा की थी, जिसे सुरक्षित रूप से हटा दिया गया है।"
            if effective_lang == "hi"
            else f"\n\nPrivacy Warning: Sensitive info ({', '.join(ai_state.get('pii_types', []))}) was detected and automatically redacted. Never share Aadhaar, PAN, OTP, or bank details."
        )

    if ai_state.get("needs_clarification"):
        questions = "\n".join([f"• {q}" for q in ai_state.get("clarification_questions", [])])
        reply = (
            (
                f"मैंने आपकी शिकायत को '{ai_state.get('category', 'other').replace('_', ' ')}' के रूप में समझा है, "
                f"लेकिन इसे भेजने से पहले कृपया नीचे दी गई जानकारी दें:\n{questions}"
                if effective_lang == "hi"
                else (
                    f"I understood your issue as **{ai_state.get('category', 'other').replace('_', ' ')}**, "
                    f"but I need a little more information before routing it:\n{questions}"
                )
            )
            + pii_note
        )
        new_draft = {
            "description": ai_state.get("redacted_description", combined_desc),
            "location_text": ai_state.get("extracted_location", ""),
            "category": ai_state.get("category", "other"),
            "ready_to_submit": False,
        }
    else:
        dup_warn = ""
        if ai_state.get("is_duplicate") and ai_state.get("best_duplicate"):
            bm = ai_state["best_duplicate"]
            dup_warn = (
                f"\n\n⚠️ संभावित डुप्लिकेट: यह शिकायत {bm['complaint_code']} से {int(bm['similarity_score'] * 100)}% मिलती है (एडमिन समीक्षा होगी)।"
                if effective_lang == "hi"
                else f"\n\n⚠️ Possible Duplicate: Matches open complaint {bm['complaint_code']} ({int(bm['similarity_score'] * 100)}% similar). Admin will review it."
            )

        if effective_lang == "hi":
            reply = (
                f"बढ़िया! मैंने आपकी शिकायत का विश्लेषण कर लिया है:\n"
                f"• श्रेणी: {ai_state.get('category', 'other').replace('_', ' ').title()}\n"
                f"• विभाग: {ai_state.get('department_name', 'Municipal Team')}\n"
                f"• स्थान: {ai_state.get('extracted_location')}\n"
                f"• प्राथमिकता: {ai_state.get('priority', 'medium').upper()} (SLA: {ai_state.get('sla_hours', 72)} घंटे)\n"
                f"• कारण: {ai_state.get('classification_explanation', '')}"
                f"{dup_warn}{pii_note}\n\n"
                f"क्या मैं इस शिकायत को दर्ज कर दूँ? ('हाँ' या 'Submit' बटन दबाएं)"
            )
        else:
            reply = (
                f"Got it! Our 6 AI agents analyzed your complaint:\n"
                f"• Category: {ai_state.get('category', 'other').replace('_', ' ').title()} ({int(float(ai_state.get('ai_confidence', 0)) * 100)}% confidence)\n"
                f"• Department: {ai_state.get('department_name', 'Municipal Team')}\n"
                f"• Location: {ai_state.get('extracted_location')}\n"
                f"• Priority: {ai_state.get('priority', 'medium').upper()} (Target SLA: {ai_state.get('sla_hours', 72)} hours)\n"
                f"• Reasoning: {ai_state.get('classification_explanation', '')}"
                f"{dup_warn}{pii_note}\n\n"
                f"Would you like me to submit this complaint now? Click **Confirm & Submit** or reply **yes**."
            )

        new_draft = {
            "title": ai_state.get("issue_summary", ""),
            "description": ai_state.get("redacted_description", combined_desc),
            "location_text": ai_state.get("extracted_location", ""),
            "ward": current_user.ward if (current_user and current_user.ward) else "",
            "category": ai_state.get("category", "other"),
            "department_name": ai_state.get("department_name", ""),
            "priority": ai_state.get("priority", "medium"),
            "sla_hours": ai_state.get("sla_hours", 72),
            "is_duplicate": bool(ai_state.get("is_duplicate")),
            "ready_to_submit": True,
        }

    history.append({
        "role": "assistant",
        "text": reply,
        "agent_logs": ai_state.get("agent_logs", []),
        "ai_mode": ai_state.get("ai_mode", "simulated"),
        "pii_warning": bool(ai_state.get("pii_warning")),
        "ready_to_submit": new_draft.get("ready_to_submit", False),
    })

    sess.language = effective_lang
    sess.messages = history
    sess.draft_state = new_draft
    db.commit()

    return {
        "session_id": sess.session_id,
        "reply": reply,
        "draft": new_draft,
        "agent_logs": ai_state.get("agent_logs", []),
        "ai_mode": ai_state.get("ai_mode", "simulated"),
        "pii_warning": bool(ai_state.get("pii_warning")),
        "messages": history,
    }
