from apps.insurance.models import (
    InsuranceIndexPage,
    InsuranceProductPage
)


def get_available_insurance_products(site):
    """
    Return publicly available insurance products
    for the supplied Wagtail site.
    """
    empty_queryset = InsuranceProductPage.objects.none()

    if site is None:
        return empty_queryset

    if not site.root_page.live:
        return empty_queryset

    insurance_index = (
        InsuranceIndexPage.objects
        .child_of(site.root_page)
        .live()
        .public()
        .first()
    )

    if insurance_index is None:
        return empty_queryset

    return insurance_index.get_products()
