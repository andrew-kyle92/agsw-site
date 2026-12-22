from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase
from django.urls import reverse

from apps.inquiries.models import Inquiry


class InquiryAdminTests(TestCase):

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()

        access_admin = Permission.objects.get(
            content_type__app_label="wagtailadmin",
            codename="access_admin",
        )

        view_permission = Permission.objects.get(
            content_type__app_label="inquiries",
            codename="view_inquiry",
        )

        change_permission = Permission.objects.get(
            content_type__app_label="inquiries",
            codename="change_inquiry",
        )

        cls.viewer = User.objects.create_user(
            username="inquiry_viewer",
            password="test-password",
            is_staff=True,
        )

        cls.viewer.user_permissions.add(
            access_admin,
            view_permission,
        )

        cls.manager = User.objects.create_user(
            username="inquiry_manager",
            password="test-password",
            is_staff=True,
        )

        cls.manager.user_permissions.add(
            access_admin,
            view_permission,
            change_permission,
        )

        cls.editor = User.objects.create_user(
            username="website_editor",
            password="test-password",
            is_staff=True,
        )

        cls.editor.user_permissions.add(
            access_admin,
        )

        cls.inquiry = Inquiry.objects.create(
            full_name="Test Customer",
            email="customer@example.com",
            message="Original customer message.",
            kind=Inquiry.Kind.GENERAL,
            status=Inquiry.Status.NEW,
        )

        cls.index_url = reverse(
            "inquiries_admin:index",
        )

        cls.detail_url = reverse(
            "inquiries_admin:detail",
            kwargs={
                "reference": cls.inquiry.reference,
            },
        )

    def test_anonymous_user_cannot_view_inquiries(self):
        response = self.client.get(
            self.index_url,
        )

        self.assertEqual(response.status_code, 302)

    def test_unauthorized_staff_cannot_view_listing(self):
        self.client.force_login(self.editor)

        response = self.client.get(
            self.index_url,
        )

        self.assertEqual(response.status_code, 403)

    def test_unauthorized_staff_cannot_view_details(self):
        self.client.force_login(self.editor)

        response = self.client.get(
            self.detail_url,
        )

        self.assertEqual(response.status_code, 403)

    def test_viewer_can_access_listing(self):
        self.client.force_login(self.viewer)

        response = self.client.get(
            self.index_url,
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            self.inquiry.full_name,
        )

    def test_viewer_can_access_detail(self):
        self.client.force_login(self.viewer)

        response = self.client.get(
            self.detail_url,
        )

        self.assertEqual(response.status_code, 200)

        self.assertContains(
            response,
            self.inquiry.message,
        )

        self.assertNotContains(
            response,
            "Update status",
        )

    def test_viewer_cannot_change_status(self):
        self.client.force_login(self.viewer)

        response = self.client.post(
            self.detail_url,
            {
                "status": Inquiry.Status.CLOSED,
            },
        )

        self.assertEqual(response.status_code, 403)

        self.inquiry.refresh_from_db()

        self.assertEqual(
            self.inquiry.status,
            Inquiry.Status.NEW,
        )

    def test_manager_can_change_status(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            self.detail_url,
            {
                "status": Inquiry.Status.IN_PROGRESS,
            },
        )

        self.assertRedirects(
            response,
            self.detail_url,
        )

        self.inquiry.refresh_from_db()

        self.assertEqual(
            self.inquiry.status,
            Inquiry.Status.IN_PROGRESS,
        )

    def test_manager_cannot_modify_original_submission(self):
        self.client.force_login(self.manager)

        self.client.post(
            self.detail_url,
            {
                "status": Inquiry.Status.CLOSED,
                "full_name": "Modified name",
                "email": "modified@example.com",
                "message": "Modified message",
                "notification_status": "sent",
            },
        )

        self.inquiry.refresh_from_db()

        self.assertEqual(
            self.inquiry.status,
            Inquiry.Status.CLOSED,
        )

        self.assertEqual(
            self.inquiry.full_name,
            "Test Customer",
        )

        self.assertEqual(
            self.inquiry.email,
            "customer@example.com",
        )

        self.assertEqual(
            self.inquiry.message,
            "Original customer message.",
        )

        self.assertEqual(
            self.inquiry.notification_status,
            Inquiry.NotificationStatus.NOT_REQUESTED,
        )

    def test_invalid_status_is_rejected(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            self.detail_url,
            {
                "status": "invalid",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("status", response.context["form"].errors)

        self.inquiry.refresh_from_db()

        self.assertEqual(
            self.inquiry.status,
            Inquiry.Status.NEW,
        )

    def test_search_returns_matching_inquiry(self):
        self.client.force_login(self.viewer)

        response = self.client.get(
            self.index_url,
            {
                "q": "Test Customer",
            },
        )

        self.assertEqual(
            list(response.context["page_obj"]),
            [self.inquiry],
        )

    def test_search_accepts_exact_reference(self):
        self.client.force_login(self.viewer)

        response = self.client.get(
            self.index_url,
            {
                "q": str(self.inquiry.reference),
            },
        )

        self.assertEqual(
            list(response.context["page_obj"]),
            [self.inquiry],
        )

    def test_status_filter_excludes_nonmatching_inquiry(self):
        self.client.force_login(self.viewer)

        response = self.client.get(
            self.index_url,
            {
                "status": Inquiry.Status.CLOSED,
            },
        )

        self.assertEqual(
            list(response.context["page_obj"]),
            [],
        )

    def test_status_update_requires_csrf_token(self):
        client = Client(
            enforce_csrf_checks=True,
        )

        client.force_login(self.manager)

        response = client.post(
            self.detail_url,
            {
                "status": Inquiry.Status.CLOSED,
            },
        )

        self.assertEqual(response.status_code, 403)

        self.inquiry.refresh_from_db()

        self.assertEqual(
            self.inquiry.status,
            Inquiry.Status.NEW,
        )
