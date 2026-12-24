from django.db import models

from modelcluster.fields import ParentalKey

from wagtail.admin.panels import (
    FieldPanel,
    InlinePanel,
    MultiFieldPanel,
)

from wagtail.fields import RichTextField
from wagtail.models import Page, Orderable
from wagtail.snippets.models import register_snippet


class HomePage(Page):
    template = "website/home_page.html"

    max_count = 1

    subpage_types = [
        "home.QuoteRequestPage",
        "home.AboutPage",
        "home.ContactPage",
        "insurance.InsuranceIndexPage",
    ]

    # Hero
    hero_eyebrow = models.CharField(
        max_length=100,
        blank=True,
        default="Insurance made personal",
    )

    hero_heading = models.CharField(
        max_length=150,
        default="Protect what matters",
    )

    hero_emphasis = models.CharField(
        max_length=100,
        blank=True,
        default="most.",
    )

    hero_description = models.TextField(
        blank=True,
        default=(
            "Explore insurance options designed around your "
            "home, your family, and your next chapter."
        ),
    )

    hero_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    hero_cta_label = models.CharField(
        max_length=50,
        default="Start a quote",
    )

    # Coverage
    coverage_heading = models.CharField(
        max_length=150,
        default="Insurance for real life.",
    )

    coverage_description = models.TextField(
        blank=True,
        default=(
            "From the place you call home to the business "
            "you've built, explore your coverage options."
        )
    )

    # About
    about_heading = models.CharField(
        max_length=150,
        default="Expertise with a human touch.",
    )

    about_description = RichTextField(
        blank=True,
        features=["bold", "italic", "link"],
        default=(
            "<p>Insurance can feel complicated. "
            "It doesn't have to.</p>"
        )
    )

    about_image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    # Getting started
    process_heading = models.CharField(
        max_length=150,
        default="Simple by design."
    )

    process_description = models.TextField(
        blank=True,
        default=(
            "Take the first step toward a conversation "
            "about coverage."
        ),
    )

    # Frequently asked questions
    faq_heading = models.CharField(
        max_length=150,
        default="A little more clarity.",
    )

    faq_description = models.TextField(
        blank=True,
        default="Start with the basics before your insurance conversation.",
    )

    # Call to action
    cta_heading = models.CharField(
        max_length=150,
        default="Let's find the right starting point.",
    )

    cta_description = models.TextField(
        blank=True,
        default="Tell us what you're looking to protect.",
    )

    cta_label = models.CharField(
        max_length=50,
        default="Get a quote",
    )

    quote_page = models.ForeignKey(
        "wagtailcore.Page",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
        help_text="Destination for the homepage quote buttons.",
    )

    content_panels = Page.content_panels + [
        MultiFieldPanel(
            [
                FieldPanel("hero_eyebrow"),
                FieldPanel("hero_heading"),
                FieldPanel("hero_emphasis"),
                FieldPanel("hero_description"),
                FieldPanel("hero_image"),
                FieldPanel("about_heading"),
            ],
            heading="Hero section",
        ),
        MultiFieldPanel(
            [
                FieldPanel("coverage_heading"),
                FieldPanel("coverage_description"),
            ],
            heading="Insurance section",
        ),
        MultiFieldPanel(
            [
                FieldPanel("about_heading"),
                FieldPanel("about_description"),
                FieldPanel("about_image"),
                InlinePanel(
                    "benefits",
                    label="Benefit",
                    max_num=3,
                )
            ],
            heading="About the brokerage"
        ),
        MultiFieldPanel(
            [
                FieldPanel("process_heading"),
                FieldPanel("process_description"),
                InlinePanel(
                    "process_steps",
                    label="Steps",
                    max_num=3,
                ),
            ],
            heading="Getting started",
        ),
        MultiFieldPanel(
            [
                FieldPanel("faq_heading"),
                FieldPanel("faq_description"),
            ],
            heading="Frequently asked questions",
        ),
        MultiFieldPanel(
            [
                FieldPanel("cta_heading"),
                FieldPanel("cta_description"),
                FieldPanel("cta_label"),
                FieldPanel("quote_page"),
            ],
            heading="Call to action",
        ),
    ]

    def get_context(self, request, *args, **kwargs):
        from apps.insurance.models import (
            InsuranceIndexPage,
            InsuranceProductPage,
        )

        context = super().get_context(request, *args, **kwargs)

        insurance_index = (
            InsuranceIndexPage.objects
            .child_of(self)
            .live()
            .public()
            .first()
        )

        featured_products = (
            insurance_index.get_products().filter(
                featured_on_homepage=True
            )
            if insurance_index
            else InsuranceProductPage.objects.none()
        )

        context.update({
            "insurance_index": insurance_index,
            "featured_products": featured_products,
            "faqs": FAQ.objects.filter(is_active=True)
        })

        return context


class HomePageBenefit(Orderable):
    page = ParentalKey(
        HomePage,
        on_delete=models.CASCADE,
        related_name="benefits",
    )

    heading = models.CharField(max_length=100)

    description = models.TextField(
        blank=True,
        max_length=300,
    )

    panels = [
        FieldPanel("heading"),
        FieldPanel("description"),
    ]

    def __str__(self):
        return self.heading


