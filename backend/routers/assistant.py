"""Authenticated, read-only AI assistance for NexCart operations."""

from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from backend.services.assistant_service import (
    answer_question,
    conversational_reply,
    create_daily_digest,
    explain_sku,
    operational_snapshot,
)
from backend.services.request_limiter import user_request_limiter
from backend.utils.logger import get_logger

logger = get_logger("router.assistant")
router = APIRouter(prefix="/assistant", tags=["Assistant"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=600)

    @field_validator("message")
    @classmethod
    def trim_message(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be blank")
        return value


class ChatResponse(BaseModel):
    answer: str
    source: Literal["llm", "fallback", "local"]
    notice: str | None = None
    generated_at: datetime


class DigestResponse(BaseModel):
    headline: str
    summary: str
    highlights: list[str]
    source: Literal["llm", "fallback"]
    notice: str | None = None
    generated_at: datetime


class SKUExplanationResponse(BaseModel):
    sku_id: str
    explanation: str
    factors: list[str]
    source: Literal["llm", "fallback"]
    notice: str | None = None
    generated_at: datetime


def _enforce_interaction_limit(
    request: Request,
    feature: str,
    *,
    cooldown_seconds: int,
    limit: int,
    window_seconds: int,
) -> None:
    user = getattr(request.state, "user", None)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    user_id = str(user.get("id") or "")
    retry_after = user_request_limiter.retry_after(
        f"{user_id}:{feature}",
        cooldown_seconds=cooldown_seconds,
        limit=limit,
        window_seconds=window_seconds,
    )
    if retry_after is not None:
        raise HTTPException(
            status_code=429,
            detail=(
                f"Please wait {retry_after} seconds before trying again. "
                "This cooldown helps keep AI responses available for everyone."
            ),
            headers={"Retry-After": str(retry_after)},
        )


@router.post("/chat", response_model=ChatResponse)
async def chat_with_assistant(payload: ChatRequest, request: Request):
    """Answer an operational question using a curated read-only data snapshot."""
    _enforce_interaction_limit(
        request,
        "assistant-chat",
        cooldown_seconds=3,
        limit=12,
        window_seconds=60,
    )
    try:
        local_reply = conversational_reply(payload.message)
        if local_reply:
            return ChatResponse(
                **local_reply,
                generated_at=datetime.now(timezone.utc),
            )
        snapshot = await operational_snapshot()
        response = await answer_question(payload.message, snapshot)
        return ChatResponse(**response, generated_at=datetime.now(timezone.utc))
    except Exception as exc:
        logger.error("Assistant chat failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="The operational snapshot is temporarily unavailable. Please try again.",
        )


@router.get("/digest", response_model=DigestResponse)
async def daily_digest(request: Request):
    """Create an on-demand rolling-24-hour operational digest."""
    _enforce_interaction_limit(
        request,
        "assistant-digest",
        cooldown_seconds=30,
        limit=2,
        window_seconds=60,
    )
    try:
        snapshot = await operational_snapshot()
        response = await create_daily_digest(snapshot)
        return DigestResponse(**response, generated_at=datetime.now(timezone.utc))
    except Exception as exc:
        logger.error("Assistant digest failed: %s", exc)
        raise HTTPException(
            status_code=503,
            detail="The operational snapshot is temporarily unavailable. Please try again.",
        )


@router.get("/skus/{sku_id}/explanation", response_model=SKUExplanationResponse)
async def sku_risk_explanation(sku_id: str, request: Request):
    """Explain one SKU's score using inventory facts and linked disruptions."""
    _enforce_interaction_limit(
        request,
        "sku-risk-explanation",
        cooldown_seconds=4,
        limit=10,
        window_seconds=60,
    )
    try:
        result = await explain_sku(sku_id)
        if result is None:
            raise HTTPException(status_code=404, detail=f"SKU '{sku_id}' not found")
        return SKUExplanationResponse(**result, generated_at=datetime.now(timezone.utc))
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("SKU explanation failed for %s: %s", sku_id, exc)
        raise HTTPException(
            status_code=503,
            detail="SKU risk details are temporarily unavailable. Please try again.",
        )
