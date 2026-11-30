import pytest
from starlette.requests import Request

from backend.routers import assistant as assistant_router
from backend.services import assistant_service
from backend.services.llm_provider import LLMGenerationResult
from backend.services.request_limiter import UserRequestLimiter


SNAPSHOT = {
    "total_skus": 12,
    "at_risk_count": 3,
    "risk_distribution": {"low": 5, "medium": 4, "high": 2, "critical": 1},
    "top_risk_skus": [
        {
            "sku_id": "SKU-1",
            "name": "Widget",
            "risk_score": 91,
            "risk_level": "critical",
            "current_stock": 2,
            "reorder_point": 10,
        }
    ],
    "signal_count_24h": 7,
    "disruption_count_24h": 2,
    "recent_disruptions": [],
    "campaigns_sent_24h": 4,
    "campaigns_7d": {"sent": 10, "opened": 6, "converted": 2},
    "revenue_recovered_7d": 125.5,
}


class UnavailableRouter:
    async def generate_json_with_status(self, system_prompt, user_prompt, **kwargs):
        return LLMGenerationResult(None, "rate_limited", 30)


@pytest.mark.asyncio
async def test_chat_uses_grounded_fallback_when_providers_are_unavailable(monkeypatch):
    monkeypatch.setattr(assistant_service, "llm_router", UnavailableRouter())

    answer = await assistant_service.answer_question("Which SKUs are riskiest?", SNAPSHOT)

    assert answer["source"] == "fallback"
    assert "12 SKUs" in answer["answer"]
    assert "Widget (SKU-1): 91/100, critical risk" in answer["answer"]


@pytest.mark.asyncio
async def test_identity_question_gets_local_conversational_reply_without_llm(monkeypatch):
    class UnexpectedRouter:
        async def generate_json_with_status(self, *_args, **_kwargs):
            raise AssertionError("Identity replies should not call an LLM")

    monkeypatch.setattr(assistant_service, "llm_router", UnexpectedRouter())

    answer = await assistant_service.answer_question("Who are you?", SNAPSHOT)

    assert answer["source"] == "local"
    assert "NexCart's operations assistant" in answer["answer"]
    assert "customer profiles" in answer["answer"]


@pytest.mark.asyncio
async def test_chat_endpoint_handles_identity_without_loading_operational_data(monkeypatch):
    async def unexpected_snapshot():
        raise AssertionError("Identity replies should not load the database")

    monkeypatch.setattr(assistant_router, "user_request_limiter", UserRequestLimiter())
    monkeypatch.setattr(assistant_router, "operational_snapshot", unexpected_snapshot)
    request = Request({
        "type": "http",
        "headers": [],
        "state": {"user": {"id": "test-user"}},
    })

    response = await assistant_router.chat_with_assistant(
        assistant_router.ChatRequest(message="Who are you?"),
        request,
    )

    assert response.source == "local"
    assert "NexCart's operations assistant" in response.answer


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("Hello!", "Hi!"),
        ("What can you do?", "Ask me about"),
        ("Thanks!", "You're welcome!"),
    ],
)
def test_common_chat_intents_get_friendly_local_replies(message, expected):
    answer = assistant_service.conversational_reply(message)

    assert answer["source"] == "local"
    assert expected in answer["answer"]


@pytest.mark.asyncio
async def test_chat_uses_fallback_when_model_response_is_invalid(monkeypatch):
    class InvalidRouter:
        async def generate_json_with_status(self, system_prompt, user_prompt, **kwargs):
            return LLMGenerationResult({"answer": "x" * 1601}, "ok")

    monkeypatch.setattr(assistant_service, "llm_router", InvalidRouter())

    answer = await assistant_service.answer_question("How much revenue?", SNAPSHOT)

    assert answer == {
        "answer": "Recorded revenue recovered over the last 7 days is $125.50.",
        "source": "fallback",
        "notice": "The AI response did not pass validation; this is a standard data-based response.",
    }


@pytest.mark.asyncio
async def test_daily_digest_returns_structured_fallback_without_llm(monkeypatch):
    monkeypatch.setattr(assistant_service, "llm_router", UnavailableRouter())

    digest = await assistant_service.create_daily_digest(SNAPSHOT)

    assert digest["source"] == "fallback"
    assert "rolling 24-hour" in digest["headline"]
    assert any("7 signals and 2 disruption events" in item for item in digest["highlights"])
    assert len(digest["highlights"]) <= 5


@pytest.mark.asyncio
async def test_daily_digest_rejects_malformed_model_output(monkeypatch):
    class InvalidRouter:
        async def generate_json_with_status(self, system_prompt, user_prompt, **kwargs):
            return LLMGenerationResult({"headline": "Too short"}, "ok")

    monkeypatch.setattr(assistant_service, "llm_router", InvalidRouter())

    digest = await assistant_service.create_daily_digest(SNAPSHOT)

    assert digest == {
        **assistant_service._fallback_digest(SNAPSHOT),
        "notice": "The AI response did not pass validation; this is a standard data-based response.",
    }


def test_sku_fallback_factors_use_stock_and_reorder_facts():
    factors = assistant_service._stock_risk_factors({
        "risk_score": 78,
        "risk_level": "critical",
        "current_stock": 4,
        "reorder_point": 10,
    })

    assert factors == [
        "Current risk score: 78/100 (critical risk).",
        "On-hand stock is 4 units, 6 below the reorder point of 10.",
    ]


@pytest.mark.asyncio
async def test_sku_explanation_uses_local_fallback_and_linked_disruptions(monkeypatch):
    class Cursor:
        def sort(self, *_args):
            return self

        def limit(self, *_args):
            return self

        async def to_list(self, length):
            return [{
                "title": "Port disruption",
                "source": "shipping",
                "severity": 4,
            }][:length]

    class SKUCollection:
        async def find_one(self, *_args):
            return {
                "sku_id": "SKU-1",
                "name": "Widget",
                "risk_score": 78,
                "risk_level": "critical",
                "current_stock": 4,
                "reorder_point": 10,
            }

    class DisruptionCollection:
        def find(self, *_args):
            return Cursor()

    class Database:
        def __getitem__(self, collection):
            if collection == "skus":
                return SKUCollection()
            return DisruptionCollection()

    monkeypatch.setattr(assistant_service, "get_db", lambda: Database())
    monkeypatch.setattr(assistant_service, "llm_router", UnavailableRouter())

    explanation = await assistant_service.explain_sku("SKU-1")

    assert explanation["source"] == "fallback"
    assert "score of 78/100" in explanation["explanation"]
    assert "does not establish that they caused the score" in explanation["explanation"]
    assert any("6 below the reorder point" in item for item in explanation["factors"])
    assert any("Port disruption" in item for item in explanation["factors"])
