from django.contrib import admin
from import_export.admin import ImportExportModelAdmin
from .models import (
    StuPreAssess,
    PreAssQuestionsMaster,
    StuPreAssProg,
    PreAssQuestionResponse,
    PreAssSectionScores,
    PreAssLsrwScores,
)

# Register your models here.
@admin.register(StuPreAssess)
class StuPretAssessAdmin(ImportExportModelAdmin):
    search_fields = ["student__full_name", "student__roll_no"]
    list_display = (
        "id",
        "created",
        "modified",
        "student",
        "uniq_id",
        "lpa",
    )
    list_filter = (
        "uniq_id",
        "student__institution",
        "student__dept",
        "created",
    )

@admin.register(PreAssQuestionsMaster)
class PreAssQuestionsMasterAdmin(ImportExportModelAdmin):
    list_display = (
        "id",
        "created_at",
        "section",
        "section_title",
        "scoring_type",
        "question_uniq_id",
        "question_text",
        # "exact_match_weight",
        # "pronunciation_weight",
        # "relevance_weight",
        # "spelling_weight",
        # "punctuations_weight",
    )
    search_fields = ["question_text","question_uniq_id", "section_title"]

@admin.register(StuPreAssProg)
class StuPreAssProgAdmin(ImportExportModelAdmin):
    list_display = (
        "id",
        "started_at",
        "completed_at",
        "student",
        "status",
        "scoring_status",
        "overall_score",
        "cefr_grade",
    )
    search_fields = ["student__full_name","student__roll_no"]

@admin.register(PreAssQuestionResponse)
class PreAssQuestionResponseAdmin(ImportExportModelAdmin):
    list_display = (
        "id",
        "created_at",
        "updated_at",
        "student",
        "assessment",
        "question",
        "processing_status",
        "user_response_text",
        "question_score",
    )
    search_fields = ["student__full_name", "student__roll_no", "processing_status"]

@admin.register(PreAssSectionScores)
class PreAssSectionScoresAdmin(ImportExportModelAdmin):
    list_display = (
        "id",
        "created_at",
        "updated_at",
        "student",
        "assessment",
        "section",
        "section_title",
        "total_questions",
        "questions_attempted",
        "section_score",
    )
    search_fields = ["assessment__student__full_name", "assessment__student__roll_no"]

@admin.register(PreAssLsrwScores)
class PreAssLsrwScoresAdmin(ImportExportModelAdmin):
    list_display = (
        "id",
        "created_at",
        "updated_at",
        "student",
        "assessment",
        "listening_score",
        "speaking_score",
        "reading_score",
        "writing_score",
        "overall_score",
        "cefr_grade",
    )
    search_fields = ["assessment__student__full_name", "assessment__student__roll_no"]
