from django import template
from django.templatetags.static import static
from django.utils.html import format_html

register = template.Library()


@register.simple_tag
def fontawesome_css():
    """Link the Font Awesome stylesheet bundled in bakerydemo/static/wagtailfontawesome."""
    return format_html(
        '<link rel="stylesheet" href="{}">',
        static('wagtailfontawesome/css/fontawesome.css'),
    )
