from django.http import HttpResponse
from django.test import RequestFactory, SimpleTestCase
from django.utils.cache import add_never_cache_headers

from apps.core.middleware import HTMLCachePolicyMiddleware


class HTMLCachePolicyTests(SimpleTestCase):

    def setUp(self):
        self.factory = RequestFactory()

    def apply_middleware(self, response):
        middleware = HTMLCachePolicyMiddleware(
            lambda request: response,
        )

        return middleware(self.factory.get("/"))

    def test_html_response_is_private(self):
        response = self.apply_middleware(
            HttpResponse("<h1>Homepage</h1>"),
        )

        cache_control = response["Cache-Control"]

        self.assertIn("private", cache_control)
        self.assertIn("no-cache", cache_control)
        self.assertIn("max-age=0", cache_control)

    def test_existing_no_store_is_preserved(self):
        response = HttpResponse("<form></form>")

        add_never_cache_headers(response)

        response = self.apply_middleware(response)

        cache_control = response["Cache-Control"]

        self.assertIn("private", cache_control)
        self.assertIn("no-store", cache_control)
        self.assertIn("must-revalidate", cache_control)

    def test_non_html_response_is_unchanged(self):
        response = HttpResponse(
            "User-agent: *",
            content_type="text/plain",
        )

        response["Cache-Control"] = "public, max-age=300"

        response = self.apply_middleware(response)

        self.assertEqual(
            response["Cache-Control"],
            "public, max-age=300",
        )

    def test_public_html_cache_directive_is_restricted(self):
        response = HttpResponse("<h1>Homepage</h1>")

        response["Cache-Control"] = "public, max-age=3600"

        response = self.apply_middleware(response)

        directives = response["Cache-Control"]

        self.assertIn("private", directives)
        self.assertIn("max-age=0", directives)
        self.assertNotIn("public", directives)
