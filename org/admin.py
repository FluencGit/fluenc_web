# -*- coding: utf-8 -*-
from django.contrib import admin
from django import forms
from django.utils import timezone
from django.db import IntegrityError
from django.core.exceptions import ValidationError

from .models import (
    HistoricalInstSeqId,
    InstSeqId,
    Institution,
    HistoricalDept,
    Dept,
    HistoricalDeptAdm,
    DeptAdm,
    HistoricalMainAdm,
    MainAdm,
    HistoricalStudent,
    Student,
    HistoricalStuModTopicProg,
    StuModTopicProg,
    HistoricalStuModProg,
    StuModProg,
    HistoricalStuModAssess,
    StuModAssess,
    HistoricalStuTopicProg,
    StuTopicProg,
    HistoricalStuTopicAssess,
    StuTopicAssess,
    Order,
    OrderTaxLine,
    StuFileUpload,
    Pricing,
    CourseDuration,
    PassPercent,
    InstModMap,
    StuModMap,
    # Dashboard,
    # LoggedUser,
    # Payment,
    # HistoricalPayment,
    InvoiceApproval,
    InvApprovalDoc,
    # InvApprovalStu,
    CertTmpl,
    ChangeNotify,
    SuAdmChangeNotify,
    CashPayments,
    StuPostAssess,
    LpaQuestionsMaster,
    LpaAssessment,
    LpaQuestionResponse,
    LpaSectionScores,
    LpaLsrwScores,
)

from .resource import (
    HistoricalInstSeqIdResource,
    InstSeqIdResource,
    InstitutionResource,
    HistoricalDeptResource,
    DeptResource,
    HistoricalDeptAdmResource,
    DeptAdmResource,
    HistoricalMainAdmResource,
    MainAdmResource,
    HistoricalStudentResource,
    StudentResource,
    HistoricalStuModTopicProgResource,
    StuModTopicProgResource,
    HistoricalStuModProgResource,
    StuModProgResource,
    HistoricalStuModAssessResource,
    StuModAssessResource,
    HistoricalStuTopicProgResource,
    StuTopicProgResource,
    HistoricalStuTopicAssessResource,
    StuTopicAssessResource,
    OrderResource,
    OrderTaxLineResource,
    StuFileUploadResource,
    PricingResource,
    CourseDurationResource,
    PassPercentResource,
    InstModMapResource,
    StuModMapResource,
    # DashboardResource,
    # PaymentResource,
)

from import_export.admin import ImportExportModelAdmin


