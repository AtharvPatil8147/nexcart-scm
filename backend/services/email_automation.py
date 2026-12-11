"""Background email workflows attached to existing NexCart operations."""
from __future__ import annotations

from typing import Any

from backend.core.settings import settings
from backend.database.collections import SKUS
from backend.database.connection import get_db
from backend.services.email_templates import low_stock_email, welcome_email
from backend.services.maileroo import MailerooEmailService
from backend.utils.logger import get_logger

logger = get_logger("email_automation")


async def send_welcome_email(name: str, email: str) -> None:
    """Send a welcome message after an administrator creates a NexCart user."""
    try:
        html, plain = welcome_email(name)
        await MailerooEmailService().send_email(
            to_email=email,
            subject="Welcome to NexCart",
            html=html,
            plain=plain,
            tag="welcome",
        )
    except Exception as exc:
        logger.error("Welcome email workflow failed (error=%s).", type(exc).__name__)


async def send_low_stock_admin_alert(sku: dict[str, Any]) -> None:
    """Notify the configured admin once for a low-stock transition."""
    sku_id = str(sku.get("sku_id", ""))
    status_value = "failed"
    try:
        if not settings.mail_admin_email:
            logger.warning("MAIL_ADMIN_EMAIL is not configured; low-stock alert skipped.")
            return

        html, plain = low_stock_email(sku, settings.frontend_url)
        sent = await MailerooEmailService().send_email(
            to_email=settings.mail_admin_email,
            subject=f"NexCart low-stock alert: {sku.get('sku_id', 'SKU')}",
            html=html,
            plain=plain,
            tag="low-stock-alert",
        )
        status_value = "sent" if sent else "failed"
    except Exception as exc:
        logger.error("Low-stock email workflow failed (error=%s).", type(exc).__name__)
    finally:
        try:
            await get_db()[SKUS].update_one(
                {"sku_id": sku_id, "low_stock_alert_status": "queued"},
                {"$set": {"low_stock_alert_status": status_value}},
            )
        except Exception as exc:
            logger.error("Could not update low-stock alert state (error=%s).", type(exc).__name__)


print("✓ email_automation.py complete")
