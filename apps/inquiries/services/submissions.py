from django.db import transaction

from apps.inquiries.models import Inquiry


@transaction.atomic
def create_inquiry(*, form, source_page):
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

    inquiry.full_clean()
    inquiry.save()

    return inquiry
