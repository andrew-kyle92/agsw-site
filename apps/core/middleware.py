from django.utils.cache import patch_cache_control


class HTMLCachePolicyMiddleware:
    """
    Prevent shared caching of dynamic HTML responses.

    Existing restrictive cache directives, including
    no-store, are preserved.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        content_type = (
            response.get("Content-Type", "")
            .split(";", 1)[0]
            .strip()
            .lower()
        )

        if content_type == "text/html":
            patch_cache_control(
                response,
                private=True,
                no_cache=True,
                max_age=0,
            )

        return response
