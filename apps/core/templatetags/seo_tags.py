import json
import logging
from urllib.parse import urljoin

from django import template
from django.conf import settings
from django.utils.safestring import mark_safe

from wagtail.images.models import SourceImageIOError
from wagtail.models import Site

from apps.core.models import SEOSettings


register = template.Library()
logger = logging.getLogger(__name__)


def serialize_json_ld(data):
    """
    Safely serialize structured data for an HTML script element.
    """
    result = json.dumps(data, ensure_ascii=True)

    return mark_safe(
        result
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


@register.simple_tag(takes_context=True)
def get_seo(context):
    request = context.get("request")
    page = context.get("page")

    site = (
        Site.find_for_request(request)
        if request is not None
        else None
    )

    site_name = (
        site.site_name
        if site and site.site_name
        else "Asset Guard Southwest"
    )

    site_settings = (
        SEOSettings.for_site(site)
        if site
        else None
    )

    is_homepage = bool(
        page
        and site
        and page.pk == site.root_page_id
    )

    is_preview = bool(
        getattr(request, "is_preview", False)
    )

    # Page title.
    title = site_name

    if page:
        custom_title = page.seo_title.strip()

        if custom_title:
            title = custom_title
        elif not is_homepage:
            title = f"{page.title} | {site_name}"

    # Page description.
    description = (
        page.search_description.strip()
        if page
        else ""
    )

    if not description and site_settings:
        description = site_settings.default_description

    # Canonical URL.
    canonical_url = (
        page.get_full_url(request=request)
        if page
        else None
    )

    # Search engine indexing.
    indexable = bool(
        settings.SITE_INDEXING_ENABLED
        and page
        and page.live
        and canonical_url
        and not is_preview
    )

    # Social sharing image.
    social_image_url = None
    social_image_alt = None

    if site_settings and site_settings.social_image:
        try:
            image = site_settings.social_image

            rendition = image.get_rendition(
                "fill-1200x630|format-jpeg"
            )

            base_url = (
                canonical_url
                or f"{site.root_url}/"
            )

            social_image_url = urljoin(
                base_url,
                rendition.url,
            )

            social_image_alt = image.title

        except SourceImageIOError:
            logger.warning(
                "Unable to generate SEO social image rendition."
            )

    # Organization structured data on the homepage.
    organization_json = None

    if is_homepage and canonical_url:
        organization_json = serialize_json_ld({
            "@context": "https://schema.org",
            "@type": "Organization",
            "name": site_name,
            "url": canonical_url,
        })

    return {
        "title": title,
        "site_name": site_name,
        "description": description,
        "canonical_url": canonical_url,
        "indexable": indexable,
        "social_image_url": social_image_url,
        "social_image_alt": social_image_alt,
        "organization_json": organization_json,
    }
