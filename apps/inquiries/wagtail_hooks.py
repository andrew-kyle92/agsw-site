from django.contrib.auth.models import Permission
from django.urls import path

from wagtail import hooks
from wagtail.admin.menu import MenuItem
from wagtail.admin.viewsets.base import ViewSet

from apps.inquiries.admin_views import (
    inquiry_detail,
    inquiry_index,
)


class InquiryMenuItem(MenuItem):

    def is_shown(self, request):
        return request.user.has_perm(
            "inquiries.view_inquiry",
        )


class InquiryViewSet(ViewSet):

    name = "inquiries_admin"
    url_prefix = "inquiries"

    icon = "form"
    menu_label = "Inquiries"
    menu_order = 300

    add_to_admin_menu = True
    menu_item_class = InquiryMenuItem

    def get_urlpatterns(self):
        return [
            path(
                "",
                inquiry_index,
                name="index",
            ),
            path(
                "<uuid:reference>/",
                inquiry_detail,
                name="detail",
            ),
        ]


@hooks.register("register_admin_viewset")
def register_inquiry_viewset():
    return InquiryViewSet()


@hooks.register("register_permissions")
def register_inquiry_permissions():
    return Permission.objects.filter(
        content_type__app_label="inquiries",
        content_type__model="inquiry",
        codename__in=[
            "view_inquiry",
            "change_inquiry",
        ],
    )
