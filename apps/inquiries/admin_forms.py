from django import forms

from apps.inquiries.models import Inquiry


class InquiryFilterForm(forms.Form):

    q = forms.CharField(
        label="Search",
        max_length=150,
        required=False,
        widget=forms.TextInput(
            attrs={
                "type": "search",
                "placeholder": "Name, email or reference",
            },
        ),
    )

    kind = forms.ChoiceField(
        label="Inquiry type",
        required=False,
        choices=[
            ("", "All types"),
            *Inquiry.Kind.choices,
        ],
    )

    status = forms.ChoiceField(
        label="Status",
        required=False,
        choices=[
            ("", "All status"),
            *Inquiry.Status.choices,
        ],
    )

    notification_status = forms.ChoiceField(
        label="Notification",
        required=False,
        choices=[
            ("", "All notifications"),
            *Inquiry.NotificationStatus.choices,
        ],
    )


class InquiryStatusForm(forms.Form):

    status = forms.ChoiceField(
        label="Inquiry status",
        choices=Inquiry.Status.choices,
    )
