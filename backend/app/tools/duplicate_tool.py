import re
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.tools.complaint_db_tool import ComplaintDatabaseTool


STOPWORDS = {
    "the", "and", "for", "with", "this", "that", "near", "from", "there", "have", "been",
    "very", "are", "was", "has", "hai", "hain", "mein", "aur", "par", "se", "ko", "ka", "ki", "ke",
}


def _tokenize(text: str) -> set:
    tokens = re.findall(r"[a-zA-Z0-9\u0900-\u097F]{2,}", (text or "").lower())
    return {t for t in tokens if t not in STOPWORDS}


class DuplicateDetectionTool:
    """Custom tool using TF-IDF cosine similarity + token overlap + category & location cues."""

    name = "DuplicateDetectionTool"
    description = "Detects potentially duplicate or repeated municipal complaints in the database."

    SIMILARITY_THRESHOLD = 0.50

    @classmethod
    def find_duplicates(
        cls,
        db: Session,
        title: str,
        description: str,
        category: str,
        location_text: str,
        ward: Optional[str] = None,
        exclude_complaint_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        candidates = ComplaintDatabaseTool.get_open_complaints(db, category=None, limit=150)
        if exclude_complaint_id is not None:
            candidates = [c for c in candidates if c["id"] != exclude_complaint_id]

        if not candidates:
            return {
                "is_duplicate": False,
                "best_match": None,
                "matches": [],
                "threshold": cls.SIMILARITY_THRESHOLD,
                "reason": "No existing complaints found to compare against.",
            }

        query_text = f"{title} {description} {location_text} {ward or ''}".strip()
        corpus = [
            f"{c['title']} {c['description']} {c['location_text']} {c['ward']} {c['landmark']}"
            for c in candidates
        ]

        try:
            vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
            matrix = vectorizer.fit_transform([query_text] + corpus)
            cos_scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        except Exception:
            cos_scores = [0.0] * len(candidates)

        q_tokens = _tokenize(query_text)
        loc_tokens = _tokenize(f"{location_text} {ward or ''}")

        matches: List[Dict[str, Any]] = []
        for idx, cand in enumerate(candidates):
            cand_text = corpus[idx]
            c_tokens = _tokenize(cand_text)
            c_loc_tokens = _tokenize(f"{cand['location_text']} {cand['ward']} {cand['landmark']}")

            jaccard = len(q_tokens & c_tokens) / max(1, len(q_tokens | c_tokens))
            loc_overlap = len(loc_tokens & c_loc_tokens) / max(1, len(loc_tokens)) if loc_tokens else 0.0
            cat_bonus = 0.15 if (category and cand["category"] == category and category != "other") else 0.0
            ward_bonus = 0.10 if (ward and cand["ward"] and ward.lower().strip() == cand["ward"].lower().strip()) else 0.0

            combined_score = min(
                0.99,
                (0.55 * float(cos_scores[idx])) + (0.20 * jaccard) + (0.15 * loc_overlap) + cat_bonus + ward_bonus,
            )

            if combined_score >= cls.SIMILARITY_THRESHOLD:
                shared_terms = sorted(list((q_tokens & c_tokens)))[:6]
                matches.append({
                    "complaint_id": cand["id"],
                    "complaint_code": cand["complaint_code"],
                    "title": cand["title"],
                    "category": cand["category"],
                    "location_text": cand["location_text"],
                    "ward": cand["ward"],
                    "status": cand["status"],
                    "similarity_score": round(combined_score, 3),
                    "shared_terms": shared_terms,
                })

        matches.sort(key=lambda m: m["similarity_score"], reverse=True)
        best = matches[0] if matches else None

        if best:
            reason = (
                f"Matched open complaint {best['complaint_code']} ({best['title']}) with "
                f"{int(best['similarity_score'] * 100)}% similarity. "
                f"Overlapping cues: {', '.join(best['shared_terms']) or 'same category/locality'}."
            )
        else:
            reason = "No open complaints exceeded the 50% duplicate similarity threshold."

        return {
            "is_duplicate": bool(best),
            "best_match": best,
            "matches": matches[:3],
            "threshold": cls.SIMILARITY_THRESHOLD,
            "reason": reason,
        }
