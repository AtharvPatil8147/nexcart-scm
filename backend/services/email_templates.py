"""Branded, escaped HTML and plain-text email templates for NexCart."""
from __future__ import annotations

from html import escape


def _layout(title: str, content: str) -> str:
    safe_title = escape(title)
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>{safe_title}</title>
</head>
<body style="margin:0;padding:24px 12px;background:#f3f4f8;font-family:Arial,Helvetica,sans-serif;color:#202235;">
  <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width:620px;margin:0 auto;background:#ffffff;border-radius:14px;overflow:hidden;">
    <tr><td style="padding:24px 32px;background:#17172b;color:#ffffff;">
      <div style="font-size:25px;font-weight:700;letter-spacing:.2px;">NexCart</div>
      <div style="margin-top:5px;font-size:12px;color:#c9c9dd;">Supply-Chain Intelligence Platform</div>
    </td></tr>
    <tr><td style="padding:32px;">{content}</td></tr>
    <tr><td style="padding:18px 32px;background:#f8f8fb;border-top:1px solid #e8e8ef;color:#73738a;font-size:12px;line-height:1.6;">
      This is an automated message from NexCart. Please do not reply directly to this email.
    </td></tr>
  </table>
</body>
</html>"""


def welcome_email(name: str) -> tuple[str, str]:
    safe_name = escape(name or "there")
    html = _layout(
        "Welcome to NexCart",
        f"""<h1 style="margin:0 0 14px;font-size:23px;color:#202235;">Welcome to NexCart, {safe_name}!</h1>
<p style="margin:0;font-size:15px;line-height:1.7;color:#55556b;">Your NexCart account has been created. You can now sign in to your workspace and explore supply-chain insights, SKU risk monitoring, and operational tools.</p>
<p style="margin:22px 0 0;font-size:14px;color:#55556b;">For account access details, please contact your NexCart administrator.</p>""",
    )
    plain = (
        f"Welcome to NexCart, {name or 'there'}!\n\n"
        "Your NexCart account has been created. You can now sign in to your "
        "workspace and explore supply-chain insights, SKU risk monitoring, "
        "and operational tools. For account access details, contact your "
        "NexCart administrator."
    )
    return html, plain


def low_stock_email(sku: dict, dashboard_url: str) -> tuple[str, str]:
    sku_id = str(sku.get("sku_id", "Unknown SKU"))
    name = str(sku.get("name") or sku_id)
    stock = sku.get("current_stock", 0)
    reorder = sku.get("reorder_point", 0)
    safe_id, safe_name = escape(sku_id), escape(name)
    safe_stock, safe_reorder = escape(str(stock)), escape(str(reorder))
    safe_url = escape(dashboard_url, quote=True)
    html = _layout(
        "Low stock alert",
        f"""<h1 style="margin:0 0 14px;font-size:23px;color:#202235;">Low stock alert</h1>
<p style="font-size:15px;line-height:1.7;color:#55556b;">A NexCart SKU has reached or fallen below its configured reorder point.</p>
<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="margin:20px 0;border-collapse:collapse;">
<tr><td style="padding:10px;border-bottom:1px solid #ececf2;color:#77778a;">SKU</td><td style="padding:10px;border-bottom:1px solid #ececf2;font-weight:700;">{safe_id}</td></tr>
<tr><td style="padding:10px;border-bottom:1px solid #ececf2;color:#77778a;">Product</td><td style="padding:10px;border-bottom:1px solid #ececf2;">{safe_name}</td></tr>
<tr><td style="padding:10px;border-bottom:1px solid #ececf2;color:#77778a;">Current stock</td><td style="padding:10px;border-bottom:1px solid #ececf2;font-weight:700;color:#b45309;">{safe_stock}</td></tr>
<tr><td style="padding:10px;border-bottom:1px solid #ececf2;color:#77778a;">Reorder point</td><td style="padding:10px;border-bottom:1px solid #ececf2;">{safe_reorder}</td></tr>
</table>
<p style="margin:22px 0 0;"><a href="{safe_url}" style="display:inline-block;padding:12px 18px;border-radius:8px;background:#6257c8;color:#fff;text-decoration:none;font-weight:700;">Open NexCart</a></p>""",
    )
    plain = (
        "NexCart low stock alert\n\n"
        f"SKU: {sku_id}\nProduct: {name}\nCurrent stock: {stock}\n"
        f"Reorder point: {reorder}\n\nOpen NexCart: {dashboard_url}"
    )
    return html, plain


def nudge_email(subject: str, body: str, cta_text: str) -> tuple[str, str]:
    safe_subject = escape(subject)
    safe_body = escape(body).replace("\n", "<br>")
    safe_cta = escape(cta_text)
    html = _layout(
        subject,
        f"""<h1 style="margin:0 0 14px;font-size:22px;color:#202235;">{safe_subject}</h1>
<p style="margin:0;font-size:15px;line-height:1.7;color:#55556b;">{safe_body}</p>
<p style="margin:22px 0 0;padding:12px 16px;border-radius:8px;background:#f1f0ff;color:#5146a5;font-weight:700;display:inline-block;">{safe_cta}</p>""",
    )
    return html, body


print("✓ email_templates.py complete")
