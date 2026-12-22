from django.db import models

from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from wagtail.contrib.settings.models import (
    BaseSiteSetting,
    register_setting,
)
from wagtail.images import get_image_model_string


@register_setting(icon="site")
class BusinessSettings(BaseSiteSetting):
    # Branding
    business_name = models.CharField(max_length=150, default='Asset Guard SW Insurance')
    tagline = models.CharField(max_length=255, blank=True)
    logo = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    # Contact information
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=30, blank=True)
    address = models.TextField(blank=True)
    office_hours = models.TextField(blank=True)

    # Social Media
    facebook_url = models.URLField(blank=True)
    instagram_url = models.URLField(blank=True)
    tiktok_url = models.URLField(blank=True)
    linkedin_url = models.URLField(blank=True)

    # Footer
    footer_description = models.TextField(blank=True)

    panels = [
        MultiFieldPanel(
            [
                FieldPanel("business_name"),
                FieldPanel("tagline"),
                FieldPanel("logo"),
            ],
            heading="Branding",
        ),
        MultiFieldPanel(
            [
                FieldPanel("email"),
                FieldPanel("phone"),
                FieldPanel("address"),
                FieldPanel("office_hours"),
            ],
            heading="Contact Information",
        ),
        MultiFieldPanel(
            [
                FieldPanel("facebook_url"),
                FieldPanel("instagram_url"),
                FieldPanel("tiktok_url"),
                FieldPanel("linkedin_url"),
            ],
            heading="Social Media",
        ),
        MultiFieldPanel(
            [
                FieldPanel('footer_description'),
            ],
            heading="Footer",
        ),
    ]

    class Meta:
        verbose_name = "Business Information"


@register_setting
class SEOSettings(BaseSiteSetting):
    default_description = models.CharField(
        max_length=255,
        blank=True,
        help_text=(
            "Fallback description for pages without "
            "a custom search description."
        ),
    )

    social_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text=(
            "Default image used when sharing website with "
            "pages on social media. Recommended size: 1200 x 630."
        ),
    )

    panels = [
        FieldPanel("default_description"),
        FieldPanel("social_image"),
    ]

    class Meta:
        verbose_name = "SEO and social sharing"
