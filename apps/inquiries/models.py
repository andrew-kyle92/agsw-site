import uuid

from django.core.exceptions import ValidationError
from django.core.validators import MaxLengthValidator
from django.db import models


class Inquiry(models.Model):

    class Kind(models.TextChoices):
        GENERAL = "general", "General inquiry"
        QUOTE = "quote", "Quote request"

    class Status(models.TextChoices):
        NEW = "new", "New"
        IN_PROGRESS = "in_progress", "In progress"
        CLOSED = "closed", "Closed"
        SPAM = "spam", "Spam"

    reference = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False,
    )

    kind = models.CharField(
        max_length=20,
        choices=Kind.choices,
        default=Kind.GENERAL,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )

    # Customer information
    full_name = models.CharField(
        max_length=150,
    )

    email = models.EmailField()

    phone = models.CharField(
        max_length=30,
        blank=True,
    )

    message = models.TextField(
        max_length=300,
        blank=True,
        validators=[MaxLengthValidator(300)],
    )

    # Insurance information
    insurance_product = models.ForeignKey(
        "insurance.InsuranceProductPage",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="inquiries",
    )

    insurance_product_title = models.CharField(
        max_length=255,
        blank=True,
        editable=False,
    )

    # Submission metadata
    source_page = models.ForeignKey(
        "wagtailcore.Page",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="received_inquiries",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        verbose_name = "inquiry"
        verbose_name_plural = "inquiries"

        ordering = [
            "-created_at",
            "-pk",
        ]

        indexes = [
            models.Index(
                fields=["status", "-created_at"],
                name="inq_status_created_idx",
            ),
        ]

    def __str__(self):
        return f"{self.get_kind_display()} - {self.reference}"

    def clean_fields(self, exclude=None):
        exclude = set(exclude or ())
        errors = {}

        try:
            super().clean_fields(exclude=exclude)
        except ValidationError as exc:
            errors.update(exc.error_dict)

        if (
                "full_name" not in exclude
                and "full_name" not in errors
                and not (self.full_name or "").strip()
        ):
            errors["full_name"] = ValidationError(
                "Please provide your name.",
                code="required",
            )

        if (
                "message" not in exclude
                and "message" not in errors
                and self.kind == self.Kind.GENERAL
                and not (self.message or "").strip()
        ):
            errors["message"] = ValidationError(
                "Please provide some information about your inquiry.",
                code="required",
            )

        if errors:
            raise ValidationError(errors)
