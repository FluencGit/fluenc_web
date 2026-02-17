from django.contrib import admin
from django.urls import reverse

from drfpasswordless.models import CallbackToken, RequestLog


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

class LandingPageLogFilter(admin.SimpleListFilter):
    title = "Landing Page Logs"
    parameter_name = "landing_page"

    def lookups(self, request, model_admin):
        return (
            ("registered_stu_info", "Registered Users Info Logs"),
            ("unregistered_stu_info", "Unregistered Users Info Logs"),
            ("insert_stu_info", "Insert Student Info Logs"),
            ("update_stu_info", "Update Student Info Logs"),
            ("ph_otp", "Phone OTP Logs"),
            ("email_otp", "Email OTP Logs"),
        )

    def queryset(self, request, queryset):
        if self.value() == "registered_stu_info":
            return queryset.filter(
                url__icontains="/org/getregisteredstudentinfo/"
            )

        if self.value() == "unregistered_stu_info":
            return queryset.filter(
                url__icontains="/org/getunregisteredstudentinfo/"
            )

        if self.value() == "insert_stu_info":
            return queryset.filter(
                url__icontains="/org/insertstudentinfo/"
            )
        
        if self.value() == "update_stu_info":
            return queryset.filter(
                url__icontains="/org/updatestudentinfo/"
            )
        if self.value() == "ph_otp":
            return queryset.filter(
                url__icontains="/auth/mobile/"
            )
        if self.value() == "email_otp":
            return queryset.filter(
                url__icontains="/auth/email/"
            )

        return queryset


class AdminRequestLog(admin.ModelAdmin):
    list_display = (
        "id",
        "timestamp",
        "method",
        "url",
        "user",
        "ph",
        "response_status",
        "duration",
    )
    search_fields = ("method","user","ph")
    list_filter = ("method", "response_status", LandingPageLogFilter)
    date_hierarchy = "timestamp"
    readonly_fields = ("timestamp",)
admin.site.register(RequestLog, AdminRequestLog)