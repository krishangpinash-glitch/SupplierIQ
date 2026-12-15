"""Lightweight offline RAG over procurement knowledge and supplier evidence.

Retrieval uses scikit-learn TF-IDF + cosine similarity. The module accepts
plain dictionaries so it is easy to test without Flask or a database.
"""
from __future__ import annotations

import re
from typing import Iterable


def chunk_text(text: str, max_chars: int = 1100, overlap: int = 160) -> list[str]:
    """Split long text into readable, overlapping chunks without losing context."""
    clean = re.sub(r"\s+", " ", (text or "")).strip()
    if not clean:
        return []
    max_chars = max(200, int(max_chars))
    overlap = min(max(0, int(overlap)), max_chars // 3)
    if len(clean) <= max_chars:
        return [clean]

    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = min(len(clean), start + max_chars)
        if end < len(clean):
            boundary = max(clean.rfind(". ", start, end), clean.rfind("; ", start, end))
            if boundary > start + max_chars // 2:
                end = boundary + 1
        piece = clean[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(clean):
            break
        start = max(start + 1, end - overlap)
    return chunks


def retrieve_passages(query: str, chunks: Iterable[dict], top_k: int = 5) -> list[dict]:
    """Return the most relevant chunks using local TF-IDF retrieval.

    Chunks are dictionaries containing at least ``content``. Extra metadata is
    retained in the result, which lets the UI display source citations.
    """
    rows = [dict(item) for item in chunks if (item.get("content") or "").strip()]
    query = (query or "").strip()
    if not query or not rows:
        return []

    texts = [str(row["content"]) for row in rows]
    try:
        import numpy as np
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity

        vectorizer = TfidfVectorizer(
            lowercase=True,
            strip_accents="unicode",
            ngram_range=(1, 2),
            sublinear_tf=True,
            max_features=12000,
            token_pattern=r"(?u)\b[\w][\w.-]+\b",
        )
        matrix = vectorizer.fit_transform(texts)
        query_vector = vectorizer.transform([query])
        scores = cosine_similarity(query_vector, matrix).ravel()
        ranked = sorted(enumerate(scores), key=lambda pair: pair[1], reverse=True)
        result = []
        for index, score in ranked[: max(1, int(top_k))]:
            if float(score) <= 0.005:
                continue
            item = rows[index]
            item["relevance"] = round(float(score), 4)
            result.append(item)
        return result
    except (ValueError, ImportError):
        # A safe lexical fallback keeps the assistant usable without sklearn.
        terms = {term.lower() for term in re.findall(r"[a-zA-Z0-9]{3,}", query)}
        ranked = []
        for row in rows:
            content_terms = set(re.findall(r"[a-zA-Z0-9]{3,}", str(row["content"]).lower()))
            score = len(terms & content_terms) / max(1, len(terms))
            if score:
                row["relevance"] = round(score, 4)
                ranked.append(row)
        return sorted(ranked, key=lambda row: row["relevance"], reverse=True)[:top_k]


def grounded_fallback(question: str, passages: list[dict]) -> str:
    """Create a transparent, citation-first answer when no LLM is configured."""
    if not passages:
        return (
            "I couldn't find supporting material in the indexed procurement "
            "knowledge base. Add the relevant SOP, supplier policy, or certificate "
            "evidence and ask again. I won't guess at a policy requirement."
        )
    lines = [f"I found {len(passages)} relevant source excerpt(s) for your question."]
    for i, passage in enumerate(passages[:3], start=1):
        title = passage.get("title") or passage.get("filename") or "Knowledge source"
        excerpt = str(passage.get("content", "")).strip()
        if len(excerpt) > 430:
            excerpt = excerpt[:427].rsplit(" ", 1)[0] + "…"
        lines.append(f"[S{i}] {title}: {excerpt}")
    lines.append("Use the cited source material as evidence; confirm current certificate status before making a supplier decision.")
    return "\n\n".join(lines)
