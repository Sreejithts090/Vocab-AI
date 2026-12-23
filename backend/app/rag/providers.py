from __future__ import annotations

from langchain_core.embeddings import Embeddings
from langchain_core.language_models.chat_models import BaseChatModel

from app.core.config import get_settings


class RAGConfigurationError(RuntimeError):
    """Raised when the configured LLM or embedding provider is incomplete."""


def get_embeddings() -> tuple[Embeddings, str, str]:
    """Return `(embeddings_client, provider_name, model_name)` from `.env` settings."""
    settings = get_settings()
    provider = settings.embedding_provider

    if provider == "ollama":
        from langchain_ollama import OllamaEmbeddings

        return (
            OllamaEmbeddings(
                base_url=settings.ollama_base_url,
                model=settings.ollama_embedding_model,
            ),
            provider,
            settings.ollama_embedding_model,
        )

    if provider == "gemini":
        if not settings.gemini_api_key:
            raise RAGConfigurationError(
                "EMBEDDING_PROVIDER=gemini requires GEMINI_API_KEY in .env."
            )
        from langchain_google_genai import GoogleGenerativeAIEmbeddings

        return (
            GoogleGenerativeAIEmbeddings(
                model=settings.gemini_embedding_model,
                google_api_key=settings.gemini_api_key,
            ),
            provider,
            settings.gemini_embedding_model,
        )

    if provider == "openai":
        if not settings.openai_api_key:
            raise RAGConfigurationError(
                "EMBEDDING_PROVIDER=openai requires OPENAI_API_KEY in .env."
            )
        from langchain_openai import OpenAIEmbeddings

        return (
            OpenAIEmbeddings(
                model=settings.openai_embedding_model,
                api_key=settings.openai_api_key,
            ),
            provider,
            settings.openai_embedding_model,
        )

    raise RAGConfigurationError(f"Unsupported EMBEDDING_PROVIDER: {provider}")


def get_chat_model() -> tuple[BaseChatModel, str, str]:
    """Return `(chat_model, provider_name, model_name)` from `.env` settings."""
    settings = get_settings()
    provider = settings.llm_provider

    if provider == "ollama":
        from langchain_ollama import ChatOllama

        return (
            ChatOllama(
                base_url=settings.ollama_base_url,
                model=settings.ollama_chat_model,
                temperature=0.2,
            ),
            provider,
            settings.ollama_chat_model,
        )

    if provider == "gemini":
        if not settings.gemini_api_key:
            raise RAGConfigurationError(
                "LLM_PROVIDER=gemini requires GEMINI_API_KEY in .env."
            )
        from langchain_google_genai import ChatGoogleGenerativeAI

        return (
            ChatGoogleGenerativeAI(
                model=settings.gemini_chat_model,
                google_api_key=settings.gemini_api_key,
                temperature=0.2,
            ),
            provider,
            settings.gemini_chat_model,
        )

    if provider == "openai":
        if not settings.openai_api_key:
            raise RAGConfigurationError(
                "LLM_PROVIDER=openai requires OPENAI_API_KEY in .env."
            )
        from langchain_openai import ChatOpenAI

        return (
            ChatOpenAI(
                model=settings.openai_chat_model,
                api_key=settings.openai_api_key,
                temperature=0.2,
            ),
            provider,
            settings.openai_chat_model,
        )

    raise RAGConfigurationError(f"Unsupported LLM_PROVIDER: {provider}")


def validate_embedding_dimension(vector: list[float]) -> list[float]:
    expected = get_settings().embedding_dim
    if len(vector) != expected:
        raise RAGConfigurationError(
            f"Embedding dimension mismatch: got {len(vector)}, expected EMBEDDING_DIM={expected}. "
            "Update EMBEDDING_DIM in .env (and migrate/reset faq_chunks) to match your embedding model."
        )
    return vector
