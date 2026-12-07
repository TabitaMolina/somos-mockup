from django import template
from django.templatetags.static import static

register = template.Library()


@register.filter
def clp(value):
    try:
        num = int(round(float(value)))
    except (TypeError, ValueError):
        num = 0
    return '$' + f"{num:,}".replace(',', '.')


@register.filter
def stars(value):
    try:
        n = max(0, min(5, int(round(float(value)))))
    except (TypeError, ValueError):
        n = 5
    return '★' * n + '☆' * (5 - n)


@register.filter
def media_src(value):
    if not value:
        return ''
    if value.startswith('http://') or value.startswith('https://') or value.startswith('/'):
        return value
    return static(value)

