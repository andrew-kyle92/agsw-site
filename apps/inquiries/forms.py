from django import forms

from apps.insurance.models import InsuranceProductPage

from .models import Inquiry
from .selectors import get_available_insurance_products


class BaseInquiryForm(forms.ModelForm):

    inquiry_kind = Inquiry.Kind.GENERAL

    class Meta:
        model = Inquiry
        fields = (
            "full_name",
            "email",
            "phone",
            "message",
        )
        labels = {
            "full_name": "Full Name",
            "email": "Email address",
            "phone": "Phone number",
            "message": "Message",
        }
        widgets = {
            "full_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "autocomplete": "email",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "type": "tel",
                    "autocomplete": "tel",
                }
            ),
            "message": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 5,
                }
            )
        }
        help_texts = {
            "message": (
                "Please do not include Social Security numbers, "
                "financial account details, or other sensitive information."
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance.pk is not None:
            raise ValueError(
                "Public inquiry forms cannot modify existing inquiries."
            )

        self.instance.kind = self.inquiry_kind


class ContactInquiryForm(BaseInquiryForm):

    inquiry_kind = Inquiry.Kind.GENERAL

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["message"].required = True


class QuoteRequestForm(BaseInquiryForm):

    inquiry_kind = Inquiry.Kind.QUOTE

    insurance_product = forms.ModelChoiceField(
        queryset=InsuranceProductPage.objects.none(),
        required=False,
        empty_label="Not sure yet",
        label="Insurance coverage",
        widget=forms.Select(
            attrs={
                "class": "form-select",
            }
        ),
    )

    class Meta(BaseInquiryForm.Meta):
        fields = (
            "full_name",
            "email",
            "phone",
            "insurance_product",
            "message",
        )

    def __init__(self, *args, site=None, selected_product_id=None, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["insurance_product"].queryset = (
            get_available_insurance_products(site)
        )

        self.fields["message"].required =False
        self.fields["message"].label = "Additional Information"

        if not self.is_bound and selected_product_id:
            self.preselect_product(selected_product_id)

    def preselect_product(self, product_id):
        try:
            product_id = int(product_id)
        except (TypeError, ValueError):
            return

        if not 0 < product_id <= 2**63 - 1:
            return

        queryset = self.fields["insurance_product"].queryset

        if queryset.filter(pk=product_id).exists():
            self.initial["insurance_product"] = product_id