@admin.register(HistoricalInstSeqId)
class HistoricalInstSeqIdAdmin(ImportExportModelAdmin):
    resource_classes = [HistoricalInstSeqIdResource]
    list_display = (
        "id",
        "created",
        "modified",
        "pattern",
        "no_of_digits_to_pad",
        "last_created_seq_no",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = ("created", "modified", "history_date", "history_user")


@admin.register(InstSeqId)
class InstSeqIdAdmin(ImportExportModelAdmin):
    resource_classes = [InstSeqIdResource]
    list_display = (
        "id",
        "created",
        "modified",
        "pattern",
        "no_of_digits_to_pad",
        "last_created_seq_no",
    )
    list_filter = ("created", "modified")


@admin.register(Institution)
class InstitutionAdmin(ImportExportModelAdmin):
    search_fields = ["title"]
    resource_classes = [InstitutionResource]
    list_display = (
        "id",
        "created",
        "modified",
        "title",
        "description",
        "slug",
        "status",
        # "status_changed",
        "line1",
        "line2",
        "area",
        "area_code",
        "city",
        "city_code",
        "state_prov",
        "pincode",
        "pan_no",
        "gst_no",
        "contact",
        "email",
        "ph",
        "logo",
        "uniq_id",
        "sales",
        "paid_ind",
        "pre_assessment",
    )
    list_filter = (
        # "status_changed",
        "state_prov",
        "sales",
        "created",
        "modified",
        "pre_assessment"
    )
    list_select_related = ("state_prov",)
    raw_id_fields = ("domains",)


@admin.register(HistoricalDept)
class HistoricalDeptAdmin(ImportExportModelAdmin):
    search_fields = ["title", "institution__title"]
    resource_classes = [HistoricalDeptResource]
    list_display = (
        "id",
        "created",
        "modified",
        "title",
        "description",
        "slug",
        "paid_ind",
        "institution",
        "domain",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = ("created", "modified", "history_date")


@admin.register(Dept)
class DeptAdmin(ImportExportModelAdmin):
    search_fields = ["title", "institution__title"]
    resource_classes = [DeptResource]
    list_display = (
        "id",
        "created",
        "modified",
        "title",
        "description",
        "slug",
        "institution",
        "domain",
        "paid_ind",
    )
    list_filter = (
        "institution",
        "domain",
        "created",
        "modified",
    )

    list_select_related = ("institution", "domain")


@admin.register(HistoricalDeptAdm)
class HistoricalDeptAdmAdmin(ImportExportModelAdmin):
    search_fields = ["full_name"]
    resource_classes = [HistoricalDeptAdmResource]
    list_display = (
        "id",
        "created",
        "modified",
        "full_name",
        "position",
        "email",
        "ph",
        "dept",
        "user",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = (
        "created",
        "modified",
        "dept",
        "user",
        "history_date",
        "history_user",
    )

    list_select_related = ("institution", "domain")


@admin.register(DeptAdm)
class DeptAdmAdmin(ImportExportModelAdmin):
    search_fields = ["full_name"]
    resource_classes = [DeptAdmResource]
    list_display = (
        "id",
        "created",
        "modified",
        "dept",
        "full_name",
        "position",
        "email",
        "ph",
        "user",
    )
    list_filter = ("dept", "user", "created", "modified")

    list_select_related = ("user", "dept")


@admin.register(HistoricalMainAdm)
class HistoricalMainAdmAdmin(ImportExportModelAdmin):
    search_fields = ["full_name"]
    resource_classes = [HistoricalMainAdmResource]
    list_display = (
        "id",
        "created",
        "modified",
        "full_name",
        "position",
        "email",
        "ph",
        "institution",
        "user",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = (
        "created",
        "modified",
        "institution",
        "user",
        "history_date",
        "history_user",
    )

    list_select_related = ("institution", "user")


@admin.register(MainAdm)
class MainAdmAdmin(ImportExportModelAdmin):
    search_fields = ["full_name"]
    resource_classes = [MainAdmResource]
    list_display = (
        "id",
        "created",
        "modified",
        "institution",
        "full_name",
        "position",
        "email",
        "ph",
        "user",
    )
    list_filter = ("institution", "user", "created", "modified")

    list_select_related = ("institution", "user")


@admin.register(HistoricalStudent)
class HistoricalStudentAdmin(ImportExportModelAdmin):
    search_fields = [
        "full_name",
        "roll_no",
        "ph",
        "email",
        "institution__title",
        "dept__title",
    ]

    resource_classes = [HistoricalStudentResource]
    list_display = (
        "id",
        "created",
        "modified",
        "full_name",
        "email",
        "ph",
        "gender",
        "age_range",
        "year_of_study",
        "roll_no",
        "agreed_to_terms",
        "app_deviceid",
        "os_name",
        "os_version",
        "model_num",
        "brand_name",
        "playerid",
        "paid_ind",
        "start_dt",
        "end_dt",
        "duration_in_days",
        "user",
        "institution",
        "dept",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = (
        "created",
        "modified",
        "agreed_to_terms",
        "start_dt",
        "end_dt",
        "history_date",
    )
    raw_id_fields = ("user", "institution", "dept", "history_user")
    list_select_related = ("institution", "dept", "user")


@admin.register(Student)
# class StudentAdmin(ImportExportModelAdmin):
#     search_fields = [
#         "full_name",
#         "roll_no",
#         "ph",
#         "email",
#         "institution__title",
#         "dept__title",
#     ]
#     date_hierarchy = "end_dt"
#     resource_classes = [StudentResource]
#     list_display = (
#         "id",
#         "created",
#         "modified",
#         "full_name",
#         "email",
#         "ph",
#         "gender",
#         "age_range",
#         "user",
#         "year_of_study",
#         "roll_no",
#         "institution",
#         "dept",
#         "agreed_to_terms",
#         "app_deviceid",
#         "os_name",
#         "os_version",
#         "model_num",
#         "brand_name",
#         "playerid",
#         "paid_ind",
#         "start_dt",
#         "end_dt",
#         "duration_in_days",
#     )
#     list_filter = (
#         "institution",
#         "dept",
#         "start_dt",
#         "paid_ind",
#     )
#     raw_id_fields = ("user", "institution", "dept")

    # list_select_related = ("user", "institution", "dept")
    # Exclude only the fields you want to hide
    # exclude = ("device_token","otp", "otp_timestamp")
#     list_select_related = ("user", "institution", "dept")


@admin.register(HistoricalStuModProg)
class HistoricalStuModProgAdmin(ImportExportModelAdmin):
    resource_classes = [HistoricalStuModProgResource]
    list_display = (
        "id",
        "created",
        "modified",
        "mod_uniq_id",
        "topic_uniq_id",
        "section_uniq_id",
        "enter_ts",
        "exit_ts",
        "duration",
        "percentage",
        "student",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = (
        "created",
        "modified",
        "enter_ts",
        "exit_ts",
        "student",
        "history_date",
        "history_user",
    )

    list_select_related = ("student", "student__institution", "student__dept")


@admin.register(StuModProg)
class StuModProgAdmin(ImportExportModelAdmin):
    search_fields = ["student__full_name", "student__roll_no"]
    resource_classes = [StuModProgResource]
    list_display = (
        "id",
        "created",
        "modified",
        "student",
        "mod_uniq_id",
        "topic_uniq_id",
        "section_uniq_id",
        "enter_ts",
        "exit_ts",
        "duration",
        "percentage",
    )
    list_filter = ("created", "modified", "student", "enter_ts", "exit_ts")

    list_select_related = ("student", "student__institution", "student__dept")


@admin.register(HistoricalStuModAssess)
class HistoricalStuModAssessAdmin(ImportExportModelAdmin):
    search_fields = ["student__full_name", "student__roll_no"]
    resource_classes = [HistoricalStuModAssessResource]
    list_display = (
        "id",
        "created",
        "modified",
        "uniq_id",
        "assess_uniq_id",
        "answer",
        "is_correct",
        "assess",
        "score",
        "percentage",
        "student",
        "stu_mod_prog",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = (
        "created",
        "modified",
        "is_correct",
        "history_date",
        "history_user",
    )
    list_select_related = ("student", "student__institution", "student__dept")


@admin.register(StuModAssess)
class StuModAssessAdmin(ImportExportModelAdmin):
    search_fields = ["student__full_name", "student__roll_no"]
    resource_classes = [StuModAssessResource]
    list_display = (
        "id",
        "created",
        "modified",
        "student",
        "stu_mod_prog",
        "uniq_id",
        "assess_uniq_id",
        "answer",
        "is_correct",
        "assess",
        "score",
        "percentage",
    )
    list_filter = (
        "uniq_id",
        "assess_uniq_id",
        "student__institution",
        "student__dept",
        "is_correct",
        "created",
        "modified",
    )

    list_select_related = ("student", "student__institution", "student__dept")

@admin.register(StuPostAssess)
class StuPostAssessAdmin(ImportExportModelAdmin):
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


@admin.register(HistoricalStuTopicProg)
class HistoricalStuTopicProgAdmin(ImportExportModelAdmin):
    resource_classes = [HistoricalStuTopicProgResource]
    list_display = (
        "id",
        "created",
        "modified",
        "mod_uniq_id",
        "topic_uniq_id",
        "assess",
        "score",
        "percentage",
        "enter_ts",
        "exit_ts",
        "duration",
        "student",
        "stu_mod_prog",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = (
        "created",
        "modified",
        "enter_ts",
        "exit_ts",
        "student",
        "stu_mod_prog",
        "history_date",
        "history_user",
    )


@admin.register(StuTopicProg)
class StuTopicProgAdmin(ImportExportModelAdmin):
    resource_classes = [StuTopicProgResource]
    list_display = (
        "id",
        "created",
        "modified",
        "student",
        "stu_mod_prog",
        "mod_uniq_id",
        "topic_uniq_id",
        "assess",
        "score",
        "percentage",
        "enter_ts",
        "exit_ts",
        "duration",
    )
    list_filter = (
        "created",
        "modified",
        "student",
        "stu_mod_prog",
        "enter_ts",
        "exit_ts",
    )


@admin.register(HistoricalStuModTopicProg)
class HistoricalStuModTopicProgAdmin(ImportExportModelAdmin):
    search_fields = ["student__full_name", "student__roll_no"]
    resource_classes = [HistoricalStuModTopicProgResource]
    list_display = (
        "id",
        "created",
        "modified",
        "student",
        "mod_uniq_id",
        "topic_uniq_id",
        "value",
        "score",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = (
        "created",
        "modified",
        "history_date",
        "history_user",
    )
    list_select_related = ["student", "student__institution", "student__dept"]


@admin.register(StuModTopicProg)
class StuModTopicProgAdmin(ImportExportModelAdmin):
    search_fields = ["student__full_name", "student__roll_no"]
    resource_classes = [StuModTopicProgResource]
    list_display = (
        "id",
        "created",
        "modified",
        "student",
        "stu_rollno",
        "stu_inst",
        "stu_dept",
        "mod_uniq_id",
        "topic_uniq_id",
        "value",
        "score",
    )
    list_filter = (
        "mod_uniq_id",
        "topic_uniq_id",
        "student__institution",
        "student__dept",
        "created",
        "modified",
    )

    list_select_related = ["student", "student__institution", "student__dept"]

    @admin.display(description="roll_no")
    def stu_rollno(self, obj):
        return obj.student.roll_no

    @admin.display(description="institution")
    def stu_inst(self, obj):
        return obj.student.institution.title

    @admin.display(description="dept")
    def stu_dept(self, obj):
        return obj.student.dept.title


@admin.register(HistoricalStuTopicAssess)
class HistoricalStuTopicAssessAdmin(ImportExportModelAdmin):
    search_fields = ["student__full_name", "student__roll_no"]
    resource_classes = [HistoricalStuTopicAssessResource]
    list_display = (
        "id",
        "created",
        "modified",
        "answer",
        "is_correct",
        "mod_uniq_id",
        "topic_uniq_id",
        "assess",
        "score",
        "percentage",
        "student",
        "stu_topic_prog",
        "history_id",
        "history_date",
        "history_change_reason",
        "history_type",
        "history_user",
    )
    list_filter = (
        "created",
        "modified",
        "is_correct",
        "history_date",
        "history_user",
    )

    list_select_related = ["student", "student__institution", "student__dept"]


@admin.register(StuTopicAssess)
class StuTopicAssessAdmin(ImportExportModelAdmin):
    search_fields = ["student__full_name", "student__roll_no"]
    resource_classes = [StuTopicAssessResource]
    list_display = (
        "id",
        "created",
        "modified",
        "student",
        "stu_topic_prog",
        "answer",
        "is_correct",
        "mod_uniq_id",
        "topic_uniq_id",
        "assess",
        "score",
        "percentage",
    )
    list_filter = (
        "mod_uniq_id",
        "topic_uniq_id",
        "student__institution",
        "student__dept",
        "created",
        "modified",
        "is_correct",
    )

    list_select_related = ["student", "student__institution", "student__dept"]


@admin.register(Order)
class OrderAdmin(ImportExportModelAdmin):
    date_hierarchy = "dt"
    search_fields = ["student__full_name", "student__roll_no", "txn_id"]
    resource_classes = [OrderResource]
    list_display = (
        "id",
        "created",
        "modified",
        "student",
        "dt",
        "price",
        "disc_perc",
        "disc_amt",
        "tax",
        "final_price",
        "full_name",
        "email",
        "ph",
        "blg_line1",
        "blg_line2",
        "blg_city",
        "blg_state_prov",
        "blg_pincode",
        "shp_line1",
        "shp_line2",
        "shp_city",
        "shp_state_prov",
        "shp_pincode",
        "txn_id",
        "pg_order_id",
        "pg_order_state",
        "pg_payment_state",
        "razorpay_order_id",
        "razorpay_payment_id",
        "razorpay_signature",
        "razorpay_payment_err",
        "pg_order_resp",
        "pg_order_err_resp",
    )
    list_filter = (
        "created",
        "modified",
        "dt",
        "blg_state_prov",
        "shp_state_prov",
        "student__institution",
    )

    list_select_related = [
        "student",
        "student__institution",
        "student__dept",
        "blg_state_prov",
        "shp_state_prov",
    ]


@admin.register(OrderTaxLine)
class OrderTaxLineAdmin(ImportExportModelAdmin):
    resource_classes = [OrderTaxLineResource]
    list_display = ("id", "created", "modified", "order", "taxclass", "tax")
    list_filter = ("created", "modified", "order", "taxclass")

    list_select_related = ("taxclass",)


@admin.register(StuFileUpload)
class StuFileUploadAdmin(ImportExportModelAdmin):
    search_fields = ["student__full_name", "student__roll_no"]
    resource_classes = [StuFileUploadResource]
    list_display = (
        "id",
        "created",
        "modified",
        "student",
        "audio",
        "seq",
        "mod_uniq_id",
        "topic_uniq_id",
        "section_uniq_id",
    )
    list_filter = (
        "mod_uniq_id",
        "topic_uniq_id",
        "section_uniq_id",
        "created",
        "modified",
    )
    list_select_related = ["student", "student__institution", "student__dept"]


@admin.register(Pricing)
class PricingAdmin(ImportExportModelAdmin):
    search_fields = ["institution__title"]
    resource_classes = [PricingResource]
    list_display = (
        "id",
        "created",
        "modified",
        "institution",
        "dept",
        "start",
        "end",
        "price",
        "disc_perc",
    )
    list_filter = (
        "institution",
        "dept",
        "start",
        "end",
        "created",
        "modified",
    )
    raw_id_fields = ("intra_st_taxes", "inter_st_taxes")

    list_select_related = ("institution",)


@admin.register(CourseDuration)
class CourseDurationAdmin(ImportExportModelAdmin):
    search_fields = ["institution__title"]
    resource_classes = [CourseDurationResource]
    list_display = (
        "id",
        "created",
        "modified",
        "institution",
        "duration_in_days",
    )
    list_filter = ("institution", "created", "modified")
    list_select_related = ("institution",)


@admin.register(PassPercent)
class PassPercentAdmin(ImportExportModelAdmin):
    search_fields = ["institution__title"]
    resource_classes = [PassPercentResource]
    list_display = ("id", "created", "modified", "institution", "percent")
    list_filter = ("institution", "created", "modified")

    list_select_related = ("institution",)


@admin.register(InstModMap)
class InstModMapAdmin(ImportExportModelAdmin):
    search_fields = ["institution__title"]
    resource_classes = [InstModMapResource]
    list_display = (
        "id",
        "created",
        "modified",
        "institution",
        "mod_uniq_id",
    )
    list_filter = ("institution", "created", "modified")

    list_select_related = ("institution",)


@admin.register(StuModMap)
class StuModMapAdmin(ImportExportModelAdmin):
    search_fields = ["student__full_name", "student__roll_no"]
    resource_classes = [StuModMapResource]
    list_display = (
        "id",
        "created",
        "modified",
        "student",
        "mod_uniq_id",
        "start_dt",
    )
    list_filter = ("created", "modified", "start_dt")
    list_select_related = ["student", "student__institution", "student__dept"]


# @admin.register(LoggedUser)
# class LoggedUserAdmin(admin.ModelAdmin):
#     list_display = ("user",)


# @admin.register(Payment)
# class PaymentAdmin(ImportExportModelAdmin):
#     date_hierarchy = "invoice_dt"
#     search_fields = ["institution__title", "txn_id"]
#     resource_classes = [PaymentResource]
#     list_display = (
#         "id",
#         "created",
#         "modified",
#         "institution",
#         "invoice_num",
#         "invoice_dt",
#         "payment_mode",
#         "txn_id",
#         "amount",
#     )
#     list_filter = ("created", "modified", "institution")

#     list_select_related = ("institution",)


# @admin.register(HistoricalPayment)
# class HistoricalPaymentAdmin(admin.ModelAdmin):
#     date_hierarchy = "invoice_dt"
#     search_fields = ["institution__title", "txn_id"]
#     list_display = (
#         "id",
#         "created",
#         "modified",
#         "institution",
#         "invoice_num",
#         "invoice_dt",
#         "payment_mode",
#         "txn_id",
#         "amount",
#     )
#     list_filter = ("created", "modified", "institution")
#     list_select_related = ("institution",)


class InvApprovalDocInline(admin.TabularInline):
    """
    Tabular Inline View for InvApprovalDoc
    """

    model = InvApprovalDoc


@admin.register(InvoiceApproval)
class InvoiceApprovalAdmin(admin.ModelAdmin):
    inlines = [
        InvApprovalDocInline,
    ]
    list_display = (
        "id",
        "created",
        "modified",
        "institution",
        "title",
        "dt",
        "contract",
        "proforma_inv",
        "status",
        "dept",
        "stu_csv_file",
        "invoice_num",
        "invoice_dt",
        "payment_mode",
        "txn_id",
        "amount",
        "is_part_payment",
        "remarks",
    )
    list_filter = (
        "created",
        "modified",
        "institution",
        "dt",
        "dept",
        "invoice_dt",
        "is_part_payment",
    )


@admin.register(InvApprovalDoc)
class InvApprovalDocAdmin(admin.ModelAdmin):
    list_display = ("id", "created", "modified", "inv_approval", "tax_inv")
    list_filter = ("created", "modified", "inv_approval")


# admin.site.register(InvApprovalStu)
admin.site.register(CertTmpl)
admin.site.register(ChangeNotify)
admin.site.register(SuAdmChangeNotify)

class StudentAdminForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Disable the payment_amount and payment_type fields by default
        self.fields['payment_amount'].widget.attrs['disabled'] = 'disabled'
        self.fields['payment_type'].widget.attrs['disabled'] = 'disabled'

        if self.instance and self.instance.pk:  # Ensure we are working with an existing student record
            # Fetch the related order for this student, if it exists
            order = Order.objects.filter(student=self.instance).first()

            # Apply logic based on the student's paid_ind status
            if self.instance.paid_ind == 'pp':
                # Case 1: If stu_onboard is present, enable fields for cheque/netbanking
                if self.instance.stu_onboard is not None:
                    self.fields['payment_amount'].widget.attrs.pop('disabled', None)
                    self.fields['payment_type'].widget.attrs.pop('disabled', None)
                    self.fields['payment_type'].initial = 'cheque_netbanking'

                # Case 2: If stu_onboard is None, determine payment type based on Order
                elif self.instance.stu_onboard is None:
                    # Enable payment_amount field and set default payment_type to cash
                    self.fields['payment_amount'].widget.attrs.pop('disabled', None)
                    self.fields['payment_type'].initial = 'cash'

                    if order and order.razorpay_payment_id:
                        if order.qr_id:
                            self.fields['payment_type'].initial = 'scanner'
                        else :
                            self.fields['payment_type'].initial = 'razorpay'
                        # If razorpay_payment_id is found, set payment_type to Razorpay
                        self.fields['payment_type'].widget.attrs.pop('disabled', None)
                        self.fields['payment_amount'].widget.attrs.pop('disabled', None)
                        self.fields['payment_amount'].initial = order.final_price 
                        
            # Pre-populate fields with data from the model instance
            self.fields['payment_type'].initial = self.instance.payment_type


    def clean_payment_amount(self):
        payment_amount = self.cleaned_data.get('payment_amount')
        if payment_amount is not None:
            if payment_amount <= 0:
                raise ValidationError("Payment amount must be greater than 0.")
            return payment_amount
        if self.instance.payment_type == 'cash' and payment_amount is None:
            return payment_amount
        else :
            return self.instance.payment_amount or payment_amount

  
# admin.py
class StudentAdmin(ImportExportModelAdmin,admin.ModelAdmin):
    form = StudentAdminForm  

    class Media:
        js = ('org/js/student_admin.js',)

    search_fields = [
        "full_name",
        "roll_no",
        "ph",
        "email",
        "institution__title",
        "dept__title",
    ]
    date_hierarchy = "end_dt"
    resource_classes = [StudentResource]
    list_display = (
        "id",
        "created",
        "modified",
        "full_name",
        "email",
        "ph",
        "gender",
        "age_range",
        "user",
        "year_of_study",
        "roll_no",
        "institution",
        "dept",
        "agreed_to_terms",
        "app_deviceid",
        "os_name",
        "os_version",
        "model_num",
        "brand_name",
        "playerid",
        "paid_ind",
        "payment_amount",
        "start_dt",
        "end_dt",
        "duration_in_days",
    )
    list_filter = (
        "institution",
        "dept",
        "start_dt",
        "paid_ind",
    )
    raw_id_fields = ("user", "institution", "dept")
    list_select_related = ("user", "institution", "dept")

    # Exclude only the fields you want to hide
    exclude = ("device_token",)

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if obj.paid_ind == 'pp':
            # Determine the payment type based on conditions
            if obj.stu_onboard is not None:
                obj.payment_type = 'cheque_netbanking'
            elif obj.stu_onboard is None:
                order = Order.objects.filter(student=obj).first()
                if order and order.razorpay_payment_id:
                    if order.qr_id:
                        obj.payment_type  = 'scanner'
                    else:
                        # Set payment_type to Razorpay if razorpay_payment_id is present
                        obj.payment_type = 'razorpay'
                    obj.payment_amount = order.final_price
                else:
                    # Default to Cash if no razorpay_payment_id is found
                    obj.payment_type = 'cash'
    
            if obj.payment_type == 'cash' and obj.payment_amount:
                cash_payment, created = CashPayments.objects.update_or_create(
                    student=obj, 
                    defaults={
                    'amount': obj.payment_amount,
                    'full_name': obj.full_name,
                    'email': obj.email,
                    'ph': obj.ph,
                    'roll_no': obj.roll_no,
                }
                )

            # Save the updated object with payment_type
            obj.save(update_fields=['payment_type'])
admin.site.unregister(Student)
admin.site.register(Student, StudentAdmin)

class CashAdmin(admin.ModelAdmin):
    list_display=(
        "id",
        "created_at",
        "student",
        "amount",
        "full_name",
        "email",
        "ph",
        "roll_no"
    )
    search_fields = [
        "full_name",
        "roll_no",
        "ph",
        "email",
    ]
    list_filter = (
        "created_at",
        "ph",
    )
admin.site.register(CashPayments,CashAdmin)

@admin.register(LpaQuestionsMaster)
class LpaQuestionsMasterAdmin(ImportExportModelAdmin):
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

@admin.register(LpaAssessment)
class LpaAssessmentAdmin(ImportExportModelAdmin):
    list_display = (
        "id",
        "started_at",
        "completed_at",
        "student",
        "status",
        "scoring_status",
        "overall_score",
        "cefr_grade",
        "previous_attempt_score",
        "previous_attempt_cefr_grade",
    )
    search_fields = ["student__full_name","student__roll_no"]

@admin.register(LpaQuestionResponse)
class LpaQuestionResponseAdmin(ImportExportModelAdmin):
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

@admin.register(LpaSectionScores)
class LpaSectionScoresAdmin(ImportExportModelAdmin):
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

@admin.register(LpaLsrwScores)
class LpaLsrwScoresAdmin(ImportExportModelAdmin):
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