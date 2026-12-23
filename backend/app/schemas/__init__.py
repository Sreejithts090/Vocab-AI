from __future__ import annotations

from app.schemas.auth import (
    FCMTokenRequest,
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.schemas.chat import ChatRequest, ChatResponse, ChatSource
from app.schemas.common import HealthResponse, MessageResponse
from app.schemas.goals import LearningGoalResponse, LearningGoalUpdate
from app.schemas.vocab import (
    CompleteWordRequest,
    CompleteWordResponse,
    DailyWordResponse,
    WordListResponse,
    WordResponse,
)

__all__ = [
    "RegisterRequest",
    "LoginRequest",
    "RefreshRequest",
    "LogoutRequest",
    "TokenResponse",
    "UserResponse",
    "FCMTokenRequest",
    "WordResponse",
    "DailyWordResponse",
    "WordListResponse",
    "CompleteWordRequest",
    "CompleteWordResponse",
    "LearningGoalResponse",
    "LearningGoalUpdate",
    "ChatRequest",
    "ChatResponse",
    "ChatSource",
    "MessageResponse",
    "HealthResponse",
]