class HomePageProcessStep(Orderable):
    page = ParentalKey(
        HomePage,
        on_delete=models.CASCADE,
        related_name="process_steps",
    )

    heading = models.CharField(max_length=100)

    description = models.TextField(
        blank=True,
        max_length=300,
    )

    panels = [
        FieldPanel("heading"),
        FieldPanel("description"),
    ]

    def __str__(self):
        return self.heading


@register_snippet
class FAQ(models.Model):
    question = models.CharField(max_length=255)

    answer = RichTextField(
        features = ["bold", "italic", "ol", "ul", "link"],
    )

    sort_order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first",
    )

    is_active = models.BooleanField(default=True)

    panels = [
        FieldPanel("question"),
        FieldPanel("answer"),
        FieldPanel("sort_order"),
        FieldPanel("is_active"),
    ]

    class Meta:
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"
        ordering = ["sort_order", "pk"]

    def __str__(self):
        return self.question



class AboutPage(Page):
    template = "website/about_page.html"

    parent_page_types = ["home.HomePage"]
    subpage_types = []

    max_count = 1

    introduction = models.TextField(blank=True)

    image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    body = RichTextField(
        blank=True,
        features = ["h2", "h3", "bold", "italic", "ol", "ul", "link"],
    )

    team_heading = models.CharField(
        max_length=150,
        default="Meet out team",
    )

    team_description = models.TextField(blank=True)

    content_panels = Page.content_panels + [
        MultiFieldPanel(
            [
                FieldPanel("introduction"),
                FieldPanel("image"),
            ],
            heading="Introduction",
        ),
        FieldPanel("body"),
        MultiFieldPanel(
            [
                FieldPanel("team_heading"),
                FieldPanel("team_description"),
                InlinePanel(
                    "team_members",
                    label="Team member",
                ),
            ],
            heading="Our team"
        ),
    ]

    class Meta:
        verbose_name = "About page"


class AboutPageTeamMember(Orderable):
    page = ParentalKey(
        AboutPage,
        on_delete=models.CASCADE,
        related_name="team_members",
    )

    name = models.CharField(max_length=150)

    position = models.CharField(
        max_length=150,
        blank=True,
    )

    biography = models.TextField(blank=True)

    image = models.ForeignKey(
        "wagtailimages.Image",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="+",
    )

    panels = [
        FieldPanel("name"),
        FieldPanel("position"),
        FieldPanel("biography"),
        FieldPanel("image"),
    ]

    def __str__(self):
        return self.name


class ContactPage(Page):
    template = "website/contact_page.html"

    parent_page_types = ["home.HomePage"]
    subpage_types = []

    max_count = 1

    introduction = models.TextField(
        blank=True,
        default=(
            "Have a question about your insurance "
            "coverage? We'd love to hear from you."
        )
    )

    contact_heading = models.CharField(
        max_length=150,
        default="Get in touch",
    )

    body = RichTextField(
        blank=True,
        features = ["h2", "h3", "bold", "italic", "ol", "ul", "link"],
    )

    form_heading = models.CharField(
        max_length=120,
        default="Send us a message",
    )

    success_message = models.TextField(
        max_length=500,
        default=(
            "Thank you for contacting Asset Guard Southwest. "
            "A member of our team will be in touch."
        )
    )

    content_panels = Page.content_panels + [
        FieldPanel("introduction"),
        MultiFieldPanel(
            [
                FieldPanel("contact_heading"),
                FieldPanel("body"),
            ],
            heading="Contact information"
        ),
        FieldPanel("form_heading"),
        FieldPanel("success_message"),
    ]

    class Meta:
        verbose_name = "Contact page"

    def serve(self, request, *args, **kwargs):
        from apps.inquiries.forms import ContactInquiryForm
        from apps.inquiries.views import serve_inquiry_page

        return serve_inquiry_page(request, self, ContactInquiryForm)


class QuoteRequestPage(Page):
    template = "website/quote_request_page.html"

    parent_page_types = ["home.HomePage",]

    subpage_types = []

    max_count = 1

    introduction = models.TextField(blank=True)

    form_heading = models.CharField(
        max_length=120,
        default="Tell us how we can help",
    )

    success_message = models.TextField(
        max_length=500,
        default=(
            "Thank you for requesting a quote. "
            "Our team will contact you to discuss "
            "your insurance needs."
        ),
    )

    content_panels = Page.content_panels + [
        FieldPanel("introduction"),
        FieldPanel("form_heading"),
        FieldPanel("success_message"),
    ]

    def serve(self, request, *args, **kwargs):
        from wagtail.models import Site

        from apps.inquiries.forms import QuoteRequestForm
        from apps.inquiries.views import serve_inquiry_page

        site = Site.find_for_request(request)

        return serve_inquiry_page(
            request,
            self,
            QuoteRequestForm,
            form_kwargs={
                "site": site,
                "selected_product_id": request.GET.get("product"),
            },
        )
