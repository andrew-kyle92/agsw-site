from unittest.mock import patch

from django.test import Client, TestCase, override_settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.urls import reverse
from django.utils.html import escape

from wagtail.models import Site

from apps.inquiries.models import Inquiry, InquirySettings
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

    def test_inquiry_submission_requires_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        for page in (self.contact_page, self.quote_page):
            with self.subTest(page=page.slug):
                response = client.post(
                    page.url,
                    {
                        "full_name": "Test Customer",
                        "email": "customer@example.com",
                        "message": "I would like more information.",
                    },
                )

                self.assertEqual(response.status_code, 403)

        self.assertFalse(Inquiry.objects.exists())

    @override_settings(
        EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
        DEFAULT_FROM_EMAIL="website@example.com",
        INQUIRY_ADMIN_ORIGIN="https://brokerage.example",
    )
    def test_complete_quote_inquiry_workflow(self):
        inquiry_settings = InquirySettings.for_site(self.site)
        inquiry_settings.notifications_enabled = True
        inquiry_settings.notification_email = "inquiries@example.com"
        inquiry_settings.save()

        visitor = Client(enforce_csrf_checks=True)

        # 1. Load the public quote form.
        response = visitor.get(self.quote_page.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

        csrf_token = str(response.context["csrf_token"])

        customer_message = '<script>alert("inquiry-test")</script>'

        payload = {
            "csrfmiddlewaretoken": csrf_token,
            "full_name": "Integration Test Customer",
            "email": "customer@example.com",
            "phone": "5205550100",
            "insurance_product": self.product.pk,
            "message": customer_message,
            "company_website": "",
        }

        # 2. Submit the inquiry and execute its notification callback.
        with self.captureOnCommitCallbacks(execute=True):
            response = visitor.post(
                self.quote_page.url,
                payload,
                follow=True,
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.redirect_chain)
        self.assertTrue(response.context["inquiry_submitted"])
        self.assertEqual(Inquiry.objects.count(), 1)

        # 3. Verify the stored inquiry.
        inquiry = Inquiry.objects.get()

        self.assertEqual(inquiry.kind, Inquiry.Kind.QUOTE)
        self.assertEqual(inquiry.status, Inquiry.Status.NEW)
        self.assertEqual(inquiry.email, payload["email"])
        self.assertEqual(inquiry.source_page_id, self.quote_page.pk)
        self.assertEqual(inquiry.insurance_product_id, self.product.pk)
        self.assertEqual(
            inquiry.insurance_product_title,
            self.product.title,
        )

        # 4. Verify the notification.
        self.assertEqual(
            inquiry.notification_status,
            Inquiry.NotificationStatus.SENT,
        )
        self.assertIsNotNone(inquiry.notification_sent_at)
        self.assertEqual(len(mail.outbox), 1)

        notification = mail.outbox[0]

        detail_url = reverse(
            "inquiries_admin:detail",
            kwargs={"reference": inquiry.reference},
        )

        self.assertEqual(
            notification.to,
            ["inquiries@example.com"],
        )
        self.assertIn(
            f"https://brokerage.example{detail_url}",
            notification.body,
        )

        # The notification must not expose customer information.
        for private_value in (
                payload["full_name"],
                payload["email"],
                payload["phone"],
                payload["message"],
        ):
            self.assertNotIn(private_value, notification.body)
            self.assertNotIn(private_value, notification.subject)

        # 5. Refreshing the page must not submit another inquiry.
        response = visitor.get(self.quote_page.url)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["inquiry_submitted"])
        self.assertEqual(Inquiry.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

        # 6. Anonymous visitors cannot access the staff interface.
        response = visitor.get(detail_url)

        self.assertEqual(response.status_code, 302)

        # 7. Create a staff user with read-only inquiry permissions.
        viewer = get_user_model().objects.create_user(
            username="inquiry-viewer",
            is_staff=True,
        )

        viewer.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="wagtailadmin",
                codename="access_admin",
            ),
            Permission.objects.get(
                content_type__app_label="inquiries",
                codename="view_inquiry",
            ),
        )

        viewer_client = Client()
        viewer_client.force_login(viewer)

        response = viewer_client.get(detail_url)

        self.assertEqual(response.status_code, 200)

        # Stored customer content must be escaped.
        self.assertContains(response, escape(customer_message))
        self.assertNotContains(response, customer_message)

        # A read-only user cannot change the inquiry status.
        response = viewer_client.post(
            detail_url,
            {"status": Inquiry.Status.IN_PROGRESS},
        )

        self.assertEqual(response.status_code, 403)

        inquiry.refresh_from_db()
        self.assertEqual(inquiry.status, Inquiry.Status.NEW)

        # 8. Give the staff user permission to manage inquiries.
        viewer.user_permissions.add(
            Permission.objects.get(
                content_type__app_label="inquiries",
                codename="change_inquiry",
            ),
        )

        staff_client = Client(enforce_csrf_checks=True)
        staff_client.force_login(viewer)

        response = staff_client.get(detail_url)

        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response.headers["Cache-Control"])

        staff_csrf_token = str(response.context["csrf_token"])

        # Even authorized staff must provide a CSRF token.
        response = staff_client.post(
            detail_url,
            {"status": Inquiry.Status.IN_PROGRESS},
        )

        self.assertEqual(response.status_code, 403)

        # 9. Update the inquiry status.
        response = staff_client.post(
            detail_url,
            {
                "csrfmiddlewaretoken": staff_csrf_token,
                "status": Inquiry.Status.IN_PROGRESS,
            },
        )

        self.assertEqual(response.status_code, 302)

        inquiry.refresh_from_db()

        # 10. Verify the final state and original information.
        self.assertEqual(
            inquiry.status,
            Inquiry.Status.IN_PROGRESS,
        )
        self.assertEqual(inquiry.email, payload["email"])
        self.assertEqual(inquiry.message, customer_message)
        self.assertEqual(
            inquiry.insurance_product_title,
            self.product.title,
        )
        self.assertEqual(
            inquiry.notification_status,
            Inquiry.NotificationStatus.SENT,
        )
        self.assertEqual(len(mail.outbox), 1)

    def test_inquiry_preserves_deleted_insurance_product(self):
        original_title = self.product.title

        response = self.client.post(
            self.quote_page.url,
            {
                "full_name": "Test Customer",
                "email": "customer@example.com",
                "insurance_product": self.product.pk,
                "message": "I would like a quote.",
            },
        )

        self.assertEqual(response.status_code, 302)

        inquiry = Inquiry.objects.get()

        self.assertEqual(
            inquiry.insurance_product_title,
            original_title,
        )

        # Rename the insurance product.
        self.product.title = "Updated Insurance Product"
        self.product.save()

        inquiry.refresh_from_db()

        self.assertEqual(
            inquiry.insurance_product_title,
            original_title,
        )

        # Remove the insurance product from the test database.
        self.product.delete()

        inquiry.refresh_from_db()

        self.assertIsNone(inquiry.insurance_product_id)
        self.assertEqual(
            inquiry.insurance_product_title,
            original_title,
        )
