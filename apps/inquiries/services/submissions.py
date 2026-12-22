from django.db import transaction

from apps.inquiries.models import Inquiry
from apps.inquiries.services.notifications import (
    get_notification_recipient,
    send_inquiry_notification,
)


@transaction.atomic
def create_inquiry(*, form, source_page, site=None):
    """
    Create an inquiry from a validated public form.
    """

    if not form.is_bound or not form.is_valid():
        raise ValueError(
            "A valid, bound inquiry form is required."
        )

    if source_page.pk is None:
        raise ValueError(
            "The source page must be saved."
        )

    inquiry = form.save(commit=False)

    inquiry.source_page = source_page
    inquiry.status = Inquiry.Status.NEW

    if inquiry.insurance_product_id:
        inquiry.insurance_product_title = (
            inquiry.insurance_product.title
        )
    else:
        inquiry.insurance_product_title = ""

    recipient = get_notification_recipient(site)

    if recipient:
        inquiry.notification_status = (
            Inquiry.NotificationStatus.PENDING
        )
    else:
        inquiry.notification_status = (
            Inquiry.NotificationStatus.NOT_REQUESTED
        )

    inquiry.full_clean()
    inquiry.save()

    if recipient:
        inquiry_id = inquiry.pk

        def notify():
            send_inquiry_notification(
                inquiry_id=inquiry_id,
                recipient=recipient,
            )

        transaction.on_commit(
            notify,
            robust=True,
        )

    return inquiry
