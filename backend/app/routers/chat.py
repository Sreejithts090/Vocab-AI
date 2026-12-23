from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.limiter import limiter
from app.core.security import get_current_user
from app.models.user import User
from app.rag.chain import answer_question
from app.rag.providers import RAGConfigurationError
from app.schemas.chat import ChatRequest, ChatResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["RAG AI Tutor"])
settings = get_settings()


@router.post(
    "",
    response_model=ChatResponse,
    summary="Ask the RAG-powered AI Tutor about FAQs or vocabulary usage",
)
@limiter.limit(settings.rate_limit_chat)
def chat_with_tutor(
    request: Request,
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),  # noqa: ARG001
    db: Session = Depends(get_db),
) -> ChatResponse:
    try:
        result = answer_question(
            db=db,
            message=payload.message,
            word_id=payload.word_id,
        )
    except RAGConfigurationError as exc:
        logger.warning("RAG configuration error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("RAG tutor request failed")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The AI Tutor is temporarily unavailable. Verify your LLM provider and vector index.",
        ) from exc

    return ChatResponse(**result)
