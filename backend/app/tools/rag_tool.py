from datetime import datetime
from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.models import KnowledgeDocument


class KnowledgeRAGTool:
    """RAG retrieval tool over municipal rules, department directories, SLA policies, and guidelines."""

    name = "KnowledgeRAGTool"
    description = "Retrieves relevant municipal policies, department scopes, and SLA rules with staleness checks."

    @staticmethod
    def retrieve(
        db: Session,
        query: str,
        top_k: int = 3,
        doc_type: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        q = db.query(KnowledgeDocument).filter(KnowledgeDocument.is_active == True)
        if doc_type:
            q = q.filter(KnowledgeDocument.doc_type == doc_type)
        docs = q.all()
        if not docs or not query.strip():
            return []

        corpus = [
            f"{d.title} {' '.join(d.tags or [])} {d.department_code or ''} {d.content}"
            for d in docs
        ]

        try:
            vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
            matrix = vectorizer.fit_transform([query] + corpus)
            scores = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
        except Exception:
            scores = [0.0] * len(docs)

        ranked = sorted(zip(docs, scores), key=lambda pair: float(pair[1]), reverse=True)
        results: List[Dict[str, Any]] = []
        now = datetime.utcnow()

        for doc, score in ranked[:top_k]:
            is_outdated = False
            if doc.last_verified_date:
                try:
                    verified_dt = datetime.strptime(doc.last_verified_date, "%Y-%m-%d")
                    if (now - verified_dt).days > 180:
                        is_outdated = True
                except ValueError:
                    is_outdated = True
            else:
                is_outdated = True

            if float(score) > 0.02 or len(results) < 1:
                results.append({
                    "id": doc.id,
                    "title": doc.title,
                    "doc_type": doc.doc_type,
                    "department_code": doc.department_code,
                    "version": doc.version,
                    "last_verified_date": doc.last_verified_date,
                    "is_outdated": is_outdated,
                    "score": round(float(score), 3),
                    "excerpt": doc.content[:420],
                })

        return results
