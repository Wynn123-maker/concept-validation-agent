from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ..evidence import tokenize
from ..models import RetrievedDocument


REQUIRED_RAW_FIELDS = {
    "note_id",
    "url",
    "title",
    "content_snippet",
    "author_type",
    "posted_at",
    "likes",
    "comments",
    "favorites",
    "is_sponsored",
    "topic_tags",
    "query",
    "manual_summary",
}


def load_raw_notes(path: str | Path) -> list[dict[str, Any]]:
    notes: list[dict[str, Any]] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        record = json.loads(stripped)
        missing = REQUIRED_RAW_FIELDS.difference(record)
        if missing:
            raise ValueError(f"Missing required Xiaohongshu note fields: {sorted(missing)}")
        notes.append(record)
    return notes


def raw_note_to_document(note: dict[str, Any]) -> RetrievedDocument:
    topic_tags = [str(tag).strip() for tag in note.get("topic_tags", []) if str(tag).strip()]
    summary = str(note.get("manual_summary") or note["content_snippet"]).strip()
    snippet_parts = [str(note["content_snippet"]).strip()]
    if summary and summary not in snippet_parts:
        snippet_parts.append(summary)
    snippet = " ".join(part for part in snippet_parts if part)

    return RetrievedDocument(
        id=str(note["note_id"]),
        title=str(note["title"]).strip(),
        snippet=snippet,
        source_name="Xiaohongshu",
        source_type="post",
        source_url=str(note["url"]).strip(),
        published_at=str(note["posted_at"]).strip(),
        metadata={
            "platform": "xiaohongshu",
            "author_type": str(note["author_type"]).strip(),
            "likes": int(note.get("likes", 0) or 0),
            "comments": int(note.get("comments", 0) or 0),
            "favorites": int(note.get("favorites", 0) or 0),
            "is_sponsored": bool(note.get("is_sponsored", False)),
            "topic_tags": topic_tags,
            "origin_query": str(note.get("query", "")).strip(),
            "manual_summary": summary,
            "content_type": "post",
        },
    )


def build_documents_from_raw_notes(notes: list[dict[str, Any]]) -> list[RetrievedDocument]:
    return [raw_note_to_document(note) for note in notes]


def save_processed_documents(documents: list[RetrievedDocument], path: str | Path) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = [document.to_dict() for document in documents]
    target.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def load_processed_documents(path: str | Path) -> list[RetrievedDocument]:
    payload = json.loads(Path(path).read_text(encoding="utf-8"))
    return [RetrievedDocument.from_dict(item) for item in payload]


def document_score(document: RetrievedDocument, query: str) -> float:
    query_tokens = tokenize(query)
    title_tokens = tokenize(document.title)
    snippet_tokens = tokenize(document.snippet)
    metadata = document.metadata
    summary_tokens = tokenize(str(metadata.get("manual_summary", "")))
    tag_tokens = {
        token
        for tag in metadata.get("topic_tags", [])
        for token in tokenize(str(tag))
    }
    origin_query_tokens = tokenize(str(metadata.get("origin_query", "")))

    score = 0.0
    score += len(query_tokens.intersection(title_tokens)) * 2.2
    score += len(query_tokens.intersection(snippet_tokens)) * 1.6
    score += len(query_tokens.intersection(summary_tokens)) * 1.4
    score += len(query_tokens.intersection(tag_tokens)) * 1.1
    score += len(query_tokens.intersection(origin_query_tokens)) * 0.6

    likes = int(metadata.get("likes", 0) or 0)
    comments = int(metadata.get("comments", 0) or 0)
    favorites = int(metadata.get("favorites", 0) or 0)
    engagement = likes + comments * 3 + favorites * 2
    score += min(engagement / 800.0, 0.85)

    if metadata.get("is_sponsored"):
        score -= 1.25
    if str(metadata.get("author_type", "")).lower() in {"tech_creator", "reviewer"}:
        score += 0.2

    return round(score, 2)


class XiaohongshuCorpusAdapter:
    def __init__(
        self,
        *,
        processed_path: str | Path | None = None,
        raw_path: str | Path | None = None,
    ) -> None:
        self.processed_path = Path(processed_path) if processed_path else None
        self.raw_path = Path(raw_path) if raw_path else None
        self._documents: list[RetrievedDocument] | None = None

    def _load_documents(self) -> list[RetrievedDocument]:
        if self._documents is not None:
            return self._documents
        if self.processed_path and self.processed_path.exists():
            self._documents = load_processed_documents(self.processed_path)
            return self._documents
        if self.raw_path and self.raw_path.exists():
            raw_notes = load_raw_notes(self.raw_path)
            self._documents = build_documents_from_raw_notes(raw_notes)
            return self._documents
        self._documents = []
        return self._documents

    def search(self, query: str, limit: int = 10) -> list[RetrievedDocument]:
        documents = self._load_documents()
        ranked = sorted(documents, key=lambda document: document_score(document, query), reverse=True)
        return ranked[:limit]
