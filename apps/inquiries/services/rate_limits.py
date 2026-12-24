import time

from datetime import datetime, timezone
from ipaddress import ip_address

from django.conf import settings
from django.db.models import F
from django.utils.crypto import salted_hmac

from apps.inquiries.models import InquiryRateLimitBucket
from apps.core.client_ip import get_client_ip


def get_client_address(request):
    raw_address = request.META.get(
        "REMOTE_ADDR",
        ""
    )

    try:
        address = ip_address(raw_address)
    except ValueError:
        return "unknown"

    return str(address)


def consume_submission_attempt(request, *, now=None):
    """
    Consume one submission attempt.

    Return None when another submission is allowed,
    or the remaining wait time in seconds when blocked.
    """

    limit = settings.INQUIRY_RATE_LIMIT
    window_seconds = settings.INQUIRY_RATE_WINDOW_SECONDS

    timestamp = int(
        time.time() if now is None else now
    )

    window_start = (
        timestamp // window_seconds
    ) * window_seconds

    window_end = window_start + window_seconds

    address = get_client_ip(request)

    key = salted_hmac(
        "inquiries.rate-limit",
        f"{window_seconds}:{window_start}:{address}",
        algorithm="sha256",
    ).hexdigest()

    InquiryRateLimitBucket.objects.get_or_create(
        pk=key,
        defaults={
            "expires_at": datetime.fromtimestamp(
                window_end,
                tz=timezone.utc,
            ),
        },
    )

    updated = InquiryRateLimitBucket.objects.filter(
        pk=key,
        attempts__lt=limit,
    ).update(
        attempts=F("attempts") + 1,
    )

    if updated:
        return None

    return max(
        1,
        window_end - timestamp,
    )
