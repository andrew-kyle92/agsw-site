from django.test import TestCase

from apps.inquiries.forms import (
    ContactInquiryForm,
    QuoteRequestForm,
)
from apps.inquiries.models import Inquiry


class ContactInquiryFormTests(TestCase):

    def get_form_data(self, **overrides):
        data = {
            "full_name": "Test Customer",
            "email": "customer@example.com",
            "phone": "520-555-0100",
            "message": "I would like more information.",
        }

        data.update(overrides)

        return data

    def test_valid_contact_form(self):
        form = ContactInquiryForm(
            data=self.get_form_data(),
        )

        self.assertTrue(form.is_valid(), form.errors)

    def test_message_is_required(self):
        form = ContactInquiryForm(
            data=self.get_form_data(message=""),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("message", form.errors)

    def test_invalid_email_is_rejected(self):
        form = ContactInquiryForm(
            data=self.get_form_data(email="invalid-email"),
        )

        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_phone_is_optional(self):
        form = ContactInquiryForm(
            data=self.get_form_data(phone=""),
        )

        self.assertEqual(
            set(form.fields),
            {
                "full_name",
                "email",
                "phone",
                "message",
            }
        )

    def test_submitted_internal_fields_are_ignored(self):
        form = ContactInquiryForm(
            data=self.get_form_data(
                kind=Inquiry.Kind.QUOTE,
                status=Inquiry.Status.CLOSED,
            ),
        )

        self.assertTrue(form.is_valid(), form.errors)

        inquiry = form.save(commit=False)

        self.assertEqual(
            inquiry.kind,
            Inquiry.Kind.GENERAL,
        )

        self.assertEqual(
            inquiry.status,
            Inquiry.Status.NEW,
        )

    def test_commit_false_does_not_create_database_record(self):
        form = ContactInquiryForm(
            data=self.get_form_data()
        )

        self.assertTrue(form.is_valid(), form.errors)

        inquiry = form.save(commit=False)

        self.assertIsNone(inquiry.pk)
        self.assertFalse(Inquiry.objects.exists())

    def test_existing_inquiry_cannot_be_edited(self):
        inquiry = Inquiry.objects.create(
            full_name="Existing Customer",
            email="existing@example.com",
            message="Existing inquiry.",
        )

        with self.assertRaises(ValueError):
            ContactInquiryForm(instance=inquiry)


class QuoteRequestFormTests(TestCase):

    def get_form_data(self, **overrides):
        data = {
            "full_name": "Test Customer",
            "email": "customer@email.com",
            "phone": "",
            "insurance_product": "",
            "message": "",
        }

        data.update(overrides)

        return data

    def test_valid_quote_request_without_message(self):
        form = QuoteRequestForm(
            data=self.get_form_data(),
        )

        self.assertTrue(form.is_valid(), form.errors)

        self.assertIsNone(
            form.cleaned_data["insurance_product"],
        )

    def test_quote_kind_is_assigned_automatically(self):
        form = QuoteRequestForm(
            data=self.get_form_data()
        )

        self.assertTrue(form.is_valid(), form.errors)

        inquiry = form.save(commit=False)

        self.assertEqual(
            inquiry.kind,
            Inquiry.Kind.QUOTE,
        )

    def test_submitted_kind_cannot_override_quote_kind(self):
        form = QuoteRequestForm(
            data=self.get_form_data(kind=Inquiry.Kind.GENERAL),
        )

        self.assertTrue(form.is_valid(), form.errors)

        inquiry = form.save(commit=False)

        self.assertEqual(
            inquiry.kind,
            Inquiry.Kind.QUOTE,
        )

    def test_missing_site_returns_no_product_choices(self):
        form = QuoteRequestForm(site=None)

        self.assertFalse(
            form.fields["insurance_product"]
            .queryset.exists()
        )

    def test_invalid_product_selection_is_rejected(self):
        form = QuoteRequestForm(
            data=self.get_form_data(
                insurance_product="999999999"
            )
        )

        self.assertFalse(form.is_valid())
        self.assertIn("insurance_product", form.errors)
