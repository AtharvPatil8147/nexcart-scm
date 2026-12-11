"""Maileroo REST API adapter for NexCart transactional email delivery.

Credentials remain server-side. A missing configuration or provider failure is
reported as a failed send and must never interrupt the originating business flow.
"""
from __future__ import annotations

from typing import Any

import httpx

from backend.core.settings import settings
from backend.utils.logger import get_logger

logger = get_logger("maileroo")

MAILEROO_SEND_URL = "https://smtp.maileroo.com/api/v2/emails"


class MailerooEmailService:
    """Small asynchronous HTTPX client for Maileroo's basic email endpoint."""

    def __init__(self) -> None:
        self.api_key = settings.maileroo_api_key
        self.from_email = settings.maileroo_from_email

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.from_email)

    async def send_email(
        self,
        to_email: str,
        subject: str,
        html: str,
        plain: str,
        *,
        tag: str = "transactional",
    ) -> bool:
        """Submit one email. Returns False for missing config or any API failure."""
        if not self.is_configured:
            logger.warning(
                "Maileroo is not configured; email skipped (type=%s). "
                "Set MAILEROO_API_KEY and MAILEROO_FROM_EMAIL.",
                tag,
            )
            return False

        payload: dict[str, Any] = {
            "from": {"address": self.from_email, "display_name": "NexCart"},
            "to": [{"address": to_email}],
            "subject": subject[:255],
            "html": html,
            "plain": plain,
            "tracking": False,
            "tags": {"application": "nexcart", "type": tag},
        }
        headers = {
            "X-Api-Key": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

        try:
            timeout = httpx.Timeout(15.0, connect=5.0)
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    MAILEROO_SEND_URL, json=payload, headers=headers
                )

            if response.status_code not in (200, 201, 202):
                logger.error(
                    "Maileroo rejected email (type=%s, status=%s).",
                    tag,
                    response.status_code,
                )
                return False

            try:
                result = response.json()
            except ValueError:
                logger.error("Maileroo returned a non-JSON success response (type=%s).", tag)
                return False

            if not isinstance(result, dict) or result.get("success") is not True:
                logger.error("Maileroo response did not confirm acceptance (type=%s).", tag)
                return False

            data = result.get("data") or {}
            reference = data.get("reference_id") or data.get("reference_ids")
            logger.info(
                "Maileroo accepted email (type=%s, reference_present=%s).",
                tag,
                bool(reference),
            )
            return True

        except httpx.TimeoutException:
            logger.error("Maileroo request timed out (type=%s).", tag)
            return False
        except httpx.HTTPError as exc:
            logger.error("Maileroo HTTP transport failed (type=%s, error=%s).", tag, type(exc).__name__)
            return False
        except Exception as exc:
            logger.error("Unexpected Maileroo error (type=%s, error=%s).", tag, type(exc).__name__)
            return False


print("✓ maileroo.py complete")
