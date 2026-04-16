"""
URL configuration for fluenc_web project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""


from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("terms/", views.terms),
    path("manual/", views.manual_detail),
    path("course_summ/", views.course_summ),
    path("course_overview/", views.course_overview),
    path("student/", views.student_detail),
    path("stumodtopicprog/", views.stumodtopicprog_list),
    path("stumodprog/", views.stumodprog_list),
    path("stumodassess/", views.stumodassess_list),
    path("stutopicassess/", views.stutopicassess_list),
    path("studentaudiotext/", views.student_convertaudiototext),
    path("studentvideotext/", views.student_convertvideototext),
    path("stuaudioupload/", views.student_audio_list),
    path("stuaudiouploadtranscription/", views.student_audio_transcription),
    path("stumodassessid/", views.stumodassess),
    path("fasretakecount/<int:stu_id>/<str:fas_id>/", views.fasRetakeCount),
    path("stureg/", views.student_reg),
    # path("pricing/", views.pricing_detail),
    path("pricing/", views.get_order_amount),
    path("sturegalt/", views.student_reg_alt),
    path("college/depts/<str:pk>/", views.college_depts),
    path("inst/onboard/", views.onboard_institution, name="onboard_institution"),
    path("inst/", views.list_institution, name="list_institution"),
    path("allstu/", views.list_students, name="list_students"),
    path("institute/", views.institute, name="institute"),
    path("domain/", views.domain, name="domain"),
    path("department/", views.department, name="department"),
    path(
        "getregisteredstudentinfo/",
        views.getregisteredstudentinfo,
        name="getregisteredstudentinfo",
    ),
    path(
        "getunregisteredstudentinfo/",
        views.getunregisteredstudentinfo,
        name="getunregisteredstudentinfo",
    ),
    path("getstudentinfo/", views.getstudentinfo, name="getstudentinfo"),
    path("updatestudentinfo/", views.updatestudentinfo, name="updatestudentinfo"),
    path("updateintrovideo/", views.updateintrovideo, name="updateintrovideo"),
    path("insertstudentinfo/", views.insertstudentinfo, name="insertstudentinfo"),
    path("placeorder/", views.place_order, name="place_order"),
    path("updatepayment/", views.update_payment_details, name="update_payment_details"),
    path("updatepaymenterr/", views.update_payment_err, name="update_payment_err"),
    path("getpricing/", views.getpricing, name="getpricing"),
    path("activateuser/", views.activateuser, name="activateuser"),
    path("inst/<str:pk>/", views.detail_institution, name="detail_institution"),
    path("inst/<str:pk>/dept/", views.detail_inst_dept, name="detail_inst_dept"),
    path("inst/<str:pk>/stu/", views.detail_inst_stu, name="detail_inst_stu"),
    path("inst/<str:pk>/upd/", views.update_institution, name="update_institution"),
    path("inst/<str:pk>/del/", views.delete_institution, name="delete_institution"),
    path(
        "inst/<str:inst>/dept/<str:dept>/deptadm/",
        views.list_deptadm,
        name="list_deptadm",
    ),
    path(
        "inst/<str:inst>/dept/<str:dept>/deptadm/new/",
        views.create_deptadm,
        name="create_deptadm",
    ),
    path(
        "inst/<str:inst>/dept/<str:dept>/deptadm/<int:pk>/dtl/",
        views.detail_deptadm,
        name="detail_deptadm",
    ),
    path(
        "inst/<str:inst>/dept/<str:dept>/deptadm/<int:pk>/del/",
        views.delete_deptadm,
        name="delete_deptadm",
    ),
    path(
        "inst/<str:inst>/dept/<str:dept>/deptadm/<int:pk>/upd/",
        views.update_deptadm,
        name="update_deptadm",
    ),
    path(
        "inst/<str:inst>/dept/<str:dept>/deptadm/<int:pk>/changepwd/",
        views.changepwd_deptadm,
        name="changepwd_deptadm",
    ),
    #
    path("inst/<str:inst>/instadm/", views.list_instadm, name="list_instadm"),
    path("inst/<str:inst>/instadm/new/", views.create_instadm, name="create_instadm"),
    path(
        "inst/<str:inst>/instadm/<int:pk>/dtl/",
        views.detail_instadm,
        name="detail_instadm",
    ),
    path(
        "inst/<str:inst>/instadm/<int:pk>/del/",
        views.delete_instadm,
        name="delete_instadm",
    ),
    path(
        "inst/<str:inst>/instadm/<int:pk>/upd/",
        views.update_instadm,
        name="update_instadm",
    ),
    path(
        "inst/<str:inst>/instadm/<int:pk>/changepwd/",
        views.changepwd_instadm,
        name="changepwd_instadm",
    ),
    #
    path("hostadm/", views.list_hostadm, name="list_hostadm"),
    path("hostadm/new/", views.create_hostadm, name="create_hostadm"),
    path(
        "hostadm/<int:pk>/dtl/",
        views.detail_hostadm,
        name="detail_hostadm",
    ),
    path(
        "hostadm/<int:pk>/del/",
        views.delete_hostadm,
        name="delete_hostadm",
    ),
    path(
        "hostadm/<int:pk>/upd/",
        views.update_hostadm,
        name="update_hostadm",
    ),
    path(
        "hostadm/<int:pk>/changepwd/",
        views.changepwd_hostadm,
        name="changepwd_hostadm",
    ),
    #
    path("price/", views.update_pricing, name="update_pricing"),
    path(
        "inst/<str:inst>/price/", views.update_inst_pricing, name="update_inst_pricing"
    ),
    path(
        "inst/<str:inst>/dept/<str:dept>/price/",
        views.update_dept_pricing,
        name="update_dept_pricing",
    ),
    path("inst/<int:inst>/stu/<int:pk>/", views.stu_detail, name="detail_student"),
    path(
        "inst/<int:inst>/stu/<int:pk>/file_upload/",
        views.detail_stu_file_upload,
        name="detail_stu_file_upload",
    ),
    path(
        "inst/<int:inst>/stu/<int:pk>/mod_prog/",
        views.detail_stu_mod_prog,
        name="detail_stu_mod_prog",
    ),
    path(
        "inst/<int:inst>/stu/<int:pk>/topic_prog/",
        views.detail_stu_topic_prog,
        name="detail_stu_topic_prog",
    ),
    path(
        "inst/<int:inst>/stu/<int:pk>/mod_assess/",
        views.detail_stu_mod_assess,
        name="detail_stu_mod_assess",
    ),
    path("ajax/filter-mod-assess/", views.filter_mod_assess_ajax, name="filter_mod_assess_ajax"),
    path(
        "inst/<int:inst>/stu/<int:pk>/topic_assess/",
        views.detail_stu_topic_assess,
        name="detail_stu_topic_assess",
    ),
    #
    path("coursedur/", views.update_coursedur, name="update_coursedur"),
    path(
        "inst/<str:inst>/coursedur/",
        views.update_inst_coursedur,
        name="update_inst_coursedur",
    ),
    path(
        "inst/<str:inst>/deptcoursedur/",
        views.update_dept_coursedur,
        name="update_dept_coursedur",
    ),
    path('get-department-duration/', views.get_department_duration, name='get_department_duration'),
    #
    path("passpercent/", views.update_passpercent, name="update_passpercent"),
    path(
        "inst/<str:inst>/passpercent/",
        views.update_inst_passpercent,
        name="update_inst_passpercent",
    ),
    # sales
    path("sales/", views.list_sales, name="list_sales"),
    path("sales/new/", views.create_sales, name="create_sales"),
    path("sales/<int:pk>/dtl/", views.detail_sales, name="detail_sales"),
    path("sales/<int:pk>/del/", views.delete_sales, name="delete_sales"),
    path("sales/<int:pk>/upd/", views.update_sales, name="update_sales"),
    path(
        "sales/<int:pk>/changepwd/",
        views.changepwd_sales_ext,
        name="changepwd_sales_ext",
    ),
    #
    path("data_dump/", views.data_dump, name="data_dump"),
    #
    path(
        "suadm_notify/", views.list_suadm_notifications, name="list_suadm_notifications"
    ),
    path(
        "mark_notification_as_read/<int:pk>/",
        views.mark_notification_as_read,
        name="mark_notification_as_read",
    ),
    # taxclass
    path("taxclass/", views.list_taxclass, name="list_taxclass"),
    path("taxclass/new/", views.create_taxclass, name="create_taxclass"),
    path("taxclass/<int:pk>/dtl/", views.detail_taxclass, name="detail_taxclass"),
    path("taxclass/<int:pk>/del/", views.delete_taxclass, name="delete_taxclass"),
    path("taxclass/<int:pk>/upd/", views.update_taxclass, name="update_taxclass"),
    # gst
    path("gst/", views.list_gst, name="list_gst"),
    path("gst/new/", views.create_gst, name="create_gst"),
    path("gst/<int:pk>/dtl/", views.detail_gst, name="detail_gst"),
    path("gst/<int:pk>/del/", views.delete_gst, name="delete_gst"),
    path("gst/<int:pk>/upd/", views.update_gst, name="update_gst"),
    # inv approval
    path("inst/<str:inst>/inv/", views.list_inv, name="list_inv"),
    path("inst/<str:inst>/inv/new/", views.create_inv, name="create_inv"),
    path("inst/<str:inst>/inv/<int:pk>/dtl/", views.detail_inv, name="detail_inv"),
    path("inst/<str:inst>/inv/<int:pk>/del/", views.delete_inv, name="delete_inv"),
    path("inst/<str:inst>/inv/<int:pk>/upd/", views.update_inv, name="update_inv"),
    # reports
    path("inst_rev_report/", views.inst_rev_report, name="inst_rev_report"),
    path("dept_rev_report/", views.dept_rev_report, name="dept_rev_report"),
    path("dom_rev_report/", views.dom_rev_report, name="dom_rev_report"),
    path("stu_mas_report/", views.stu_mas_report, name="stu_mas_report"),
    path("stu_mod_progress_report/", views.stu_mod_progress_report, name="stu_mod_progress_report"),
    path(
        "stu_login_report/",
        views.inactive_stu_login_report,
        name="inactive_stu_login_report",
    ),
    path("stu_score_report/", views.stu_score_report, name="stu_score_report"),
    path("ajax/load-domains-depts/", views.load_domains_departments, name="load_domains_depts"),
    path(
        "stu_time_taken_report/",
        views.stu_time_taken_report,
        name="stu_time_taken_report",
    ),
    path("stu_overall_report/", views.stu_performance_report, name="stu_performance_report"),
    path(
        "stu_mod_comp_report_inst_wise/",
        views.stu_mod_comp_report_inst_wise,
        name="stu_mod_comp_report_inst_wise",
    ),
    path("stu_mod_prog_report/", views.stu_mod_prog_report, name="stu_mod_prog_report"),
    path("cert/<int:pk>/", views.gen_cert, name="gen_cert"),
    path("cert/download/<int:pk>/", views.download_cert, name="download_cert"),
    path("verify_qrcode_payment/", views.verify_qrcode_payment, name="verify_qrcode_payment"),
    path("close_qrcode/", views.close_qrcode, name="close_qrcode"),
    path("claude_ai_analyze_text/", views.analyze_text, name="analyze_text"),
    # path("gpt_ai_analyze_text/", views.analyze_text_gpt, name="analyze_text_gpt"),

    # LPA Assessment
    path("stulangassess/", views.stupostassess),
    path("start_lpa_assessment/", views.start_lpa_assessment, name="start_lpa_assessment"),
    path("lpa_write_resp/", views.stu_lpa_write_api, name="stu_lpa_write_api"),
    path("lpa_assessment_result/",views.get_lpa_assessment_result, name= "get_lpa_assessment_result"),
    path("stu_pv_audio_evaluation/",views.student_pv_audio_evaluation, name= "student_pv_audio_evaluation")
]
