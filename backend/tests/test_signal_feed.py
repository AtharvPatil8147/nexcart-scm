from datetime import datetime, timezone

import pytest

from backend.routers.signals import _serialize_doc
from backend.services.news_service import NewsService


@pytest.mark.asyncio
async def test_google_news_rss_description_is_plain_text(monkeypatch):
    rss = """<?xml version="1.0"?>
    <rss><channel><item>
      <title>UCL: IMO Net-Zero Framework delay risks fragmented shipping decarbonization</title>
      <description><![CDATA[<a href="https://news.google.com/rss/articles/test">UCL: IMO Net-Zero Framework delay risks fragmented shipping decarbonization</a>&nbsp;&nbsp;<font color="#6f6f6f">safety4sea</font>]]></description>
      <source>safety4sea</source>
      <link>https://news.google.com/rss/articles/test</link>
      <pubDate>Fri, 12 Dec 2025 09:00:00 GMT</pubDate>
    </item></channel></rss>"""

    class FakeResponse:
        text = rss

        def raise_for_status(self):
            return None

    class FakeClient:
        def __init__(self, **kwargs):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, *args, **kwargs):
            return FakeResponse()

    monkeypatch.setattr("backend.services.news_service.httpx.AsyncClient", FakeClient)

    signals = await NewsService()._fetch_google_news()

    assert signals[0]["description"] == (
        "UCL: IMO Net-Zero Framework delay risks fragmented shipping decarbonization safety4sea"
    )
    assert signals[0]["published_at"] == datetime(2025, 12, 12, 9, tzinfo=timezone.utc)


def test_signal_serialization_cleans_existing_feed_html_and_normalizes_mongo_time():
    timestamp = datetime(2025, 12, 12, 9)
    description = '<a href="https://example.com">Article headline</a>&nbsp;<font>Publisher</font>'

    signal = _serialize_doc({
        "raw_payload": {"description": description},
        "processed_at": timestamp,
    })

    assert signal["description"] == "Article headline Publisher"
    assert signal["processed_at"] == timestamp.replace(tzinfo=timezone.utc)
