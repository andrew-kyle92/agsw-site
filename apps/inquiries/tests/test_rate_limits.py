from django.test import (
    RequestFactory,
    TestCase,
    override_settings,
)

from apps.inquiries.services.rate_limits import (
    consume_submission_attempt,
)


@override_settings(
    INQUIRY_RATE_LIMIT=2,
    INQUIRY_RATE_WINDOW_SECONDS=600,
)
class InquiryRateLimitTests(TestCase):

    def setUp(self):
        self.factory = RequestFactory()

    def build_request(self, address="192.0.2.10"):
        return self.factory.post(
            "/contact/",
            REMOTE_ADDR=address,
        )

    def test_attempts_below_limit_are_allowed(self):
        request = self.build_request()

        self.assertIsNone(
            consume_submission_attempt(
                request,
                now=1200,
            )
        )

        self.assertIsNone(
            consume_submission_attempt(
                request,
                now=1200,
            )
        )

    def test_attempts_above_limit_are_blocked(self):
        request = self.build_request()

        consume_submission_attempt(request, now=1200)
        consume_submission_attempt(request, now=1200)

        retry_after = consume_submission_attempt(
            request,
            now=1200,
        )

        self.assertEqual(retry_after, 600)

    def test_different_clients_have_independent_limits(self):
        first = self.build_request("192.0.2.10")
        second = self.build_request("192.0.2.11")

        consume_submission_attempt(first, now=1200)
        consume_submission_attempt(first, now=1200)

        self.assertIsNone(
            consume_submission_attempt(
                second,
                now=1200,
            )
        )

    def test_new_window_resets_limit(self):
        request = self.build_request()

        consume_submission_attempt(request, now=1200)
        consume_submission_attempt(request, now=1200)

        self.assertIsNotNone(
            consume_submission_attempt(
                request,
                now=1200,
            )
        )

        self.assertIsNone(
            consume_submission_attempt(
                request,
                now=1800,
            )
        )

    def test_forwarded_header_does_not_override_address(self):
        request = self.build_request()

        consume_submission_attempt(request, now=1200)
        consume_submission_attempt(request, now=1200)

        request.META["HTTP_X_FORWARDED_FOR"] = "192.0.2.99"

        self.assertIsNotNone(
            consume_submission_attempt(
                request,
                now=1200,
            )
        )
