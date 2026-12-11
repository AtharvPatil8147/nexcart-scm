"""
NexCart — Notification Service (Push + Email)
================================================
Sends push notifications via Firebase Cloud Messaging and email via Maileroo.
"""

from typing import Any, Optional

import httpx

from backend.utils.logger import get_logger
from backend.core.settings import settings
from backend.services.email_templates import nudge_email
from backend.services.maileroo import MailerooEmailService

logger = get_logger("notification")


class NotificationService:
    """Sends push and email notifications for nudge campaigns."""

    def __init__(self) -> None:
        self.firebase_key: str = settings.firebase_server_key
        self.maileroo = MailerooEmailService()

    async def send_push(
        self,
        push_token: str,
        title: str,
        body: str,
        data: Optional[dict[str, Any]] = None,
    ) -> bool:
        """
        Send a push notification via Firebase Cloud Messaging.

        Args:
            push_token: FCM device registration token
            title: Notification title
            body: Notification body text
            data: Optional data payload

        Returns:
            bool: True if sent successfully (or gracefully logged)
        """
        if not self.firebase_key:
            logger.warning(
                f"FIREBASE_SERVER_KEY not set — logging push notification: "
                f"token={push_token[:20]}..., title='{title}', body='{body}'"
            )
            return True  # Graceful degradation

        try:
            payload = {
                "to": push_token,
                "notification": {
                    "title": title,
                    "body": body,
                    "icon": "nexcart_icon",
                    "click_action": "OPEN_NUDGE",
                },
                "data": data or {},
            }

            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    "https://fcm.googleapis.com/fcm/send",
                    json=payload,
                    headers={
                        "Authorization": f"key={self.firebase_key}",
                        "Content-Type": "application/json",
                    },
                )

                if response.status_code == 200:
                    result = response.json()
                    if result.get("success", 0) > 0:
                        logger.info(f"Push sent to {push_token[:20]}...")
                        return True
                    else:
                        logger.error(f"FCM push failed: {result}")
                        return False
                else:
                    logger.error(
                        f"FCM HTTP error: {response.status_code} — "
                        f"{response.text}"
                    )
                    return False

        except httpx.HTTPError as exc:
            logger.error(f"FCM HTTP error: {exc}")
            return False
        except Exception as exc:
            logger.error(f"FCM unexpected error: {exc}")
            return False

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        cta_text: str = "View Details",
    ) -> bool:
        """Send an existing customer nudge through Maileroo's REST API."""
        html_content, plain_content = nudge_email(subject, body, cta_text)
        return await self.maileroo.send_email(
            to_email=to_email,
            subject=subject,
            html=html_content,
            plain=plain_content,
            tag="customer-nudge",
        )


print("✓ notification.py complete")
