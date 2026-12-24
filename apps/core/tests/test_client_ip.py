from django.test import (
    RequestFactory,
    SimpleTestCase,
    override_settings,
)

from apps.core.client_ip import get_client_ip


class ClientIPTests(SimpleTestCase):

    def setUp(self):
        self.factory = RequestFactory()

    @override_settings(TRUSTED_PROXY_IPS=())
    def test_direct_client_ip(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="192.0.2.10",
        )

        self.assertEqual(
            get_client_ip(request),
            "192.0.2.10",
        )

    @override_settings(TRUSTED_PROXY_IPS=())
    def test_untrusted_forwarded_header_is_ignored(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="192.0.2.10",
            HTTP_X_REAL_IP="203.0.113.20",
        )

        self.assertEqual(
            get_client_ip(request),
            "192.0.2.10",
        )

    @override_settings(
        TRUSTED_PROXY_IPS=("127.0.0.1",),
    )
    def test_trusted_proxy_header(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_REAL_IP="203.0.113.20",
        )

        self.assertEqual(
            get_client_ip(request),
            "203.0.113.20",
        )

    @override_settings(
        TRUSTED_PROXY_IPS=("127.0.0.1",),
    )
    def test_invalid_forwarded_address(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_REAL_IP="invalid-address",
        )

        self.assertEqual(
            get_client_ip(request),
            "127.0.0.1",
        )

    @override_settings(
        TRUSTED_PROXY_IPS=("127.0.0.1",),
    )
    def test_forwarded_address_list_is_rejected(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="127.0.0.1",
            HTTP_X_REAL_IP=(
                "192.0.2.10, 203.0.113.20"
            ),
        )

        self.assertEqual(
            get_client_ip(request),
            "127.0.0.1",
        )

    def test_invalid_remote_address(self):
        request = self.factory.get(
            "/",
            REMOTE_ADDR="invalid-address",
        )

        self.assertEqual(
            get_client_ip(request),
            "unknown",
        )
