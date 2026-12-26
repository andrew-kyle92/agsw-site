from django.conf import settings
from django.http import Http404, HttpResponse
from django.views.decorators.http import require_safe
from django.views.decorators.cache import cache_control
from django.urls import reverse

from wagtail.contrib.sitemaps.views import sitemap
from wagtail.models import Site


@require_safe
@cache_control(public=True, max_age=300)
def sitemap_view(request):
    if not settings.SITE_INDEXING_ENABLED:
        raise Http404

    return sitemap(request)


@require_safe
@cache_control(public=True, max_age=300)
def robots_txt(request):
    lines = [
        "User-agent: *",
        "Disallow: /admin/",
        "Disallow: /django-admin/",
    ]

    if settings.SITE_INDEXING_ENABLED:
        site = Site.find_for_request(request)

        if site:
            sitemap_url = (
                f"{site.root_url.rstrip('/')}"
                f"{reverse('sitemap')}"
            )

            lines.extend([
                "",
                f"Sitemap: {sitemap_url}",
            ])

    return HttpResponse(
        "\n".join(lines) + "\n",
        content_type="text/plain",
    )
