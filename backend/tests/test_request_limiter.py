import pytest
from fastapi import HTTPException
from starlette.requests import Request

from backend.routers import assistant
from backend.services.request_limiter import UserRequestLimiter


def test_user_limiter_applies_cooldown_and_sliding_window(monkeypatch):
    clock = {"now": 100.0}
    monkeypatch.setattr(
        "backend.services.request_limiter.time.monotonic",
        lambda: clock["now"],
    )
    limiter = UserRequestLimiter()
    options = {
        "cooldown_seconds": 3,
        "limit": 2,
        "window_seconds": 10,
    }

    assert limiter.retry_after("user:chat", **options) is None
    clock["now"] = 101.0
    assert limiter.retry_after("user:chat", **options) == 2
    clock["now"] = 103.0
    assert limiter.retry_after("user:chat", **options) is None
    clock["now"] = 106.0
    assert limiter.retry_after("user:chat", **options) == 4
    clock["now"] = 110.0
    assert limiter.retry_after("user:chat", **options) is None


def test_user_limiter_keeps_independent_user_buckets():
    limiter = UserRequestLimiter()
    options = {
        "cooldown_seconds": 3,
        "limit": 1,
        "window_seconds": 60,
    }

    assert limiter.retry_after("user-a:chat", **options) is None
    assert limiter.retry_after("user-b:chat", **options) is None


def test_chat_cooldown_returns_graceful_retry_after_response(monkeypatch):
    limiter = UserRequestLimiter()
    monkeypatch.setattr(assistant, "user_request_limiter", limiter)
    request = Request({
        "type": "http",
        "headers": [],
        "state": {"user": {"id": "test-user"}},
    })
    options = {
        "cooldown_seconds": 3,
        "limit": 12,
        "window_seconds": 60,
    }

    assistant._enforce_interaction_limit(request, "assistant-chat", **options)
    with pytest.raises(HTTPException) as error:
        assistant._enforce_interaction_limit(request, "assistant-chat", **options)

    assert error.value.status_code == 429
    assert error.value.headers["Retry-After"] == "3"
    assert "wait 3 seconds" in error.value.detail
