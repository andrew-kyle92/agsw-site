from django.test import TestCase

from wagtail.test.utils import WagtailPageTestCase

from home.models import HomePage, FAQ
from apps.insurance.models import (
    InsuranceIndexPage,
    InsuranceProductPage,
)


class InsurancePageTests(WagtailPageTestCase):

    @classmethod
    def setUpTestData(cls):
        cls.home = HomePage.objects.get()

        cls.insurance_index = InsuranceIndexPage(
            title="Insurance",
            slug="insurance",
            live=False,
        )

        cls.home.add_child(instance=cls.insurance_index)

        cls.insurance_index.save_revision().publish()

        cls.featured_product = InsuranceProductPage(
            title="Auto Insurance",
            slug="auto",
            summary="Explore your auto coverage options.",
            featured_on_homepage=True,
            live=False,
        )

        cls.insurance_index.add_child(
            instance=cls.featured_product,
        )

        cls.featured_product.save_revision().publish()

        cls.non_featured_product = InsuranceProductPage(
            title="Business Insurance",
            slug="business",
            summary="Explore your business coverage options.",
            featured_on_homepage=False,
            live=False,
        )

        cls.insurance_index.add_child(
            instance=cls.non_featured_product,
        )

        cls.non_featured_product.save_revision().publish()

        cls.draft_product = InsuranceProductPage(
            title="Draft Insurance",
            slug="draft",
            summary="Unpublished insurance offering.",
            live=False,
        )

        cls.insurance_index.add_child(
            instance=cls.draft_product,
        )

        cls.draft_product.save_revision().publish()

    def test_page_hierarchy(self):
        self.assertCanCreateAt(
            HomePage,
            InsuranceIndexPage,
        )

        self.assertCanCreateAt(
            InsuranceIndexPage,
            InsuranceProductPage,
        )

        self.assertCanNotCreateAt(
            HomePage,
            InsuranceProductPage,
        )

    def test_index_displays_published_products(self):
        response = self.client.get("/insurance/")

        self.assertEqual(response.status_code, 200)

        self.assertContains(response, "Auto Insurance")
        self.assertContains(response, "Business Insurance")
        self.assertNotContains(response, "Draft Insurance")

    def test_product_detail_page_renders(self):
        response = self.client.get("/insurance/auto/")

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "insurance/product_page.html",
        )

    def test_homepage_displays_active_faqs(self):
        FAQ.objects.create(
            question="What does a brokerage do?",
            answer="<p>A brokerage helps explore coverage.</p>",
            is_active=True,
        )

        FAQ.objects.create(
            question="Inactive question",
            answer="<p>Inactive answer.</p>",
            is_active=False,
        )

        response = self.client.get("/")

        self.assertContains(
            response,
            "What does a brokerage do?",
        )

        self.assertNotContains(
            response,
            "Inactive question",
        )
