import uuid

from django.core.exceptions import ValidationError
from django.test import TestCase

from wagtail.models import Page

from apps.inquiries.models import Inquiry


class InquiryModelTests(TestCase):

    def build_inquiry(self, **overrides):
        data = {
            "full_name": "Test Customer",
            "email": "customer@example.com",
            "kind": Inquiry.Kind.GENERAL,
            "message": "I would like more information.",
        }

        data.update(overrides)

        return Inquiry(**data)

    def create_inquiry(self, **overrides):
        inquiry = self.build_inquiry(**overrides)
        inquiry.full_clean()
        inquiry.save()

        return inquiry

    def test_general_inquiry_can_be_created(self):
        inquiry = self.create_inquiry()

        inquiry.refresh_from_db()

        self.assertIsNotNone(inquiry.pk)
        self.assertEqual(inquiry.kind, Inquiry.Kind.GENERAL)
        self.assertEqual(inquiry.status, Inquiry.Status.NEW)
        self.assertEqual(
            inquiry.email,
            "customer@example.com",
        )

    def test_reference_is_generated_automatically(self):
        inquiry = self.create_inquiry()

        self.assertIsInstance(
            inquiry.reference,
            uuid.UUID,
        )

    def test_references_are_unique(self):
        first = self.create_inquiry()
        second = self.create_inquiry()

        self.assertNotEqual(
            first.reference,
            second.reference,
        )

    def test_general_inquiry_requires_message(self):
        inquiry = self.build_inquiry(message="")

        with self.assertRaises(ValidationError) as context:
            inquiry.full_clean()

        self.assertIn(
            "message",
            context.exception.message_dict,
        )

    def test_whitespace_only_message_is_invalid(self):
        inquiry = self.build_inquiry(message="   ")

        with self.assertRaises(ValidationError) as context:
            inquiry.full_clean()

        self.assertIn(
            "message",
            context.exception.message_dict,
        )

    def test_quote_request_does_not_require_message(self):
        inquiry = self.create_inquiry(
            kind=Inquiry.Kind.QUOTE,
            message="",
        )

        self.assertEqual(
            inquiry.kind,
            Inquiry.Kind.QUOTE,
        )

        self.assertEqual(inquiry.message, "")

    def test_quote_request_can_omit_insurance_product(self):
        inquiry = self.create_inquiry(
            kind=Inquiry.Kind.QUOTE,
            insurance_product=None,
        )

        self.assertIsNone(
            inquiry.insurance_product,
        )

    def test_phone_is_optional(self):
        inquiry = self.create_inquiry(phone="")

        self.assertEqual(inquiry.phone, "")

    def test_invalid_email_is_rejected(self):
        inquiry = self.build_inquiry(
            email="invalid-email",
        )

        with self.assertRaises(ValidationError) as context:
            inquiry.full_clean()

        self.assertIn(
            "email",
            context.exception.message_dict,
        )

    def test_blank_customer_name_is_rejected(self):
        inquiry = self.build_inquiry(full_name="   ")

        with self.assertRaises(ValidationError) as context:
            inquiry.full_clean()

        self.assertIn(
            "full_name",
            context.exception.message_dict,
        )

    def test_message_length_is_validated(self):
        inquiry = self.build_inquiry(
            message="a" * 3001,
        )

        with self.assertRaises(ValidationError) as context:
            inquiry.full_clean()

        self.assertIn(
            "message",
            context.exception.message_dict,
        )

    def test_invalid_status_is_rejected(self):
        inquiry = self.build_inquiry(
            status="invalid",
        )

        with self.assertRaises(ValidationError) as context:
            inquiry.full_clean()

        self.assertIn(
            "status",
            context.exception.message_dict,
        )

    def test_timestamps_are_populated(self):
        inquiry = self.create_inquiry()

        self.assertIsNotNone(inquiry.created_at)
        self.assertIsNotNone(inquiry.updated_at)

    def test_inquiries_are_ordered_newest_first(self):
        first = self.create_inquiry()
        second = self.create_inquiry()

        self.assertEqual(
            list(Inquiry.objects.values_list("pk", flat=True)),
            [second.pk, first.pk],
        )

    def test_deleting_source_page_preserves_inquiry(self):
        root = Page.get_first_root_node()

        source_page = root.add_child(
            instance=Page(
                title="Test inquiry source",
                slug="test-inquiry-source",
            ),
        )

        inquiry = self.create_inquiry(
            source_page=source_page,
        )

        source_page.delete()

        inquiry.refresh_from_db()

        self.assertIsNone(inquiry.source_page)
        self.assertEqual(inquiry.status, Inquiry.Status.NEW)
