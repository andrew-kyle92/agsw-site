import logging

from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone
from django.urls import reverse

from apps.inquiries.models import (
    Inquiry,
    InquirySettings,
)

logger = logging.getLogger(__name__)


def get_notification_recipient(site):
    if site is None:
        return ""

    config = InquirySettings.for_site(site)

    if not config.notifications_enabled:
        return ""

    return config.notification_email


def send_inquiry_notification(*, inquiry_id, recipient):
    inquiry = Inquiry.objects.filter(
        pk=inquiry_id,
        notification_status=Inquiry.NotificationStatus.PENDING,
    ).first()

    if inquiry is None:
        return

    subject = (
        f"New website {inquiry.get_kind_display().lower()}"
    )

    body = (
        "A new inquiry has been received through the website.\n\n"
        f"Reference: {inquiry.reference}\n"
        f"Type: {inquiry.get_kind_display()}\n\n"
        "Please sign in to the administration interface "
        "to review the submission"
    )

    admin_origin = settings.INQUIRY_ADMIN_ORIGIN.rstrip("/")

    if admin_origin:
        detail_path = reverse(
            "inquiries_admin:detail",
            kwargs={
                "reference": inquiry.reference,
            },
        )

        body += (
            f"\n\nReview inquiry:\n"
            f"{admin_origin}{detail_path}"
        )

    try:
        email = EmailMessage(
            subject=subject,
            body=body,
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[recipient],
        )

        if email.send() != 1:
            raise RuntimeError(
                "Email backend did not accept the notification."
            )

    except Exception as exc:
        Inquiry.objects.filter(
            pk=inquiry_id,
        ).update(
            notification_status=Inquiry.NotificationStatus.FAILED,
            notification_sent_at=None
        )

        logger.warning(
            "Inquiry notification failed: reference=%s error=%s",
            inquiry.reference,
            type(exc).__name__,
        )

        return

    Inquiry.objects.filter(
        pk=inquiry_id,
    ).update(
        notification_status=Inquiry.NotificationStatus.SENT,
        notification_sent_at=timezone.now(),
    )
