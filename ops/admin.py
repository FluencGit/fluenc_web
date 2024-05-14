["103.155.85.193", "localhost.com"]
# -*- coding: utf-8 -*-
from django.contrib import admin

from .models import HistoricalTicket, Ticket, TicketComment, TicketCat


@admin.register(HistoricalTicket)
class HistoricalTicketAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "issue_summ",
        "issue_desc",
        "issue_dt",
        "institution",
        "dept",
        "student",
        "inst_adm",
        "dept_adm",
        "assigned_to",
        "logged_by",
        "updated_by",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = (
        "created",
        "modified",
        "issue_dt",
        "institution",
        "dept",
        "student",
        "inst_adm",
        "dept_adm",
        "assigned_to",
        "logged_by",
        "updated_by",
        "history_date",
        "history_user",
    )


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "institution",
        "dept",
        "student",
        "inst_adm",
        "dept_adm",
        "issue_summ",
        "issue_desc",
        "issue_dt",
        "assigned_to",
        "logged_by",
        "updated_by",
    )
    list_filter = (
        "created",
        "modified",
        "institution",
        "dept",
        "student",
        "inst_adm",
        "dept_adm",
        "issue_dt",
        "assigned_to",
        "logged_by",
        "updated_by",
    )


@admin.register(TicketComment)
class TicketCommentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "ticket",
        "comment",
        "host_adm",
        "student",
        "inst_adm",
        "dept_adm",
        "updated_by",
    )
    list_filter = (
        "created",
        "modified",
        "ticket",
        "host_adm",
        "student",
        "inst_adm",
        "dept_adm",
        "updated_by",
    )


admin.site.register(TicketCat)
