from django.test import TestCase

from wagtail.models import (
    Page,
    PageViewRestriction,
    Site,
)

from apps.inquiries.forms import QuoteRequestForm
from apps.inquiries.selectors import (
    get_available_insurance_products,
)
from apps.insurance.models import (
    InsuranceIndexPage,
    InsuranceProductPage,
)


class InsuranceProductSelectorTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.site = Site.objects.get(
            is_default_site=True,
        )

        home_page = cls.site.root_page.specific

        cls.insurance_index = InsuranceIndexPage(
            title="Test Insurance",
            slug="inquiry-test-insurance",
            introduction="Explore available coverage.",
            live=True,
        )

        home_page.add_child(
            instance=cls.insurance_index,
        )

        cls.live_product = cls.create_product(
            title="Auto Insurance",
            slug="auto",
            live=True,
        )

        cls.draft_product = cls.create_product(
            title="Home Insurance",
            slug="home",
            live=False,
        )

        cls.private_product = cls.create_product(
            title="Private Insurance",
            slug="private",
            live=True,
        )

        PageViewRestriction.objects.create(
            page=cls.private_product,
            restriction_type=PageViewRestriction.LOGIN,
        )

        other_root = Page(
            title="Other site",
            slug="inquiry-test-other-site",
        )

        Page.get_first_root_node().add_child(
            instance=other_root,
        )

        cls.other_site = Site.objects.create(
            hostname="other.example.com",
            root_page=other_root,
            is_default_site=False,
        )

    @classmethod
    def create_product(cls, *, title, slug, live):
        product = InsuranceProductPage(
            title=title,
            slug=slug,
            summary="Test insurance coverage.",
            body="<p>Test coverage information.</p>",
            coverage_heading="Coverage options",
            icon="auto",
            live=live,
        )

        cls.insurance_index.add_child(
            instance=product,
        )

        return product

    def get_form_data(self, product):
        return {
            "full_name": "Test Customer",
            "email": "customer@example.com",
            "phone": "",
            "message": "",
            "insurance_product": product.pk,
        }

    def test_selector_includes_published_product(self):
        products = get_available_insurance_products(
            self.site,
        )

        self.assertIn(self.live_product, products)

    def test_selector_excludes_draft_product(self):
        products = get_available_insurance_products(
            self.site,
        )

        self.assertNotIn(self.draft_product, products)

    def test_selector_excludes_private_product(self):
        products = get_available_insurance_products(
            self.site,
        )

        self.assertNotIn(self.private_product, products)

    def test_form_accepts_available_product(self):
        form = QuoteRequestForm(
            site=self.site,
            data=self.get_form_data(self.live_product),
        )

        self.assertTrue(form.is_valid(), form.errors)

        self.assertEqual(
            form.cleaned_data["insurance_product"],
            self.live_product,
        )

    def test_form_rejects_draft_product(self):
        form = QuoteRequestForm(
            site=self.site,
            data=self.get_form_data(self.draft_product),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("insurance_product", form.errors)

    def test_form_rejects_private_product(self):
        form = QuoteRequestForm(
            site=self.site,
            data=self.get_form_data(self.private_product),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("insurance_product", form.errors)

    def test_form_rejects_product_from_different_site(self):
        form = QuoteRequestForm(
            site=self.other_site,
            data=self.get_form_data(self.live_product),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("insurance_product", form.errors)

    def test_unpublished_index_excludes_products(self):
        InsuranceIndexPage.objects.filter(
            pk=self.insurance_index.pk,
        ).update(live=False)

        products = get_available_insurance_products(
            self.site,
        )

        self.assertNotIn(self.live_product, products)
