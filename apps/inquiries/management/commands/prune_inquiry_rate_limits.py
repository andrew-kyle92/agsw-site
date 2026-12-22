from django.core.management import BaseCommand
from django.utils import timezone

from apps.inquiries.models import InquiryRateLimitBucket


class Command(BaseCommand):

    help = "Remove expired inquiry rate limit buckets."

    def handle(self, *args, **options):
        deleted, _ = InquiryRateLimitBucket.objects.filter(
            expires_at__lte=timezone.now()
        ).delete()

        self.stdout.write(
            self.style.SUCCESS(
                f"Remove {deleted} expired rate limit buckets."
            )
        )
