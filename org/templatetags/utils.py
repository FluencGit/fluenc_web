from django import template

register = template.Library()


# obsolete
@register.filter
def get_type(value):
    return type(value)
