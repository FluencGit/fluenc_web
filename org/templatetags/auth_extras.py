from django import template
from django.contrib.auth.models import Group

register = template.Library()


@register.filter(name="can_access_rev")
def can_access_rev(user):
    user_role_set = set(user.groups.values_list("name", flat=True))
    revenue_role_set = set(["super_admin", "finance", "sales", "sales_external"])
    show_revenue = user_role_set & revenue_role_set

    return show_revenue
