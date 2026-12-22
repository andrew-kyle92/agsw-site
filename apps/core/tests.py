from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.core.templatetags.navigation_tags import (
    in_section,
)


class NavigationTagsTests(SimpleTestCase):

    def test_matches_current_page(self):
        page = SimpleNamespace(path="000100010001")

        self.assertTrue(in_section(page, page))

    def test_matches_descendant_page(self):
        parent = SimpleNamespace(
            path="000100010001",
        )

        child = SimpleNamespace(
            path="0001000100010001",
        )

        self.assertTrue(in_section(child, parent))

    def test_does_not_match_unrelated_page(self):
        current = SimpleNamespace(
            path="000100010002",
        )

        section = SimpleNamespace(
            path="000100010001",
        )

        self.assertFalse(in_section(current, section))

    def test_handles_missing_current_page(self):
        section = SimpleNamespace(
            path="000100010001",
        )

        self.assertFalse(in_section(None, section))
