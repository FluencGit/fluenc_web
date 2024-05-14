# -*- coding: utf-8 -*-
from import_export.admin import ImportExportModelAdmin

from django.contrib import admin

from .models import (
    HistoricalHostOrg,
    # HistoricalSuperAdmin,
    HostOrg,
    # Pricing,
    Sales,
    StateProv,
    # SuperAdmin,
    Taxclass,
    TermsAndCond,
    HostAdm,
    Manual,
)

from .resource import SalesResource, HostAdmResource


@admin.register(StateProv)
class StateProvAdmin(admin.ModelAdmin):
    list_display = ("id", "created", "modified", "code", "title")
    list_filter = ("created", "modified")


@admin.register(HistoricalHostOrg)
class HistoricalHostOrgAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "title",
        "description",
        "slug",
        "line1",
        "line2",
        "city",
        "country",
        "pincode",
        "pan_no",
        "gst_no",
        "contact",
        "email",
        "ph",
        "logo",
        "state_prov",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = (
        "created",
        "modified",
        "state_prov",
        "history_date",
        "history_user",
    )
    search_fields = ("slug",)


@admin.register(HostOrg)
class HostOrgAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "title",
        "description",
        "slug",
        "line1",
        "line2",
        "city",
        "state_prov",
        "country",
        "pincode",
        "pan_no",
        "gst_no",
        "contact",
        "email",
        "ph",
        "logo",
    )
    list_filter = ("created", "modified", "state_prov")
    search_fields = ("slug",)


# @admin.register(HistoricalSuperAdmin)
# class HistoricalSuperAdminAdmin(admin.ModelAdmin):
#     list_display = (
#         "id",
#         "created",
#         "modified",
#         "full_name",
#         "email",
#         "ph",
#         "user",
#         "history_id",
#         "history_date",
#         "history_change_reason",
#         "history_type",
#         "history_user",
#     )
#     list_filter = (
#         "created",
#         "modified",
#         "user",
#         "history_date",
#         "history_user",
#     )


# @admin.register(SuperAdmin)
# class SuperAdminAdmin(admin.ModelAdmin):
#     list_display = (
#         "id",
#         "created",
#         "modified",
#         "full_name",
#         "email",
#         "ph",
#         "user",
#     )
#     list_filter = ("created", "modified", "user")


@admin.register(TermsAndCond)
class TermsAndCondAdmin(admin.ModelAdmin):
    list_display = ("id", "created", "modified", "terms", "start", "end")
    list_filter = ("created", "modified", "start", "end")


@admin.register(Taxclass)
class TaxclassAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "title",
        "description",
        "slug",
        "perc",
    )
    list_filter = ("created", "modified")
    search_fields = ("slug",)


# @admin.register(Pricing)
# class PricingAdmin(admin.ModelAdmin):
#     list_display = (
#         "id",
#         "created",
#         "modified",
#         "start",
#         "end",
#         "price",
#         "disc_perc",
#     )
#     list_filter = ("created", "modified", "start", "end")
#     raw_id_fields = ("intra_st_taxes", "inter_st_taxes")


@admin.register(Sales)
class SalesAdmin(ImportExportModelAdmin):
    search_fields = ("full_name", "ph", "email", "company_name", "sales_id")
    list_display = (
        "id",
        "created",
        "modified",
        "full_name",
        "ph",
        "email",
        "sales_type",
        "internal_emp",
        "sales_id",
        "company_name",
        "line1",
        "line2",
        "city",
        "state_prov",
        "country",
        "pincode",
        "pan_no",
        "gst_no",
        "external_user",
    )
    list_filter = ("sales_type", "created", "modified")
    resource_classes = [SalesResource]


@admin.register(HostAdm)
class HostAdmAdmin(ImportExportModelAdmin):
    search_fields = ("full_name", "ph", "email")
    list_display = (
        "id",
        "created",
        "modified",
        "full_name",
        "grp2",
        "position",
        "email",
        "ph",
        "user",
        "emp_id",
        "aadhaar",
        "pan_no",
        "line1",
        "line2",
        "city",
        "state_prov",
        "country",
        "pincode",
    )
    list_filter = ("grp2", "created", "modified")
    resource_classes = [HostAdmResource]


admin.site.register(Manual)
