from ipaddress import ip_address

from django.conf import settings


def normalize_ip(value):
    if not value:
        return None

    try:
        return str(ip_address(value.strip()))

    except ValueError:
        return None


def get_client_ip(request):
    remote_ip = normalize_ip(
        request.META.get("REMOTE_ADDR")
    )

    trusted_proxies = getattr(
        settings,
        "TRUSTED_PROXY_IPS",
        (),
    )

    if remote_ip and remote_ip in trusted_proxies:
        forwarded_ip = normalize_ip(
            request.META.get("HTTP_X_REAL_IP")
        )

        if forwarded_ip:
            return forwarded_ip

    return remote_ip or "unknown"
