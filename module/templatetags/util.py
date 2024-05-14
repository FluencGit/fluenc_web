from django import template

register = template.Library()


@register.filter
def get_type(value):
    if type(value) is str:
        return "str"
    elif type(value) is dict:
        return "dict"
    elif type(value) is list:
        return "list"
    else:
        return ""

    # return str(type(value))
