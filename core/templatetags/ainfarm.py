from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from django import template
from django.utils.safestring import mark_safe

register = template.Library()

MONTHS = ["", "janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]


@register.filter
def fcf(value):
    try:
        number = int(Decimal(str(value)))
    except (InvalidOperation, TypeError, ValueError):
        return "—"
    return f"{number:,}".replace(",", " ") + " FCFA"


@register.filter
def xof_number(value):
    try:
        return f"{int(Decimal(str(value))):,}".replace(",", " ")
    except (InvalidOperation, TypeError, ValueError):
        return "0"


@register.filter
def qty(value):
    try:
        number = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return str(value)
    if number == number.to_integral_value():
        return str(int(number))
    return f"{number.normalize():f}".replace(".", ",")


@register.filter
def month_name(value):
    try:
        return MONTHS[int(value)]
    except (IndexError, TypeError, ValueError):
        return ""


@register.filter
def get_item(mapping, key):
    try:
        return mapping.get(key, "")
    except AttributeError:
        return ""


@register.simple_tag(takes_context=True)
def url_replace(context, **kwargs):
    query = context["request"].GET.copy()
    for key, value in kwargs.items():
        if value is None or value == "":
            query.pop(key, None)
        else:
            query[key] = value
    return query.urlencode()


@register.simple_tag
def query_string(**kwargs):
    return urlencode({k: v for k, v in kwargs.items() if v not in (None, "")})


@register.filter
def nl2br(value):
    from django.utils.html import escape
    return mark_safe("<br>".join(escape(part) for part in str(value).splitlines()))


@register.filter
def subtract(value, arg):
    try:
        return Decimal(str(value)) - Decimal(str(arg))
    except (InvalidOperation, TypeError, ValueError):
        return value
