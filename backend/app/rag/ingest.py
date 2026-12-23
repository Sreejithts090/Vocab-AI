from __future__ import annotations

import argparse
import hashlib
import logging
import re
from pathlib import Path
from typing import Any

from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy import delete, select

from app.core.database import SessionLocal
from app.models.rag import FAQChunk
from app.models.vocab import Word
from app.rag.providers import get_embeddings, validate_embedding_dimension

logger = logging.getLogger(__name__)
FAQ_DOC_PATH = Path(__file__).resolve().parent / "faq_docs.md"
_SECTION_RE = re.compile(r"(?=^##\s+)", flags=re.MULTILINE)


def _hash_content(source_type: str, source_id: str, content: str) -> str:
    payload = f"{source_type}::{source_id}::{content}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _load_faq_documents() -> list[dict[str, Any]]:
    if not FAQ_DOC_PATH.exists():
        logger.warning("FAQ document not found at %s", FAQ_DOC_PATH)
        return []

    raw_text = FAQ_DOC_PATH.read_text(encoding="utf-8").strip()
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=700,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " "],
    )

    chunks: list[dict[str, Any]] = []
    sections = [s.strip() for s in _SECTION_RE.split(raw_text) if s.strip()]
    for sec_idx, section in enumerate(sections):
        first_line = section.splitlines()[0].lstrip("#").strip()
        title = first_line[:200] if first_line else f"Vocab AI FAQ #{sec_idx + 1}"
        sub_chunks = splitter.split_text(section)
        for sub_idx, text in enumerate(sub_chunks):
            source_id = f"faq:{sec_idx}:{sub_idx}"
            chunks.append(
                {
                    "source_type": "faq",
                    "source_id": source_id,
                    "title": title,
                    "content": text,
                    "metadata_json": {"section": title},
                }
            )
    return chunks


def _load_word_documents(db) -> list[dict[str, Any]]:
    words = db.execute(select(Word)).scalars().all()
    docs: list[dict[str, Any]] = []
    for word in words:
        synonyms = ", ".join(word.synonyms) if word.synonyms else "None listed"
        antonyms = ", ".join(word.antonyms) if word.antonyms else "None listed"
        content = (
            f"Word: {word.word} ({word.part_of_speech or 'term'})\n"
            f"Pronunciation: {word.pronunciation or 'N/A'}\n"
            f"Difficulty: {word.difficulty}\n"
            f"Definition: {word.definition}\n"
            f"Synonyms: {synonyms}\n"
            f"Antonyms: {antonyms}\n"
            f"Interview example: {word.interview_example}\n"
            f"Competitive exam example: {word.exam_example}\n"
            f"Daily life example: {word.daily_life_example}"
        )
        docs.append(
            {
                "source_type": "word",
                "source_id": str(word.id),
                "title": f"Word: {word.word}",
                "content": content,
                "metadata_json": {
                    "word_id": str(word.id),
                    "word": word.word,
                    "difficulty": word.difficulty,
                },
            }
        )
    return docs


def ingest_all(reset: bool = False) -> dict[str, int]:
    """Embed FAQ docs and scraped/seeded words into pgvector idempotently."""
    embeddings, provider, model_name = get_embeddings()
    logger.info("Using embedding provider '%s' (%s).", provider, model_name)

    with SessionLocal() as db:
        if reset:
            db.execute(delete(FAQChunk))
            db.commit()
            logger.info("Cleared existing faq_chunks rows.")

        docs = _load_faq_documents() + _load_word_documents(db)
        if not docs:
            return {"inserted": 0, "skipped": 0, "total": 0}

        existing_hashes = set(db.execute(select(FAQChunk.content_hash)).scalars().all())

        to_insert: list[dict[str, Any]] = []
        skipped = 0
        for doc in docs:
            content_hash = _hash_content(doc["source_type"], doc["source_id"], doc["content"])
            if content_hash in existing_hashes:
                skipped += 1
                continue
            doc["content_hash"] = content_hash
            to_insert.append(doc)

        if not to_insert:
            return {"inserted": 0, "skipped": skipped, "total": len(docs)}

        vectors = embeddings.embed_documents([doc["content"] for doc in to_insert])
        for doc, vec in zip(to_insert, vectors, strict=True):
            validated_vec = validate_embedding_dimension(vec)
            db.add(
                FAQChunk(
                    source_type=doc["source_type"],
                    source_id=doc["source_id"],
                    title=doc["title"],
                    content=doc["content"],
                    metadata_json=doc["metadata_json"],
                    content_hash=doc["content_hash"],
                    embedding=validated_vec,
                )
            )
        db.commit()

        return {"inserted": len(to_insert), "skipped": skipped, "total": len(docs)}


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description="Ingest FAQ docs and vocabulary words into pgvector.")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Delete existing faq_chunks before re-ingesting.",
    )
    args = parser.parse_args()
    stats = ingest_all(reset=args.reset)
    logger.info("RAG ingestion complete: %s", stats)


if __name__ == "__main__":
    main()
