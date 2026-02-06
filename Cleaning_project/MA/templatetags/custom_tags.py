from django import template

register = template.Library()

@register.filter
def dict_get(d, key):
    """Safely get a dictionary value. Returns empty list if key not found."""
    if d and key in d:
        return d[key]
    return []
