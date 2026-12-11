"""Unit tests for the Maileroo adapter and HTML template escaping."""
from types import SimpleNamespace

import pytest

from backend.services import maileroo
from backend.services.email_templates import low_stock_email, nudge_email, welcome_email


class FakeResponse:
    def __init__(self, status_code=200, body=None):
        self.status_code = status_code
        self._body = body or {"success": True, "data": {"reference_id": "abc"}}

    def json(self):
        return self._body


class FakeAsyncClient:
    response = FakeResponse()
    last_request = None

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def post(self, url, json, headers):
        type(self).last_request = {"url": url, "json": json, "headers": headers}
        return type(self).response


@pytest.mark.asyncio
async def test_maileroo_sends_documented_payload(monkeypatch):
    monkeypatch.setattr(
        maileroo,
        "settings",
        SimpleNamespace(maileroo_api_key="test-sending-key", maileroo_from_email="sender@sandbox.example"),
    )
    monkeypatch.setattr(maileroo.httpx, "AsyncClient", FakeAsyncClient)
    FakeAsyncClient.response = FakeResponse()

    sent = await maileroo.MailerooEmailService().send_email(
        "recipient@example.com", "Test subject", "<p>Hello</p>", "Hello", tag="unit-test"
    )

    assert sent is True
    request = FakeAsyncClient.last_request
    assert request["url"] == "https://smtp.maileroo.com/api/v2/emails"
    assert request["headers"]["X-Api-Key"] == "test-sending-key"
    assert request["json"]["from"]["address"] == "sender@sandbox.example"
    assert request["json"]["to"] == [{"address": "recipient@example.com"}]
    assert request["json"]["html"] == "<p>Hello</p>"


@pytest.mark.asyncio
async def test_maileroo_skips_when_not_configured(monkeypatch):
    monkeypatch.setattr(
        maileroo,
        "settings",
        SimpleNamespace(maileroo_api_key="", maileroo_from_email=""),
    )
    assert await maileroo.MailerooEmailService().send_email(
        "recipient@example.com", "Subject", "<p>Body</p>", "Body"
    ) is False


@pytest.mark.asyncio
async def test_maileroo_rejects_unsuccessful_provider_response(monkeypatch):
    monkeypatch.setattr(
        maileroo,
        "settings",
        SimpleNamespace(maileroo_api_key="test-sending-key", maileroo_from_email="sender@sandbox.example"),
    )
    monkeypatch.setattr(maileroo.httpx, "AsyncClient", FakeAsyncClient)
    FakeAsyncClient.response = FakeResponse(200, {"success": False, "message": "rejected"})
    assert await maileroo.MailerooEmailService().send_email(
        "recipient@example.com", "Subject", "<p>Body</p>", "Body"
    ) is False


def test_email_templates_escape_untrusted_values():
    html, plain = welcome_email("<script>alert(1)</script>")
    assert "<script>" not in html
    assert "&lt;script&gt;" in html
    assert "alert(1)" in plain

    html, _ = low_stock_email(
        {"sku_id": "<SKU>", "name": "Test", "current_stock": 2, "reorder_point": 5},
        "http://localhost:5173",
    )
    assert "<SKU>" not in html
    assert "&lt;SKU&gt;" in html

    html, _ = nudge_email("Subject", "<b>unsafe</b>", "Open")
    assert "<b>unsafe</b>" not in html
    assert "&lt;b&gt;unsafe&lt;/b&gt;" in html
