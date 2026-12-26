"""Google Gemini client wrapper with transparent, resilient simulated fallback."""
import json
import logging
import re
from typing import Any, Dict, Optional

from app.config import settings

logger = logging.getLogger(__name__)


def _extract_json(raw: str) -> Optional[Dict[str, Any]]:
    if not raw:
        return None
    raw = raw.strip()
    # Strip markdown code fences if present
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    try:
        return json.loads(raw)
    except Exception:
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            try:
                return json.loads(match.group(0))
            except Exception:
                return None
    return None


def call_gemini_json(system_prompt: str, user_prompt: str) -> Dict[str, Any]:
    """
    Call Google Gemini and parse structured JSON.
    Returns dict with keys: {"ok": bool, "data": dict|None, "ai_mode": "gemini"|"simulated", "error": str|None}
    """
    if settings.SIMULATE_AI_FAILURE:
        return {
            "ok": False,
            "data": None,
            "ai_mode": "simulated_fallback",
            "error": "Simulated AI service outage active (testing graceful degradation).",
        }

    if not settings.gemini_configured:
        return {
            "ok": False,
            "data": None,
            "ai_mode": "simulated",
            "error": "GEMINI_API_KEY not configured; using transparent rule-based simulated AI.",
        }

    try:
        from langchain_google_genai import ChatGoogleGenerativeAI
        from langchain_core.messages import HumanMessage, SystemMessage

        llm = ChatGoogleGenerativeAI(
            model=settings.GEMINI_MODEL,
            google_api_key=settings.GEMINI_API_KEY,
            temperature=0.1,
            max_retries=1,
            timeout=15,
        )
        response = llm.invoke([
            SystemMessage(content=system_prompt + "\nRespond ONLY with valid JSON. No markdown fences."),
            HumanMessage(content=user_prompt),
        ])
        content = response.content if isinstance(response.content, str) else str(response.content)
        parsed = _extract_json(content)
        if parsed is None:
            return {
                "ok": False,
                "data": None,
                "ai_mode": "simulated_fallback",
                "error": "Gemini returned non-JSON output; fell back to rule-based agent.",
            }
        return {"ok": True, "data": parsed, "ai_mode": "gemini", "error": None}
    except Exception as exc:
        logger.warning("Gemini call failed, degrading gracefully: %s", exc)
        return {
            "ok": False,
            "data": None,
            "ai_mode": "simulated_fallback",
            "error": f"AI service temporarily unavailable ({type(exc).__name__}); using fallback rules.",
        }
