from unittest.mock import patch

from django.core import mail
from django.db import transaction
from django.test import TestCase, override_settings

from wagtail.models import Site

from apps.inquiries.forms import ContactInquiryForm
from apps.inquiries.models import Inquiry, InquirySettings
from apps.inquiries.services.submissions import create_inquiry


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    DEFAULT_FROM_EMAIL="website@example.com",
)
class InquiryNotificationTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.site = Site.objects.get(
            is_default_site=True,
        )

        cls.source_page = cls.site.root_page

        cls.config = InquirySettings.for_site(cls.site)
        cls.config.notifications_enabled = True
        cls.config.notification_email = (
            "brokerage@example.com"
        )
        cls.config.save()

    def submit_inquiry(self):
        form = ContactInquiryForm(
            data={
                "full_name": "Test Customer",
                "email": "customer@example.com",
                "message": "I would like more information.",
            },
        )

        return create_inquiry(
            form=form,
            source_page=self.source_page,
            site=self.site,
        )

    def test_notification_runs_after_commit(self):
        with self.captureOnCommitCallbacks(
                execute=True,
        ):
            inquiry = self.submit_inquiry()

            self.assertEqual(
                inquiry.notification_status,
                Inquiry.NotificationStatus.PENDING,
            )

            self.assertEqual(len(mail.outbox), 0)

        inquiry.refresh_from_db()

        self.assertEqual(len(mail.outbox), 1)

        self.assertEqual(
            inquiry.notification_status,
            Inquiry.NotificationStatus.SENT,
        )

        self.assertIsNotNone(
            inquiry.notification_sent_at,
        )

    def test_notification_uses_configured_recipient(self):
        with self.captureOnCommitCallbacks(
                execute=True,
        ):
            self.submit_inquiry()

        self.assertEqual(
            mail.outbox[0].to,
            ["brokerage@example.com"],
        )

    def test_notification_excludes_customer_information(self):
        with self.captureOnCommitCallbacks(
                execute=True,
        ):
            inquiry = self.submit_inquiry()

        body = mail.outbox[0].body

        self.assertIn(str(inquiry.reference), body)
        self.assertNotIn(inquiry.full_name, body)
        self.assertNotIn(inquiry.email, body)
        self.assertNotIn(inquiry.message, body)

    def test_disabled_notifications_are_not_sent(self):
        self.config.notifications_enabled = False
        self.config.save()

        with self.captureOnCommitCallbacks(
                execute=True,
        ):
            inquiry = self.submit_inquiry()

        self.assertEqual(len(mail.outbox), 0)

        self.assertEqual(
            inquiry.notification_status,
            Inquiry.NotificationStatus.NOT_REQUESTED,
        )

    @patch(
        "apps.inquiries.services.notifications.EmailMessage.send",
        side_effect=OSError("SMTP unavailable"),
    )
    def test_email_failure_preserves_inquiry(self, mock_send):
        with self.captureOnCommitCallbacks(
                execute=True,
        ):
            inquiry = self.submit_inquiry()

        inquiry.refresh_from_db()

        self.assertTrue(
            Inquiry.objects.filter(pk=inquiry.pk).exists(),
        )

        self.assertEqual(
            inquiry.notification_status,
            Inquiry.NotificationStatus.FAILED,
        )

        self.assertIsNone(
            inquiry.notification_sent_at,
        )

        mock_send.assert_called_once()

    def test_rollback_prevents_notification(self):
        with self.captureOnCommitCallbacks(
                execute=True,
        ) as callbacks:
            with self.assertRaises(RuntimeError):
                with transaction.atomic():
                    self.submit_inquiry()

                    raise RuntimeError(
                        "Simulated transaction rollback.",
                    )

        self.assertEqual(len(callbacks), 0)
        self.assertEqual(len(mail.outbox), 0)
        self.assertFalse(Inquiry.objects.exists())

    @override_settings(
        INQUIRY_ADMIN_ORIGIN="https://example.com",
    )
    def test_notification_contains_admin_detail_link(self):
        from django.urls import reverse

        with self.captureOnCommitCallbacks(
                execute=True,
        ):
            inquiry = self.submit_inquiry()

        expected_url = (
            "https://example.com"
            + reverse(
            "inquiries_admin:detail",
            kwargs={
                "reference": inquiry.reference,
            },
        )
        )

        self.assertIn(
            expected_url,
            mail.outbox[0].body,
        )
