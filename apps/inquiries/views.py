from django.core.exceptions import ValidationError
from django.http import (
    Http404,
    HttpResponseNotAllowed,
    HttpResponse,
)
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import (
    sensitive_post_parameters,
)

from wagtail.models import Site

from apps.inquiries.services.submissions import create_inquiry
from apps.inquiries.services.rate_limits import consume_submission_attempt


@never_cache
@csrf_protect
@sensitive_post_parameters()
def serve_inquiry_page(
    request,
    page,
    form_class,
    *,
    form_kwargs=None,
):
    """
    Handle the rendering and submission of a
    Wagtail inquiry page.
    """

    form_kwargs = form_kwargs or {}

    is_preview = getattr(request, "is_preview", False)

    allowed_methods = ["GET", "HEAD"]

    if not is_preview:
        allowed_methods.append("POST")

    if request.method not in allowed_methods:
        return HttpResponseNotAllowed(
            allowed_methods,
        )

    session_key = f"inquiry_submitted:{page.pk}"
    inquiry_submitted = False

    if request.method == "POST":
        retry_after = consume_submission_attempt(request)

        if retry_after is not None:
            return HttpResponse(
                "Too many submission attempts. "
                "Please wait before trying again.",
                status=429,
                content_type="text/plain",
                headers={
                    "Retry-After": str(retry_after),
                },
            )

        form = form_class(
            data=request.POST,
            **form_kwargs,
        )

        honeypot_filled = any(
            request.POST.getlist("company_website")
        )

        if honeypot_filled:
            form.add_error(
                None,
                "We couldn't accept your submission. "
                "Please try again or contact our office directly.",
            )
        elif form.is_valid():
            page_url = page.get_url(
                request=request,
            )

            if not page_url:
                raise Http404

            try:
                create_inquiry(
                    form=form,
                    source_page=page,
                    site=Site.find_for_request(request),
                )

            except ValidationError:
                form.add_error(
                    None,
                    "We couldn't accept your request. "
                    "Please review your information and try again.",
                )

            else:
                request.session[session_key] = True

                return redirect(
                    f"{page_url}#inquiry-form"
                )

    else:
        form = form_class(**form_kwargs)

        if not is_preview and request.method == "GET":
            inquiry_submitted = request.session.pop(session_key, False)

    context = page.get_context(request)
    context.update({
        "inquiry_form": form,
        "inquiry_submitted": inquiry_submitted,
    })

    return TemplateResponse(
        request,
        page.get_template(request),
        context
    )
