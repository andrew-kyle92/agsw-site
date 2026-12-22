from django import template

register = template.Library()


@register.filter
def in_section(current_page, section):
    current_path = getattr(current_page, "path", None)
    section_path = getattr(section, "path", None)

    if not current_path or not section_path:
        return False

    return current_path.startswith(section_path)
