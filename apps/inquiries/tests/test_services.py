from django.test import TestCase

from wagtail.models import Site

from apps.inquiries.forms import ContactInquiryForm
from apps.inquiries.models import Inquiry
from apps.inquiries.services.submissions import create_inquiry


class InquirySubmissionServiceTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.source_page = Site.objects.get(
            is_default_site=True,
        ).root_page

    def get_form(self, **overrides):
        data = {
            "full_name": "Test Customer",
            "email": "customer@example.com",
            "message": "I would like more information.",
        }

        data.update(overrides)

        return ContactInquiryForm(data=data)

    def test_service_persists_valid_inquiry(self):
        inquiry = create_inquiry(
            form=self.get_form(),
            source_page=self.source_page,
        )

        self.assertIsNotNone(inquiry.pk)
        self.assertEqual(Inquiry.objects.count(), 1)

    def test_service_assigns_source_page(self):
        inquiry = create_inquiry(
            form=self.get_form(),
            source_page=self.source_page,
        )

        self.assertEqual(
            inquiry.source_page_id,
            self.source_page.pk,
        )

    def test_service_assigns_default_status(self):
        inquiry = create_inquiry(
            form=self.get_form(),
            source_page=self.source_page,
        )

        self.assertEqual(
            inquiry.status,
            Inquiry.Status.NEW,
        )

    def test_invalid_form_cannot_be_saved(self):
        form = self.get_form(
            email="invalid-email",
        )

        with self.assertRaises(ValueError):
            create_inquiry(
                form=form,
                source_page=self.source_page,
            )

        self.assertFalse(Inquiry.objects.exists())
