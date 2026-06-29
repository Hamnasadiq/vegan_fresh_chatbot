"""
Email Service
-------------
Sends daily order summary emails via SMTP (async, using aiosmtplib).
Uses Jinja2 for HTML email templates.
"""

import logging
from datetime import date
from typing import List

import aiosmtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from jinja2 import Environment, BaseLoader

from app.core.config import get_settings
from app.models.schemas import Order

logger = logging.getLogger(__name__)
settings = get_settings()


# ─── HTML Email Template ──────────────────────────────────────────────────────

EMAIL_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <style>
    body { font-family: Arial, sans-serif; color: #333; margin: 0; padding: 0; background: #f4f4f4; }
    .container { max-width: 620px; margin: 30px auto; background: #fff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
    .header { background: #2d7a2d; padding: 24px 32px; color: #fff; }
    .header h1 { margin: 0; font-size: 22px; }
    .header p { margin: 4px 0 0; opacity: 0.85; font-size: 14px; }
    .summary-bar { display: flex; gap: 0; border-bottom: 2px solid #eee; }
    .stat { flex: 1; padding: 20px 24px; text-align: center; }
    .stat .value { font-size: 28px; font-weight: bold; color: #2d7a2d; }
    .stat .label { font-size: 12px; color: #888; margin-top: 4px; }
    .section { padding: 24px 32px; }
    .section h2 { margin: 0 0 16px; font-size: 16px; color: #555; border-bottom: 1px solid #eee; padding-bottom: 8px; }
    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th { background: #f8f8f8; text-align: left; padding: 10px 12px; color: #666; font-weight: 600; }
    td { padding: 10px 12px; border-bottom: 1px solid #f0f0f0; }
    tr:last-child td { border-bottom: none; }
    .badge-pos { background: #e6f4ea; color: #2d7a2d; border-radius: 12px; padding: 2px 10px; font-size: 12px; }
    .total-row td { font-weight: bold; background: #f9f9f9; }
    .footer { background: #f8f8f8; padding: 16px 32px; text-align: center; font-size: 12px; color: #aaa; }
  </style>
</head>
<body>
<div class="container">
  <div class="header">
    <h1>🥦 VeggieBot Daily Order Summary</h1>
    <p>{{ report_date }} · Generated automatically</p>
  </div>

  <div class="summary-bar">
    <div class="stat">
      <div class="value">{{ orders|length }}</div>
      <div class="label">Total Orders</div>
    </div>
    <div class="stat">
      <div class="value">${{ "%.2f"|format(total_revenue) }}</div>
      <div class="label">Total Revenue</div>
    </div>
    <div class="stat">
      <div class="value">{{ total_items }}</div>
      <div class="label">Items Sold</div>
    </div>
  </div>

  <div class="section">
    <h2>Order Details</h2>
    <table>
      <thead>
        <tr>
          <th>Order ID</th>
          <th>Customer</th>
          <th>Items</th>
          <th>Total</th>
        </tr>
      </thead>
      <tbody>
        {% for order in orders %}
        <tr>
          <td><strong>#{{ order.order_id }}</strong></td>
          <td>{{ order.customer_name }}</td>
          <td>
            {% for item in order.items %}
              {{ item.quantity }}× {{ item.product }}{% if not loop.last %}, {% endif %}
            {% endfor %}
          </td>
          <td>${{ "%.2f"|format(order.total) }}</td>
        </tr>
        {% endfor %}
        <tr class="total-row">
          <td colspan="3">Grand Total</td>
          <td>${{ "%.2f"|format(total_revenue) }}</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="footer">
    This is an automated summary from VeggieBot · Do not reply to this email
  </div>
</div>
</body>
</html>
"""

jinja_env = Environment(loader=BaseLoader())
_template = jinja_env.from_string(EMAIL_TEMPLATE)


# ─── Email sender ─────────────────────────────────────────────────────────────

async def send_daily_summary(
    recipient_email: str,
    recipient_name: str,
    orders: List[Order],
    report_date: str = None,
) -> bool:
    """
    Render and send a daily order summary email.
    Returns True on success, False on failure.
    """
    if report_date is None:
        report_date = date.today().strftime("%B %d, %Y")

    total_revenue = sum(o.total for o in orders)
    total_items = sum(item.quantity for o in orders for item in o.items)

    html_body = _template.render(
        orders=orders,
        report_date=report_date,
        total_revenue=total_revenue,
        total_items=total_items,
        recipient_name=recipient_name,
    )

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"🥦 VeggieBot Daily Summary — {report_date}"
    msg["From"] = f"{settings.email_from_name} <{settings.email_from}>"
    msg["To"] = recipient_email

    # Plain text fallback
    plain = (
        f"VeggieBot Daily Summary — {report_date}\n\n"
        f"Total Orders: {len(orders)}\n"
        f"Total Revenue: ${total_revenue:.2f}\n\n"
        "Please view this email in an HTML-capable client for full details."
    )
    msg.attach(MIMEText(plain, "plain"))
    msg.attach(MIMEText(html_body, "html"))

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_username,
            password=settings.smtp_password,
            start_tls=True,
        )
        logger.info(f"Summary email sent to {recipient_email} ({len(orders)} orders)")
        return True
    except Exception as exc:
        logger.error(f"Failed to send email to {recipient_email}: {exc}")
        return False
