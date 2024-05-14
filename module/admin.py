# -*- coding: utf-8 -*-
from django.contrib import admin

from .models import (
    HistoricalIndustry,
    HistoricalIntroVideo,
    Industry,
    IntroVideo,
    ModTmpl,
    ModuleMedia,
    ModTmplUpload,
    ModTmplUploadFile,
    ModTmplDownloadHist,
)


@admin.register(HistoricalIntroVideo)
class HistoricalIntroVideoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "title",
        "description",
        "slug",
        "intro_video",
        "uniq_id",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = ("created", "modified", "history_date", "history_user")
    search_fields = ("slug",)


@admin.register(IntroVideo)
class IntroVideoAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "title",
        "description",
        "slug",
        "intro_video",
        "uniq_id",
    )
    list_filter = ("created", "modified")
    search_fields = ("slug",)


@admin.register(HistoricalIndustry)
class HistoricalIndustryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "title",
        "description",
        "slug",
        "code",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = ("created", "modified", "history_date", "history_user")
    search_fields = ("slug",)


@admin.register(Industry)
class IndustryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "title",
        "description",
        "slug",
        "code",
    )
    list_filter = ("created", "modified")
    search_fields = ("title",)


@admin.register(ModTmpl)
class ModTmplAdmin(admin.ModelAdmin):
    search_fields = ["mod_uniq_id", "domain__title"]
    list_display = (
        "id",
        "created",
        "modified",
        "start",
        "end",
        "status",
        "status_changed",
        "mod_uniq_id",
        "topic_uniq_id",
        # "tmpl",
        "domain",
    )
    list_filter = (
        "mod_uniq_id",
        "domain",
        "created",
        "modified",
        # "start",
        # "end",
        # "status_changed",
    )


from .models import ModuleMedia
from .resource import ModuleMediaResource
from import_export.admin import ImportExportModelAdmin


class ModuleMediaAdmin(ImportExportModelAdmin):
    search_fields = [
        "mod_uniq_id",
        "topic_uniq_id",
        "section_uniq_id",
        "img",
        "audio",
        "video",
        "filepath",
        "filename",
    ]
    resource_classes = [ModuleMediaResource]

    list_display = (
        "id",
        "created",
        "modified",
        "mod_uniq_id",
        "topic_uniq_id",
        "section_uniq_id",
        "img",
        "audio",
        "video",
        "filepath",
        "filename",
        "upload_by",
    )
    list_filter = ("mod_uniq_id", "topic_uniq_id", "section_uniq_id")


# from .models import ModuleMedia
# from .resource import ModuleMediaResource
# from import_export.admin import ImportExportModelAdmin
# class ModuleMediaAdmin(ImportExportModelAdmin):
#     resource_classes = [ModuleMediaResource]
# admin.site.register(ModuleMedia, ModuleMediaAdmin)
admin.site.register(ModuleMedia, ModuleMediaAdmin)


@admin.register(ModTmplUpload)
class ModTmplUploadAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created",
        "modified",
        "user",
        "description",
        "status",
    )
    list_filter = ("created", "modified", "user")


@admin.register(ModTmplUploadFile)
class ModTmplUploadFileAdmin(admin.ModelAdmin):
    list_display = ("id", "created", "modified", "upload", "file")
    list_filter = ("created", "modified", "upload")


@admin.register(ModTmplDownloadHist)
class ModTmplDownloadHistAdmin(admin.ModelAdmin):
    list_display = ("id", "created", "modified", "user", "mod_uniq_id")
    list_filter = ("created", "modified", "user")
