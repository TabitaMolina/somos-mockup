from django import template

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
