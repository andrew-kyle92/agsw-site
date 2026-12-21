from home.models import (
    HomePage,
    AboutPage,
    AboutPageTeamMember,
    ContactPage,
)

from apps.core.models import BusinessSettings

from wagtail.models import Page, Site
from wagtail.test.utils import WagtailPageTestCase


class HomeSetUpTests(WagtailPageTestCase):
    """
    Tests for basic page structure setup and HomePage creation.
    """

    def test_root_create(self):
        root_page = Page.objects.get(pk=1)
        self.assertIsNotNone(root_page)

    def test_homepage_create(self):
        root_page = Page.objects.get(pk=1)
        homepage = HomePage(title="Home")
        root_page.add_child(instance=homepage)
        self.assertTrue(HomePage.objects.filter(title="Home").exists())


class HomeTests(WagtailPageTestCase):
    """
    Tests for homepage functionality and rendering.
    """

    def setUp(self):
        """
        Create a homepage instance for testing.
        """
        root_page = Page.get_first_root_node()
        Site.objects.create(
            hostname="testsite",
            root_page=root_page,
            is_default_site=True,
        )
        self.homepage = HomePage(title="Home")
        root_page.add_child(instance=self.homepage)

    def test_homepage_is_renderable(self):
        self.assertPageIsRenderable(self.homepage)

    def test_homepage_template_used(self):
        response = self.client.get(self.homepage.url)
        self.assertTemplateUsed(response, "website/home_page.html")


class ContentPageTests(WagtailPageTestCase):

    @classmethod
    def setUpTestData(cls):
        cls.home = HomePage.objects.get()

        cls.about = AboutPage(
            title="About Us",
            slug="about",
            introduction="Learn more about our brokerage.",
            show_in_menus=True,
            live=False,
        )

        cls.home.add_child(instance=cls.about)

        cls.about.team_members.add(
            AboutPageTeamMember(
                name="Example Agent",
                position="Insurance Agent",
                sort_order=0,
            ),
        )

        cls.about.save_revision().publish()

        cls.contact = ContactPage(
            title="Contact Us",
            slug="contact",
            show_in_menus=True,
            live=False,
        )

        cls.home.add_child(instance=cls.contact)
        cls.contact.save_revision().publish()

        site = Site.objects.get(is_default_site=True)

        business = BusinessSettings.for_site(site)

        business.email = "office@example.com"
        business.phone = "520-555-0100"

        business.save()

    def test_page_hierarchy(self):
        self.assertCanCreateAt(HomePage, AboutPage)
        self.assertCanCreateAt(HomePage, ContactPage)

        self.assertCanNotCreateAt(AboutPage, ContactPage)

    def test_about_page_renders(self):
        response = self.client.get("/about/")

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "website/about_page.html",
        )

        self.assertContains(response, "Example Agent")

    def test_contact_page_renders(self):
        response = self.client.get("/contact/")

        self.assertEqual(response.status_code, 200)

        self.assertTemplateUsed(
            response,
            "website/contact_page.html",
        )

        self.assertContains(
            response,
            "office@example.com",
        )

        self.assertContains(response, "520-555-0100")

    def test_homepage_contains_navigation_links(self):
        response = self.client.get("/")

        self.assertContains(response, 'href="/about/"')
        self.assertContains(response, 'href="/contact/"')
