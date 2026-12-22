from unittest.mock import patch
from django.test import Client, TestCase, override_settings

from wagtail.models import Site

from apps.inquiries.models import Inquiry
from apps.insurance.models import (
    InsuranceIndexPage,
    InsuranceProductPage,
)
from home.models import ContactPage, QuoteRequestPage


class InquiryPageTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.site = Site.objects.get(
            is_default_site=True,
        )

        home_page = cls.site.root_page.specific

        cls.contact_page = home_page.add_child(
            instance=ContactPage(
                title="Contact",
                slug="test-contact",
                introduction="Contact our team.",
                contact_heading="Contact information",
                live=True,
            ),
        )

        cls.quote_page = home_page.add_child(
            instance=QuoteRequestPage(
                title="Request a Quote",
                slug="test-request-a-quote",
                introduction="Tell us how we can help.",
                live=True,
            ),
        )

        cls.insurance_index = home_page.add_child(
            instance=InsuranceIndexPage(
                title="Insurance",
                slug="test-insurance",
                introduction="Explore insurance coverage.",
                live=True,
            ),
        )

        cls.product = cls.insurance_index.add_child(
            instance=InsuranceProductPage(
                title="Auto Insurance",
                slug="auto-insurance",
                summary="Auto insurance coverage.",
                body="<p>Auto coverage information.</p>",
                coverage_heading="Coverage options",
                icon="auto",
                live=True,
            ),
        )

    def get_contact_data(self, **overrides):
        data = {
            "full_name": "Test Customer",
            "email": "customer@example.com",
            "phone": "",
            "message": "I would like more information.",
        }

        data.update(overrides)

        return data

    def test_contact_page_renders_form(self):
        response = self.client.get(
            self.contact_page.url,
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("inquiry_form", response.context)

    def test_valid_contact_submission_creates_inquiry(self):
        response = self.client.post(
            self.contact_page.url,
            data=self.get_contact_data(),
        )

        self.assertEqual(response.status_code, 302)

        inquiry = Inquiry.objects.get()

        self.assertEqual(
            inquiry.kind,
            Inquiry.Kind.GENERAL,
        )

        self.assertEqual(
            inquiry.source_page_id,
            self.contact_page.pk,
        )

    def test_invalid_submission_does_not_create_inquiry(self):
        response = self.client.post(
            self.contact_page.url,
            data=self.get_contact_data(
                email="invalid-email",
            ),
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "email",
            response.context["inquiry_form"].errors,
        )

        self.assertFalse(Inquiry.objects.exists())

    def test_successful_submission_displays_confirmation(self):
        response = self.client.post(
            self.contact_page.url,
            data=self.get_contact_data(),
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            response.context["inquiry_submitted"],
        )

    def test_refresh_does_not_create_duplicate_inquiry(self):
        self.client.post(
            self.contact_page.url,
            data=self.get_contact_data(),
            follow=True,
        )

        response = self.client.get(
            self.contact_page.url,
        )

        self.assertEqual(Inquiry.objects.count(), 1)

        self.assertFalse(
            response.context["inquiry_submitted"],
        )

    def test_quote_page_preselects_valid_product(self):
        response = self.client.get(
            self.quote_page.url,
            {"product": self.product.pk},
        )

        form = response.context["inquiry_form"]

        self.assertEqual(
            form.initial.get("insurance_product"),
            self.product.pk,
        )

    def test_invalid_product_preselection_is_ignored(self):
        response = self.client.get(
            self.quote_page.url,
            {"product": "invalid"},
        )

        form = response.context["inquiry_form"]

        self.assertIsNone(
            form.initial.get("insurance_product"),
        )

    def test_quote_submission_captures_product_snapshot(self):
        data = self.get_contact_data(
            insurance_product=self.product.pk,
            message="",
        )

        response = self.client.post(
            self.quote_page.url,
            data=data,
        )

        self.assertEqual(response.status_code, 302)

        inquiry = Inquiry.objects.get()

        self.assertEqual(
            inquiry.kind,
            Inquiry.Kind.QUOTE,
        )

        self.assertEqual(
            inquiry.insurance_product_id,
            self.product.pk,
        )

        self.assertEqual(
            inquiry.insurance_product_title,
            self.product.title,
        )

    def test_submission_requires_csrf_token(self):
        client = Client(
            enforce_csrf_checks=True,
        )

        response = client.post(
            self.contact_page.url,
            data=self.get_contact_data(),
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Inquiry.objects.exists())

    def test_form_page_disables_caching(self):
        response = self.client.get(
            self.contact_page.url,
        )

        self.assertIn(
            "no-store",
            response["Cache-Control"],
        )

    def test_honeypot_prevents_submission(self):
        response = self.client.post(
            self.contact_page.url,
            data=self.get_contact_data(
                company_website="https://example.com",
            ),
        )

        self.assertEqual(response.status_code, 200)

        self.assertTrue(
            response.context["inquiry_form"].non_field_errors(),
        )

        self.assertFalse(
            Inquiry.objects.exists(),
        )


    @override_settings(
        INQUIRY_RATE_LIMIT=2,
        INQUIRY_RATE_WINDOW_SECONDS=600,
    )
    @patch(
        "apps.inquiries.services.rate_limits.time.time",
        return_value=1200,
    )
    def test_excessive_submissions_are_blocked(self, mock_time):
        for _ in range(2):
            response = self.client.post(
                self.contact_page.url,
                data=self.get_contact_data(),
            )

            self.assertEqual(
                response.status_code,
                302,
            )

        response = self.client.post(
            self.contact_page.url,
            data=self.get_contact_data(),
        )

        self.assertEqual(
            response.status_code,
            429,
        )

        self.assertIn(
            "Retry-After",
            response.headers,
        )

        self.assertEqual(
            Inquiry.objects.count(),
            2,
        )
