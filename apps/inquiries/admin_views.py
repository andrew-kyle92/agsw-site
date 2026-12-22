from uuid import UUID

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponseForbidden
from django.shortcuts import (
    get_object_or_404,
    redirect,
    render,
)
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import (
    require_http_methods,
    require_safe,
)

from wagtail.admin import messages

from apps.inquiries.admin_forms import (
    InquiryFilterForm,
    InquiryStatusForm,
)
from apps.inquiries.models import Inquiry


@never_cache
@require_safe
def inquiry_index(request):

    if not request.user.has_perm("inquiries.view_inquiry"):
        return HttpResponseForbidden()

    inquiries = Inquiry.objects.all()

    counts = inquiries.aggregate(
        new=Count(
            "pk",
            filter=Q(status=Inquiry.Status.NEW),
        ),
        in_progress=Count(
            "pk",
            filter=Q(status=Inquiry.Status.IN_PROGRESS),
        ),
        closed=Count(
            "pk",
            filter=Q(status=Inquiry.Status.CLOSED),
        ),
        failed_notifications=Count(
            "pk",
            filter=Q(
                notification_status=Inquiry.NotificationStatus.FAILED,
            ),
        ),
    )

    filter_form = InquiryFilterForm(request.GET)

    if filter_form.is_valid():
        data = filter_form.cleaned_data

        query = data.get("q")

        if query:
            search_filter = (
                Q(full_name__icontains=query)
                | Q(email__icontains=query)
                | Q(insurance_product_title__icontains=query)
            )

            try:
                reference = UUID(query)
            except ValueError:
                pass
            else:
                search_filter |= Q(reference=reference)

            inquiries = inquiries.filter(
                search_filter,
            )

        if data["kind"]:
            inquiries = inquiries.filter(
                kind=data["kind"],
            )

        if data["status"]:
            inquiries = inquiries.filter(
                status=data["status"],
            )

        if data["notification_status"]:
            inquiries = inquiries.filter(
                notification_status=data["notification_status"],
            )

    else:
        inquiries = inquiries.none()

    paginator = Paginator(
        inquiries,
        25,
    )

    page_obj = paginator.get_page(
        request.GET.get("page"),
    )

    return render(
        request,
        "inquiries/admin/index.html",
        {
            "counts": counts,
            "filter_form": filter_form,
            "page_obj": page_obj,
        },
    )


@never_cache
@csrf_protect
@require_http_methods(["GET", "HEAD", "POST"])
def inquiry_detail(request, reference):

    if not request.user.has_perm("inquiries.view_inquiry"):
        return HttpResponseForbidden()

    inquiry = get_object_or_404(
        Inquiry.objects.select_related("source_page"),
        reference=reference,
    )

    can_change = request.user.has_perm(
        "inquiries.change_inquiry",
    )

    if request.method == "POST":

        if not can_change:
            return HttpResponseForbidden()

        form = InquiryStatusForm(
            data=request.POST,
        )

        if form.is_valid():
            Inquiry.objects.filter(
                pk=inquiry.pk,
            ).update(
                status=form.cleaned_data["status"],
                updated_at=timezone.now(),
            )

            messages.success(
                request,
                "Inquiry status updated successfully.",
            )

            return redirect(
                "inquiries_admin:detail",
                reference=inquiry.reference,
            )

    else:
        form = InquiryStatusForm(
            initial={
                "status": inquiry.status,
            },
        )

    return render(
        request,
        "inquiries/admin/detail.html",
        {
            "inquiry": inquiry,
            "form": form,
            "can_change": can_change,
        },
    )
