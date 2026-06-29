"""
Email Router — /api/email
"""

import logging
from datetime import date

from fastapi import APIRouter, HTTPException
from app.models.schemas import EmailSummaryRequest, EmailSummaryResponse
from app.services.email_service import send_daily_summary

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/email", tags=["Email Automation"])


@router.post("/summary", response_model=EmailSummaryResponse)
async def send_order_summary(request: EmailSummaryRequest):
    """
    Send a daily order summary email to the specified recipient.
    Renders a rich HTML email with order table, totals, and stats.
    """
    report_date = request.date or date.today().strftime("%B %d, %Y")

    total_revenue = sum(order.total for order in request.orders)
    orders_count = len(request.orders)

    success = await send_daily_summary(
        recipient_email=str(request.recipient_email),
        recipient_name=request.recipient_name,
        orders=request.orders,
        report_date=report_date,
    )

    if not success:
        raise HTTPException(
            status_code=502,
            detail="Failed to send email. Check SMTP configuration and logs.",
        )

    return EmailSummaryResponse(
        success=True,
        message=f"Summary email sent to {request.recipient_email}",
        orders_count=orders_count,
        total_revenue=total_revenue,
    )
