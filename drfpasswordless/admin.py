from django.contrib import admin
from django.urls import reverse

from drfpasswordless.models import CallbackToken,RequestLog


class UserLinkMixin(object):
    """
    A mixin to add a linkable list_display user field.
    """

    LINK_TO_USER_FIELD = "link_to_user"

    def link_to_user(self, obj):
        link = reverse("admin:users_user_change", args=[obj.user.id])
        return "<a href={}>{}</a>".format(link, obj.user.username)

    link_to_user.allow_tags = True
    link_to_user.short_description = "User"


class AbstractCallbackTokenInline(admin.StackedInline):
    max_num = 0
    extra = 0
    readonly_fields = ("created_at", "key", "type", "is_active")
    fields = ("created_at", "user", "key", "type", "is_active")


class CallbackInline(AbstractCallbackTokenInline):
    model = CallbackToken


class AbstractCallbackTokenAdmin(UserLinkMixin, admin.ModelAdmin):
    readonly_fields = ("created_at", "user", "key", "type", "to_alias_type")
    list_display = (
        "created_at",
        UserLinkMixin.LINK_TO_USER_FIELD,
        "key",
        "type",
        "is_active",
        "to_alias_type",
    )
    fields = ("created_at", "user", "key", "type", "is_active", "to_alias_type")
    extra = 0


@admin.register(CallbackToken)
class CallbackTokenAdmin(admin.ModelAdmin):
    search_fields = ("to_alias",)
    list_display = (
        "id",
        "created_at",
        "user",
        "is_active",
        "to_alias",
        "to_alias_type",
        "key",
        "type",
    )
    list_filter = ("created_at", "is_active")
    date_hierarchy = "created_at"

class AdminRequestLog(admin.ModelAdmin):
    list_display = (
        "id",
        "method",
        "url",
        "user_token",
        "response_status",
        "duration",
        "timestamp",
    )
    search_fields = ("method","user_token")
    list_filter = ("method", "response_status","user_token", "timestamp")
    date_hierarchy = "timestamp"
    readonly_fields = ("timestamp",)
admin.site.register(RequestLog, AdminRequestLog)