from django.db import models

from modelcluster.fields import ParentalKey

from wagtail.admin.panels import (
    FieldPanel,
    InlinePanel,
    MultiFieldPanel,
)
from wagtail.fields import RichTextField
from wagtail.models import Page, Orderable
from wagtail.search import index


class InsuranceIndexPage(Page):
    template = "insurance/index_page.html"

    parent_page_types = ["home.HomePage"]
    subpage_types = ["insurance.InsuranceProductPage"]

    max_count = 1

    introduction = models.TextField(blank=True)

    content_panels = Page.content_panels + [
        FieldPanel("introduction"),
    ]

    def get_products(self):
        return (
            InsuranceProductPage.objects
            .child_of(self)
            .live()
            .public()
            .order_by("path")
        )

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)

        context["products"] = self.get_products()

        return context


class InsuranceProductPage(Page):

    class CoverageIcon(models.TextChoices):
        SHIELD = "shield", "General coverage"
        HOME = "home", "Homeowners"
        AUTO = "auto", "Auto"
        RENTERS = "renters", "Renters"
        BUSINESS = "business", "Business"

    @property
    def icon_name(self):
        icon_mapping = {
            self.CoverageIcon.SHIELD: "shield-check",
            self.CoverageIcon.HOME: "house",
            self.CoverageIcon.AUTO: "car",
            self.CoverageIcon.RENTERS: "key-round",
            self.CoverageIcon.BUSINESS: "briefcase-business",
        }

        return icon_mapping.get(self.icon, "shield-check")

    template = "insurance/product_page.html"

    parent_page_types = ["insurance.InsuranceIndexPage"]
    subpage_types = []

    # Summary and card appearance
    summary = models.CharField(max_length=255)

    icon = models.CharField(
        max_length=30,
        choices=CoverageIcon.choices,
        default=CoverageIcon.SHIELD,
    )

    featured_on_homepage = models.BooleanField(
        default=True,
        help_text=(
            "Display this insurance product in the "
            "homepage coverage section."
        ),
    )

    # Detail page content
    image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    body = RichTextField(
        blank=True,
        features=["h2", "h3", "bold", "italic", "ol", "ul", "link"],
    )

    coverage_heading = models.CharField(
        max_length=150,
        default="Coverage considerations",
    )

    content_panels = Page.content_panels + [
        MultiFieldPanel(
            [
                FieldPanel("summary"),
                FieldPanel("icon"),
                FieldPanel("featured_on_homepage"),
            ],
            heading="Product overview",
        ),
        MultiFieldPanel(
            [
                FieldPanel("image"),
                FieldPanel("body"),
            ],
            heading="Page content",
        ),
        MultiFieldPanel(
            [
                FieldPanel("coverage_heading"),
                InlinePanel(
                    "coverage_items",
                    label="Coverage item",
                ),
            ],
            heading="Coverage details",
        ),
    ]

    search_fields = Page.search_fields + [
        index.SearchField("summary"),
        index.SearchField("body"),
    ]

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)

        insurance_index = self.get_parent().specific
        home_page = insurance_index.get_parent().specific

        context["insurance_index"] = insurance_index
        context["home_page"] = home_page.quote_page

        return context

    class Meta:
        verbose_name = "Insurance product"


class InsuranceCoverageItem(Orderable):
    page = ParentalKey(
        InsuranceProductPage,
        on_delete=models.CASCADE,
        related_name="coverage_items",
    )

    heading = models.CharField(max_length=255)

    description = models.TextField(blank=True)

    panels = [
        FieldPanel("heading"),
        FieldPanel("description"),
    ]

    def __str__(self):
        return self.heading
