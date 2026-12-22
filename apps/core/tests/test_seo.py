from django.test import TestCase, override_settings
from django.urls import reverse

from wagtail.models import Site

from apps.core.models import SEOSettings


class SEOTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.site = Site.objects.get(
            is_default_site=True,
        )

        cls.home = cls.site.root_page.specific

        cls.home.seo_title = "Custom SEO Title"
        cls.home.search_description = (
            "Custom search description."
        )
        cls.home.save()

        seo_settings = SEOSettings.for_site(cls.site)
        seo_settings.default_description = (
            "Default business description."
        )
        seo_settings.save()

    def test_page_seo_title_is_rendered(self):
        response = self.client.get(self.home.url)

        self.assertContains(response, "Custom SEO Title")

    def test_page_search_description_is_rendered(self):
        response = self.client.get(self.home.url)

        self.assertContains(
            response,
            '<meta name="description" '
            'content="Custom search description.">',
            html=True,
        )

    def test_default_description_is_used(self):
        self.home.search_description = ""
        self.home.save()

        response = self.client.get(self.home.url)

        self.assertContains(
            response,
            '<meta name="description" '
            'content="Default business description.">',
            html=True,
        )

    def test_canonical_url_excludes_query_parameters(self):
        response = self.client.get(
            self.home.url,
            {"utm_source": "test"},
        )

        self.assertContains(
            response,
            '<link rel="canonical" '
            f'href="{self.home.get_full_url()}">',
            html=True,
        )

    @override_settings(SITE_INDEXING_ENABLED=False)
    def test_indexing_disabled(self):
        response = self.client.get(self.home.url)

        self.assertContains(
            response,
            '<meta name="robots" content="noindex, follow">',
            html=True,
        )

    @override_settings(SITE_INDEXING_ENABLED=True)
    def test_indexing_enabled(self):
        response = self.client.get(self.home.url)

        self.assertNotContains(response, "noindex")

    @override_settings(SITE_INDEXING_ENABLED=True)
    def test_sitemap_is_available(self):
        response = self.client.get(reverse("sitemap"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            self.home.get_full_url(),
        )

    @override_settings(SITE_INDEXING_ENABLED=False)
    def test_sitemap_is_disabled(self):
        response = self.client.get(reverse("sitemap"))

        self.assertEqual(response.status_code, 404)

    @override_settings(SITE_INDEXING_ENABLED=True)
    def test_robots_contains_sitemap(self):
        response = self.client.get(
            reverse("robots-txt"),
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            f"Sitemap: {self.site.root_url}/sitemap.xml",
        )

    @override_settings(SITE_INDEXING_ENABLED=False)
    def test_robots_omits_disabled_sitemap(self):
        response = self.client.get(
            reverse("robots-txt"),
        )

        self.assertNotContains(response, "Sitemap:")

    def test_homepage_contains_structured_data(self):
        response = self.client.get(self.home.url)

        self.assertContains(
            response,
            'type="application/ld+json"',
        )
