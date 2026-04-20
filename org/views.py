from django.forms import modelformset_factory
from django.utils.text import slugify
import django_filters
from django.core.paginator import Paginator
from django.db.models import Avg, Sum, Count
from django.db.models import OuterRef, Subquery
from django.db.models.functions import JSONObject, Upper
from django.forms import inlineformset_factory
from django.core.exceptions import PermissionDenied
from django.core.files.uploadedfile import InMemoryUploadedFile
from django_fsm import TransitionNotAllowed
import pdfkit
from rest_framework.renderers import BaseRenderer
from rest_framework.decorators import action, api_view, authentication_classes
from rest_framework.exceptions import ValidationError 
import collections
import csv
import decimal
import io
import json
import string
import urllib.parse
import uuid
from datetime import datetime, timedelta
import re
import ffmpeg
import numpy as np
import razorpay
import requests
import soundfile as sf
import whisper
from django import forms
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
    user_passes_test,
)
from django.contrib.auth.models import Group
from django.core.serializers import serialize
from django.db import transaction
from django.db.models import Q
from django.forms.models import model_to_dict
from django.http import HttpResponse, HttpResponseRedirect, JsonResponse, Http404
from django.shortcuts import render, reverse, get_object_or_404, redirect
from django.utils import timezone
from django_readers import pairs, qs, specs
from pydub import AudioSegment
from rest_framework import status
from rest_framework.decorators import (
    api_view,
    parser_classes,
    permission_classes,
    renderer_classes,
)
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny, DjangoModelPermissions
from rest_framework.response import Response

from hostorg.models import (
    StateProv,
    Taxclass,
    TermsAndCond,
    HostAdm,
    Sales,
    Gst,
    Manual,
)
from module.models import Industry
from firebase_admin import auth
from .forms import DeptFormset, CreateInstForm, UpdateInstForm, DeptMdlForm
# , GenerateScannerForm
from .models import (
    CourseDuration,
    PassPercent,
    Dept,
    DeptAdm,
    Institution,
    InstModMap,
    MainAdm,
    Order,
    OrderTaxLine,
    Pricing,
    Student,
    StuFileUpload,
    StuModAssess,
    StuModMap,
    StuModTopicProg,
    StuModProg,
    StuTopicAssess,
    # Payment,
    InvoiceApproval,
    InvApprovalDoc,
    CertTmpl,
    StuOnboardStatus,
    SuAdmChangeNotify,
    ChangeNotify,
    Pricing,
    CashPayments,
    StuPostAssess,
    LpaAssessment,
    LpaQuestionsMaster,
    LpaQuestionResponse,
    LpaSectionScores,
    LpaLsrwScores,
)
from . import serializers
from .serializers import (
    InstitutionSerializer,
    NewStuModAssessSerializer,
    NewStuModProgSerializer,
    NewStuTopicAssessSerializer,
    NewStuModTopicProgSerializer,
    PlaceOrderSerializer,
    # PricingSerializer,
    StudentRegAltSerializer,
    StudentRegSerializer,
    StudentSerializer,
    StuFileUploadSerializer,
    StuNewFileUploadSerializer,
    StuModAssessSerializer,
    StuModProgSerializer,
    StuModTopicProgSerializer,
    StuTopicAssessSerializer,
    TermsSerializer,
    UpdatePaymentErrSerializer,
    UpdatePaymentSerializer,
    ManualSerializer,
    CourseSummSerializer,
    CourseOverviewSerializer,
    devicetoken,
    NewStuPostAssessSerializer,
    PVSectionSerializer,
)

from preassess.models import StuPreAssProg
from drfpasswordless.models import CallbackToken
from verification.models import NewUser
from firebase_admin import auth as firebase_auth
from django.contrib.auth import authenticate, login
from verification.emailservice import EmailService
import time
from twilio.rest import Client
from requests.auth import HTTPBasicAuth
import mimetypes
import os
import threading
import tempfile
from html import escape
import math
CUST_USER = get_user_model()
from django.apps import apps
import logging
from django.db.models import Min

logger = logging.getLogger(__name__)

from fluenc_web.utils import get_inst_by_role

class InvalidStatusTransition(Exception):
    pass


class NotEnoughPermission(Exception):
    pass


class StuOnboardError(Exception):
    pass


class NoEditAllowedError(Exception):
    pass


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", MultipleFileInput())
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single_file_clean = super().clean
        if isinstance(data, (list, tuple)):
            result = [single_file_clean(d, initial) for d in data]
        else:
            result = single_file_clean(data, initial)
        return result


# used
@api_view(["GET"])
def manual_detail(request):
    qs = Manual.objects.all()

    if not qs:
        return Response(status=status.HTTP_404_NOT_FOUND)

    serializer = ManualSerializer(qs.first())
    return Response(serializer.data)


# used
@api_view(["GET"])
def course_summ(request):
    qs = Manual.objects.all()

    if not qs:
        return Response(status=status.HTTP_404_NOT_FOUND)

    serializer = CourseSummSerializer(qs.first())
    return Response(serializer.data)

@api_view(["GET"])
def course_overview(request):
    qs = Manual.objects.all()

    if not qs:
        return Response(status=status.HTTP_404_NOT_FOUND)

    serializer = CourseOverviewSerializer(qs.first())
    return Response(serializer.data)

# used
@api_view(["GET", "POST"])
def stumodtopicprog_list(request):
    """
    List all code snippets, or create a new snippet.
    """

    # from request.user -> student
    # group check
    student = Student.objects.get(user=request.user)

    if request.method == "GET":
        # only latest rec needed here
        # progs = StuModProg.objects.latest('created')
        progs = StuModTopicProg.objects.filter(student=student).order_by("-created")
        serializer = StuModTopicProgSerializer(progs, many=True)
        return Response(serializer.data)

    elif request.method == "POST":
        # created, modified will not be passed
        serializer = NewStuModTopicProgSerializer(data=request.data)
        if serializer.is_valid():
            # serializer.save()

            stu = {"student": student}
            stu.update(serializer.validated_data)

            StuModTopicProg.objects.get_or_create(**stu)
            # StuModProg.objects.get_or_create(**serializer.validated_data)

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# used
@api_view(["GET", "POST"])
def stumodprog_list(request):
    """
    List all code snippets, or create a new snippet.
    """
    
    # from request.user -> student
    # group check
    student = Student.objects.get(user=request.user)

    if request.method == "GET":
        # only latest rec needed here
        # progs = StuModProg.objects.latest('created')
        progs = StuModProg.objects.filter(student=student).order_by("-created")
        serializer = StuModProgSerializer(progs, many=True)
        return Response(serializer.data)

    elif request.method == "POST":
        # created, modified will not be passed
        serializer = NewStuModProgSerializer(data=request.data)
        if serializer.is_valid():
            # serializer.save()

            with transaction.atomic():
                logger.debug(serializer.validated_data)

                stu = {"student": student}
                stu.update(serializer.validated_data)

                StuModProg.objects.get_or_create(**stu)
                # StuModProg.objects.get_or_create(**serializer.validated_data)

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# used
# track student assessment
# mod assess
@api_view(["GET", "POST"])
def stumodassess_list(request):
    """
    List all code snippets, or create a new snippet.
    """
    student = Student.objects.get(user=request.user)
    # from request.user -> student

    if request.method == "GET":
        # only latest rec needed here
        # progs = StuModProg.objects.latest('created')
        uniq_id = request.GET["uniq_id"]
        assess_uniq_id = request.GET["assess_uniq_id"]
        progs = StuModAssess.objects.filter(
            student=student, uniq_id=uniq_id, assess_uniq_id=assess_uniq_id
        ).order_by("-created")
        success_progs = [prog for prog in progs if prog.assess.get("alreadytaken") is True ]  
        serializer = StuModAssessSerializer(success_progs, many=True)
        return Response(serializer.data)

    # elif request.method == "POST":
    #     # created, modified will not be passed
    #     serializer = NewStuModAssessSerializer(data=request.data)
    #     if serializer.is_valid():
    #         # serializer.save()

    #         with transaction.atomic():
    #             logger.debug(serializer.validated_data)
    #             uniq_id = serializer.validated_data["uniq_id"]
    #             assess_uniq_id = serializer.validated_data["assess_uniq_id"]
    #             # student = serializer.validated_data["student"]
    #             # StuModAssess.objects.get_or_create(
    #             #     uniq_id=uniq_id,
    #             #     assess_uniq_id=assess_uniq_id,
    #             #     student=student,
    #             #     defaults={
    #             #         "assess": serializer.validated_data["assess"],
    #             #         "score": serializer.validated_data["score"],
    #             #         "percentage": serializer.validated_data["percentage"],
    #             #     },
    #             # )
    #             StuModAssess.objects.create(
    #                 uniq_id=uniq_id,
    #                 assess_uniq_id=assess_uniq_id,
    #                 student=student,
    #                 assess=serializer.validated_data["assess"],
    #                 score=serializer.validated_data["score"],
    #                 percentage=serializer.validated_data["percentage"],
    #                 )
    #         return Response(serializer.data, status=status.HTTP_201_CREATED)
    #     return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    elif request.method == "POST":
        # created, modified will not be passed
        serializer = NewStuModAssessSerializer(data=request.data)
        if serializer.is_valid():
            # serializer.save()

            with transaction.atomic():
                logger.debug(serializer.validated_data)
                uniq_id = serializer.validated_data["uniq_id"]
                assess_uniq_id = serializer.validated_data["assess_uniq_id"]
                assignmentStatus = serializer.validated_data["assess"]["assignmentStatus"]

                previous_qs = StuModAssess.objects.filter(uniq_id=uniq_id,assess_uniq_id=assess_uniq_id,student=student)
                if previous_qs.exists():
                    last_record = previous_qs.first()
                    retakeCount = last_record.assess["retakeCount"] + 1
                    retaken = True
                else:
                    if assignmentStatus == "failed":
                        retakeCount = 1
                        retaken = True
                    else:
                        retakeCount = 0
                        retaken = False
                assess_data = serializer.validated_data["assess"]
                assess_data["retakeCount"] = retakeCount
                assess_data["retaken"] = retaken

                if assignmentStatus=="success":
                    exists = StuModAssess.objects.filter(
                        uniq_id=uniq_id, assess_uniq_id=assess_uniq_id, student=student ,assess__assignmentStatus=assignmentStatus
                    ).exists()

                    if not exists:  
                        StuModAssess.objects.create(
                            uniq_id=uniq_id,
                            assess_uniq_id=assess_uniq_id,
                            student=student,
                            assess=assess_data,
                            score=serializer.validated_data["score"],
                            percentage=serializer.validated_data["percentage"],
                        )
                else: 
                    obj, created = StuModAssess.objects.update_or_create(
                        uniq_id=uniq_id,
                        assess_uniq_id=assess_uniq_id,
                        student=student,
                        defaults={
                            "assess": assess_data,
                            "score": serializer.validated_data["score"],
                            "percentage": serializer.validated_data["percentage"],
                        },
                    )

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# used
@api_view(["GET"])
def stumodassess(request):
    """
    List all code snippets, or create a new snippet.
    """
    student = Student.objects.get(user=request.user)
    # from request.user -> student

    if request.method == "GET":
        # only latest rec needed here
        # progs = StuModProg.objects.latest('created')
        uniq_id = request.query_params["uniq_id"]
        progs = StuModAssess.objects.filter(student=student, uniq_id=uniq_id).order_by(
            "-created"
        )
        success_progs = [prog for prog in progs if prog.assess.get("alreadytaken") is True ]
        serializer = StuModAssessSerializer(success_progs, many=True)
        return Response(serializer.data)

from decimal import Decimal
def calculate_and_store_lpa_scores(student, assessment):
    """
    Calculates section scores, LSRW scores and updates assessment
    """
    # STEP 1: SECTION SCORE CALCULATION

    total_questions_map = dict(
        LpaQuestionsMaster.objects
        .filter(is_active=True)
        .values_list("section")
        .annotate(cnt=Count("id"))
    )
    section_data = (
        LpaQuestionResponse.objects
        .filter(
            assessment=assessment,
            student=student,
            processing_status="completed",
            question_score__isnull=False
        )
        .values(
            "question__section",
            "question__section_title"
        )
        .annotate(
            avg_score=Avg("question_score"),
            total_score=Sum("question_score"), 
            questions_attempted=Count("id",
                filter=Q(question_score__isnull=False)
            )
        )
    )

    section_score_map = {}

    for sec in section_data:
        section = sec["question__section"]
        raw_total_score = sec.get("total_score", 0)
        total_score = Decimal(raw_total_score) if raw_total_score is not None else Decimal("0")
        total_questions = total_questions_map.get(section, 0)

        # Avoid division by zero
        if total_questions > 0:
            section_score = (total_score / Decimal(total_questions)).quantize(
                Decimal("0.01")
            )
        else:
            section_score = Decimal("0.00")
        
        section_score_map[section] = section_score

        LpaSectionScores.objects.update_or_create(
            assessment=assessment,
            student=student,
            section=section,
            defaults={
                "section_title": sec["question__section_title"],
                "section_score": section_score,
                "total_questions": total_questions,
                "questions_attempted": sec["questions_attempted"],
                "updated_at": timezone.now()
            }
        )

    # STEP 2: SECTION LOOKUP HELPER FUNCTION

    def S(code):
        return section_score_map.get(code, Decimal("0"))

    A = S("A")
    B = S("B")
    C = S("C")
    D = S("D")
    E = S("E")
    F = S("F")
    G = S("G")
    H = S("H")

    # STEP 3: LSRW FORMULA CALCULATION

    listening = (
        (A * 10) + (B * 8) + (C * 10) + (E * Decimal("7.5")) + (H * Decimal("2.5"))
    ) / Decimal("38")

    speaking = (
        (A * 10) + (B * 8) + (C * 10) + (G * 3)
    ) / Decimal("31")

    reading = (
        (D * 4) + (F * 5) + (G * 3)
    ) / Decimal("12")

    writing = (
        (D * 4) + (E * Decimal("7.5")) + (F * 5) + (H * Decimal("2.5"))
    ) / Decimal("19")

    listening = listening.quantize(Decimal("0.01"))
    speaking = speaking.quantize(Decimal("0.01"))
    reading = reading.quantize(Decimal("0.01"))
    writing = writing.quantize(Decimal("0.01"))

    overall_score = (
        (listening * Decimal("0.38")) +
        (speaking  * Decimal("0.31")) +
        (reading   * Decimal("0.12")) +
        (writing   * Decimal("0.19"))
    )

    overall_score = overall_score.quantize(Decimal("0.01"))

    def calculate_cefr(overall_score):
        """
        overall_score expected in range 0–100
        """

        score = Decimal(overall_score)

        if score <= 30:
            return "A1"
        elif score <= 50:
            return "A2"
        elif score <= 70:
            return "B1"
        elif score <= 80:
            return "B2"
        elif score <= 90:
            return "C1"
        else:
            return "C2"
        
    cefr_grade = calculate_cefr(overall_score)

    # STEP 4: SAVE LSRW SCORES

    LpaLsrwScores.objects.update_or_create(
        assessment=assessment,
        student=student,
        defaults={
            "listening_score": listening,
            "speaking_score": speaking,
            "reading_score": reading,
            "writing_score": writing,
            "overall_score": overall_score,
            "cefr_grade": cefr_grade
        }
    )

    # STEP 5: UPDATE ASSESSMENT
    if assessment.overall_score is not None and assessment.cefr_grade is not None:
        assessment.previous_attempt_score = assessment.overall_score
        assessment.previous_attempt_cefr_grade = assessment.cefr_grade

    assessment.status = "completed"
    assessment.scoring_status = "completed"
    assessment.completed_at = timezone.now()
    assessment.overall_score = overall_score
    assessment.cefr_grade = cefr_grade
    assessment.save()


@api_view(["GET", "POST"])
def stupostassess(request):
    """
    List all code snippets, or create a new snippet.
    """
    student = Student.objects.get(user=request.user)

    if request.method == "GET":
        stu_post_assess = (
            StuPostAssess.objects
            .filter(student=student)
            .order_by("-id")
            .first()
        )
            
        retake_count = 0
        is_completed = False
        already_taken = False

        if stu_post_assess and stu_post_assess.lpa:
            lpa = stu_post_assess.lpa

            if isinstance(lpa, list) and lpa:
                last_obj = lpa[-1]
                retake_count = last_obj.get("retakeCount", 0)
                already_taken = last_obj.get("AlreadyTaken", False)

                # completed only when retakeCount == 5
                if retake_count >= 5:
                    is_completed = True

        return Response(
            {
                "student": student.roll_no,
                "retakeCount": retake_count,
                "is_completed": is_completed,
                "AlreadyTaken": already_taken,
            },
            status=status.HTTP_200_OK
        )
    
    elif request.method == "POST":
        serializer = NewStuPostAssessSerializer(data=request.data)
        if serializer.is_valid():

            with transaction.atomic():
                logger.debug(serializer.validated_data)
                uniq_id = serializer.validated_data["uniq_id"]
                student = serializer.validated_data["student"]
                lpa = serializer.validated_data["lpa"]

                existing_obj = StuPostAssess.objects.filter(
                    uniq_id=uniq_id,
                    student=student
                ).first()

                if existing_obj is None:
                    last_obj = lpa[-1]
                    if last_obj.get("type") == "end":
                        last_obj["retakeCount"] = 1
                        last_obj["AlreadyTaken"] = True
                else:
                    if isinstance(existing_obj.lpa, list) and lpa:
                        prev_count = existing_obj.lpa[-1].get("retakeCount", 0)
                        last_obj = lpa[-1]
                        if last_obj.get("type") == "end":
                            last_obj["retakeCount"] = prev_count + 1
                            last_obj["AlreadyTaken"] = True
                    
                StuPostAssess.objects.update_or_create(
                    uniq_id=uniq_id,
                    student=student,
                    defaults={
                        "lpa": lpa
                    }
                )

                # LPA Score calculations and store
                if last_obj.get("type") == "end":
                    try:
                        assessment = (
                            LpaAssessment.objects
                            .filter(student=student, status="in_progress")
                            .order_by("-id")
                            .first()
                        )

                        if not assessment:
                            logger.warning(
                                f"No active LPA assessment found for student {student.id}"
                            )
                        else:
                            calculate_and_store_lpa_scores(student, assessment)

                    except Exception as e:
                        logger.exception(
                            f"LPA scoring failed for student {student.id}: {str(e)}"
                        )

                        # OPTIONAL: mark assessment as error state
                        if assessment:
                            assessment.scoring_status = "error"
                            assessment.save(update_fields=["scoring_status"])

            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    
@api_view(["GET"])
@permission_classes([AllowAny])
def fasRetakeCount(request, stu_id, fas_id):

    student = get_object_or_404(Student, id=stu_id)

    # Get the latest record based on created timestamp
    latest_record = (
        StuModAssess.objects
        .filter(student=student, uniq_id=fas_id)
        .order_by("-created")
        .first()
    )

    if not latest_record:
        return Response({}, status=200)

    serializer = StuModAssessSerializer(latest_record)
    return Response(serializer.data)


# used
# topic assess/practice
@api_view(["GET", "POST"])
def stutopicassess_list(request):
    # from request.user -> student

    student = Student.objects.get(user=request.user)

    if request.method == "GET":
        # only latest rec needed here
        # progs = StuModProg.objects.latest('created')
        mod_uniq_id = request.GET["mod_uniq_id"]
        topic_uniq_id = request.GET["topic_uniq_id"]
        progs = StuTopicAssess.objects.filter(
            student=student, mod_uniq_id=mod_uniq_id, topic_uniq_id=topic_uniq_id
        ).order_by("-created")
        serializer = StuTopicAssessSerializer(progs, many=True)
        return Response(serializer.data)

    elif request.method == "POST":
        # created, modified will not be passed
        serializer = NewStuTopicAssessSerializer(data=request.data)
        if serializer.is_valid():
            # serializer.save()

            with transaction.atomic():
                logger.debug(serializer.validated_data)

                mod_uniq_id = serializer.validated_data["mod_uniq_id"]
                topic_uniq_id = serializer.validated_data["topic_uniq_id"]
                # student = serializer.validated_data["student"]

                StuTopicAssess.objects.get_or_create(
                    mod_uniq_id=mod_uniq_id,
                    topic_uniq_id=topic_uniq_id,
                    student=student,
                    defaults={
                        "assess": serializer.validated_data["assess"],
                        "score": serializer.validated_data["score"],
                        "percentage": serializer.validated_data["percentage"],
                    },
                )
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


def get_pass_percent(inst):
    """
    Retrieves the pass percentage for a given institution.

    This function takes an 'inst' parameter representing the institution and retrieves the pass percentage
    associated with it. If no pass percentage is found for the given institution, it falls back to the pass
    percentage set for all institutions (institution=None).

    :param inst: The institution for which the pass percentage is to be retrieved.
    :type inst: object
    :return: The pass percentage for the specified institution.
    :rtype: float
    :raises AssertionError: If no pass percentage is found for the institution or if the pass percentage is empty or zero.
    """

    pp = 0
    pp_qs = PassPercent.objects.filter(Q(institution=None) | Q(institution=inst))

    pp_recs = list(pp_qs)
    assert pp_recs, "Please setup Pass Percentage!"

    recs = list(filter(lambda x: x.institution is not None, pp_recs))
    if recs:
        pp = recs[0].percent
        assert pp, "pass percent cant be empty/None/zero"
    else:
        recs = list(filter(lambda x: x.institution is None, pp_recs))

        assert recs, "Please setup Pass Percentage!"
        if recs:
            pp = recs[0].percent
            assert pp, "pass percent cant be empty/None/zero"

    return pp


# student detail


# used
@api_view(["GET", "PUT"])
@permission_classes([AllowAny])
def student_detail(request):
    # looks like we need to pass inst id as well

    # print(request.user)
    student = None
    # return request
    try:
        student = Student.objects.select_related("institution").get(user=request.user)
    except Student.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == "GET":
        pass_percent = get_pass_percent(student.institution)

        serializer = StudentSerializer(student, context={"pass_percent": pass_percent})
        inst_id = serializer.data.get('institution_id')
        inst_logo = None
        inst_uniq_id = None
        mobile_input = None
        lpa_module = None
        pre_assessment = None
        if inst_id:
            try:
                inst = Institution.objects.get(id=inst_id)
                if inst.logo:
                    inst_logo = inst.logo.url.split("?")[0] 
                inst_uniq_id = inst.uniq_id
                mobile_input = inst.mobile_input
                lpa_module = inst.lpa_module
                pre_assessment = inst.pre_assessment
            except Institution.DoesNotExist:
                inst_logo = None

        response_data = serializer.data
        response_data["institution_logo"] = inst_logo
        response_data["inst_uniq_id"] = inst_uniq_id
        response_data["mobile_input"] = mobile_input
        response_data["lpa_module"] = lpa_module
        response_data["pre_assessment"] = pre_assessment
        return Response(response_data)
    elif request.method == "PUT":
        serializer = StudentSerializer(student, data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    return Response(serializer.data)
import gc 
# from fluenc_web.wsgi import application
# whisper_model = getattr(application, "whisper_model", None)
# if whisper_model is None:
#     try:
#         org_config.whisper_model = whisper.load_model("base")
#         whisper_model = org_config.whisper_model
#         print("Whisper model loaded loaded locally.")
#     except Exception as e:
#         print(f"Error loading Whisper model: {e}")
#         whisper_model = None
lock = threading.Lock()

def download_file(url, file_path):
    """Stream file download to save memory."""
    try:
        with requests.get(url, stream=True) as r:
            r.raise_for_status()
            with open(file_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
    except Exception as e:
        logger.exception("Error downloading file")
        raise e

def preprocess_audio(input_path, output_path):
    """Convert the audio to mono and set the frame rate to 16000Hz."""
    try:
        audio = AudioSegment.from_file(input_path)
        # Convert to mono channel and set the sampling rate to 16000 Hz
        audio = audio.set_channels(1).set_frame_rate(16000)
        audio.export(output_path, format="wav")
    except Exception as e:
        logger.exception("Error preprocessing audio file")
        raise e

@api_view(["POST"])
def student_convertaudiototext(request):
    path = request.data.get("path", "").strip()
    filename = request.data.get("filename", "").strip()

    if not path or not filename:
        return Response({"error": "Missing 'path' or 'filename' parameter"}, status=400)

    # Use tempfile to create unique file names for each request
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".ogg") as temp_ogg_file:
            audio_file_path = temp_ogg_file.name
            # Download the file to the temporary location
            download_file(path, audio_file_path)

        # Preprocess the audio file before transcription
        try:
            with tempfile.NamedTemporaryFile(delete=False, suffix=".wav") as temp_wav_file:
                temp_audio_path = temp_wav_file.name
                preprocess_audio(audio_file_path, temp_audio_path)

            # Transcription
            try:
                # Use lock to ensure thread-safe transcription
                with lock:
                    # if whisper_model is None:
                    #     return JsonResponse({"error": "Whisper model not initialized"}, status=500)
                    # whisper_model = whisper.load_model("base")
                    # transcription = whisper_model.transcribe(temp_audio_path, fp16=False)
                    # result = transcription["text"]
                    headers = {"Authorization": f"Bearer {LEMONFOX_API_KEY}"}
                    response = requests.post(
                        LEMONFOX_API_URL,
                        headers=headers,
                        files={"file": ("audio.wav", open(temp_audio_path, "rb"), "audio/wav")},
                        data={"language": "english"},
                        timeout=120,
                    )

                    if response.status_code == 200:
                        transcription_result = response.json()
                        result = transcription_result.get("text", "").strip()

                        if isEnglish(result):
                            regex = r"(\.{1,5})"
                            result = re.sub(regex, ".", result)
                            result = result
                        else:
                            result = ""
                    else:
                        logger.error(f"LemonFox API Error: {response.status_code} {response.text}")
                        return Response({"error": "Transcription failed via API"}, status=500)
            except Exception as e:
                logger.exception("Error during transcription")
                return Response({"error": "Failed to transcribe audio file"}, status=500)

        except Exception as e:
            logger.exception("Error preprocessing audio file")
            return Response({"error": "Failed to preprocess audio file"}, status=500)
        finally:
            # Clean up temporary audio files
            os.remove(audio_file_path)
            os.remove(temp_audio_path)
        # Trigger garbage collection
        gc.collect()

    except Exception as e:
        logger.exception("Error downloading or handling audio file")
        return Response({"error": "Failed to process the audio file"}, status=500)

    return Response(result)

# previous audio to text code
# @api_view(["POST"])
# def student_convertaudiototext(request):
#     path = request.data.get("path", "").strip()
#     filename = request.data.get("filename", "").strip()
#     # path = request.POST["path"].strip()
#     # filename = request.POST["filename"].strip()
#     audio_file_path = f"/tmp/{filename}.ogg"

#     try:
#         r = requests.get(path)
#         with open(audio_file_path, "wb") as f:
#             f.write(r.content)

#     except Exception as e:
#         logger.exception(
#             f"error saving uploaded audio file on server -{audio_file_path}"
#         )
#         # need to return a error response to client
#         raise e

#     result = None

#     try:
#         # print("Writing")
        #    speech = whisper.load_model("base")
#         whisp = speech.transcribe(audio_file_path, fp16=False)
#         result = whisp["text"]

#         if isEnglish(result):
#             regex = r"(\.{1,5})"
#             result = re.sub(regex, ".", result)
#             result = result
#         else:
#             result = ""
#         logger.debug(result)
#     except Exception as e:
#         logger.exception(f"error transcribing speech to text.")
#         # need to return a error response to client
#         raise e

#     return Response(result)
def isEnglish(s):
    return s.isascii()


# obsolete
@api_view(["POST"])
def student_convertvideototext(request):
    path = request.POST["path"].strip()
    # print(path)
    filename = request.POST["filename"].strip()
    # print(filename)

    audio_file_path = f"/tmp/{filename}.mp4"
    try:
        r = requests.get(path)
        with open(audio_file_path, "wb") as f:
            f.write(r.content)
    except Exception as e:
        logger.exception(
            f"error saving uploaded audio file on server -{audio_file_path}"
        )
        # need to return a error response to client
        raise e

    result = None

    try:
        # print("Writing")
        speech = whisper.load_model("base")
        whisp = speech.transcribe(audio_file_path, fp16=False)
        result = whisp["text"]
        if isEnglish(result):
            result = result
        else:
            result = ""
        logger.debug(result)
    except Exception as e:
        logger.exception(f"error transcribing speech to text.")
        # need to return a error response to client
        raise e

    return Response(result)


# used
@api_view(["GET"])
@permission_classes((AllowAny,))
def institute(request):
    institute = Institution.objects.filter(status="onboarded")
    querydata = []
    for i in institute:
        data = {}
        data["id"] = i.id
        data["title"] = i.title
        data["line1"] = i.line1
        data["line2"] = i.line2
        data["area"] = i.area
        data["area_code"] = i.area_code
        data["city"] = i.city
        data["city_code"] = i.city_code
        data["pincode"] = i.pincode
        state = StateProv.objects.get(id=i.state_prov_id)
        if state:
            data["state_code"] = state.code
            data["state_title"] = state.title
            data["state_id"] = state.id
        data["email"] = i.email
        data["contact"] = i.contact
        data["ph"] = i.ph
        data["inst_uniq_id"] = i.uniq_id
        data["mobile_input"] = i.mobile_input
        data["lpa_module"] = i.lpa_module
        data["pre_assessment"] = i.pre_assessment

        querydata.append(data)
    json_object = json.dumps(querydata, indent=4)
    return HttpResponse(json_object, content_type="application/json")


# used
@api_view(["GET"])
@permission_classes((AllowAny,))
def domain(request):
    industry = Industry.objects.all()
    querydata = []
    for i in industry:
        data = {}
        data["id"] = i.id
        data["title"] = i.title
        querydata.append(data)
    json_object = json.dumps(querydata, indent=4)
    return HttpResponse(json_object, content_type="application/json")


# used
@api_view(["GET"])
@permission_classes((AllowAny,))
def department(request):
    id = request.query_params["id"]
    dept = Dept.objects.filter(institution_id=id, institution__status="onboarded")
    querydata = []
    for i in dept:
        data = {}
        data["id"] = i.id
        data["title"] = i.title
        querydata.append(data)
    json_object = json.dumps(querydata, indent=4)
    return HttpResponse(json_object, content_type="application/json")


# used
# students get into system in 2 ways
# either thru student onboarding -- set of students and invoice info will get into system
#      -- approval flow
#             -- new  -- only students info available
#             -- fin_approved (finance) -- students + invoice info available
#             -- approved (super admin) -- paid flat set + course duration set at this point
#      -- register user
#             -- login info set + student details update ( gender, year of study, ) + device info(sim id, brand etc)  + agree to terms
#
# either thru razor pay
#       -- on demand student
#             -- student info -- student
#             -- login info (auth user) + inactive ( 1st api call)


#             -- paid + course duration (after payment in razor pay) + active (  razor pay update api call)
#


# used
# registered student -- via student onbarding
@api_view(["GET"])
@permission_classes((AllowAny,))
def getregisteredstudentinfo(request):
    institutionid = request.query_params["institutionid"].strip().upper()
    rollno = request.query_params["rollno"].strip().upper()
    ph = request.query_params["phone"]
    if ph:
        ph = ph.strip().replace(" ", "")
    # logger.info(str(institutionid))
    # logger.info(str(rollno))
    # logger.info(str(ph))
    try:
        inst = Institution.objects.get(uniq_id=institutionid, status="onboarded")
    except Institution.DoesNotExist:
        inst = None
    try:
        if inst is None:
            data = {}
            data[
                "error"
            ] = "Please Provide Correct Institution ID to Proceed,Please Contact Fluenc Administrator"
            json_object = json.dumps(data, indent=4)
            return HttpResponse(json_object, content_type="application/json")
        logger.info("Id is " + str(inst.id))
        stu = Student.objects.select_related("stu_onboard").annotate(
                upper_roll_no=Upper('roll_no')).get(
            institution_id=inst.id, upper_roll_no=rollno
        )
        order_status = Order.objects.filter(student_id=stu.id).first()
        if order_status and order_status.qr_id:
            if stu.paid_ind == "np":
                logger.info("entering to the verify payment method.")
                response = requests.get(
                    f"https://api.razorpay.com/v1/payments/qr_codes/{order_status.qr_id}/payments",
                    auth=HTTPBasicAuth(key_id, key_secret)
                )
                if response.status_code != 200:
                    return Response({"error": "Error fetching payment details from Razorpay"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
                payments = response.json()
                successful_payment = next(
                    (p for p in payments.get("items", []) if p.get("status") == "captured"), None
                )

                if successful_payment:
                    payment_id = successful_payment.get("id")
                    amount = successful_payment.get("amount") / 100  # Convert paise to INR
                    # Update database records based on successful payment
                    order_status.pg_payment_state="captured"
                    order_status.razorpay_payment_id=payment_id
                    order_status.save()
                    inst = Institution.objects.get(id=stu.institution_id)
                    dur = get_course_duration(inst,stu.dept)
                    # logger.info(f"{dur}")
                    today = datetime.now().date()
                    end_dt = today + timedelta(days=dur)
                    stu.start_dt=today
                    stu.end_dt=end_dt
                    stu.duration_in_days=dur
                    stu.paid_ind="pp"
                    stu.payment_type = "scanner"
                    stu.payment_amount = amount
                    stu.save()
                    logger.info("student paid ind was updated.")
                    # Close the QR code after successful payment
                    close_response = requests.post(
                        f"https://api.razorpay.com/v1/payments/qr_codes/{order_status.qr_id}/close",
                        auth=HTTPBasicAuth(key_id, key_secret)
                    )
        # check student is via student onboarding
        if stu.stu_onboard:
            if stu.stu_onboard.status == "onboarded":
                pass
            else:
                stu = None

    except Student.DoesNotExist:
        stu = None
    if stu is None:
        data = {}
        data[
            "error"
        ] = "Registered User Information Missing,Please Contact Fluenc Administrator"

        json_object = json.dumps(data, indent=4)
        return HttpResponse(json_object, content_type="application/json")
    else:
        # if "+91" in ph:
        #     ph = ph
        # else:
        #     ph = "+91" + ph

        # if ph != stu.ph:
        #     data = {}
        #     data[
        #         "error"
        #     ] = "Registered Mobile Nos Missing,Please Contact Fluenc Administrator"

        #     json_object = json.dumps(data, indent=4)
        #     return HttpResponse(json_object, content_type="application/json")
        
        data = {}
        inst_logo = None
        data["id"] = stu.id
        data["full_name"] = stu.full_name
        data["email"] = stu.email
        data["ph"] = stu.ph
        data["gender"] = stu.gender
        data["age_range"] = stu.age_range
        data["rollno"] = stu.roll_no
        data["institution"] = stu.institution.id
        data["department"] = stu.dept.id
        data["agreed_to_terms"] = stu.agreed_to_terms
        data["year_of_study"] = stu.year_of_study
        data["paid_ind"] = stu.paid_ind
        data["app_deviceid"] = stu.app_deviceid
        data["institution_id"] = inst.id
        data["is_intro_video"] = stu.is_intro_video
        if inst.logo:
            inst_logo = inst.logo.url.split("?")[0]
        data["institution_logo"] = inst_logo
        data["mobile_input"] = inst.mobile_input
        data["lpa_module"] = inst.lpa_module
        data["pre_assessment"] = inst.pre_assessment
        json_object = json.dumps(data, indent=4)

        return HttpResponse(json_object, content_type="application/json")


# terminology -- registered user --
# used -- via razor pay
@api_view(["GET"])
@permission_classes((AllowAny,))
def getunregisteredstudentinfo(request):
    institutionid = request.query_params["institutionid"].strip().upper()
    rollno = request.query_params["rollno"].strip().upper()
    ph = request.query_params["phone"].strip().replace(" ", "")
    # logger.info(str(institutionid))
    # logger.info(str(rollno))
    # logger.info(str(ph))
    try:
        industry = Institution.objects.get(uniq_id=institutionid, status="onboarded")
    except Institution.DoesNotExist:
        industry = None
    try:
        if industry is None:
            data = {}
            data[
                "error"
            ] = "Please Provide Correct Institution ID to Proceed,Please Contact Fluenc Administrator"
            json_object = json.dumps(data, indent=4)
            return HttpResponse(json_object, content_type="application/json")

        roll_exists = Student.objects.annotate(
                upper_roll_no=Upper('roll_no')).filter(
            institution_id=industry.id, upper_roll_no=rollno
        ).exists()

        if roll_exists:
            obj = {}
            obj[
                "error"
            ] = "You are a registered user/Your Roll Number Already Exist,Please Contact Fluenc Administrator."
            json_object = json.dumps(obj, indent=4)
            return HttpResponse(json_object, content_type="application/json")

        # TODO: enforce phno unique constraint
        phone_exists = Student.objects.filter(
            ph=ph,
            institution_id=industry.id
            ).exclude(
                Q(ph__isnull=True) | Q(ph="")
            ).exists()

        if phone_exists:
            obj = {}
            obj[
                "error"
            ] = "You are a registered user/Your Phone Number Already Exist,Please Contact Fluenc Administrator."
            json_object = json.dumps(obj, indent=4)
            return HttpResponse(json_object, content_type="application/json")

        logger.info("Id is " + str(industry.id))
        stu = Student.objects.annotate(
                upper_roll_no=Upper('roll_no')).get(institution_id=industry.id, upper_roll_no=rollno, ph=ph)
    except Student.DoesNotExist:
        stu = None
    if stu is None:
        data = {}
        inst_logo = None
        data["full_name"] = ""
        data["email"] = ""
        data["ph"] = ""
        data["gender"] = ""
        data["age_range"] = ""
        data["rollno"] = ""
        data["institution"] = ""
        data["department"] = ""
        data["agreed_to_terms"] = ""
        data["paid_ind"] = "np"
        data["year_of_study"] = ""
        data["is_intro_video"] = ""
        data["institution_id"] = industry.id
        if industry.logo:
            inst_logo = industry.logo.url.split("?")[0]
        data["institution_logo"] = inst_logo
        data["mobile_input"] = industry.mobile_input
        data["lpa_module"] = industry.lpa_module
        data["pre_assessment"] = industry.pre_assessment
        json_object = json.dumps(data, indent=4)
        return HttpResponse(json_object, content_type="application/json")
    else:
        data = {}
        data["error"] = "You are a Registered user, log in through Registered user"
        json_object = json.dumps(data, indent=4)

        return HttpResponse(json_object, content_type="application/json")


# used
# permission required
@api_view(["GET"])
@permission_classes((AllowAny,))
def getstudentinfo(request):
    collegeid = request.query_params["collegeid"]
    rollno = request.query_params["rollno"]
    try:
        stu = Student.objects.get(institution=collegeid, roll_no=rollno)
    except Student.DoesNotExist:
        stu = None
    if stu is None:
        data = {}
        data["full_name"] = ""
        data["email"] = ""
        data["ph"] = ""
        data["gender"] = ""
        data["age_range"] = ""
        data["rollno"] = ""
        data["institution"] = ""
        data["department"] = ""
        data["agreed_to_terms"] = ""
        data["paid_ind"] = "np"
        data["year_of_study"] = ""
        data["app_deviceid"] = ""
        data["is_intro_video"] = ""
        json_object = json.dumps(data, indent=4)
        return HttpResponse(json_object, content_type="application/json")
    else:
        data = {}
        data["id"] = stu.id
        data["full_name"] = stu.full_name
        data["email"] = stu.email
        data["ph"] = stu.ph
        data["gender"] = stu.gender
        data["age_range"] = stu.age_range
        data["rollno"] = stu.roll_no
        data["institution"] = stu.institution.id
        data["department"] = stu.dept.id
        data["agreed_to_terms"] = stu.agreed_to_terms
        data["year_of_study"] = stu.year_of_study
        data["paid_ind"] = stu.paid_ind
        data["app_deviceid"] = stu.app_deviceid
        data["is_intro_video"] = stu.is_intro_video

        json_object = json.dumps(data, indent=4)

        return HttpResponse(json_object, content_type="application/json")


# used
@api_view(["POST", "PUT"])
@permission_classes((AllowAny,))
def insertstudentinfo(request):
    collegeid = request.data.get("collegeid")
    rollno = request.data.get("rollno").strip()
    agreed_to_terms = request.data.get("agreed_to_terms")
    gender = request.data.get("gender")
    year_of_study = request.data.get("year_of_study")
    email = (request.data.get("email") or "").strip()
    ph = (request.data.get("ph") or "").strip()

    if not ph:
        ph = None

    # logger.debug(str(collegeid))
    # logger.debug(str(rollno))
    # logger.debug(str(agreed_to_terms))
    # logger.debug(str(gender))

    stu = None

    studentappdevicid = Student.objects.filter(
        app_deviceid=request.data.get("app_deviceid")
    ).count()

    if studentappdevicid > 0:
        is_student_app_id_match = Student.objects.filter(
            app_deviceid=request.data.get("app_deviceid")
        ).exclude(email=request.data.get("email")).count()
        if is_student_app_id_match > 0:
            obj = {}
            obj["status"] = "Your device is already registered with us. Please login with correct details."
            json_object = json.dumps(obj, indent=4)
            return HttpResponse(json_object, content_type="application/json")

    # unique constraint for email
    studentcount = Student.objects.filter(email__iexact=email).count()

    if studentcount > 0:
        obj = {}
        obj["status"] = "You are a Registered user, log in through Registered user"
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")

    stucount = Student.objects.filter(institution=collegeid, roll_no=rollno).count()

    if stucount > 0:
        obj = {}
        obj["status"] = "You are a Registered user, log in through Registered user"
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")

    if not agreed_to_terms:
        obj = {}
        obj[
            "status"
        ] = "User needs to agree to terms and conditions to proceed further."
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")

    student_grp = Group.objects.get(name="student")
    stu_user = None
    user_status = "Exist"


    try:

        # Require at least one
        if not email and not ph:
            return Response(
                {"error": "Email or phone number is required"},
                status=400
            )

        filters = Q()
        if email:
            filters |= Q(email=email)
        if ph:
            filters |= Q(mobile=ph)   # use correct field name

        user = CUST_USER.objects.filter(filters).first()

        user_status = "Exist" if user else "New"
    except CUST_USER.DoesNotExist:
        user_status = "New" 


    logger.debug("Status" + user_status)

    if user_status == "New":
        stu_user = CUST_USER.objects.create_user(
            # request.data.get("email"),
            # email=request.data.get("email"),
            # password="2GksoWN3",
            # is_active=True,
            # phone_number=request.data.get("ph"),
            ph if ph else email,
            email=email if email else None,
            phone_number=ph if ph else None,
            password="2GksoWN3",
            is_active=True,
        )
        # add user to student group
        stu_user.is_active = True
        stu_user.save()
        stu_user.groups.add(student_grp)

        # we shd be updating course dur only after payment
        # inst = Institution.objects.get(id=collegeid)
        # dur = get_course_duration(inst)
        # today = datetime.now().date()
        # end_dt = today + timedelta(days=dur)
        # duration_in_days = dur
        # today = datetime.now().date()
        # end_dt = today + timedelta(days=90)
        # duration_in_days = 90

        if gender == "":
            logger.debug("Student Saving ")
            stu = Student.objects.create(
                institution_id=collegeid,
                roll_no=rollno,
                dept_id=request.data.get("dept"),
                full_name=request.data.get("full_name"),
                ph=ph,
                email=request.data.get("email"),
                year_of_study=year_of_study,
                age_range=request.data.get("age_range"),
                agreed_to_terms=agreed_to_terms,
                app_deviceid=request.data.get("app_deviceid"),
                os_name=request.data.get("os_name"),
                os_version=request.data.get("os_version"),
                model_num=request.data.get("model_num"),
                brand_name=request.data.get("brand_name"),
                playerid=request.data.get("playerid"),
                is_sim_verified=request.data.get("is_sim_verified"),
                user_id=stu_user.id,
                start_dt=None,
                end_dt=None,
                duration_in_days=0,
            )

        else:
            logger.debug("Student Saving ")
            stu = Student.objects.create(
                institution_id=collegeid,
                roll_no=rollno,
                dept_id=request.data.get("dept"),
                full_name=request.data.get("full_name"),
                ph=ph,
                email=request.data.get("email"),
                gender=request.data.get("gender"),
                year_of_study=year_of_study,
                age_range=request.data.get("age_range"),
                agreed_to_terms=agreed_to_terms,
                app_deviceid=request.data.get("app_deviceid"),
                os_name=request.data.get("os_name"),
                os_version=request.data.get("os_version"),
                model_num=request.data.get("model_num"),
                brand_name=request.data.get("brand_name"),
                playerid=request.data.get("playerid"),
                is_sim_verified=request.data.get("is_sim_verified"),
                user_id=stu_user.id,
                start_dt=None,
                end_dt=None,
                duration_in_days=0,
            )

        logger.debug(stu)
        # stu.save()
        obj = {}
        obj["status"] = "User Created successfully"
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")

    else:
        obj = {}
        obj["status"] = "User Already Exist"
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")


# used -- login required
@api_view(["POST", "PUT"])
@permission_classes((AllowAny,))
def updateintrovideo(request):
    collegeid = request.data.get("collegeid")
    rollno = request.data.get("rollno")
    # logger.debug(str(collegeid))
    # logger.debug(str(rollno))
    stu = None
    stu_status = "Exist"
    try:
        stu = Student.objects.get(institution_id=collegeid, roll_no=rollno)
    except Student.DoesNotExist:
        stu_status = "DoesNotExist"

    if stu_status == "Exist":
        stu.is_intro_video = True
        stu.save()
        obj = {}
        obj["status"] = "Intro Video Updated successfully"
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")
    else:
        obj = {}
        obj["status"] = "Intro Video Update Failed"
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")


# used -- via onboarding
@api_view(["POST", "PUT"])
@permission_classes((AllowAny,))
def updatestudentinfo(request):
    collegeid = request.data.get("collegeid")
    rollno = request.data.get("rollno").strip()
    agreed_to_terms = request.data.get("agreed_to_terms")
    paid_ind = request.data.get("paid_ind")
    phone = (request.data.get("ph") or "").strip()
    email = (request.data.get("email") or "").strip()

    # logger.debug(str(collegeid))
    # logger.debug(str(rollno))
    # logger.debug(str(agreed_to_terms))
    stu = None
    paid_status = "pp"

    studentappdevicid = Student.objects.filter(
        app_deviceid=request.data.get("app_deviceid"), paid_ind=paid_status
    ).count()

    if studentappdevicid > 0:
        obj = {}
        obj["status"] = "You are a registered user, log in through registered user"
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")

    if not agreed_to_terms:
        obj = {}
        obj[
            "status"
        ] = "User needs to agree to terms and conditions to proceed further."
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")

    # not required ?
    if paid_ind == "pp":
        obj = {}
        obj["status"] = "User Already Paid and Registered"
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")

    stu_status = "Exist"
    try:
        stu = Student.objects.get(institution_id=collegeid, roll_no=rollno)
    except Student.DoesNotExist:
        stu_status = "DoesNotExist"

    if stu_status == "Exist":
        if stu.app_deviceid:
            if stu.app_deviceid != request.data.get("app_deviceid"):
                obj = {}
                obj["status"] = "The phone number is not associated with this device. Please contact FluenC administrator."
                json_object = json.dumps(obj, indent=4)
                return HttpResponse(json_object, content_type="application/json")
        student_grp = Group.objects.get(name="student")
        stu_user = None
        
        filters = Q()
        if phone:
            filters |= Q(mobile=phone)
        if email:
            filters |= Q(email=email)
        stu_user = CUST_USER.objects.filter(filters).first()

        if not stu_user:
            # print(e)
            stu_user = CUST_USER.objects.create_user(
                username=email or phone,
                email=email if email else None,
                phone_number=phone if phone else None,
                password="2GksoWN3",
                is_active=True,
            )
            # add user to student group
            stu_user.groups.add(student_grp)

        stu_user.is_active = True
        stu_user.save()
        stu.user = stu_user
        stu.full_name = request.data.get("full_name")
        stu.agreed_to_terms = True
        stu.gender = request.data.get("gender")
        stu.year_of_study = request.data.get("year_of_study")
        stu.app_deviceid = request.data.get("app_deviceid")
        stu.os_name = request.data.get("os_name")
        stu.os_version = request.data.get("os_version")
        stu.model_num = request.data.get("model_num")
        stu.brand_name = request.data.get("brand_name")
        stu.playerid = request.data.get("playerid")
        stu.is_sim_verified = request.data.get("is_sim_verified")

        # for reg users, course duration is already set in student onboarding , so this is not required
        # today = datetime.now().date()
        # end_dt = today + timedelta(days=90)
        # duration_in_days = 90
        # stu.start_dt = today
        # stu.end_dt = end_dt
        # stu.duration_in_days = duration_in_days

        stu.save()
        logger.debug("Student Updating !!!!!")
        obj = {}
        obj["status"] = "Student Updated successfully"
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")
    else:
        obj = {}
        obj["status"] = "Student Does Not Exist"
        json_object = json.dumps(obj, indent=4)
        return HttpResponse(json_object, content_type="application/json")


# used
@api_view(["GET"])
@permission_classes((AllowAny,))
def getpricing(request):
    id = request.query_params["id"]
    logger.debug("id!!!!!!!!!!!" + id)
    try:
        pricing = Pricing.objects.filter(institution_id=id)
        logger.debug("Pricing!!!!!!!!!!!" + str(pricing))
        # Fallback to a record with institution_id=None if no match is found
        if not pricing.exists():
            logger.debug("No pricing found for institution_id. Falling back to null record.")
            pricing = Pricing.objects.filter(institution_id=None)

        if not pricing.exists():  # No fallback record exists
            logger.debug("No pricing found for null institution_id.")
            return JsonResponse(
                {"error": "Pricing not found for the given institution ID or fallback."},
                status=404,
            )

    # except Pricing.DoesNotExist:
    #     pricing = None
    # if pricing is None:
    #     data = {}
    #     json_object = json.dumps(data, indent=4)
    #     return HttpResponse(
    #         "Invalid Value, Pass Correct Institution ID",
    #         content_type="application/json",
    #     )
    # else:
        data = {}
        for p in pricing:
            data["id"] = p.id

            disc_amt = p.price * p.disc_perc / decimal.Decimal(100)
            disc_price = p.price - disc_amt

            intra_st_tax_splits = []
            total_tax = decimal.Decimal(0)
            for taxclass in p.intra_st_taxes.all():
                tax_amt = disc_price * taxclass.perc / decimal.Decimal(100)
                total_tax += tax_amt
                intra_st_tax_splits.append(
                    {
                        "title": taxclass.title,
                        "perc": taxclass.perc,
                        "tax": tax_amt,
                        "id": taxclass.id,
                    }
                )

            inter_st_tax_splits = []
            for taxclass in p.inter_st_taxes.all():
                tax_amt = disc_price * taxclass.perc / decimal.Decimal(100)
                inter_st_tax_splits.append(
                    {
                        "title": taxclass.title,
                        "perc": taxclass.perc,
                        "tax": tax_amt,
                        "id": taxclass.id,
                    }
                )

            final_price = disc_price + total_tax

            data["price"] = str(p.price)
            data["disc_perc"] = str(p.disc_perc)
            data["disc_amt"] = str(disc_amt)
            data["tax"] = str(total_tax)
            data["final_price"] = str(final_price)
            data["intra_st_taxes"] = str(intra_st_tax_splits)
            data["inter_st_taxes"] = str(inter_st_tax_splits)
            data["institution"] = p.institution_id
            data["department"] = p.dept_id
        json_object = json.dumps(data, indent=4)
        return HttpResponse(json_object, content_type="application/json")
    except Exception as e:
        logger.error(f"Error processing pricing data: {str(e)}")
        return JsonResponse({"error": "An unexpected error occurred."}, status=500)

# used -- after payment -- need to remove-- move to updatepaymentserializer
@api_view(["PUT"])
def activateuser(request):
    email = request.data.get("email")
    stu_user = CUST_USER.objects.get(email=email)
    student = Student.objects.get(user=request.user)
    # paid ind and course duration shd be set on payment
    student.paid_ind = "pp"
    student.save()
    stu_user.is_active = True
    stu_user.save()
    obj = {}
    obj["status"] = "User is Activated"
    json_object = json.dumps(obj, indent=4)
    return HttpResponse(json_object, content_type="application/json")


# used
#   /terms/ -- get
@api_view(["GET"])
@permission_classes((AllowAny,))
def terms(request):
    terms = None

    try:
        terms = TermsAndCond.objects.latest("start")
    except TermsAndCond.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    serializer = TermsSerializer(terms)
    return Response(serializer.data)


ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
import anthropic
def get_relevance_score(question, user_answer, sec_name):
    """
    Uses Claude to evaluate relevance score (0–100)
    based on section type:
    - C->conversations
    - D->sentence builds
    """

    # Extract conversation & question safely
    conversation = ""
    question = question
    if sec_name == "C" and "Question_key:" in question:
        parts = question.split("Question_key:", 1)
        conversation = parts[0].replace("Conversation:", "").strip()
        question = parts[1].strip()

        relevance_prompt = f"""
        You are an English examiner.

        Conversation:
        {conversation}

        Question:
        {question}

        Student Answer:
        "{user_answer}"

        Evaluate how well the student's answer correctly responds
        to the question based on the conversation.

        Give a score between 0 and 100:
        - 100 = fully correct and relevant
        - 50 = partially correct
        - 0 = irrelevant or incorrect or no user answer

        Respond ONLY in valid JSON:
        {{
            "relevance_score": <number>
        }}
        """
    elif sec_name == "D": 
        relevance_prompt = f"""
        You are an English language examiner.

        Sentence with blank:
        "{question}"

        Student Answer (word for blank):
        "{user_answer}"

        Tasks:
        1. Evaluate whether the word fits grammatically and semantically.
        2. Evaluate spelling quality realistically.

        Relevance scoring (0–100):
        - 100 = perfect grammatical + semantic fit
        - 80 = correct meaning, slightly awkward
        - 50 = partially correct
        - 0 = incorrect meaning or grammar or no user answer

        Spelling scoring (0–100):
        - 100 = perfect spelling
        - 85–95 = minor typo (1 character missing/extra)
        - 70–85 = phonetically correct but misspelled
        - 40–70 = multiple spelling errors
        - 0–40 = incorrect or unrelated word or no user answer

        Important:
        - Do NOT be binary.
        - Penalize gently for small spelling mistakes.
        - Consider real learner mistakes.

        Respond ONLY in valid JSON:
        {{
            "relevance_score": <number>,
            "spelling_score": <number>
        }}
        """
    elif sec_name == "E":
        relevance_prompt = f"""
        You are an English language examiner.

        Reference sentence:
        "{question}"

        Student answer:
        "{user_answer}"

        Tasks:
        1. Check if the student sentence matches the reference sentence.
        2. Evaluate spelling accuracy realistically.
        3. Evaluate punctuation accuracy realistically.

        Scoring rules:

        Exact match score (0 or 100):
        Exact match score:
        - 100 = same sentence (ignore case, punctuation, articles like "the")
        - 80 = same meaning with minor grammar differences
        - 50 = partially same meaning
        - 0 = different meaning or no user answer

        Spelling score (0–100):
        - 100 = no spelling mistakes
        - 85–95 = 1 minor typo
        - 70–85 = few spelling errors but understandable
        - 40–70 = many spelling errors
        - 0–40 = unreadable or unrelated or no user answer

        Punctuation score (0–100):
        - 100 = punctuation exactly matches
        - 80–90 = 1 minor punctuation mistake
        - 50–80 = multiple punctuation mistakes
        - 0–50 = punctuation mostly incorrect or missing or no user answer

        Important:
        - Penalize gently for small mistakes
        - Do NOT be overly strict
        - Consider real learner writing

        Respond ONLY in valid JSON:
        {{
            "exact_match_score": <number>,
            "spelling_score": <number>,
            "puncuations_score": <number>
        }}
        """
    elif sec_name == "F":
        relevance_prompt = f"""
        You are an English language examiner evaluating a REWRITE task.

        Reference paragraph:
        "{question}"

        Student response:
        "{user_answer}"

        Evaluation criteria:

        1. Relevance / Meaning score (0–100):
        - 100 = meaning fully preserved, very clear
        - 80–90 = meaning preserved with minor clarity issues
        - 60–75 = meaning mostly preserved but some ideas unclear
        - 40–55 = partial understanding
        - 0–30 = meaning incorrect or missing or no user answer

        2. Spelling score (0–100):
        - 100 = no spelling mistakes
        - 90–95 = 1 very minor typo
        - 75–90 = few spelling mistakes but readable
        - 50–75 = many spelling mistakes
        - 0–50 = hard to understand due to spelling or no user answer

        3. Punctuation score (0–100):
        - 100 = punctuation correct and natural
        - 85–95 = 1–2 minor punctuation errors
        - 65–85 = multiple punctuation errors
        - 0–65 = punctuation mostly incorrect or missing or no user answer

        Important instructions:
        - Do NOT expect exact wording.
        - Focus on meaning and clarity.
        - Penalize gently for small mistakes.
        - Think like a real English examiner.

        Respond ONLY in valid JSON:
        {{
            "relevance_score": <number>,
            "spelling_score": <number>,
            "puncuations_score": <number>
        }}
        """
    elif sec_name == "G":
        relevance_prompt = f"""
        You are an English language examiner.

        Task type:
        Topic-based speaking response.

        Topic given to the student:
        "{question}"

        Student spoken answer (transcribed):
        "{user_answer}"

        Evaluation guidelines:

        1. Relevance score (0–100):
        - 100 = Fully on topic, clear ideas, logically structured
        - 80–95 = On topic, minor missing details or repetition
        - 60–80 = Mostly on topic but shallow or unclear in parts
        - 30–60 = Partially related to topic
        - 0–30 = Mostly or completely off-topic or no user answer

        2. Spelling score (0–100):
        - 100 = No spelling errors
        - 90–99 = 1 very minor spelling error
        - 75–90 = Few spelling errors but meaning clear
        - 40–75 = Multiple spelling errors
        - 0–40 = Meaning unclear due to spelling or no user answer

        Note:
        - Ignore capitalization mistakes.
        - Do NOT penalize punctuation here.

        3. Punctuation score (0–100):
        - 100 = Correct punctuation and sentence separation
        - 85–95 = 1–2 minor punctuation or spacing issues
        - 60–85 = Several punctuation issues
        - 0–60 = Very poor or missing punctuation or no user answer

        Important rules:
        - Do NOT require exact wording.
        - Judge meaning, clarity, and relevance.
        - Penalize gently for minor mistakes.
        - Assume this is learner English.

        Respond ONLY in valid JSON:

        Respond ONLY in valid JSON:
        {{
            "relevance_score": <number>,
            "spelling_score": <number>,
            "puncuations_score": <number>
        }}

        """
    elif sec_name == "H":
        relevance_prompt = f"""
        You are an English language examiner.

        Reference activities (heard by the student):
        {question}

        Student answer (typed by the student):
        {user_answer}

        Task:
        1. Treat each reference activity as one scoring unit (10 marks each).
        2. Identify how many reference activities are correctly recalled by the student.
        3. Compare meaning, not formatting.

        Scoring rules (Exact Match – Content Recall):
        # - Total score = (Number of correctly recalled activities × 10)
        - 100 = all activities correctly recalled (ignore case, commas, order)
        - Maximum score = 100
        - Deduct 10 marks for each missing or incorrect activity.

        Matching rules:
        - Ignore capitalization, commas, quotes, dots, and spacing.
        - Ignore order of activities.
        - Accept minor spelling mistakes if the word is clearly recognizable.
        - Do NOT penalize punctuation differences.

        Spelling score (0–100):
        - 100 = all words spelled correctly
        - 90 = 1 minor spelling mistake
        - 80 = 2 minor spelling mistakes
        - 60 = multiple spelling mistakes but still understandable
        - 0 = many incorrect or unreadable words or no user answer

        Important:
        - Be fair and learner-friendly.
        - Do NOT be overly strict.
        - Penalize only for missing, incorrect, or unrecognizable activities.

        Respond ONLY in valid JSON:
        {{
        "exact_match_score": <number>,
        "spelling_score": <number>
        }}
        """
    else:
        return 0.0
    
    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

        response = safe_claude_call(
            client,
            relevance_prompt.strip(),
            system_msg="You are a strict evaluator. Return ONLY JSON.",
            max_tokens=100
        )

        if isinstance(response, JsonResponse):
            if sec_name == "D" or sec_name == "H":
                return 0.0, 0.0
            elif sec_name == "E" or sec_name == "F" or sec_name == "G":
                return 0.0, 0.0, 0.0
            return 0.0

        raw = response.content[0].text.strip()

        # Cleanup if Claude wraps JSON
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1:
            raw = raw[start:end + 1]

        data = json.loads(raw)
        # print(data,"relevance score")
        if sec_name == "D":
            return float(data.get("relevance_score", 0.0)), float(data.get("spelling_score", 0.0))
        elif sec_name == "E":
            return (
                float(data.get("exact_match_score", 0.0)),
                float(data.get("spelling_score", 0.0)),
                float(data.get("puncuations_score", 0.0)),
            )
        elif sec_name == "F" or sec_name == "G":
            return (
                float(data.get("relevance_score", 0.0)),
                float(data.get("spelling_score", 0.0)),
                float(data.get("puncuations_score", 0.0)),
            )
        elif sec_name == "H":
            return float(data.get("exact_match_score", 0.0)), float(data.get("spelling_score", 0.0))
        return float(data.get("relevance_score", 0.0))

    except Exception as e:
        logger.error(f"Claude relevance scoring failed: {str(e)}")
        return 0.0


def speechace_score_audio(audio_bytes, reference_text,  max_retries=3):
    try:
        files = {
            "user_audio_file": ("audio.wav", audio_bytes, "audio/wav")
        }

        params = {
            "key": settings.SPEECHACE_API_KEY,
            "dialect": "en-us"
        }

        data = {
            "text": reference_text,
            "dialect": "en-us",
            "include_fluency": 1
        }

        response = post_with_retry(
            settings.SPEECHACE_API_URL,
            params=params,
            data=data,
            files=files,
            timeout=60,
            max_retries=max_retries,
        )

        result = response.json()
        # print("SpeechAce response:", result)

        if result.get("status") != "success":
            return 0.0, 0.0

        # Pronunciation score
        pronunciation = (
            result.get("text_score", {})
                  .get("speechace_score", {})
                  .get("pronunciation", 0)
        )

        # Accuracy (derived from word quality)
        words = result.get("text_score", {}).get("word_score_list", [])
        if words:
            accuracy = sum(w.get("quality_score", 0) for w in words) / len(words)
        else:
            accuracy = 0
        
        # transcript = result.get("text_score", {}).get("text", "")
        # print(transcript)
        
        # print(f"Pronunciation: {pronunciation}, Accuracy: {accuracy}")

        return round(float(pronunciation), 2), round(float(accuracy), 2)

    except Exception as e:
        print("SpeechAce Error:", e)
        return 0.0, 0.0

TRANSIENT_STATUS_CODES = {400, 429, 500, 502, 503, 504}

def post_with_retry( url,*,max_retries=3,timeout=60,backoff_factor=1.5,retry_on_status=TRANSIENT_STATUS_CODES,**kwargs):
    """
    Safe POST retry with exponential backoff.
    Retries only transient HTTP failures and network errors.
    """
    for attempt in range(1, max_retries + 1):
        try:
            response = requests.post(url, timeout=timeout, **kwargs)

            if response.status_code < 400:
                return response

            if response.status_code not in retry_on_status:
                logger.error(
                    f"Non-retryable HTTP {response.status_code}: {response.text}"
                )
                return response

            logger.warning(
                f"Retryable HTTP {response.status_code} "
                f"(attempt {attempt}/{max_retries})"
            )

        except requests.exceptions.RequestException as e:
            logger.warning(
                f"Request exception (attempt {attempt}/{max_retries}): {str(e)}"
            )

        if attempt < max_retries:
            time.sleep(backoff_factor ** attempt)

    raise RuntimeError("Max retries exceeded")

from multiprocessing import Pool
from django.core.files.storage import default_storage
import shutil
from concurrent.futures import ThreadPoolExecutor
import concurrent.futures
from io import BytesIO
import base64
import numpy as np
from pydub import AudioSegment
import io
from tempfile import NamedTemporaryFile
from django.core.files.uploadedfile import TemporaryUploadedFile, InMemoryUploadedFile
from threading import Thread
        
# its working but taking time of 7-8 sec
import soundfile as sf
from threading import Lock
transcription_lock = Lock()

LEMONFOX_API_URL = os.getenv("LEMONFOX_API_URL")
LEMONFOX_API_KEY = os.getenv("LEMONFOX_API_KEY")

# used
@api_view(["GET", "POST"])
@parser_classes([FormParser, MultiPartParser])       
def student_audio_transcription(request):
    student = Student.objects.get(user=request.user)

    if request.method == "GET":
        file_uploads = StuFileUpload.objects.filter(student=student).order_by("-created")
        serializer = StuFileUploadSerializer(file_uploads, many=True)
        return Response(serializer.data)

    elif request.method == "POST":
        serializer = StuNewFileUploadSerializer(data=request.data)
        if serializer.is_valid():
            validated_data = serializer.validated_data
            file_data = validated_data.pop("file_data")
            mod_uniq_id = validated_data.get("mod_uniq_id", None)
            topic_uniq_id = validated_data.get("topic_uniq_id", None)
            section_uniq_id = validated_data.get("section_uniq_id", None)
            audio_stream = None
            # Update LPA score responses
            pronunciation_score = 0
            accuracy_score = 0
            final_score = 0

            relevance_score = 0
            spelling_score = 0
            puncuations_score = 0   
            try:
                # Decode the audio file once
                audio_bytes = base64.b64decode(file_data.split(",")[1])
                audio_stream = BytesIO(audio_bytes)

                # Send the audio to LemonFox API for transcription
                headers = {"Authorization": f"Bearer {LEMONFOX_API_KEY}"}
                response = post_with_retry(
                    LEMONFOX_API_URL,
                    headers=headers,
                    files={"file": ("audio.aac", audio_stream, "audio/aac")},
                    data={"language": "english"},
                    timeout=120,
                    max_retries=3,
                )

                if response.status_code == 200:
                    transcription_result = response.json()
                    transcription_text = transcription_result.get("text", "").strip()

                    # Validate transcription language
                    if isEnglish(transcription_text):
                        transcription_text = re.sub(r"(\.{1,5})", ".", transcription_text)
                    else:
                        transcription_text = ""
                else:
                    logger.error(f"LemonFox API Error: {response.status_code} {response.text}")
                    return Response({"error": "Transcription failed via API"}, status=500)

            except Exception as e:
                logger.error(f"Transcription failed: {str(e)}")
                return Response({"error": "Transcription failed"}, status=500)

            finally:
                # Close the audio stream
                if audio_stream:
                    audio_stream.close()

            with transaction.atomic():

                if mod_uniq_id == "epas":
                    # EPAS → Replace
                    file_upload = (
                        StuFileUpload.objects
                        .filter(
                            student=student,
                            mod_uniq_id=mod_uniq_id, 
                            topic_uniq_id=topic_uniq_id,
                            section_uniq_id=section_uniq_id,
                        )
                        .order_by("-modified")
                        .first()
                    )

                    if file_upload:
                        file_upload.replace_audio_file(audio_bytes, file_data)
                    else:
                        file_upload = StuFileUpload(student=student, **validated_data)
                        file_upload.upload_audio_file(audio_bytes, file_data)
                    
                    # Storing LPA Audio response in LpaQuestionResponse table
                    try:
                        # Get active assessment
                        assessment = LpaAssessment.objects.filter(
                            student=student,
                            status="in_progress"
                        ).order_by("-started_at").first()

                        if assessment:
                            # Get matching question
                            question = LpaQuestionsMaster.objects.filter(
                                question_uniq_id=section_uniq_id,
                                is_active=True
                            ).first()

                            if question:
                                # Question data
                                question_uniq_id = question.question_uniq_id
                                section_name = question.section
                                scoring_type = question.scoring_type
                                question_text = question.question_text
                                correct_ans_text = question.correct_answer
                                exact_match_weight = question.exact_match_weight
                                pronounciation_weight = question.pronunciation_weight
                                relevance_weight = question.relevance_weight
                                spelling_weight = question.spelling_weight
                                puncuations_weight = question.puncuations_weight
                                
                                # Sections A & B score handling
                                if section_name == "A":
                                    pronunciation_score, accuracy_score = speechace_score_audio(
                                        audio_bytes,
                                        question_text
                                    )

                                    final_score = (
                                        (accuracy_score * float(exact_match_weight)) +
                                        (pronunciation_score * float(pronounciation_weight))
                                    ) / max(
                                        float(exact_match_weight + pronounciation_weight), 1
                                    )
                                if section_name == "B":
                                    pronunciation_score, accuracy_score = speechace_score_audio(
                                        audio_bytes,
                                        correct_ans_text
                                    )

                                    final_score = (
                                        (accuracy_score * float(exact_match_weight)) +
                                        (pronunciation_score * float(pronounciation_weight))
                                    ) / max(
                                        float(exact_match_weight + pronounciation_weight), 1
                                    )

                                if section_name == "C":
                                    conversation_full_text = question_text
                                    
                                    relevance_score = get_relevance_score(
                                        question = question_text,
                                        user_answer = transcription_text,
                                        sec_name = section_name
                                    )

                                    pronunciation_score, accuracy_score = speechace_score_audio(
                                        audio_bytes,
                                        transcription_text
                                    )
                                    accuracy_score = 0  # ignore accuracy for section C

                                    final_score = (
                                        (relevance_score * float(relevance_weight)) +
                                        (pronunciation_score * float(pronounciation_weight))
                                    ) / max(
                                        float(relevance_weight + pronounciation_weight), 1
                                    )

                                if section_name == "G":
                                    relevance_score, spelling_score, puncuations_score = get_relevance_score(
                                        question = question_text,
                                        user_answer = transcription_text,
                                        sec_name = section_name
                                    )
                                    final_score = (
                                        (relevance_score * float(relevance_weight)) +
                                        (spelling_score * float(spelling_weight)) +
                                        (puncuations_score * float(puncuations_weight)) 
                                    ) / max(
                                        float(relevance_weight + spelling_weight + puncuations_weight), 1
                                    )

                                # Update user response in LpaQuestionResponse table
                                LpaQuestionResponse.objects.filter(
                                    assessment=assessment,
                                    question=question,
                                    student=student
                                ).update(
                                    user_audio_url=file_upload.audio if file_upload.audio else None,
                                    user_response_text=transcription_text,
                                    exact_match_score = accuracy_score,
                                    pronunciation_score = pronunciation_score,
                                    relevance_score = relevance_score,
                                    spelling_score = spelling_score,
                                    puncuations_score = puncuations_score,
                                    question_score=round(final_score, 2),
                                    processing_status="completed",
                                    updated_at=timezone.now()
                                )

                    except Exception as e:
                        logger.error(f"LPA response update failed: {str(e)}")

                else:
                    # Other modules → allow duplicates
                    file_upload = StuFileUpload(student=student, **validated_data)
                    file_upload.upload_audio_file(audio_bytes, file_data)
                    file_upload.save()

            # Prepare the response
            response_data = StuFileUploadSerializer(file_upload).data
            response_data["transcription"] = transcription_text
            if mod_uniq_id == "epas" and section_uniq_id is not None:
                response_data["lpa_pronounciation_score"] = round(pronunciation_score, 2)
                response_data["lpa_accuracy_score"] = round(accuracy_score, 2)
                response_data["lpa_relevance_score"] = round(relevance_score, 2)
                response_data["lpa_spelling_score"] = round(spelling_score, 2)
                response_data["lpa_puncuations_score"] = round(puncuations_score, 2)
                response_data["lpa_audio_final_score"] = round(final_score, 2)
            return Response(response_data, status=201)
        else:
            logger.error(serializer.errors)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
               
# single api by loading the model in our server
# @api_view(["GET", "POST"])
# @parser_classes([FormParser, MultiPartParser])
# def student_audio_transcription(request):
#     student = Student.objects.get(user=request.user)
 
#     if request.method == "GET":
#         file_uploads = StuFileUpload.objects.filter(student=student)
#         serializer = StuFileUploadSerializer(file_uploads, many=True)
#         return Response(serializer.data)
 
#     elif request.method == "POST":
#         serializer = StuNewFileUploadSerializer(data=request.data)
#         if serializer.is_valid():
#             validated_data = serializer.validated_data
#             file_data = validated_data.pop("file_data")
#             try:
#                 # Decode and process audio
#                 audio_bytes = base64.b64decode(file_data.split(",")[1])
#                 audio_stream = BytesIO(audio_bytes)
#                 audio = AudioSegment.from_file(audio_stream).set_channels(1).set_frame_rate(16000)
#                 samples = np.array(audio.get_array_of_samples(), dtype=np.float32) / (2 ** 15)
 
#                 # Transcribe audio
#                 with transcription_lock:
                    #   whisper_model = whisper.load_model("base")
#                     transcription_result = whisper_model.transcribe(audio=samples, fp16=False, language="en")
#                 transcription_text = transcription_result.get("text", "").strip()
#                 if isEnglish(transcription_text):
#                     regex = r"(\.{1,5})"
#                     transcription_text = re.sub(regex, ".", transcription_text)
#                 else:
#                     transcription_text = ""
 
#             except Exception as e:
#                 logger.error(f"Transcription failed: {str(e)}")
#                 return Response({"error": "Transcription failed"}, status=500)
#             finally:
#                 audio_stream.close()
 
#             # Save file upload
#             file_upload = StuFileUpload(student=student, **validated_data)
#             file_upload.upload_audio_file(file_data)
#             file_upload.save()
 
#             # Prepare response
#             response_data = StuFileUploadSerializer(file_upload).data
#             response_data["transcription"] = transcription_text
#             return Response(response_data, status=201)
#         else:
#             logger.error(serializer.errors)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
      
# used
@api_view(["GET", "POST"])
@parser_classes([FormParser, MultiPartParser])
def student_audio_list(request):
    #   upload audio file using normal django post

    student = Student.objects.get(user=request.user)

    if request.method == "GET":
        file_uploads = StuFileUpload.objects.filter(student=student)
        serializer = StuFileUploadSerializer(file_uploads, many=True)
        return Response(serializer.data)
    elif request.method == "POST":
        serializer = StuNewFileUploadSerializer(data=request.data)
        if serializer.is_valid():
            with transaction.atomic():
                file_data = serializer.validated_data.pop("file_data")
                file_upload = StuFileUpload(
                    student=student, **serializer.validated_data
                )
                file_upload.upload_audio_file(file_data)
                #
                new_serializer = StuFileUploadSerializer(file_upload)
                return Response(new_serializer.data, status=status.HTTP_201_CREATED)
        else:
            logger.error(serializer.errors)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# ??
@api_view(["GET"])
@permission_classes((AllowAny,))
def college_depts(request, pk):
    college = Institution.objects.get(uniq_id=pk)
    depts = Dept.objects.filter(institution=college).order_by("title")

    resp = {
        "college": pk,
        "depts": [{"id": dept.id, "title": dept.title} for dept in depts],
    }

    return Response(resp)


# obsolete
@api_view(["GET"])
# @permission_classes((AllowAny,))
def pricing_detail(request):
    """
    Retrieve, update or delete a code snippet.
    """
    try:
        pricing = Pricing.objects.latest("start")
    except Pricing.DoesNotExist:
        return Response(status=status.HTTP_404_NOT_FOUND)

    if request.method == "GET":
        serializer = PricingSerializer(pricing)
        return Response(serializer.data)


# obsolete
@api_view(["POST"])
@permission_classes((AllowAny,))
def student_reg(request):
    """
    register student/ signup -- get/post
    /stureg/?college=&roll_no=
    normal flow
        paid
        agree to terms
    alternate flow
       if not paid or student rec does not exist--
       create student
       create user
        associate dept
        place order -- payment gateway integration
        agree to terms
    """

    serializer = StudentRegSerializer(data=request.data)
    if serializer.is_valid():
        logger.debug(serializer.data)
        serializer.save()

        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# obsolete
@api_view(["POST"])
@permission_classes((AllowAny,))
def student_reg_alt(request):
    """
    register student/ signup -- get/post
    /stureg/?college=&roll_no=
    normal flow
        paid
        agree to terms
    alternate flow
       if not paid or student rec does not exist--
       create student
       create user
        associate dept
        place order -- payment gateway integration
        agree to terms
    """

    serializer = StudentRegAltSerializer(data=request.data)
    if serializer.is_valid():
        logger.debug(serializer.data)
        serializer.save()

        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# razorpay_client = razorpay.Client(
#    auth=("rzp_test_iCJAfrR9xaD5oz", "Zn4pdpAzlssKQHXg98oTtfrz")
# )

# razor pay integration *********
# key_id    key_secret
key_id = settings.RAZORPAY_KEYID
key_secret = settings.RAZORPAY_KEYSECRET

razorpay_client = razorpay.Client(auth=(key_id, key_secret))
razorpay_client.set_app_details({"title": "Fluenc", "version": "1.0"})

# Helper functions
def create_qr_code(data):
    """
    Create a QR code using Razorpay API.
    """
    response = requests.post(
        "https://api.razorpay.com/v1/payments/qr_codes",
        auth=HTTPBasicAuth(key_id, key_secret),
        json=data,
    )
    return response

def close_qr_code(qr_id):
    """
    Close an existing QR code using Razorpay API.
    """
    response = requests.post(
        f"https://api.razorpay.com/v1/payments/qr_codes/{qr_id}/close",
        auth=HTTPBasicAuth(key_id, key_secret),
    )
    return response

def fetch_qr_status(qr_id):
    """
    Fetch the status of an existing QR code.
    """
    response = requests.get(
        f"https://api.razorpay.com/v1/payments/qr_codes/{qr_id}",
        auth=HTTPBasicAuth(key_id, key_secret),
    )
    return response

def validate_qr_payment(qr_id):
    """
    Validate payment status for a QR code.
    """
    response = requests.get(
        f"https://api.razorpay.com/v1/payments/qr_codes/{qr_id}/payments",
        auth=HTTPBasicAuth(key_id, key_secret),
    )
    return response
RAZORPAY_QR_EXPIRY_SECONDS = 300
@api_view(["POST"])
def place_order(request):
    student = Student.objects.get(user=request.user)

    # print("data", request.data)

    serializer = PlaceOrderSerializer(data=request.data)
    if serializer.is_valid():
        try:
            # print("val data", serializer.validated_data)
            txn_id = uuid.uuid1()

            logger.debug(type(serializer.validated_data["final_price"]))

            data = {
                "amount": int(
                    serializer.validated_data["final_price"] * decimal.Decimal(100)
                ),
                "currency": "INR",
                "receipt": str(txn_id),
            }
            resp = razorpay_client.order.create(data=data)

            logger.debug(resp)
            pg_order_resp = None
            pg_order_err_resp = None

            if resp.get("error"):
                pg_order_err_resp = resp
                logger.error(resp)
                # raise Exception("error calling razorpay order api")
                return Response("error calling razorpay order api", status=500)
            else:
                pg_order_resp = resp
                payment_type = serializer.validated_data.get("payment_type")
                qr_id, qrcode_url = None, None
                if payment_type == "qrcode":
                    qr_data = {
                        "type": "upi_qr",
                        "name": f"Payment for {student.full_name}",     
                        "usage": "single_use",
                        "fixed_amount": True,
                        "payment_amount": data["amount"],
                        "description": f"Payment for order {pg_order_resp['id']}",
                        "close_by": int(time.time()) + RAZORPAY_QR_EXPIRY_SECONDS,
                        "notes": {
                            "purpose": "QR Code"
                        }
                    }
                    order = Order.objects.filter(student_id=student.id).first()
                    if order and order.qr_id :
                        qr_status_resp = fetch_qr_status(order.qr_id).json()
                        created_at = datetime.fromtimestamp(qr_status_resp.get("created_at", 0))
                        if (qr_status_resp.get("payments_count_received", 0) > 0 or (datetime.now() - created_at).total_seconds() < RAZORPAY_QR_EXPIRY_SECONDS):
                            if qr_status_resp.get("payments_count_received", 0) > 0:
                                close_qr_code(order.qr_id)
                            qrcode_url = qr_status_resp.get("image_url")
                            qr_id = order.qr_id
                        else:
                            close_qr_code(order.qr_id)
                            qr_response = create_qr_code(qr_data)
                            qr_response_data = qr_response.json()
                            qrcode_url = qr_response_data.get("image_url")
                            qr_id = qr_response_data.get("id")
                    else:
                        qr_response = create_qr_code(qr_data)
                        qr_response_data = qr_response.json()
                        qrcode_url = qr_response_data.get("image_url")
                        qr_id = qr_response_data.get("id")
                payment_type = serializer.validated_data.pop("payment_type", None)
                serializer.save(
                    student=student,
                    txn_id=txn_id,
                    pg_order_resp=pg_order_resp,
                    pg_order_err_resp=pg_order_err_resp,
                    pg_order_id=pg_order_resp["id"],
                    pg_order_state=pg_order_resp["status"],
                    qr_id = qr_id,
                )
                # print(serializer.data)
                response_data = serializer.data
                if qrcode_url:
                    response_data = {**response_data, "qrcode_url": qrcode_url}
                return Response(response_data, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.exception("error saving order.")
            raise e

    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# used
@api_view(["GET"])
# @permission_classes([AllowAny])
def get_order_amount(request):
    """
    List all code snippets, or create a new snippet.
    """

    if request.method == "GET":
        pricing = Pricing.objects.latest("start")

        disc_amt = pricing.price * pricing.disc_perc / decimal.Decimal(100)
        disc_price = pricing.price - disc_amt

        intra_st_tax_splits = []
        total_tax = decimal.Decimal(0)
        for taxclass in pricing.intra_st_taxes.all():
            tax_amt = disc_price * taxclass.perc / decimal.Decimal(100)
            total_tax += tax_amt
            intra_st_tax_splits.append(
                {"title": taxclass.title, "perc": taxclass.perc, "tax": tax_amt}
            )

        inter_st_tax_splits = []
        for taxclass in pricing.inter_st_taxes.all():
            tax_amt = disc_price * taxclass.perc / decimal.Decimal(100)
            inter_st_tax_splits.append(
                {"title": taxclass.title, "perc": taxclass.perc, "tax": tax_amt}
            )

        final_price = disc_price + total_tax

        resp = {
            "price": pricing.price,
            "disc_perc": pricing.disc_perc,
            "disc_amt": disc_amt,
            "tax": total_tax,
            "final_price": final_price,
            "intra_st_taxes": intra_st_tax_splits,
            "inter_st_taxes": inter_st_tax_splits,
        }

        return Response(resp)


# used
# upd payment status
@api_view(["POST"])
def update_payment_details(request):
    """
    Verify payment details and update the student record with the payment type.
    """
    student = Student.objects.get(user=request.user)

    serializer = UpdatePaymentSerializer(data=request.data)
    if serializer.is_valid():
        razorpay_id=serializer.validated_data.get('razorpay_order_id')
        # Verify the payment signature
        if razorpay_client.utility.verify_payment_signature(request.data):
            inst = Institution.objects.get(id=student.institution_id)
            dept = Dept.objects.get(title=student.dept, institution=student.institution)
            dur = get_course_duration(inst,dept)
            order = Order.objects.get(pg_order_id=razorpay_id)
            # Save the payment details
            serializer.save(student=student, duration_in_days=dur, final_price=order.final_price)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        else:
            return Response(
                "Payment Signature did not match", status=status.HTTP_400_BAD_REQUEST
            )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# used


@api_view(["POST"])
def update_payment_err(request):
    student = Student.objects.get(user=request.user)

    serializer = UpdatePaymentErrSerializer(data=request.data)
    if serializer.is_valid():
        serializer.save(student=student)

        # print(serializer.data)

        return Response(serializer.data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# admin code *******************************
# view code
@permission_required("org.add_institution", raise_exception=True)
@login_required
def onboard_institution(request):
    # print(request.POST)
    dom_trig = request.POST.get("dom_trigger")
    if request.method == "POST":
        form = CreateInstForm(request.POST, request.FILES)
        form.is_valid()
        formset = DeptFormset(
            request.POST, form_kwargs={"sel_doms": form.cleaned_data.get("domains")}
        )

        # print(form.errors)
        # print(formset.errors)
        if not dom_trig and form.is_valid() and formset.is_valid():
            # print("data is valid")
            with transaction.atomic():
                cd_copy = d_copy(form.cleaned_data, ["domains"])

                contract = cd_copy.pop("contract")
                proforma_inv = cd_copy.pop("proforma_inv")

                dept_formset = [frm for frm in formset if frm.cleaned_data.get("title")]
                inst = Institution(**cd_copy).onboard(
                    dept_formset,
                    domains=form.cleaned_data.get("domains", []),
                    contract=contract,
                    proforma_inv=proforma_inv,
                )

            messages.success(request, "Institution created successfully.")

            return HttpResponseRedirect(reverse("list_institution"))
    else:
        form = CreateInstForm()
        formset = DeptFormset(form_kwargs={"sel_doms": []})
    context = {"form": form, "formset": formset}
    return render(request, "org/onboard_institution.html", context)


class InstFilter(django_filters.FilterSet):
    title = django_filters.CharFilter(lookup_expr="icontains")
    uniq_id = django_filters.CharFilter(
        lookup_expr="icontains", label="Unique Id contains"
    )

    ordering = django_filters.OrderingFilter(
        fields=(
            ("title", "title"),    # sort alphabetically
            ("created", "created") # sort by latest
        ),
        field_labels={
            "title": "Alphabetical",
            "created": "Latest",
        },
        label="Sort by"
    )

    class Meta:
        model = Institution
        fields = ["title", "uniq_id"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.form.fields:
            if isinstance(self.form.fields[fld].widget, forms.widgets.SelectMultiple):
                self.form.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            elif isinstance(self.form.fields[fld].widget, forms.widgets.RadioSelect):
                pass
            else:
                self.form.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("org.view_institution", raise_exception=True)
@login_required
def list_institution(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    qs = Institution.objects.all()
    if limit_inst:
        qs = qs.filter(id__in=inst_ids)

    # filter
    f = InstFilter(request.GET, queryset=qs)

    # Appling filter for sorting by alphabets and latest inst
    filtered_qs = f.qs

    # pagination
    paginator = Paginator(f.qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    # return render(request, "list.html", {"page_obj": page_obj})

    context = {"page_obj": page_obj, "filter": f}
    return render(request, "org/list_institution.html", context)

from django.template.loader import render_to_string
@permission_required("org.view_institution", raise_exception=True)
@login_required
def list_students(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    stu_qs = Student.objects.all()

    search_query = request.GET.get("q", "").strip()
    institution_id = request.GET.get("institution") or None
    dept_id = request.GET.get("dept") or None
    domain_id = request.GET.get("domain") or None

    stu_qs = Student.objects.select_related("institution", "dept")

    if limit_inst:
        stu_qs = stu_qs.filter(institution_id__in=inst_ids)
    
    if search_query:
        stu_qs = stu_qs.filter(
            Q(full_name__icontains=search_query) |
            Q(roll_no__icontains=search_query)
        )
    #Filter by Institution
    if institution_id:
        stu_qs = stu_qs.filter(institution_id=institution_id)
    if institution_id in ["", "None"]:
        institution_id = None

    #Filter by Department
    if dept_id:
        stu_qs = stu_qs.filter(dept_id=dept_id)

    #Filter by Domain (via Dept)
    if domain_id:
        stu_qs = stu_qs.filter(dept__domain_id=domain_id)


    stu_qs = stu_qs.annotate(
        mod_count=Count("mod_progs"),
        iscoursecompleted = Exists(
            StuModTopicProg.objects.filter(
                student = OuterRef("pk"),
                mod_uniq_id__endswith = "fas"
            )
        ),
        mod_progress=Count(
            "mod_progs",
            filter=Q(mod_progs__topic_uniq_id__endswith="as") &
                   ~Q(mod_progs__topic_uniq_id__endswith="fas")
        ),
        fas_score=StuModTopicProg.objects.filter(
            student=OuterRef("pk"),
            mod_uniq_id__endswith="fas"
        ).values("score")[:1]
    )

    # Pagination
    paginator = Paginator(stu_qs, 100)  
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    modules = [f"m{i}as" for i in range(1, 11)]

    for stu in page_obj:
        mod_scores = {}
        for mod in modules:
            score = (
                StuModTopicProg.objects.filter(
                    student=stu,
                    topic_uniq_id__endswith=mod
                )
                .values_list("score", flat=True)
                .first()
            )
            try:
                mod_scores[mod.replace("as", "")] = int(score) if score else 0
            except ValueError:
                mod_scores[mod.replace("as", "")] = 0
        stu.module_scores = json.dumps(mod_scores)

        # --- Student Module Progress Percentage Calculation ---
        module_progress = {}
        module_list = [f"m{i}" for i in range(1, 11)]  # m1 to m10
        topic_suffixes = ["t1", "t2", "t3", "pv", "as"]

        # Optional: define any special topic replacements per module
        special_topic_map = {
            "m2": {"t2": "t2in"},  # If mod_uniq_id endswith 'm2' → use 't2in' instead of 't2'
        }

        for mod in module_list:
            completed_topics = [
                c for c in StuModTopicProg.objects.filter(
                    student=stu,
                    mod_uniq_id__icontains=mod
                ).values_list("topic_uniq_id", flat=True)
                if c
            ]

            done = 0
            for t in topic_suffixes:
                # Apply special rule if the module has one
                match_suffix = (
                    special_topic_map.get(mod, {}).get(t, t)
                )  # Get special suffix if defined, else keep original

                # Check if any topic_uniq_id ends with this suffix
                if any((c or "").endswith(match_suffix) for c in completed_topics):
                    done += 1

            total = len(topic_suffixes)
            percentage = round((done / total) * 100, 2) if total else 0

            module_progress[mod] = percentage

            # Save as JSON for frontend use
            stu.module_progress = json.dumps(module_progress)


    # Filtering-----
    # Institutions
    if limit_inst:
        institutions = Institution.objects.filter(id__in=inst_ids)
    else:
        institutions = Institution.objects.all()

    # Domains
    if limit_inst:
        # only domains under allowed institutions
        domains = Industry.objects.filter(institution__id__in=inst_ids).distinct()
    elif institution_id:
        domains = Industry.objects.filter(institution__id=institution_id).distinct()
    else:
        domains = Industry.objects.all()

    # Departments
    if institution_id and domain_id:
        depts = Dept.objects.filter(institution_id=institution_id, domain_id=domain_id)
    elif institution_id:
        depts = Dept.objects.filter(institution_id=institution_id)
    elif domain_id:
        depts = Dept.objects.filter(domain_id=domain_id)
    elif limit_inst:
        # only depts under allowed institutions
        depts = Dept.objects.filter(institution_id__in=inst_ids)
    else:
        depts = Dept.objects.all()

    # Apply dept-level restrictions
    if limit_dept:
        depts = depts.filter(id__in=dept_ids)


    context = {
        "stu_qs": page_obj,   # IMPORTANT: use page_obj instead of stu_qs
        "page_obj": page_obj,
        "institutions": institutions,
        "depts": depts,
        "domains": domains,
        "search_query": search_query,
        "selected_institution": institution_id,
        "selected_dept": dept_id,
        "selected_domain": domain_id,
        }
    return render(request, "org/list_students.html", context)


@permission_required("org.delete_institution", raise_exception=True)
@login_required
def delete_institution(request, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(pk) in inst_ids):
        raise PermissionDenied

    inst = Institution.objects.get(pk=pk)

    if request.method == "POST":
        try:
            # inst.delete()
            # messages.success(request, "Institution deleted successfully.")
            return HttpResponseRedirect(reverse("list_institution"))

        except Exception as e:
            messages.error(request, "Error deleting Institution")
            logger.exception("Error deleting Institution")
    else:
        pass

    context = {"inst": inst}
    return render(request, "org/delete_institution.html", context)


@permission_required("org.change_institution", raise_exception=True)
@login_required
def update_institution(request, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(pk) in inst_ids):
        raise PermissionDenied

    inst = get_object_or_404(Institution, pk=pk)
    DeptInlineFormSet = inlineformset_factory(
        Institution,
        Dept,
        fields=["title", "description", "domain"],
        extra=3,
        form=DeptMdlForm,
    )

    dom_trig = request.POST.get("dom_trigger")

    if request.method == "POST":
        form = UpdateInstForm(request.POST, request.FILES, instance=inst)

        form.is_valid()

        # formset = DeptFormset(request.POST)
        formset = DeptInlineFormSet(
            request.POST,
            instance=inst,
            form_kwargs={"sel_doms": form.cleaned_data.get("domains")},
        )
        # print(form.errors)
        # print(formset.errors)
        if not dom_trig and form.is_valid() and formset.is_valid():
            # print("data is valid")
            try:
                with transaction.atomic():
                    # cd_copy = d_copy(form.cleaned_data, ["domains"])

                    status2 = form.cleaned_data.pop("status2")
                    obj = form.save(commit=False)
                    if inst.status != status2:
                        if status2 == "new":
                            raise InvalidStatusTransition()
                        # elif status2 == "fin_approved":
                        #     if (
                        #         request.user.groups.filter(name="finance").exists()
                        #         or request.user.is_superuser
                        #     ):
                        #         obj.inst_finapprove()
                        #     else:
                        #         raise NotEnoughPermission()
                        elif status2 == "onboarded":
                            if (
                                request.user.groups.filter(name="super_admin").exists()
                                or request.user.is_superuser
                            ):
                                obj.inst_onboard()
                            else:
                                raise NotEnoughPermission()
                        elif status2 == "deactivated":
                            if (
                                request.user.groups.filter(name="super_admin").exists()
                                or request.user.is_superuser
                            ):
                                obj.deactivate_inst()
                            else:
                                raise NotEnoughPermission()
                    obj.save()
                    obj.domains.set(form.cleaned_data.get("domains"))
                    formset.save()

                messages.success(request, "Institution updated successfully.")

                return HttpResponseRedirect(
                    reverse("detail_institution", kwargs={"pk": inst.id})
                )
            except NotEnoughPermission:
                # raise e
                messages.error(
                    request, "Not enough permission for this status change !"
                )
            except InvalidStatusTransition:
                # raise e
                messages.error(request, "Invalid Status Transition !")
            except TransitionNotAllowed:
                # raise e
                messages.error(request, "Invalid Status Transition !")
        else:
            logger.error(form.errors)
            logger.error(formset.errors)
    else:
        form = UpdateInstForm(instance=inst, initial={"status2": inst.status})

        # formset = DeptFormset()
        formset = DeptInlineFormSet(
            instance=inst, form_kwargs={"sel_doms": inst.domains.all()}
        )

    context = {
        "form": form,
        "formset": formset,
        "inst": inst,
        "curr_tab": "update_institution",
    }
    return render(request, "org/onboard_institution.html", context)


def is_finance(user):
    return user.groups.filter(name="finance").exists() or user.is_superuser


def is_super_admin(user):
    return user.groups.filter(name="super_admin").exists() or user.is_superuser


# update payment details
@permission_required("org.view_institution", raise_exception=True)
@login_required
def detail_stu_file_upload(request, pk, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    spec = [
        "id",
        "full_name",
        "email",
        "ph",
        "gender",
        "age_range",
        "year_of_study",
        "roll_no",
        {
            "dept": ["title", "paid_ind", {"domain": ["title"]}],
        },
        "agreed_to_terms",
        "paid_ind",
        # {
        #     "orders": [
        #         "dt",
        #         "price",
        #         "disc_perc",
        #         "disc_amt",
        #         "tax",
        #         "final_price",
        #         "full_name",
        #         "email",
        #         "ph",
        #         "blg_line1",
        #         "blg_line2",
        #         "blg_city",
        #         "blg_state_prov",
        #         "blg_pincode",
        #         "shp_line1",
        #         "shp_line2",
        #         "shp_city",
        #         "shp_state_prov",
        #         "shp_pincode",
        #         "txn_id",
        #         "pg_order_id",
        #         "pg_order_state",
        #         "pg_payment_state",
        #         "razorpay_order_id",
        #         "razorpay_payment_id",
        #         "razorpay_signature",
        #         "razorpay_payment_err",
        #         "pg_order_resp",
        #         "pg_order_err_resp",
        #         {"tax_split": ["taxclass", "tax"]},
        #     ]
        # },
        {
            "file_uploads": [
                pairs.order_by("-created", "mod_uniq_id", "topic_uniq_id"),
                "audio",
                "seq",
                "mod_uniq_id",
                "topic_uniq_id",
                "section_uniq_id",
                "created",
                "modified",
            ]
        },
        # {
        #     "mod_progs": [
        #         "mod_uniq_id",
        #         "topic_uniq_id",
        #         "section_uniq_id",
        #         "enter_ts",
        #         "exit_ts",
        #         "duration",
        #         "percentage",
        #     ]
        # },
        {
            "mod_topic_progs": [
                "mod_uniq_id",
                "topic_uniq_id",
                "value",
                "score",
                "rwscore",
                "lsscore",
            ]
        },
        {
            "mod_assess": [
                "uniq_id",
                "assess_uniq_id",
                "answer",
                "is_correct",
                "assess",
                "score",
                "percentage",
            ]
        },
        {
            "topic_assess": [
                "answer",
                "is_correct",
                "mod_uniq_id",
                "topic_uniq_id",
                "assess",
                "score",
                "percentage",
            ]
        },
    ]

    prepare, project = specs.process(spec)
    queryset = prepare(Student.objects.filter(pk=pk))
    resp = {"students": [project(stu) for stu in queryset]}

    student = None
    students = resp.get("students", [])
    if students:
        student = students[0]

    context = {
        "student": student,
        "inst_obj": inst_obj,
        "curr_tab": "detail_stu_file_upload",
    }
    return render(request, "org/detail_stu_file_upload.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def detail_stu_mod_prog(request, pk, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    spec = [
        "id",
        "full_name",
        "email",
        "ph",
        "gender",
        "age_range",
        "year_of_study",
        "roll_no",
        {
            "dept": ["title", "paid_ind", {"domain": ["title"]}],
        },
        "agreed_to_terms",
        "paid_ind",
        # {
        #     "orders": [
        #         "dt",
        #         "price",
        #         "disc_perc",
        #         "disc_amt",
        #         "tax",
        #         "final_price",
        #         "full_name",
        #         "email",
        #         "ph",
        #         "blg_line1",
        #         "blg_line2",
        #         "blg_city",
        #         "blg_state_prov",
        #         "blg_pincode",
        #         "shp_line1",
        #         "shp_line2",
        #         "shp_city",
        #         "shp_state_prov",
        #         "shp_pincode",
        #         "txn_id",
        #         "pg_order_id",
        #         "pg_order_state",
        #         "pg_payment_state",
        #         "razorpay_order_id",
        #         "razorpay_payment_id",
        #         "razorpay_signature",
        #         "razorpay_payment_err",
        #         "pg_order_resp",
        #         "pg_order_err_resp",
        #         {"tax_split": ["taxclass", "tax"]},
        #     ]
        # },
        {
            "file_uploads": [
                "audio",
                "seq",
                "mod_uniq_id",
                "topic_uniq_id",
                "section_uniq_id",
                "created",
                "modified",
            ]
        },
        # {
        #     "mod_progs": [
        #         "mod_uniq_id",
        #         "topic_uniq_id",
        #         "section_uniq_id",
        #         "enter_ts",
        #         "exit_ts",
        #         "duration",
        #         "percentage",
        #     ]
        # },
        {
            "mod_topic_progs": [
                pairs.order_by("-created", "mod_uniq_id", "topic_uniq_id"),
                "mod_uniq_id",
                "topic_uniq_id",
                "value",
                "score",
                "rwscore",
                "lsscore",
            ]
        },
        {
            "mod_assess": [
                "uniq_id",
                "assess_uniq_id",
                "answer",
                "is_correct",
                "assess",
                "score",
                "percentage",
            ]
        },
        {
            "topic_assess": [
                "answer",
                "is_correct",
                "mod_uniq_id",
                "topic_uniq_id",
                "assess",
                "score",
                "percentage",
            ]
        },
    ]

    prepare, project = specs.process(spec)
    queryset = prepare(Student.objects.filter(pk=pk))
    resp = {"students": [project(stu) for stu in queryset]}

    student = None
    students = resp.get("students", [])
    if students:
        student = students[0]

    context = {
        "student": student,
        "inst_obj": inst_obj,
        "curr_tab": "detail_stu_mod_prog",
    }
    return render(request, "org/detail_stu_mod_prog.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def detail_stu_topic_prog(request, pk, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    spec = [
        "id",
        "full_name",
        "email",
        "ph",
        "gender",
        "age_range",
        "year_of_study",
        "roll_no",
        {
            "dept": ["title", "paid_ind", {"domain": ["title"]}],
        },
        "agreed_to_terms",
        "paid_ind",
        # {
        #     "orders": [
        #         "dt",
        #         "price",
        #         "disc_perc",
        #         "disc_amt",
        #         "tax",
        #         "final_price",
        #         "full_name",
        #         "email",
        #         "ph",
        #         "blg_line1",
        #         "blg_line2",
        #         "blg_city",
        #         "blg_state_prov",
        #         "blg_pincode",
        #         "shp_line1",
        #         "shp_line2",
        #         "shp_city",
        #         "shp_state_prov",
        #         "shp_pincode",
        #         "txn_id",
        #         "pg_order_id",
        #         "pg_order_state",
        #         "pg_payment_state",
        #         "razorpay_order_id",
        #         "razorpay_payment_id",
        #         "razorpay_signature",
        #         "razorpay_payment_err",
        #         "pg_order_resp",
        #         "pg_order_err_resp",
        #         {"tax_split": ["taxclass", "tax"]},
        #     ]
        # },
        {
            "file_uploads": [
                "audio",
                "seq",
                "mod_uniq_id",
                "topic_uniq_id",
                "section_uniq_id",
                "created",
                "modified",
            ]
        },
        # {
        #     "mod_progs": [
        #         "mod_uniq_id",
        #         "topic_uniq_id",
        #         "section_uniq_id",
        #         "enter_ts",
        #         "exit_ts",
        #         "duration",
        #         "percentage",
        #     ]
        # },
        {
            "mod_topic_progs": [
                "mod_uniq_id",
                "topic_uniq_id",
                "value",
                "score",
                "rwscore",
                "lsscore",
            ]
        },
        {
            "mod_assess": [
                "uniq_id",
                "assess_uniq_id",
                "answer",
                "is_correct",
                "assess",
                "score",
                "percentage",
            ]
        },
        {
            "topic_assess": [
                "answer",
                "is_correct",
                "mod_uniq_id",
                "topic_uniq_id",
                "assess",
                "score",
                "percentage",
            ]
        },
    ]

    prepare, project = specs.process(spec)
    queryset = prepare(Student.objects.filter(pk=pk))
    resp = {"students": [project(stu) for stu in queryset]}

    student = None
    students = resp.get("students", [])
    if students:
        student = students[0]

    context = {
        "student": student,
        "inst_obj": inst_obj,
        "curr_tab": "detail_stu_topic_prog",
    }
    return render(request, "org/detail_stu_topic_prog.html", context)

class ModAssessFilterForm(forms.Form):
    mod_uniq_id = forms.ChoiceField(
        required=False,
        label="Module Unique ID",
        choices=[],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    assignment_status = forms.ChoiceField(
        required=False,
        label="Assignment Status",
        choices=[],
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    def __init__(self, *args, mod_uniq_id_choices=None, status_choices=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['mod_uniq_id'].choices = [('', 'All')] + [(val, val) for val in (mod_uniq_id_choices or [])]
        self.fields['assignment_status'].choices = [('', 'All')] + [(val, val.capitalize()) for val in (status_choices or [])]

def filter_mod_assess_ajax(request):
    mod_uniq_id = request.GET.get("mod_uniq_id")
    assignment_status = request.GET.get("assignmentStatus")
    student_id = request.GET.get("student_id")

    try:
        student = Student.objects.get(id=student_id)

        prepare, project = specs.process([
            {
                "mod_assess": [
                    specs.pairs.order_by("uniq_id"),
                    "uniq_id",
                    "assess_uniq_id",
                    "answer",
                    "is_correct",
                    "assess",
                    "score",
                    "percentage",
                ]
            }
        ])
        mod_assess_data = prepare(Student.objects.filter(id=student_id))
        student_data = project(mod_assess_data[0])
        filtered_assessments = []

        for m in student_data.get("mod_assess", []):
            assess = m.get("assess", {})
            if (
                m.get("uniq_id") and
                assess.get("assignmentStatus") == assignment_status and
                assess.get("mod_uniq_id") == mod_uniq_id
            ):
                filtered_assessments.append(m)

        return JsonResponse({"filtered_mod_assess": filtered_assessments})
    except Exception as e:
        return JsonResponse({"error": str(e)}, status=400)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def detail_stu_mod_assess(request, pk, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    pass_percent_obj = PassPercent.objects.get(institution_id=inst)
    spec = [
        "id",
        "full_name",
        "email",
        "ph",
        "gender",
        "age_range",
        "year_of_study",
        "roll_no",
        {
            "dept": ["title", "paid_ind", {"domain": ["title"]}],
        },
        "agreed_to_terms",
        "paid_ind",
        # {
        #     "orders": [
        #         "dt",
        #         "price",
        #         "disc_perc",
        #         "disc_amt",
        #         "tax",
        #         "final_price",
        #         "full_name",
        #         "email",
        #         "ph",
        #         "blg_line1",
        #         "blg_line2",
        #         "blg_city",
        #         "blg_state_prov",
        #         "blg_pincode",
        #         "shp_line1",
        #         "shp_line2",
        #         "shp_city",
        #         "shp_state_prov",
        #         "shp_pincode",
        #         "txn_id",
        #         "pg_order_id",
        #         "pg_order_state",
        #         "pg_payment_state",
        #         "razorpay_order_id",
        #         "razorpay_payment_id",
        #         "razorpay_signature",
        #         "razorpay_payment_err",
        #         "pg_order_resp",
        #         "pg_order_err_resp",
        #         {"tax_split": ["taxclass", "tax"]},
        #     ]
        # },
        {
            "file_uploads": [
                "audio",
                "seq",
                "mod_uniq_id",
                "topic_uniq_id",
                "section_uniq_id",
                "created",
                "modified",
            ]
        },
        # {
        #     "mod_progs": [
        #         "mod_uniq_id",
        #         "topic_uniq_id",
        #         "section_uniq_id",
        #         "enter_ts",
        #         "exit_ts",
        #         "duration",
        #         "percentage",
        #     ]
        # },
        {
            "mod_topic_progs": [
                pairs.filter(mod_uniq_id__endswith="fas"),
                "mod_uniq_id",
                "topic_uniq_id",
                "value",
                "score",
                "rwscore",
                "lsscore",
            ]
        },
        {
            "mod_assess": [
                pairs.order_by("uniq_id"),
                "uniq_id",
                "assess_uniq_id",
                "answer",
                "is_correct",
                "assess",
                "score",
                "percentage",
            ]
        },
        {
            "topic_assess": [
                "answer",
                "is_correct",
                "mod_uniq_id",
                "topic_uniq_id",
                "assess",
                "score",
                "percentage",
            ]
        },
    ]

    prepare, project = specs.process(spec)
    queryset = prepare(Student.objects.filter(pk=pk))
    resp = {"students": [project(stu) for stu in queryset]}

    fas_score = 0

    student = None
    students = resp.get("students", [])
    if students:
        student = students[0]

        # fas score
        fas_mod_uniq_id = ""
        fas_score = 0
        fas = None
        fas_progs = student.get("mod_topic_progs", [])
        if fas_progs:
            fas = fas_progs[0]

            fas_score = fas.get("score", 0)
            fas_mod_uniq_id = fas.get("mod_uniq_id")

        for ass in student.get("mod_assess", []):
            if ass.get("assess"):
                for sec in ass.get("assess").get("sections", []):
                    for chunk in sec.get("chunks", []):
                        for cont in chunk.get("content", []):
                            for q in cont.get("questions", []):
                                if q.get("user_ans"):
                                    if type(q.get("user_ans")) == list:
                                        if type(q.get("user_ans")[0]) == str:
                                            # user_ans_fmt = " ".join(
                                            #     q.get("user_ans", [])
                                            # )
                                            if q.get("multiple_ans"):
                                                # Format each answer in its own <li> line
                                                color = "text-green-700" if q.get("is_correct") else "text-red-700"
                                                user_ans_fmt = f"<ul class='list {color}'>"
                                                for ans in q.get("user_ans"):
                                                    user_ans_fmt += f"<li>{ans.strip()}</li>"
                                                user_ans_fmt += "</ul>"
                                            else:
                                                sentence = " ".join(s.strip() for s in q["user_ans"])
                                                color = "text-green-700" if q.get("is_correct") else "text-red-700"
                                                user_ans_fmt = f"<span class='{color}'>{sentence}</span>"
                                            
                                        elif type(q.get("user_ans")[0]) == dict:
                                            user_ans_fmt = ""

                                            if q.get("is_correct") is True:
                                                # Join the bold answer (it's already HTML formatted)
                                                user_ans_fmt = q.get("bold_ans")[0]
                                            else:
                                                # Highlight incorrect parts in the user's answer
                                                for part in q.get("user_ans"):
                                                    word = part.get("value", "")
                                                    if part.get("highlighted") is True:
                                                        user_ans_fmt += "<span class='bg-yellow-200 text-red-700'>{}</span> ".format(word)
                                                    else:
                                                        user_ans_fmt += "{} ".format(word)

                                        q["user_ans_fmt"] = user_ans_fmt
                                question = q.get("question", "")
                                if question and ("$blank$" in question or "$select$" in question):
                                    q["question_fmt"] = question.replace("$blank$", "__________").replace("$select$", "__________")
                                elif question:
                                    q["question_fmt"] = question
                                else:
                                    q["question_fmt"] = "" 

                                if q.get("user_audio_final_url"):
                                    q["user_audio_final_url"] = q["user_audio_final_url"].split("?")[0]
    
    mod_uniq_ids = set()
    for m_assess in student.get("mod_assess", []):
        # finding uniq mod id's
        mod_id = m_assess.get("uniq_id")
        if mod_id:
            mod_uniq_ids.add(mod_id)
        
        # extracting module numbers
        if mod_id:
            modNum = ''.join(re.findall(r'\d+', str(mod_id)))
            if modNum.isdigit():
                m_assess["ModuleNum"] = f"Module {modNum}"
            else:
                m_assess["ModuleNum"] = f"Final Assessment"
            


    context = {
        "student": student,
        "fas_score": fas_score,
        "fas_mod_uniq_id": fas_mod_uniq_id,
        # "mod_assess": mod_assess,
        "mod_uniq_ids": sorted(mod_uniq_ids),
        "inst_obj": inst_obj,
        "inst_passPercent_obj":pass_percent_obj,
        "curr_tab": "detail_stu_mod_assess",
    }
    return render(request, "org/detail_stu_mod_assess.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def detail_stu_topic_assess(request, pk, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    spec = [
        "id",
        "full_name",
        "email",
        "ph",
        "gender",
        "age_range",
        "year_of_study",
        "roll_no",
        {
            "dept": ["title", "paid_ind", {"domain": ["title"]}],
        },
        "agreed_to_terms",
        "paid_ind",
        # {
        #     "orders": [
        #         "dt",
        #         "price",
        #         "disc_perc",
        #         "disc_amt",
        #         "tax",
        #         "final_price",
        #         "full_name",
        #         "email",
        #         "ph",
        #         "blg_line1",
        #         "blg_line2",
        #         "blg_city",
        #         "blg_state_prov",
        #         "blg_pincode",
        #         "shp_line1",
        #         "shp_line2",
        #         "shp_city",
        #         "shp_state_prov",
        #         "shp_pincode",
        #         "txn_id",
        #         "pg_order_id",
        #         "pg_order_state",
        #         "pg_payment_state",
        #         "razorpay_order_id",
        #         "razorpay_payment_id",
        #         "razorpay_signature",
        #         "razorpay_payment_err",
        #         "pg_order_resp",
        #         "pg_order_err_resp",
        #         {"tax_split": ["taxclass", "tax"]},
        #     ]
        # },
        {
            "file_uploads": [
                "audio",
                "seq",
                "mod_uniq_id",
                "topic_uniq_id",
                "section_uniq_id",
                "created",
                "modified",
            ]
        },
        # {
        #     "mod_progs": [
        #         "mod_uniq_id",
        #         "topic_uniq_id",
        #         "section_uniq_id",
        #         "enter_ts",
        #         "exit_ts",
        #         "duration",
        #         "percentage",
        #     ]
        # },
        {
            "mod_topic_progs": [
                "mod_uniq_id",
                "topic_uniq_id",
                "value",
                "score",
                "rwscore",
                "lsscore",
            ]
        },
        {
            "mod_assess": [
                "uniq_id",
                "assess_uniq_id",
                "answer",
                "is_correct",
                "assess",
                "score",
                "percentage",
            ]
        },
        {
            "topic_assess": [
                "answer",
                "is_correct",
                "mod_uniq_id",
                "topic_uniq_id",
                "assess",
                "score",
                "percentage",
            ]
        },
    ]

    prepare, project = specs.process(spec)
    queryset = prepare(Student.objects.filter(pk=pk))
    resp = {"students": [project(stu) for stu in queryset]}

    student = None
    students = resp.get("students", [])
    if students:
        student = students[0]

    context = {
        "student": student,
        "inst_obj": inst_obj,
        "curr_tab": "detail_stu_topic_assess",
    }
    return render(request, "org/detail_stu_topic_assess.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def stu_detail(request, pk, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    spec = [
        "id",
        "full_name",
        "email",
        "ph",
        "gender",
        "age_range",
        "year_of_study",
        "roll_no",
        {
            "dept": ["title", "paid_ind", {"domain": ["title"]}],
        },
        "agreed_to_terms",
        "paid_ind",
        # {
        #     "orders": [
        #         "dt",
        #         "price",
        #         "disc_perc",
        #         "disc_amt",
        #         "tax",
        #         "final_price",
        #         "full_name",
        #         "email",
        #         "ph",
        #         "blg_line1",
        #         "blg_line2",
        #         "blg_city",
        #         "blg_state_prov",
        #         "blg_pincode",
        #         "shp_line1",
        #         "shp_line2",
        #         "shp_city",
        #         "shp_state_prov",
        #         "shp_pincode",
        #         "txn_id",
        #         "pg_order_id",
        #         "pg_order_state",
        #         "pg_payment_state",
        #         "razorpay_order_id",
        #         "razorpay_payment_id",
        #         "razorpay_signature",
        #         "razorpay_payment_err",
        #         "pg_order_resp",
        #         "pg_order_err_resp",
        #         {"tax_split": ["taxclass", "tax"]},
        #     ]
        # },
        {
            "file_uploads": [
                "audio",
                "seq",
                "mod_uniq_id",
                "topic_uniq_id",
                "section_uniq_id",
                "created",
                "modified",
            ]
        },
        # {
        #     "mod_progs": [
        #         "mod_uniq_id",
        #         "topic_uniq_id",
        #         "section_uniq_id",
        #         "enter_ts",
        #         "exit_ts",
        #         "duration",
        #         "percentage",
        #     ]
        # },
        {
            "mod_topic_progs": [
                "mod_uniq_id",
                "topic_uniq_id",
                "value",
                "score",
                "rwscore",
                "lsscore",
            ]
        },
        {
            "mod_assess": [
                "uniq_id",
                "assess_uniq_id",
                "answer",
                "is_correct",
                "assess",
                "score",
                "percentage",
            ]
        },
        {
            "topic_assess": [
                "answer",
                "is_correct",
                "mod_uniq_id",
                "topic_uniq_id",
                "assess",
                "score",
                "percentage",
            ]
        },
    ]

    prepare, project = specs.process(spec)
    queryset = prepare(Student.objects.filter(pk=pk))
    resp = {"students": [project(stu) for stu in queryset]}

    student = None
    students = resp.get("students", [])
    if students:
        student = students[0]

    context = {"student": student, "inst_obj": inst_obj, "curr_tab": "detail_student"}
    return render(request, "org/detail_student.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def detail_inst_dept(request, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(pk) in inst_ids):
        raise PermissionDenied

    spec = [
        "title",
        "slug",
        "description",
        "line1",
        "line2",
        "area",
        "area_code",
        "city",
        "city_code",
        {
            "state_prov": ["title", "code"],
        },
        "pincode",
        "pan_no",
        "gst_no",
        "contact",
        "email",
        "ph",
        "logo",
        {
            "domains": [
                "title",
            ],
        },
        "uniq_id",
        "paid_ind",
        "created",
        "modified",
        {
            "students": [
                "id",
                "full_name",
                "email",
                "ph",
                "gender",
                "age_range",
                "year_of_study",
                "roll_no",
                {
                    "dept": ["title", "paid_ind", {"domain": ["title"]}],
                },
                "agreed_to_terms",
                "paid_ind",
            ]
        },
        {
            "depts": [
                "id",
                "title",
                "slug",
                "description",
                "paid_ind",
                {"domain": ["title"]},
                {
                    "dept_pricing": [
                        "id",
                        "price",
                        "disc_perc",
                        {"intra_st_taxes": ["title", "perc"]},
                        {"inter_st_taxes": ["title", "perc"]},
                    ]
                },
            ]
        },
        {
            "inst_pricing": [
                pairs.filter(institution__isnull=False, dept__isnull=True),
                "id",
                "price",
                "disc_perc",
                {"intra_st_taxes": ["title", "perc"]},
                {"inter_st_taxes": ["title", "perc"]},
            ]
        },
    ]
    prepare, project = specs.process(spec)
    queryset = prepare(Institution.objects.filter(pk=pk))
    resp = {"insts": [project(inst) for inst in queryset]}

    # pricing ***
    spec2 = [
        "id",
        "price",
        "disc_perc",
        {"intra_st_taxes": ["title", "perc"]},
        {"inter_st_taxes": ["title", "perc"]},
    ]

    prepare2, project2 = specs.process(spec2)
    qs2 = prepare2(Pricing.objects.filter(institution=None))
    resp.update({"pricing": [project2(p) for p in qs2]})

    logger.debug(resp)

    # return render(
    #     "book_list.html",
    #     {"books": [project(book) for book in queryset]},
    # )

    inst = Institution.objects.get(pk=pk)

    pricing_qs = Pricing.objects.filter(Q(institution=inst) | Q(institution=None))

    pricing = None
    if pricing_qs:
        tmp_qs = list(
            filter(lambda x: x.institution is not None and x.dept is None, pricing_qs)
        )
        if not tmp_qs:
            tmp_qs = list(filter(lambda x: x.institution is None, pricing_qs))
        if tmp_qs:
            pricing = tmp_qs[0]

    dept_pricings = []
    if pricing:
        dept_pricings = [p for p in pricing_qs if p.id != pricing.id]
    else:
        dept_pricings = [p for p in pricing_qs]
    dept_pricing_dict = {p.dept_id: p for p in dept_pricings}

    depts = Dept.objects.annotate(num_students=Count("stu_dept")).filter(institution=pk)

    # owner check
    if limit_dept:
        depts = depts.filter(id__in=dept_ids)

    dept_tup = []
    for d in depts:
        d_price = dept_pricing_dict.get(d.id)
        dept_tup.append((d, d_price))

    students = Student.objects.filter(institution=inst)
    # owner check
    if limit_dept:
        students = students.filter(dept_id__in=dept_ids)

    context = {
        "curr_tab": "detail_inst_dept",
        "stu_count": students.count(),
        "inst": inst,
        "students": students,
        "dept_tup": dept_tup,
        "pricing": pricing,
    }
    return render(request, "org/detail_inst_dept.html", context)


class StuFilter(django_filters.FilterSet):
    full_name = django_filters.CharFilter(lookup_expr="icontains")
    roll_no = django_filters.CharFilter(lookup_expr="icontains")

    class Meta:
        model = Student
        fields = ["full_name", "roll_no"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.form.fields:
            if isinstance(self.form.fields[fld].widget, forms.widgets.SelectMultiple):
                self.form.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            elif isinstance(self.form.fields[fld].widget, forms.widgets.RadioSelect):
                pass
            else:
                self.form.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("org.view_institution", raise_exception=True)
@login_required
def detail_inst_stu(request, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(pk) in inst_ids):
        raise PermissionDenied

    inst = Institution.objects.get(pk=pk)

    stu_qs = Student.objects.filter(institution_id=inst)

    search_query = request.GET.get("q", "").strip()
    institution_id = request.GET.get("institution")
    dept_id = request.GET.get("dept")
    domain_id = request.GET.get("domain")

    stu_qs = stu_qs.select_related("institution", "dept")

    if limit_inst:
        stu_qs = stu_qs.filter(institution_id__in=inst_ids)
    
    if search_query:
        stu_qs = stu_qs.filter(
            Q(full_name__icontains=search_query) |
            Q(roll_no__icontains=search_query)
        )
    #Filter by Institution
    if institution_id:
        stu_qs = stu_qs.filter(institution_id=institution_id)

    #Filter by Department
    if dept_id:
        stu_qs = stu_qs.filter(dept_id=dept_id)

    #Filter by Domain (via Dept)
    if domain_id:
        stu_qs = stu_qs.filter(dept__domain_id=domain_id)


    stu_qs = stu_qs.annotate(
        mod_count=Count("mod_progs"),
        iscoursecompleted = Exists(
            StuModTopicProg.objects.filter(
                student = OuterRef("pk"),
                mod_uniq_id__endswith = "fas"
            )
        ),
        mod_progress=Count(
            "mod_progs",
            filter=Q(mod_progs__topic_uniq_id__endswith="as") &
                   ~Q(mod_progs__topic_uniq_id__endswith="fas")
        ),
        fas_score=StuModTopicProg.objects.filter(
            student=OuterRef("pk"),
            mod_uniq_id__endswith="fas"
        ).values("score")[:1]
    )

   # Pagination
    paginator = Paginator(stu_qs, 100)  
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    modules = [f"m{i}as" for i in range(1, 11)]

    for stu in page_obj:
        mod_scores = {}
        for mod in modules:
            score = (
                StuModTopicProg.objects.filter(
                    student=stu,
                    topic_uniq_id__endswith=mod
                )
                .values_list("score", flat=True)
                .first()
            )
            try:
                mod_scores[mod.replace("as", "")] = int(score) if score else 0
            except ValueError:
                mod_scores[mod.replace("as", "")] = 0
        stu.module_scores = json.dumps(mod_scores)

        # --- Student Module Progress Percentage Calculation ---
        module_progress = {}
        module_list = [f"m{i}" for i in range(1, 11)]  # m1 to m10
        topic_suffixes = ["t1", "t2", "t3", "pv", "as"]

        # Optional: define any special topic replacements per module
        special_topic_map = {
            "m2": {"t2": "t2in"},  # If mod_uniq_id endswith 'm2' → use 't2in' instead of 't2'
        }

        for mod in module_list:
            completed_topics = [
                c for c in StuModProg.objects.filter(
                    student=stu,
                    mod_uniq_id__icontains=mod
                ).values_list("topic_uniq_id", flat=True)
                if c
            ]

            done = 0
            for t in topic_suffixes:
                # Apply special rule if the module has one
                match_suffix = (
                    special_topic_map.get(mod, {}).get(t, t)
                )  # Get special suffix if defined, else keep original

                # Check if any topic_uniq_id ends with this suffix
                if any((c or "").endswith(match_suffix) for c in completed_topics):
                    done += 1

            total = len(topic_suffixes)
            percentage = round((done / total) * 100, 2) if total else 0

            module_progress[mod] = percentage

            # Save as JSON for frontend use
            stu.module_progress = json.dumps(module_progress)
    
    # Filtering-----
    # Institutions
    if limit_inst:
        institutions = Institution.objects.filter(id__in=inst_ids)
    else:
        institutions = Institution.objects.filter(title=inst)
        institution_id = institutions.values_list("id", flat=True).first()

    # Domains
    if limit_inst:
        # only domains under allowed institutions
        domains = Industry.objects.filter(institution__id__in=inst_ids).distinct()
    elif institution_id:
        domains = Industry.objects.filter(institution__id=institution_id).distinct()
    else:
        domains = Industry.objects.all()

    # Departments
    if institution_id and domain_id:
        depts = Dept.objects.filter(institution_id=institution_id, domain_id=domain_id)
    elif institution_id:
        depts = Dept.objects.filter(institution_id=institution_id)
    elif domain_id:
        depts = Dept.objects.filter(domain_id=domain_id)
    elif limit_inst:
        # only depts under allowed institutions
        depts = Dept.objects.filter(institution_id__in=inst_ids)
    else:
        depts = Dept.objects.all()

    # Apply dept-level restrictions
    if limit_dept:
        depts = depts.filter(id__in=dept_ids)


    context = {
        "curr_tab": "detail_inst_stu",
        "inst": inst,
        "stu_qs": page_obj,
        "page_obj": page_obj,
        "institutions": institutions,
        "depts": depts,
        "domains": domains,
        "search_query": search_query,
        "selected_institution": institution_id,
        "selected_dept": dept_id,
        "selected_domain": domain_id,
    }
    return render(request, "org/detail_inst_stu.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def detail_institution(request, pk):
    # print(dir(settings))
    # print(settings.PASSWORDLESS_AUTH)
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(pk) in inst_ids):
        raise PermissionDenied
    
    inst = Institution.objects.get(pk=pk)

    pricing_qs = Pricing.objects.filter(Q(institution=inst) | Q(institution=None))

    pricing = None
    if pricing_qs:
        tmp_qs = list(
            filter(lambda x: x.institution is not None and x.dept is None, pricing_qs)
        )
        if not tmp_qs:
            tmp_qs = list(filter(lambda x: x.institution is None, pricing_qs))
        if tmp_qs:
            pricing = tmp_qs[0]

    dept_pricings = []
    if pricing:
        dept_pricings = [p for p in pricing_qs if p.id != pricing.id]
    else:
        dept_pricings = [p for p in pricing_qs]
    dept_pricing_dict = {p.dept_id: p for p in dept_pricings}
    depts = Dept.objects.annotate(num_students=Count("stu_dept")).filter(institution=pk)
    if limit_dept:
        depts = depts.filter(id__in=dept_ids)

    dept_tup = []
    for d in depts:
        d_price = dept_pricing_dict.get(d.id)
        dept_tup.append((d, d_price))

    students = Student.objects.filter(institution=inst)
    
    today = datetime.now().date()
    # active students
    act_stu_count = students.filter(start_dt__lte=today, end_dt__gte=today).count()

    # active students today
    act_stu_today_count = students.filter(last_seen__date=today).count()

    # expired students
    expired_stu_count = students.filter(end_dt__lt=today).count()

    # not paid students
    np_stu_count = students.filter(Q(paid_ind="np")|Q(paid_ind=None)).count()

    completed_students = students.filter(
        mod_topic_progs__mod_uniq_id__endswith="fas"
    ).distinct()

    course_completed_stu_count = completed_students.count()

    # Students expiring in next 30, 15, 7 days
    # 7 days group
    expiry_7_days_students = students.filter(
        end_dt__gte=today, end_dt__lte=today + timedelta(days=7)
    )

    # 15 days group (exclude 7 days)
    expiry_15_days_students = students.filter(
        end_dt__gt=today + timedelta(days=7), end_dt__lte=today + timedelta(days=15)
    )

    # 30 days group (exclude 15 days)
    expiry_30_days_students = students.filter(
        end_dt__gt=today + timedelta(days=15), end_dt__lte=today + timedelta(days=30)
    )


    expiry_data = {
        "expiry_7": {
            "count": expiry_7_days_students.count(),
            "students": list(expiry_7_days_students.values_list("id", flat=True)),
            "next_7_days_date": (today + timedelta(days=7)).strftime("%d-%m-%Y"),
        },
        "expiry_15": {
            "count": expiry_15_days_students.count(),
            "students": list(expiry_15_days_students.values_list("id", flat=True)),
            "next_15_days_date": (today + timedelta(days=15)).strftime("%d-%m-%Y"),
        },
        "expiry_30": {
            "count": expiry_30_days_students.count(),
            "students": list(expiry_30_days_students.values_list("id", flat=True)),
            "next_30_days_date": (today + timedelta(days=30)).strftime("%d-%m-%Y"),
        }
    }

    if limit_dept:
        students = students.filter(dept_id__in=dept_ids)
    context = {
        "curr_tab": "detail_institution",
        "stu_count": students.count(),
        "inst": inst,
        "students": students,
        "dept_tup": dept_tup,
        "pricing": pricing,
        "act_stu_count": act_stu_count,
        "act_stu_today_count": act_stu_today_count,
        "course_completed_stu_count":course_completed_stu_count,
        "expired_stu_count": expired_stu_count,
        "np_stu_count": np_stu_count,
        "expiry_data_json": json.dumps(expiry_data),
        "limit_inst": limit_inst, 
    }
    return render(request, "org/detail_institution.html", context)

class StudentForm(forms.ModelForm):
    country_code = forms.CharField(max_length=5,required=True)  
    class Meta:
        model = Student
        fields = (
            "full_name",
            "email",
            "ph",
            "gender",
            "age_range",
            "year_of_study",
            "roll_no",
            # "institution",
            "dept",
            "agreed_to_terms",
            "paid_ind",
            "start_dt",
        )
 
    def clean(self):
        cleaned_data = super().clean()
        
        email = (cleaned_data.get("email") or "").strip()
        ph = (cleaned_data.get("ph") or "").strip()
        country_code = (cleaned_data.get("country_code") or "").strip()
 
        # ph_pat = re.compile(r"(\d{10})|(\+91\d{10})|(\+91\s{1}\d{10})|(\+\d{1,3}\s?\d{4,14})")
        # if not ph_pat.fullmatch(ph):
        #     raise forms.ValidationError(
        #         "Invalid Phone number. Valid formats are: xxxxxxxxxx (India), +91xxxxxxxxxx, +91 xxxxxxxxxx, or international formats such as +<CountryCode> <Number>."
        #     )

        if not email and not ph:
            raise forms.ValidationError(
                "Either Email or Phone number is required."
            )

        if ph:
            if not country_code:
                self.add_error("country_code", "")
    
            if not ph.isdigit():
                self.add_error("ph", "Invalid phone number")
    
            if not country_code.startswith("+"):
                country_code = f"+{country_code}"

            if country_code:    
                cleaned_data["ph"] = f"{country_code}{ph}"  # Store formatted phone number
        else:
            cleaned_data["ph"] = None
 
        # Remove 'country_code' from cleaned_data
        cleaned_data.pop("country_code", None)
 
        return cleaned_data
 
    def clean_start_dt(self):
        start_dt = self.cleaned_data["start_dt"]
 
        logger.debug("start dt: %s", start_dt)
 
        return start_dt
 
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
 
        all_flds = (
            "full_name",
            "email",
            "ph",
            "gender",
            "age_range",
            "year_of_study",
            "roll_no",
            # "institution",
            "dept",
            "agreed_to_terms",
            "paid_ind",
            "start_dt",
        )
 
        req_flds = [
            "full_name",
            # "email",
            # "ph",
            "gender",
            # "age_range",
            # "year_of_study",
            "roll_no",
            # "institution",
            # "dept",
            # "agreed_to_terms",
            # "paid_ind",
            # "start_dt",
        ]
 
        for fld in all_flds:
            if fld in req_flds:
                self.fields[fld].required = True
            else:
                self.fields[fld].required = False
 
        self.fields["start_dt"].input_formats = ["%d-%m-%Y"]
 
        self.fields["gender"].error_messages[
            "invalid_choice"
        ] = "Select a valid choice. valid choices- 'm','f','o'"
        self.fields["age_range"].error_messages[
            "invalid_choice"
        ] = "Select a valid choice. valid choices- '11-15', '16-20', '21-25', '26-30', '31-35', '36-40', '40+'"
 
        self.fields["start_dt"].error_messages[
            "invalid"
        ] = "Enter a valid date in format dd-mm-yyyy"

# class StudentForm(forms.ModelForm):
#     class Meta:
#         model = Student
#         fields = (
#             "full_name",
#             "email",
#             "ph",
#             "gender",
#             "age_range",
#             "year_of_study",
#             "roll_no",
#             # "institution",
#             "dept",
#             "agreed_to_terms",
#             "paid_ind",
#             "start_dt",
#         )

#     def clean_ph(self):
#         ph = self.cleaned_data["ph"]

#         ph_pat = re.compile(r"(\d{10})|(\+91\d{10})|(\+91\s{1}\d{10})|(\+\d{1,3}\s?\d{4,14})")
#         if not ph_pat.fullmatch(ph):
#             raise forms.ValidationError(
#                 "Invalid Phone number. Valid formats are: xxxxxxxxxx (India), +91xxxxxxxxxx, +91 xxxxxxxxxx, or international formats such as +<CountryCode> <Number>."
#             )

#         # assuming india phone nums only
#         if ph:
#             ph = ph.strip()
#             # if len(ph) <= 10 and not ph.startswith("+91"):
#             #     ph = "+91{}".format(ph)
#             # elif ph.startswith("+91"):
#             #     # skip if country code already present
#             #     pass

#         return ph

#     def clean_start_dt(self):
#         start_dt = self.cleaned_data["start_dt"]

#         logger.debug("start dt: %s", start_dt)

#         return start_dt

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)

#         all_flds = (
#             "full_name",
#             "email",
#             "ph",
#             "gender",
#             "age_range",
#             "year_of_study",
#             "roll_no",
#             # "institution",
#             "dept",
#             "agreed_to_terms",
#             "paid_ind",
#             "start_dt",
#         )

#         req_flds = [
#             "full_name",
#             "email",
#             "ph",
#             "gender",
#             # "age_range",
#             # "year_of_study",
#             "roll_no",
#             # "institution",
#             # "dept",
#             # "agreed_to_terms",
#             # "paid_ind",
#             # "start_dt",
#         ]

#         for fld in all_flds:
#             if fld in req_flds:
#                 self.fields[fld].required = True
#             else:
#                 self.fields[fld].required = False

#         self.fields["start_dt"].input_formats = ["%d-%m-%Y"]

#         self.fields["gender"].error_messages[
#             "invalid_choice"
#         ] = "Select a valid choice. valid choices- 'm','f','o'"
#         self.fields["age_range"].error_messages[
#             "invalid_choice"
#         ] = "Select a valid choice. valid choices- '11-15', '16-20', '21-25', '26-30', '31-35', '36-40', '40+'"

#         self.fields["start_dt"].error_messages[
#             "invalid"
#         ] = "Enter a valid date in format dd-mm-yyyy"


def get_course_duration(inst,dept_title):
    dur = 0
    try:
        dept = Dept.objects.get(title=dept_title, institution=inst)
        if dept.duration_in_days > 0:
            return dept.duration_in_days 
    except Dept.DoesNotExist:
        pass  

    dur_qs = CourseDuration.objects.filter(Q(institution=None) | Q(institution=inst))
    dur_recs = list(dur_qs)
    assert dur_recs, "Please setup Course Duration!"

    recs = list(filter(lambda x: x.institution is not None, dur_recs))
    if recs:
        dur = recs[0].duration_in_days
        assert dur, "duration cant be empty/None/zero"
    else:
        recs = list(filter(lambda x: x.institution is None, dur_recs))

        assert recs, "Please setup Course Duration!"
        if recs:
            dur = recs[0].duration_in_days
            assert dur, "duration cant be empty/None/zero"

    return dur


def is_staff_user(user):
    return user.is_staff


@permission_required("org.view_deptadm", raise_exception=True)
@login_required
def list_deptadm(request, dept, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    if limit_dept and not (int(dept) in dept_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    dept_obj = Dept.objects.get(pk=dept, institution=inst_obj)

    mainadms = DeptAdm.objects.filter(dept=dept_obj)
    context = {
        "inst": inst,
        "dept": dept,
        "inst_obj": inst_obj,
        "dept_obj": dept_obj,
        "mainadms": mainadms,
    }
    return render(request, "org/list_deptadm.html", context)


class MainAdmCreateForm(forms.Form):
    full_name = forms.CharField(max_length=100, required=True)
    position = forms.CharField(max_length=100, required=False)
    email = forms.EmailField(
        max_length=255, required=True, help_text="Please use email as your login user."
    )
    ph = forms.CharField(max_length=15, required=False)

    password = forms.CharField(max_length=32, widget=forms.PasswordInput, required=True)
    confirm_password = forms.CharField(
        max_length=32, widget=forms.PasswordInput, required=True
    )

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password != confirm_password:
            # Only do something if both fields are valid so far.
            raise forms.ValidationError(
                "Password and Confirm password are not matching."
            )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


class MainAdmUpdateForm(forms.Form):
    full_name = forms.CharField(max_length=100, required=True)
    position = forms.CharField(max_length=100, required=False)
    email = forms.EmailField(
        max_length=255, required=True, help_text="Please use email as your login user."
    )
    ph = forms.CharField(max_length=15, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


class AdmChangePwdForm(forms.Form):
    password = forms.CharField(max_length=32, widget=forms.PasswordInput, required=True)
    confirm_password = forms.CharField(
        max_length=32, widget=forms.PasswordInput, required=True
    )

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password != confirm_password:
            # Only do something if both fields are valid so far.
            raise forms.ValidationError(
                "Password and Confirm password are not matching."
            )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("org.add_deptadm", raise_exception=True)
@permission_required("org.change_deptadm", raise_exception=True)
@login_required
def create_deptadm(request, dept, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    if limit_dept and not (int(dept) in dept_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    dept_obj = Dept.objects.get(pk=dept, institution=inst_obj)

    if request.method == "POST":
        form = MainAdmCreateForm(request.POST)
        if form.is_valid():
            try:
                cd_copy = d_copy(form.cleaned_data, ["password", "confirm_password"])
                DeptAdm(**cd_copy, dept=dept_obj).create(
                    form.cleaned_data["password"], form.cleaned_data["confirm_password"]
                )

                messages.success(request, "Department admin created successfully.")
                return HttpResponseRedirect(
                    reverse("list_deptadm", kwargs={"inst": inst, "dept": dept})
                )
            except Exception as e:
                logger.exception("Error creating department admin.")
                messages.error(request, f"Error creating department admin -{e}")

        else:
            logger.debug(form.errors)
    else:
        form = MainAdmCreateForm()
    context = {
        "dept": dept,
        "inst": inst,
        "inst_obj": inst_obj,
        "dept_obj": dept_obj,
        "form": form,
        "cancel_url": reverse("list_deptadm", kwargs={"inst": inst, "dept": dept}),
    }
    return render(request, "org/create_deptadm.html", context)


@permission_required("org.view_deptadm", raise_exception=True)
@login_required
def detail_deptadm(request, dept, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    if limit_dept and not (int(dept) in dept_ids):
        raise PermissionDenied
    inst_obj = Institution.objects.get(pk=inst)
    dept_obj = Dept.objects.get(pk=dept, institution=inst_obj)

    adm = DeptAdm.objects.get(pk=pk, dept=dept_obj)
    context = {
        "dept": dept,
        "inst": inst,
        "inst_obj": inst_obj,
        "dept_obj": dept_obj,
        "pk": pk,
        "adm": adm,
        "cancel_url": reverse("list_deptadm", kwargs={"inst": inst, "dept": dept}),
    }
    return render(request, "org/detail_deptadm.html", context)


@permission_required("org.delete_deptadm", raise_exception=True)
@login_required
def delete_deptadm(request, dept, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    if limit_dept and not (int(dept) in dept_ids):
        raise PermissionDenied
    inst_obj = Institution.objects.get(pk=inst)
    dept_obj = Dept.objects.get(pk=dept, institution=inst_obj)

    adm = DeptAdm.objects.get(pk=pk, dept=dept_obj)
    if request.method == "POST":
        try:
            adm.delete_adm()
            messages.success(request, "Department admin deleted successfully.")
            return HttpResponseRedirect(
                reverse("list_deptadm", kwargs={"inst": inst, "dept": dept})
            )
        except Exception as e:
            logger.exception("Error deleting department admin")
            messages.error(request, f"Error deleting department admin - {e}")

    context = {
        "dept": dept,
        "inst": inst,
        "inst_obj": inst_obj,
        "dept_obj": dept_obj,
        "pk": pk,
        "adm": adm,
        "cancel_url": reverse("list_deptadm", kwargs={"inst": inst, "dept": dept}),
    }
    return render(request, "org/delete_deptadm.html", context)


@permission_required("org.add_deptadm", raise_exception=True)
@permission_required("org.change_deptadm", raise_exception=True)
@login_required
def update_deptadm(request, dept, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    if limit_dept and not (int(dept) in dept_ids):
        raise PermissionDenied
    inst_obj = Institution.objects.get(pk=inst)

    dept_obj = Dept.objects.get(pk=dept, institution=inst_obj)

    adm = DeptAdm.objects.get(pk=pk, dept=dept_obj)
    adm_dict = m_to_d(adm)
    logger.debug(adm_dict)
    if request.method == "POST":
        form = MainAdmUpdateForm(request.POST)
        if form.is_valid():
            # MainAdm(**form.cleaned_data).update()
            adm.update(**form.cleaned_data)

            messages.success(request, "Department admin updated successfully.")
            return HttpResponseRedirect(
                reverse("list_deptadm", kwargs={"inst": inst, "dept": dept})
            )
        else:
            logger.debug(form.errors)
    else:
        form = MainAdmUpdateForm(initial=adm_dict)

    context = {
        "dept": dept,
        "inst": inst,
        "inst_obj": inst_obj,
        "dept_obj": dept_obj,
        "pk": pk,
        "adm": adm,
        "form": form,
        "cancel_url": reverse("list_deptadm", kwargs={"inst": inst, "dept": dept}),
    }
    return render(request, "org/create_deptadm.html", context)


@permission_required("org.add_deptadm", raise_exception=True)
@permission_required("org.change_deptadm", raise_exception=True)
@login_required
def changepwd_deptadm(request, dept, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    if limit_dept and not (int(dept) in dept_ids):
        raise PermissionDenied
    inst_obj = Institution.objects.get(pk=inst)

    dept_obj = Dept.objects.get(pk=dept, institution=inst_obj)

    adm = DeptAdm.objects.get(pk=pk, dept=dept_obj)
    adm_dict = m_to_d(adm)
    logger.debug(adm_dict)
    if request.method == "POST":
        form = AdmChangePwdForm(request.POST)
        if form.is_valid():
            try:
                adm.change_pwd(**form.cleaned_data)

                messages.success(
                    request, "Department admin password has been changed successfully."
                )
                return HttpResponseRedirect(
                    reverse("list_deptadm", kwargs={"inst": inst, "dept": dept})
                )
            except Exception as e:
                logger.exception("Error changing password.")
                messages.error(request, f"Error changing password - {e}")
        else:
            logger.debug(form.errors)
    else:
        form = AdmChangePwdForm(initial=adm_dict)

    context = {
        "dept": dept,
        "inst": inst,
        "inst_obj": inst_obj,
        "dept_obj": dept_obj,
        "pk": pk,
        "adm": adm,
        "form": form,
        "cancel_url": reverse("list_deptadm", kwargs={"inst": inst, "dept": dept}),
    }
    return render(request, "org/change_pwd.html", context)


# institution admin **********
@permission_required("org.view_mainadm", raise_exception=True)
@login_required
def list_instadm(request, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    mainadms = MainAdm.objects.filter(institution=inst_obj)
    context = {
        "inst": inst,
        "inst_obj": inst_obj,
        "mainadms": mainadms,
        "curr_tab": "list_instadm",
    }
    return render(request, "org/list_instadm.html", context)


@permission_required("org.add_mainadm", raise_exception=True)
@permission_required("org.change_mainadm", raise_exception=True)
@login_required
def create_instadm(request, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)

    if request.method == "POST":
        form = MainAdmCreateForm(request.POST)
        if form.is_valid():
            try:
                cd_copy = d_copy(form.cleaned_data, ["password", "confirm_password"])
                MainAdm(**cd_copy, institution=inst_obj).create(
                    form.cleaned_data["password"], form.cleaned_data["confirm_password"]
                )

                messages.success(request, "Institution admin created successfully.")
                return HttpResponseRedirect(
                    reverse("list_instadm", kwargs={"inst": inst})
                )
            except Exception as e:
                logger.exception("Error creating institution admin.")
                messages.error(request, f"Error creating institution admin -{e}")

        else:
            logger.debug(form.errors)
    else:
        form = MainAdmCreateForm()
    context = {
        "inst": inst,
        "inst_obj": inst_obj,
        "form": form,
        "cancel_url": reverse("list_instadm", kwargs={"inst": inst}),
    }
    return render(request, "org/create_instadm.html", context)


@permission_required("org.view_mainadm", raise_exception=True)
@login_required
def detail_instadm(request, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)

    adm = MainAdm.objects.get(pk=pk, institution=inst_obj)
    context = {
        "inst": inst,
        "inst_obj": inst_obj,
        "pk": pk,
        "adm": adm,
        "cancel_url": reverse("list_instadm", kwargs={"inst": inst}),
    }
    return render(request, "org/detail_instadm.html", context)


@permission_required("org.delete_mainadm", raise_exception=True)
@login_required
def delete_instadm(request, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)

    adm = MainAdm.objects.get(pk=pk, institution=inst_obj)
    if request.method == "POST":
        try:
            adm.delete_adm()
            messages.success(request, "Institution admin deleted successfully.")
            return HttpResponseRedirect(reverse("list_instadm", kwargs={"inst": inst}))
        except Exception as e:
            logger.exception("Error deleting institution admin")
            messages.error(request, f"Error deleting institution admin - {e}")

    context = {
        "inst": inst,
        "inst_obj": inst_obj,
        "pk": pk,
        "adm": adm,
        "cancel_url": reverse("list_instadm", kwargs={"inst": inst}),
    }
    return render(request, "org/delete_instadm.html", context)


@permission_required("org.add_mainadm", raise_exception=True)
@permission_required("org.change_mainadm", raise_exception=True)
@login_required
def update_instadm(request, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)

    adm = MainAdm.objects.get(pk=pk, institution=inst_obj)
    adm_dict = m_to_d(adm)
    logger.debug(adm_dict)
    if request.method == "POST":
        form = MainAdmUpdateForm(request.POST)
        if form.is_valid():
            # MainAdm(**form.cleaned_data).update()
            adm.update(**form.cleaned_data)

            messages.success(request, "Institution admin updated successfully.")
            return HttpResponseRedirect(reverse("list_instadm", kwargs={"inst": inst}))
        else:
            logger.debug(form.errors)
    else:
        form = MainAdmUpdateForm(initial=adm_dict)

    context = {
        "inst": inst,
        "inst_obj": inst_obj,
        "pk": pk,
        "adm": adm,
        "form": form,
        "cancel_url": reverse("list_instadm", kwargs={"inst": inst}),
    }
    return render(request, "org/create_instadm.html", context)


@permission_required("org.add_mainadm", raise_exception=True)
@permission_required("org.change_mainadm", raise_exception=True)
@login_required
def changepwd_instadm(request, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)

    adm = MainAdm.objects.get(pk=pk, institution=inst_obj)
    adm_dict = m_to_d(adm)
    logger.debug(adm_dict)
    if request.method == "POST":
        form = AdmChangePwdForm(request.POST)
        if form.is_valid():
            try:
                adm.change_pwd(**form.cleaned_data)

                messages.success(
                    request, "Institution admin password has been changed successfully."
                )
                return HttpResponseRedirect(
                    reverse("list_instadm", kwargs={"inst": inst})
                )
            except Exception as e:
                logger.exception("Error changing password.")
                messages.error(request, f"Error changing password - {e}")
        else:
            logger.debug(form.errors)
    else:
        form = AdmChangePwdForm(initial=adm_dict)

    context = {
        "inst": inst,
        "inst_obj": inst_obj,
        "pk": pk,
        "adm": adm,
        "form": form,
        "cancel_url": reverse("list_instadm", kwargs={"inst": inst}),
    }
    return render(request, "org/change_pwd.html", context)


# host admin ********************


@permission_required("hostorg.view_hostadm", raise_exception=True)
@login_required
def list_hostadm(request):
    mainadms = HostAdm.objects.all()
    context = {"mainadms": mainadms}
    return render(request, "org/list_hostadm.html", context)


class HostAdmCreateForm(forms.Form):
    full_name = forms.CharField(max_length=100, required=True)
    # grp = forms.ChoiceField(
    #     choices=[
    #         ("sales", "sales"),
    #         ("ops", "ops"),
    #         ("content_admin", "content_admin"),
    #         ("super_admin", "super_admin"),
    #     ],
    #     required=False,
    # )

    grp2 = forms.ModelChoiceField(
        label="Role",
        queryset=Group.objects.exclude(
            name__in=["sales_external", "main_admin", "dept_admin", "student"]
        ),
        required=True,
    )
    position = forms.CharField(max_length=100, required=False)
    email = forms.EmailField(
        max_length=255, required=True, help_text="Please use email as your login user."
    )
    ph = forms.CharField(max_length=15, required=False)

    emp_id = forms.CharField(max_length=50, required=False)
    # identity
    aadhaar = forms.CharField(max_length=50, required=False)
    pan_no = forms.CharField(max_length=50, required=False)
    # address
    line1 = forms.CharField(max_length=255, required=False)
    line2 = forms.CharField(max_length=255, required=False)
    city = forms.CharField(max_length=255, required=False)
    state_prov = forms.ModelChoiceField(StateProv.objects.all(), required=False)
    country = forms.CharField(max_length=100, required=False)
    pincode = forms.CharField(max_length=10, required=False)

    password = forms.CharField(max_length=32, widget=forms.PasswordInput, required=True)
    confirm_password = forms.CharField(
        max_length=32, widget=forms.PasswordInput, required=True
    )

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password != confirm_password:
            # Only do something if both fields are valid so far.
            raise forms.ValidationError(
                "Password and Confirm password are not matching."
            )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


class HostAdmUpdateForm(forms.Form):
    full_name = forms.CharField(max_length=100, required=True)
    # grp = forms.ChoiceField(
    #     choices=[
    #         ("sales", "sales"),
    #         ("ops", "ops"),
    #         ("content_admin", "content_admin"),
    #         ("super_admin", "super_admin"),
    #     ],
    #     required=False,
    # )

    grp2 = forms.ModelChoiceField(
        label="Role",
        queryset=Group.objects.exclude(
            name__in=["sales_external", "main_admin", "dept_admin", "student"]
        ),
        required=True,
    )
    position = forms.CharField(max_length=100, required=False)
    email = forms.EmailField(
        max_length=255, required=True, help_text="Please use email as your login user."
    )
    ph = forms.CharField(max_length=15, required=False)

    emp_id = forms.CharField(max_length=50, required=False)
    # identity
    aadhaar = forms.CharField(max_length=50, required=False)
    pan_no = forms.CharField(max_length=50, required=False)
    # address
    line1 = forms.CharField(max_length=255, required=False)
    line2 = forms.CharField(max_length=255, required=False)
    city = forms.CharField(max_length=255, required=False)
    state_prov = forms.ModelChoiceField(StateProv.objects.all(), required=False)
    country = forms.CharField(max_length=100, required=False)
    pincode = forms.CharField(max_length=10, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


# class MainAdmUpdateForm(forms.Form):
#     full_name = forms.CharField(max_length=100, required=True)
#     position = forms.CharField(max_length=100, required=False)
#     email = forms.EmailField(max_length=255, required=True)
#     ph = forms.CharField(max_length=15, required=False)


# class AdmChangePwdForm(forms.Form):
#     password = forms.CharField(max_length=32, widget=forms.PasswordInput, required=True)
#     confirm_password = forms.CharField(
#         max_length=32, widget=forms.PasswordInput, required=True
#     )

#     def clean(self):
#         cleaned_data = super().clean()
#         password = cleaned_data.get("password")
#         confirm_password = cleaned_data.get("confirm_password")

#         if password != confirm_password:
#             # Only do something if both fields are valid so far.
#             raise forms.ValidationError(
#                 "Password and Confirm password are not matching."
#             )


@permission_required("hostorg.add_hostadm", raise_exception=True)
@permission_required("hostorg.change_hostadm", raise_exception=True)
@login_required
def create_hostadm(request):
    if request.method == "POST":
        form = HostAdmCreateForm(request.POST)
        if form.is_valid():
            try:
                cd_copy = d_copy(form.cleaned_data, ["password", "confirm_password"])
                HostAdm(**cd_copy).create(
                    form.cleaned_data["password"], form.cleaned_data["confirm_password"]
                )

                messages.success(request, "Host admin created successfully.")
                return HttpResponseRedirect(reverse("list_hostadm"))
            except Exception as e:
                logger.exception("Error creating host admin.")
                messages.error(request, f"Error creating host admin -{e}")

        else:
            logger.debug(form.errors)
    else:
        form = HostAdmCreateForm()
    context = {
        "form": form,
        "cancel_url": reverse("list_hostadm"),
    }
    return render(request, "org/create_hostadm.html", context)


@permission_required("hostorg.view_hostadm", raise_exception=True)
@login_required
def detail_hostadm(request, pk):
    adm = HostAdm.objects.get(pk=pk)
    context = {
        "pk": pk,
        "adm": adm,
        "cancel_url": reverse("list_hostadm"),
    }
    return render(request, "org/detail_hostadm.html", context)


@permission_required("hostorg.delete_hostadm", raise_exception=True)
@login_required
def delete_hostadm(request, pk):
    adm = HostAdm.objects.get(pk=pk)
    if request.method == "POST":
        try:
            adm.delete_adm()
            messages.success(request, "Host admin deleted successfully.")
            return HttpResponseRedirect(reverse("list_hostadm"))
        except Exception as e:
            logger.exception("Error deleting host admin")
            messages.error(request, f"Error deleting host admin - {e}")

    context = {
        "pk": pk,
        "adm": adm,
        "cancel_url": reverse("list_hostadm"),
    }
    return render(request, "org/delete_hostadm.html", context)


@permission_required("hostorg.add_hostadm", raise_exception=True)
@permission_required("hostorg.change_hostadm", raise_exception=True)
@login_required
def update_hostadm(request, pk):
    adm = HostAdm.objects.get(pk=pk)
    adm_dict = m_to_d(adm)
    logger.debug(adm_dict)
    if request.method == "POST":
        form = HostAdmUpdateForm(request.POST)
        if form.is_valid():
            # MainAdm(**form.cleaned_data).update()
            adm.update(**form.cleaned_data)

            messages.success(request, "Host admin updated successfully.")
            return HttpResponseRedirect(reverse("list_hostadm"))
        else:
            logger.debug(form.errors)
    else:
        adm_dict["grp2"] = adm_dict.get("grp2_id")
        adm_dict["state_prov"] = adm_dict.get("state_prov_id")
        form = HostAdmUpdateForm(initial=adm_dict)

    context = {
        "pk": pk,
        "adm": adm,
        "form": form,
        "cancel_url": reverse("list_hostadm"),
    }
    return render(request, "org/create_hostadm.html", context)


@permission_required("hostorg.add_hostadm", raise_exception=True)
@permission_required("hostorg.change_hostadm", raise_exception=True)
@login_required
def changepwd_hostadm(request, pk):
    adm = HostAdm.objects.get(pk=pk)
    adm_dict = m_to_d(adm)
    logger.debug(adm_dict)
    if request.method == "POST":
        form = AdmChangePwdForm(request.POST)
        if form.is_valid():
            try:
                adm.change_pwd(**form.cleaned_data)

                messages.success(
                    request, "Host admin password has been changed successfully."
                )
                return HttpResponseRedirect(reverse("list_hostadm"))
            except Exception as e:
                logger.exception("Error changing password.")
                messages.error(request, f"Error changing password - {e}")
        else:
            logger.debug(form.errors)
    else:
        form = AdmChangePwdForm(initial=adm_dict)

    context = {
        "pk": pk,
        "adm": adm,
        "form": form,
        "cancel_url": reverse("list_hostadm"),
    }
    return render(request, "org/update_hostadm.html", context)


# pricing related ****


class PricingForm(forms.Form):
    price = forms.DecimalField()
    disc_perc = forms.DecimalField(label="Discount Percent")
    intra_st_taxes = forms.ModelMultipleChoiceField(
        queryset=Taxclass.objects.all(), label="Intra State Taxes"
    )
    inter_st_taxes = forms.ModelMultipleChoiceField(
        queryset=Taxclass.objects.all(), label="Inter State Taxes"
    )
    price_incl_gst = forms.DecimalField(required=False)
    id = forms.IntegerField(required=False, widget=forms.HiddenInput())
    created = forms.DateTimeField(required=False, widget=forms.HiddenInput())
    modified = forms.DateTimeField(required=False, widget=forms.HiddenInput())

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["price_incl_gst"].widget.attrs.update({"readonly": ""})

        self.fields["price"].widget.attrs.update(
            {
                "hx-trigger": "change",
                "hx-post": ".",
                "hx-select": "#id_content",
                "hx-target": "#id_content",
            }
        )
        self.fields["disc_perc"].widget.attrs.update(
            {
                "hx-trigger": "change",
                "hx-post": ".",
                "hx-select": "#id_content",
                "hx-target": "#id_content",
            }
        )
        self.fields["intra_st_taxes"].widget.attrs.update(
            {
                "hx-trigger": "change",
                "hx-post": ".",
                "hx-select": "#id_content",
                "hx-target": "#id_content",
            }
        )

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )

    def clean(self):
        cleaned_data = super().clean()

        #
        price = cleaned_data.get("price", decimal.Decimal(0))
        disc_perc = cleaned_data.get("disc_perc", decimal.Decimal(0))
        intra_st_taxes = cleaned_data.get("intra_st_taxes", [])
        print(intra_st_taxes)

        p = price - (price * disc_perc / decimal.Decimal(100))
        gst = decimal.Decimal(0)
        for tax in intra_st_taxes:
            gst += p * tax.perc / decimal.Decimal(100)
        p_incl_gst = round(p + gst)

        print(p_incl_gst)

        #
        cleaned_data["price_incl_gst"] = p_incl_gst

        return cleaned_data


def m_to_d(m, excl_addn=[]):
    # print("__dict__", m.__dict__)
    excl = ["_state"] + excl_addn
    return {k: v for k, v in m.__dict__.items() if k not in excl}


def d_copy(d, excl_flds=[]):
    d_copy = d.copy()
    if excl_flds:
        for fld in excl_flds:
            del d_copy[fld]

    return d_copy


@permission_required("org.add_pricing", raise_exception=True)
@permission_required("org.change_pricing", raise_exception=True)
@login_required
def update_pricing(request):
    pricing = None
    pricing_qs = Pricing.objects.filter(institution=None)
    if pricing_qs:
        pricing = pricing_qs.first()

    init_data = {}

    if request.method == "POST":
        form = PricingForm(request.POST)
        if request.META.get("HTTP_HX_REQUEST"):
            form.is_valid()
            form = PricingForm(form.cleaned_data)
        else:
            # print(form.errors)
            # print(formset.errors)
            if form.is_valid():
                with transaction.atomic():
                    cd_copy = d_copy(
                        form.cleaned_data, ["intra_st_taxes", "inter_st_taxes"]
                    )

                    cd_copy.pop("price_incl_gst")

                    instance = Pricing(**cd_copy).setup(
                        form.cleaned_data.get("intra_st_taxes", []),
                        form.cleaned_data.get("inter_st_taxes", []),
                    )
                    # instance.save()
                    # instance.intra_st_taxes.set(form.cleaned_data.get("intra_st_taxes", []))
                    # instance.inter_st_taxes.set(form.cleaned_data.get("inter_st_taxes", []))

                    messages.success(request, "Pricing has been setup successfully.")

                return HttpResponseRedirect(reverse("home"))
    else:
        init_data = {}
        if pricing:
            init_data = m_to_d(pricing)
            init_data["intra_st_taxes"] = pricing.intra_st_taxes.all()
            init_data["inter_st_taxes"] = pricing.inter_st_taxes.all()
            init_data["price_incl_gst"] = pricing.get_price_incl_gst()

        form = PricingForm(initial=init_data)

    context = {
        "pricing_p": pricing,
        # "pricing_p": init_data,
        "form": form,
    }
    return render(request, "org/update_pricing.html", context)


@permission_required("org.add_pricing", raise_exception=True)
@permission_required("org.change_pricing", raise_exception=True)
@login_required
def update_inst_pricing(request, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    pricing_qs = (
        Pricing.objects.prefetch_related("intra_st_taxes")
        .prefetch_related("inter_st_taxes")
        .filter(Q(institution=inst_obj) | Q(institution=None))
    )
    pricing = None
    pricing_p = None
    pricing_i = None
    if pricing_qs:
        # inst level pricing
        tmp_qs = list(filter(lambda x: x.institution is not None, pricing_qs))
        if tmp_qs:
            # pricing = tmp_qs[0]
            pricing_i = tmp_qs[0]

        # platform level pricing
        tmp_qs = list(filter(lambda x: x.institution is None, pricing_qs))
        if tmp_qs:
            # pricing = tmp_qs[0]
            pricing_p = tmp_qs[0]

        # if overriden at inst level
        if pricing_i:
            pricing = pricing_i
        elif pricing_p:
            # else use platform level
            pricing = pricing_p

        # if not tmp_qs:
        #     tmp_qs = list(filter(lambda x: x.institution is None, pricing_qs))
        #     if tmp_qs:
        #         pricing = tmp_qs[0]
        #         pricing_p = tmp_qs[0]
        # else:
        #     pricing = tmp_qs[0]
        #     pricing_i = tmp_qs[0]

    if request.method == "POST":
        form = PricingForm(request.POST)

        if request.META.get("HTTP_HX_REQUEST"):
            form.is_valid()
            form = PricingForm(form.cleaned_data)
        else:
            # print(form.errors)
            # print(formset.errors)
            if form.is_valid():
                with transaction.atomic():
                    cd_copy = d_copy(
                        form.cleaned_data, ["intra_st_taxes", "inter_st_taxes"]
                    )
                    cd_copy.pop("price_incl_gst")
                    instance = Pricing(**cd_copy, institution=inst_obj).setup(
                        form.cleaned_data.get("intra_st_taxes", []),
                        form.cleaned_data.get("inter_st_taxes", []),
                    )

                    # instance = Pricing(**cd_copy)
                    # instance.institution = inst_obj
                    # instance.save()
                    # instance.intra_st_taxes.set(form.cleaned_data.get("intra_st_taxes", []))
                    # instance.inter_st_taxes.set(form.cleaned_data.get("inter_st_taxes", []))

                    messages.success(request, "Pricing has been setup successfully.")

                return HttpResponseRedirect(
                    reverse("detail_institution", kwargs={"pk": inst_obj.id})
                )
            else:
                logger.debug(form.errors)
    else:
        init_data = {}
        if pricing:
            excl_flds = []
            if not pricing.institution:
                excl_flds = ["id"]
            init_data = m_to_d(pricing, excl_flds)
            init_data["intra_st_taxes"] = pricing.intra_st_taxes.all()
            init_data["inter_st_taxes"] = pricing.inter_st_taxes.all()
            init_data["price_incl_gst"] = pricing.get_price_incl_gst()
        form = PricingForm(initial=init_data)

    context = {
        "pricing": pricing,
        "pricing_i": pricing_i,
        "pricing_p": pricing_p,
        "inst_obj": inst_obj,
        "form": form,
        "curr_tab": "update_inst_pricing",
    }

    return render(request, "org/update_pricing.html", context)


@permission_required("org.add_pricing", raise_exception=True)
@permission_required("org.change_pricing", raise_exception=True)
@login_required
def update_dept_pricing(request, inst, dept):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied
    if limit_dept and not (int(dept) in dept_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)
    dept_obj = Dept.objects.get(pk=dept, institution=inst)

    pricing_qs = Pricing.objects.filter(
        Q(institution=inst_obj, dept=None)
        | Q(institution=None)
        | Q(institution=inst_obj, dept=dept_obj)
    )

    pricing = None
    pricing_p = None
    pricing_i = None
    pricing_d = None

    if pricing_qs:
        tmp_qs = list(
            filter(
                lambda x: x.institution is not None and x.dept is not None, pricing_qs
            )
        )
        if tmp_qs:
            pricing_d = tmp_qs[0]

        # if not tmp_qs:
        tmp_qs = list(
            filter(lambda x: x.institution is not None and x.dept is None, pricing_qs)
        )
        if tmp_qs:
            pricing_i = tmp_qs[0]

        # if not tmp_qs:
        tmp_qs = list(
            filter(lambda x: x.institution is None and x.dept is None, pricing_qs)
        )

        if tmp_qs:
            pricing_p = tmp_qs[0]

        if pricing_d:
            pricing = pricing_d
        elif pricing_i:
            pricing = pricing_i
        elif pricing_p:
            pricing = pricing_p

    if request.method == "POST":
        form = PricingForm(request.POST)

        if request.META.get("HTTP_HX_REQUEST"):
            form.is_valid()
            form = PricingForm(form.cleaned_data)
        else:
            # print(form.errors)
            # print(formset.errors)
            if form.is_valid():
                with transaction.atomic():
                    cd_copy = d_copy(
                        form.cleaned_data, ["intra_st_taxes", "inter_st_taxes"]
                    )
                    cd_copy.pop("price_incl_gst")
                    instance = Pricing(
                        **cd_copy, institution=inst_obj, dept=dept_obj
                    ).setup(
                        form.cleaned_data.get("intra_st_taxes", []),
                        form.cleaned_data.get("inter_st_taxes", []),
                    )

                    # instance = Pricing(**cd_copy)
                    # instance.institution = inst_obj
                    # instance.dept = dept_obj
                    # instance.save()
                    # instance.intra_st_taxes.set(form.cleaned_data.get("intra_st_taxes", []))
                    # instance.inter_st_taxes.set(form.cleaned_data.get("inter_st_taxes", []))

                messages.success(request, "Pricing has been setup successfully.")

                return HttpResponseRedirect(
                    reverse("detail_institution", kwargs={"pk": inst_obj.id})
                )
    else:
        init_data = {}
        if pricing:
            excl_flds = []
            if pricing.institution is None or (
                pricing.institution is not None and pricing.dept is None
            ):
                excl_flds = ["id"]
            init_data = m_to_d(pricing, excl_flds)
            init_data["intra_st_taxes"] = pricing.intra_st_taxes.all()
            init_data["inter_st_taxes"] = pricing.inter_st_taxes.all()
            init_data["price_incl_gst"] = pricing.get_price_incl_gst()

        form = PricingForm(initial=init_data)

    context = {
        "pricing": pricing,
        "pricing_d": pricing_d,
        "pricing_i": pricing_i,
        "pricing_p": pricing_p,
        "inst_obj": inst_obj,
        "dept_obj": dept_obj,
        "form": form,
    }
    return render(request, "org/update_pricing.html", context)

def send_sms_with_callback_token(user, mobile_token, **kwargs):
    today = datetime.now().date()
 
    try:
        stu = Student.objects.get(
            user=user
        )  # , start_dt__lte=today, end_dt__gte=today)
    except Student.DoesNotExist:
        # raise e
        logger.error("No Student associated with this user - %s.", user.mobile)
        # logger.error("no valid course is present for the user - %s", user.mobile)
        # return False
        raise Exception("no_student_assoc")
 
    mobile_no = user.mobile
 
    assert mobile_no
    
    app_hash = settings.APP_HASH
    if mobile_no.startswith("+91") :
        if mobile_no.startswith("+91") and len(mobile_no) == 13:
            mobile_no = user.mobile[3:]
        elif mobile_no.startswith("91") and len(mobile_no) == 12:
            mobile_no = user.mobile[2:]
        api_url = settings.SMS_API_URL
        params = {
            "username": settings.SMS_API_USERNAME,
            "apikey": settings.SMS_API_KEY,
            "sender": settings.SMS_API_SENDER,
            "TemplateID": settings.SMS_API_TMPLID,
            "apirequest": "Text",
            "mobile": mobile_no,  # user.mobile.replace("+", ""),
            # "message": f"Use this code to log in: {mobile_token}",  # Your OTP is {#var#} for Login to account. Thanks WEB TEXT
            "message": f"Your OTP for logging in to FluenC App is {mobile_token}. Valid for the next 10 min. Do not share with anyone. {app_hash}",  # Your OTP is {#var#} for Login to account. Thanks WEB TEXT
            "route": "TRANS",
            "format": "JSON",
        }
    
        enc_params = urllib.parse.urlencode(params)
    
        logger.debug(enc_params)
    
        try:
            r = requests.get(f"{api_url}?{enc_params}")
    
            logger.debug("json response --%s", r.json())
    
            json_resp = r.json()
    
            # {"status":"success","message-id":["7263-635-b7d8-b1c1"],"message":"SMS Sent Successfully"}
            if json_resp.get("status") == "success":
                return True
            elif r.text:
                logger.error("json response --%s", r.json())
                return False
    
        except Exception as e:
            # raise e
            logger.exception("error while sending sms.")
            return False
    else :
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)

        # SMS Message
        message_body = (
            f"Your OTP for logging in to FluenC App is {mobile_token}. Valid for the next 10 min. Do not share with anyone."
        )
        try:
            # Send SMS via Twilio
            message = client.messages.create(
                body=message_body,
                from_=settings.TWILIO_PHONE_NUMBER,
                to= mobile_no 
                # "+18777804236"
                # mobile_no
            )

            logger.debug("Twilio SMS sent with SID: %s", message.sid)
            return True
        except Exception as e:
            logger.exception("Error while sending SMS via Twilio.")
            return False 
    # 
    # # ...................................................................
    
    # Assume the SMS was sent successfully without actually sending it
    return False

# course duration ***********
class DeptCourseDurationForm(forms.Form):
    department = forms.ChoiceField(
        choices=[('', 'Select Department')],
        required=True,
        label="Department",
    )
    duration_in_days = forms.IntegerField(required=True)

    def clean_duration_in_days(self):
        dept_dur = self.cleaned_data.get("duration_in_days")
        if dept_dur <= 0:
            raise forms.ValidationError("Department Duration should be > 0.")
        return dept_dur

    def __init__(self, *args,institution=None ,**kwargs):
        super().__init__(*args, **kwargs)

        if institution:
            self.fields['department'].choices += [
                (dept.id, dept.title) for dept in Dept.objects.filter(institution_id=institution)
            ]
        self.fields['department'].widget.attrs.update({"id": "id_department"})
        self.fields['duration_in_days'].widget.attrs.update({"id": "id_duration"})

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


class CourseDurationForm(forms.Form):
    duration_in_days = forms.IntegerField(required=True)

    def clean_duration_in_days(self):
        dur = self.cleaned_data["duration_in_days"]
        if dur <= 0:
            raise forms.ValidationError("Duration should be > 0.")

        return dur

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("org.add_courseduration", raise_exception=True)
@permission_required("org.change_courseduration", raise_exception=True)
@login_required
def update_coursedur(request):
    course_dur = None
    course_dur_p = None
    try:
        course_dur = CourseDuration.objects.get(institution=None)
        course_dur_p = course_dur
    except CourseDuration.DoesNotExist:
        pass

    if request.method == "POST":
        form = CourseDurationForm(request.POST)
        if form.is_valid():
            try:
                if course_dur:
                    for key, value in form.cleaned_data.items():
                        setattr(course_dur, key, value)
                    course_dur.save()
                else:
                    CourseDuration.objects.create(**form.cleaned_data)

                messages.success(request, "Course Duration created successfully.")
                return HttpResponseRedirect(reverse("home"))
            except Exception as e:
                logger.exception("Error creating course duration.")
                messages.error(request, f"Error creating course duration -{e}")

        else:
            logger.debug(form.errors)
    else:
        initial = {}
        if course_dur:
            initial = {"duration_in_days": course_dur.duration_in_days}
        form = CourseDurationForm(initial=initial)
    context = {
        "course_dur": course_dur,
        "course_dur_p": course_dur_p,
        "form": form,
        "cancel_url": reverse("home"),
    }
    return render(request, "org/create_coursedur.html", context)


@permission_required("org.add_courseduration", raise_exception=True)
@permission_required("org.change_courseduration", raise_exception=True)
@login_required
def update_inst_coursedur(request, inst):
    course_dur_inst = None
    course_dur_platform = None
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)

    course_dur_platform = None
    course_dur_inst = None
    duration = 0

    qs = CourseDuration.objects.filter(Q(institution=inst_obj) | Q(institution=None))
    students = Student.objects.filter(institution=inst)
    departments = Dept.objects.filter(institution=inst_obj) 
    if qs:
        tmp_qs = list(filter(lambda x: x.institution is not None, qs))
        if tmp_qs:
            course_dur_inst = tmp_qs[0]

        tmp_qs = list(filter(lambda x: x.institution is None, qs))
        if tmp_qs:
            course_dur_platform = tmp_qs[0]

        if course_dur_inst:
            duration = course_dur_inst.duration_in_days
        elif course_dur_platform:
            duration = course_dur_platform.duration_in_days

    if request.method == "POST":
        form = CourseDurationForm(request.POST)
        if form.is_valid():
            try:
                if course_dur_inst:
                    course_dur_inst.update(**form.cleaned_data)
                else:
                    course_dur_inst = CourseDuration.objects.create(
                        **form.cleaned_data, institution=inst_obj
                    )
 
                # Update the course duration for all currently enrolled students
                new_duration = form.cleaned_data['duration_in_days']
                for student in students:
                    if student.start_dt:
                        student.end_dt = student.start_dt + timezone.timedelta(days=new_duration)
                        student.duration_in_days = new_duration
                        student.save()
                #Set if institution course then department durations should be 0 
                for dept in departments:
                    dept.duration_in_days = 0
                    dept.save()
 
                messages.success(request, "Course Duration updated successfully.")
                return HttpResponseRedirect(
                    reverse("detail_institution", kwargs={"pk": inst_obj.id})
                )
            except Exception as e:
                logger.exception("Error updating course duration.")
                messages.error(request, f"Error updating course duration - {e}")
 
        else:
            logger.debug(form.errors)
    else:
        initial = {"duration_in_days": duration}
        form = CourseDurationForm(initial=initial)

    context = {
        "form": form,
        "course_dur_p": course_dur_platform,
        "course_dur_i": course_dur_inst,
        "inst_obj": inst_obj,
        "cancel_url": reverse("detail_institution", kwargs={"pk": inst_obj.id}),
        "curr_tab": "update_inst_coursedur",
    }
    return render(request, "org/create_coursedur.html", context)

def get_department_duration(request):
    dept_id = request.GET.get("dept_id")
    
    if dept_id:
        department = get_object_or_404(Dept, id=dept_id)
        
        institution = department.institution
        institution_duration = 0  

        course_dur_inst = None
        course_dur_platform = None
        course_dur = 0

        qs = CourseDuration.objects.filter(Q(institution=institution) | Q(institution=None))
        if qs.exists():
            tmp_qs = list(filter(lambda x: x.institution is not None, qs))
            if tmp_qs:
                course_dur_inst = tmp_qs[0]

            tmp_qs = list(filter(lambda x: x.institution is None, qs))
            if tmp_qs:
                course_dur_platform = tmp_qs[0]

            if course_dur_inst:
                course_dur = course_dur_inst.duration_in_days
            elif course_dur_platform:
                course_dur = course_dur_platform.duration_in_days
        if course_dur:
            institution_duration = course_dur if course_dur else 0
        return JsonResponse({
            "duration_in_days": department.duration_in_days,
            "institution_duration": institution_duration
        })
    
    return JsonResponse({"error": "Invalid department ID"}, status=400)

@permission_required("org.change_dept_courseduration", raise_exception=True)
@login_required
def update_dept_coursedur(request, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)

    duration = 0

    students = Student.objects.filter(institution=inst)
    qs = CourseDuration.objects.filter(Q(institution=inst_obj) | Q(institution=None))
    course_dur_inst = None
    course_dur_platform = None
    course_dur = 0
    if qs.exists():
        tmp_qs = list(filter(lambda x: x.institution is not None, qs))
        if tmp_qs:
            course_dur_inst = tmp_qs[0]

        tmp_qs = list(filter(lambda x: x.institution is None, qs))
        if tmp_qs:
            course_dur_platform = tmp_qs[0]

        if course_dur_inst:
            course_dur = course_dur_inst.duration_in_days
        elif course_dur_platform:
            course_dur = course_dur_platform.duration_in_days

    # Fetch departments and their course durations
    departments = Dept.objects.filter(institution=inst_obj).values("id", "title","duration_in_days")

    department_durations = [
        {
            "id": dept["id"],
            "title": dept["title"],
            "duration": dept["duration_in_days"] if dept["duration_in_days"]!=0 else course_dur
        }
        for dept in departments
    ]

    if request.method == "POST":
        form = DeptCourseDurationForm(request.POST,institution=inst_obj)
        if form.is_valid():
            department_id = form.cleaned_data.get('department')
            dept_duration = form.cleaned_data['duration_in_days']
            try:
                # Update the course duration for all currently enrolled students
                if department_id:
                    students = students.filter(dept_id=department_id)
                    new_duration = dept_duration

                    dept_obj = Dept.objects.get(id=department_id, institution=inst_obj)
                    dept_obj.duration_in_days = dept_duration
                    dept_obj.save()
                
                for student in students:
                    if student.start_dt:
                        student.end_dt = student.start_dt + timezone.timedelta(days=new_duration)
                        student.duration_in_days = new_duration
                        student.save()
 
                messages.success(request, "Course Duration department level updated successfully.")
                return HttpResponseRedirect(
                    reverse("detail_institution", kwargs={"pk": inst_obj.id})
                )
            except Exception as e:
                logger.exception("Error updating Department course duration.")
                messages.error(request, f"Error updating Department course duration - {e}")
 
        else:
            logger.debug(form.errors)
    else:
        initial = {"duration_in_days": duration}
        form = DeptCourseDurationForm(initial=initial,institution=inst_obj)

    context = {
        "form": form,
        "inst_obj": inst_obj,
        "department_durations": department_durations,
        "institution_duration": course_dur,
        "cancel_url": reverse("detail_institution", kwargs={"pk": inst_obj.id}),
        "curr_tab": "update_dept_coursedur",
    }
    return render(request, "org/update_dept_courseduration.html", context)



class PassPercentForm(forms.Form):
    final_percentage = forms.IntegerField()
    module_percentage = forms.IntegerField()
    def clean(self):
        cleaned_data = super().clean()
        per_cent = cleaned_data.get("final_percentage")
        mod_per_cent = cleaned_data.get("module_percentage")

        # Validate the percentage field
        if per_cent is not None and not (0 < per_cent <= 100):
            self.add_error('final_percentage', "Final Percentage should be > 0 and <= 100.")

        # Validate the module_percentage field
        if mod_per_cent is not None and not (0 < mod_per_cent <= 100):
            self.add_error('module_percentage', "Module Pass Percentage should be > 0 and <= 100.")

        return cleaned_data

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("org.add_passpercent", raise_exception=True)
@permission_required("org.change_passpercent", raise_exception=True)
@login_required
def update_passpercent(request):
    pass_percent = None
    pass_percent_p = None
    try:
        pass_percent = PassPercent.objects.get(institution=None)
        pass_percent_p = pass_percent
    except PassPercent.DoesNotExist:
        pass

    if request.method == "POST":
        form = PassPercentForm(request.POST)
        if form.is_valid():
            try:
                if pass_percent:
                    pass_percent.update(
                        percent=form.cleaned_data["final_percentage"],
                        module_pass_percent=form.cleaned_data["module_percentage"] 
                        # **{"percent": form.cleaned_data["percentage"]}
                    )
                else:
                    PassPercent(
                        percent=form.cleaned_data["final_percentage"],
                        module_pass_percent=form.cleaned_data["module_percentage"]
                        # **{"percent": form.cleaned_data["percentage"]}
                    ).create()

                messages.success(request, "Pass Percentage created successfully.")
                return HttpResponseRedirect(reverse("home"))
            except Exception as e:
                logger.exception("Error creating pass percentage.")
                messages.error(request, f"Error creating pass percentage -{e}")

        else:
            logger.debug(form.errors)
    else:
        initial = {"final_percentage": 0, "module_percentage": 0}
        if pass_percent:
            initial = {"final_percentage": pass_percent.percent, "module_percentage": pass_percent.module_pass_percent}
        form = PassPercentForm(initial=initial)

    logger.debug(form)

    context = {
        "pass_percent": pass_percent,
        "pass_percent_p": pass_percent_p,
        "form": form,
        "cancel_url": reverse("home"),
    }
    return render(request, "org/create_passpercent.html", context)


@permission_required("org.add_passpercent", raise_exception=True)
@permission_required("org.change_passpercent", raise_exception=True)
@login_required
def update_inst_passpercent(request, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = Institution.objects.get(pk=inst)

    pass_percent_platform = None
    pass_percent_inst = None
    percent = 0
    module_pass_percent = 40
    qs = PassPercent.objects.filter(Q(institution=inst_obj) | Q(institution=None))
    if qs:
        tmp_qs = list(filter(lambda x: x.institution is not None, qs))
        if tmp_qs:
            pass_percent_inst = tmp_qs[0]

        tmp_qs = list(filter(lambda x: x.institution is None, qs))
        if tmp_qs:
            pass_percent_platform = tmp_qs[0]

        if pass_percent_inst:
            percent = pass_percent_inst.percent
            module_pass_percent = pass_percent_inst.module_pass_percent
        elif pass_percent_platform:
            percent = pass_percent_platform.percent
            module_pass_percent = pass_percent_platform.module_pass_percent
    if request.method == "POST":
        form = PassPercentForm(request.POST)
        if form.is_valid():
            try:
                if pass_percent_inst:
                    pass_percent_inst.update(
                        # **{"percent": form.cleaned_data["percentage"]}
                        percent=form.cleaned_data["final_percentage"],
                        module_pass_percent=form.cleaned_data.get("module_percentage")  # Use default if not provided
                    )
                else:
                    PassPercent(
                        # **{"percent": form.cleaned_data["percentage"]},
                        # institution=inst_obj,
                        percent=form.cleaned_data["final_percentage"],
                        module_pass_percent=form.cleaned_data.get("module_percentage"),
                        institution=inst_obj,
                    ).create()

                messages.success(request, "pass percentage created successfully.")
                return HttpResponseRedirect(
                    reverse("detail_institution", kwargs={"pk": inst_obj.id})
                )
            except Exception as e:
                logger.exception("Error creating pass percentage.")
                messages.error(request, f"Error creating pass percentage -{e}")

        else:
            logger.debug(form.errors)
    else:
        initial = {"final_percentage": percent, "module_percentage": module_pass_percent}
        form = PassPercentForm(initial=initial)

    context = {
        "form": form,
        "pass_percent_p": pass_percent_platform,
        "pass_percent_i": pass_percent_inst,
        "inst_obj": inst_obj,
        "cancel_url": reverse("detail_institution", kwargs={"pk": inst_obj.id}),
        "curr_tab": "update_inst_passpercent",
    }
    return render(request, "org/create_passpercent.html", context)

from django.db.models.functions import ExtractYear, ExtractMonth
import calendar
from django.db.models import Count, Q, Exists, OuterRef
from django.utils.timezone import now
@permission_required("org.view_dashboard", raise_exception=True)
@login_required
def home_page(request):
    # *******

    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    # -----------------------
    # Institution Filter 
    # -----------------------
    selected_inst_id = request.GET.get("institution", None)

    if selected_inst_id == "":  # All institutions selected
        request.session.pop("dashboard_selected_inst_id", None)
        selected_inst_id = None
    elif selected_inst_id is not None:
        try:
            request.session["dashboard_selected_inst_id"] = int(selected_inst_id)
        except ValueError:
            request.session.pop("dashboard_selected_inst_id", None)
            selected_inst_id = None
    else:
        selected_inst_id = request.session.get("dashboard_selected_inst_id")

    # Institution queryset for dropdown
    inst_qs = Institution.objects.all()
    if limit_inst:
        inst_qs = inst_qs.filter(id__in=inst_ids)

    # Narrow scope if institution selected
    if selected_inst_id:
        inst_ids = [int(selected_inst_id)]
        dept_ids = list(
            Dept.objects.filter(institution_id=selected_inst_id).values_list("id", flat=True)
        )
        limit_inst = True
        limit_dept = True

    # if all institutions then remain domain and department unfiltered
    if selected_inst_id is None:
        selected_domain_id = None
        selected_dept_id = None
        request.session.pop("dashboard_selected_domain_id", None)
        request.session.pop("dashboard_selected_dept_id", None)



    # -----------------------
    # Domain Filter
    # -----------------------
    selected_domain_id = request.GET.get("domain", None)
    if selected_domain_id == "":
        request.session.pop("dashboard_selected_domain_id", None)
        selected_domain_id = None
    elif selected_domain_id is not None:
        try:
            request.session["dashboard_selected_domain_id"] = int(selected_domain_id)
        except ValueError:
            request.session.pop("dashboard_selected_domain_id", None)
            selected_domain_id = None
    else:
        selected_domain_id = request.session.get("dashboard_selected_domain_id")

    # Domain queryset for dropdown
    dom_qs_drop_down = Industry.objects.all()

    if selected_inst_id:
        dom_qs_drop_down = dom_qs_drop_down.filter(dept__institution_id=selected_inst_id)

    # Apply department limit if necessary
    if limit_dept:
        dom_qs_drop_down = dom_qs_drop_down.filter(dept__id__in=dept_ids)
        
    
    if selected_domain_id:
        # Narrow scope if domain selected
        dom_ids = [int(selected_domain_id)]
        dept_ids = list(Dept.objects.filter(domain_id=selected_domain_id).values_list("id", flat=True))
        limit_dept = True
    dom_qs_drop_down = dom_qs_drop_down.distinct()

    dom_count = dom_qs_drop_down.count()

    # -----------------------
    # Department Filter
    # -----------------------
    selected_dept_id = request.GET.get("department", None)

    if selected_dept_id == "":  # All departments selected
        request.session.pop("dashboard_selected_dept_id", None)
        selected_dept_id = None
    elif selected_dept_id is not None:
        try:
            request.session["dashboard_selected_dept_id"] = int(selected_dept_id)
        except ValueError:
            request.session.pop("dashboard_selected_dept_id", None)
            selected_dept_id = None
    else:
        selected_dept_id = request.session.get("dashboard_selected_dept_id")

    dept_qs = Dept.objects.all()

    # Case 1: If institution selected → filter departments under it
    if selected_inst_id:
        dept_qs = dept_qs.filter(institution_id=selected_inst_id)

    # Case 2: If institution + domain selected → filter under both
    if selected_inst_id and selected_domain_id:
        dept_qs = dept_qs.filter(
            institution_id=selected_inst_id,
            domain_id=selected_domain_id
        )

    # Case 3: If department selected → narrow scope
    if selected_dept_id:
        dept_ids = [int(selected_dept_id)]
        dept_qs = dept_qs.filter(id__in=dept_ids)
        limit_dept = True
    else:
        dept_ids = list(dept_qs.values_list("id", flat=True))

    dept_count = dept_qs.count()

    # -----------------------
    # Year Filter
    # -----------------------
    selected_year = request.GET.get("year", str(now().year))

    #-----------------------
    # Revenue 
    #-----------------------
    revenue = 0
    user_role_set = set(request.user.groups.values_list("name", flat=True))
    revenue_role_set = set(["super_admin", "finance", "sales", "sales_external"])
    show_revenue = user_role_set & revenue_role_set
    revenue_by_year = {}
    chart_data_list = json.dumps([])

    if show_revenue or request.user.is_superuser:
        # Invoice Approval amount added to revenue
        inv_qs = InvoiceApproval.objects.filter(status="onboarded")
        if limit_inst:
            inv_qs = inv_qs.filter(institution_id__in=inst_ids)
        if limit_dept:
            inv_qs = inv_qs.filter(dept_id__in=dept_ids)
        if selected_domain_id:
            inv_qs = inv_qs.filter(dept__domain_id=selected_domain_id)
        inv = inv_qs.aggregate(Sum("amount"))
        try:
            revenue += inv.get("amount__sum", 0)
        except:
            pass

        invoice_data = (
            inv_qs
            .annotate(year=ExtractYear("modified"), month=ExtractMonth("modified"))
            .values("year", "month")
            .annotate(total_price=Sum("amount"))
            .order_by("year", "month")
        )

        # Build dictionary by year
        for item in invoice_data:
            year = item["year"]
            month_num = item["month"]
            month_name = calendar.month_abbr[month_num]  # Jan, Feb, ...

            if year not in revenue_by_year:
                # Initialize months with 0 so graph doesn’t skip
                revenue_by_year[year] = [
                    {"month": calendar.month_abbr[m], "price": 0} for m in range(1, 13)
                ]

            # Replace value for this month
            for entry in revenue_by_year[year]:
                if entry["month"] == month_name:
                    entry["price"] = float(item["total_price"])
        
        # Order amount added to revenue (converted from paise to rupees)

        # ord_qs = Order.objects.filter(
        #     student__institution__status="onboarded", student__paid_ind="pp"
        # )
        # if limit_inst:
        #     ord_qs = ord_qs.filter(student__institution_id__in=inst_ids)
        # ord_sum = sum(
        #     [
        #         o.pg_order_resp.get("amount", 0) / decimal.Decimal("100")
        #         for o in ord_qs
        #         if o.pg_order_resp and o.pg_order_resp.get("status", "") == "created"
        #     ]
        # )
        
        # Razorpay amount added to revenue
        razorpay_orders = Order.objects.filter(razorpay_payment_id__isnull=False)
        if limit_inst:
            razorpay_orders = razorpay_orders.filter(student__institution_id__in=inst_ids)
        if limit_dept:
            razorpay_orders = razorpay_orders.filter(student__dept_id__in=dept_ids)
        if selected_domain_id:
            razorpay_orders = razorpay_orders.filter(student__dept__domain_id=selected_domain_id)

        ord_sum = razorpay_orders.aggregate(total_sum=Sum("final_price"))["total_sum"] or 0
        revenue += ord_sum

        # Group by year and month
        revenue_data = (
            razorpay_orders
            .annotate(year=ExtractYear("modified"), month=ExtractMonth("modified"))
            .values("year", "month")
            .annotate(total_price=Sum("final_price"))
            .order_by("year", "month")
        )

        # Build dictionary by year
        for item in revenue_data:
            year = item["year"]
            month_num = item["month"]
            month_name = calendar.month_abbr[month_num]  # Jan, Feb, ...

            if year not in revenue_by_year:
                # Initialize months with 0 so graph doesn’t skip
                revenue_by_year[year] = [
                    {"month": calendar.month_abbr[m], "price": 0} for m in range(1, 13)
                ]

            # Replace value for this month
            for entry in revenue_by_year[year]:
                if entry["month"] == month_name:
                    entry["price"] += float(item["total_price"])
                    break

        
        # Add cash payment amount for revenue
        cash_payments_qs = CashPayments.objects.all()
        if limit_inst:
            cash_payments_qs = cash_payments_qs.filter(student__institution_id__in=inst_ids)
        if limit_dept:
            cash_payments_qs = cash_payments_qs.filter(student__dept_id__in=dept_ids)
        if selected_domain_id:
            cash_payments_qs = cash_payments_qs.filter(student__dept__domain_id=selected_domain_id)
        cash_payments_sum = cash_payments_qs.aggregate(Sum("amount"))
        
        try:
            revenue += cash_payments_sum.get("amount__sum", 0) or 0
        except:
            pass
        
        cash_data = (
            cash_payments_qs
            .annotate(year=ExtractYear("created_at"), month=ExtractMonth("created_at"))
            .values("year", "month")
            .annotate(total_price=Sum("amount"))
            .order_by("year", "month")
        )

        for item in cash_data:
            year = item["year"]
            month_num = item["month"]
            month_name = calendar.month_abbr[month_num]  # Jan, Feb, ...

            if year not in revenue_by_year:
                # Initialize months with 0 so graph doesn’t skip
                revenue_by_year[year] = [
                    {"month": calendar.month_abbr[m], "price": 0} for m in range(1, 13)
                ]

            # Replace value for this month
            for entry in revenue_by_year[year]:
                if entry["month"] == month_name:
                    entry["price"] += float(item["total_price"])
                    break

        # Selected year and relevant chart data
        selected_year = int(request.GET.get("year", datetime.now().year))
        chart_data = revenue_by_year.get(selected_year, [])
        chart_data_list = json.dumps([{"label": d["month"], "y": d["price"]} for d in chart_data])
    
    total_revenue = []
    for year, records in revenue_by_year.items():
        year_total = sum(item['price'] for item in records)
        total_revenue.append({'label': str(year), 'y': year_total})
    
    # inst *******
    inst_qs = Institution.objects.all()
    if limit_inst:
        inst_qs = inst_qs.filter(id__in=inst_ids)
    inst_count = inst_qs.count()

    chart_stu_qs = Student.objects.all()
    if limit_inst:
        chart_stu_qs = chart_stu_qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        chart_stu_qs = chart_stu_qs.filter(dept_id__in=dept_ids)

    # domains
    dom_qs = Industry.objects.all()
    if limit_inst:
        dom_qs = dom_qs.filter(dept__institution_id__in=inst_ids)
    if limit_dept:
        dom_qs = dom_qs.filter(dept__id__in=dept_ids)
    dom_set = set([d.title for d in dom_qs])
    dom_count = len(dom_set)
    doms = dom_qs.annotate(Count("dept__stu_dept"))
    total_stu_in_domains = {dom.title:dom.dept__stu_dept__count for dom in doms}

    # ---------------------------------------------------------------------
    # Student start date and course completed details for Student Progress
    # ---------------------------------------------------------------------

    # Step 1: Subquery to check if a student has any "fas" module
    completed_qs = StuModTopicProg.objects.filter(
        student=OuterRef("pk"),
        mod_uniq_id__endswith="fas"
    )

    started_qs = chart_stu_qs.annotate(
        has_started=Exists(
            StuModProg.objects.filter(student=OuterRef("pk"), mod_uniq_id__endswith="m1")
        )
    )

    # Step 2: Get domains with total & completed students
    doms = dom_qs.annotate(
        total_students=Count("dept__stu_dept", distinct=True),
        completed_students=Count(
            "dept__stu_dept",
            filter=Q(dept__stu_dept__in=chart_stu_qs.annotate(
                has_completed=Exists(completed_qs)
            ).filter(has_completed=True)),
            distinct=True
        ),
        started_students=Count(
            "dept__stu_dept",
            filter=Q(dept__stu_dept__in=started_qs.filter(has_started=True)),
            distinct=True
        )
    )

    # Step 3: Calculate %
    domain_chart_data = []
    domain_start_count = []
    for dom in doms:
        if dom.total_students > 0:
            percentage = (dom.completed_students / dom.total_students) * 100
            started_percentage = (dom.started_students / dom.total_students) * 100
        else:
            percentage = 0
            started_percentage = 0
        domain_chart_data.append({
            "label": dom.title,
            "y": round(percentage, 2)
        })
        domain_start_count.append({
            "label": dom.title,
            "y": round(started_percentage, 2)
        })
        
    domain_stats = []

    for dom in doms:  # doms contains total, started, completed
        total = dom.total_students
        completed = dom.completed_students
        started = dom.started_students

        # Calculate percentages
        if total > 0:
            completed_pct = (completed / total) * 100
            started_not_completed_pct = ((started - completed) / total) * 100
            not_started_pct = ((total - started) / total) * 100
        else:
            completed_pct = started_not_completed_pct = not_started_pct = 0
        domain_stats.append({
            "label": dom.title,
            "total_students": total,
            "completed_students": completed,
            "started_students": started,
            "completed_pct": round(completed_pct, 2),
            "started_not_completed_pct": round(started_not_completed_pct, 2),
            "not_started_pct": round(not_started_pct, 2)
        })

    # ------------------------------------------
    # Course Completion Status for all students
    # ------------------------------------------

    # Aggregate totals across all domains
    total_students = sum(dom.total_students for dom in doms)
    total_completed = sum(dom.completed_students for dom in doms)
    total_started = sum(dom.started_students for dom in doms)

    # Calculate overall percentages
    if total_students > 0:
        completed_pct = (total_completed / total_students) * 100
        inprogress_pct = ((total_started - total_completed) / total_students) * 100
        not_started_pct = ((total_students - total_started) / total_students) * 100
    else:
        completed_pct = inprogress_pct = not_started_pct = 0

    # Prepare data for chart
    overall_data = [
        {"label": "Completed", "y": round(completed_pct, 2),"color":"#0b5394"},
        {"label": "InProgress", "y": round(inprogress_pct, 2), "color":"rgba(0, 100, 0, 5)"},
        {"label": "Not Started", "y": round(not_started_pct, 2), "color":"rgba(211, 211, 211, 1)"},
    ]

    # ------------------------------------------
    # institutions with not-started students
    # ------------------------------------------
    today = datetime.now().date()
    
    insts = Institution.objects.annotate(
        total_students=Count("students", distinct=True),
        started_students=Count(
            "students",
            filter=Exists(
                StuModProg.objects.filter(
                    student=OuterRef("students__id"),
                    mod_uniq_id__endswith="m1"
                )
            ),
            distinct=True
        ),
    )

    inst_stu_course_details = []
    for inst in insts:
        not_started_count = inst.total_students - inst.started_students
        inst_stu_course_details.append({
            "institution_id": inst.id,
            "institution": inst.title,
            "total_students": inst.total_students,
            "course_started_students": inst.started_students,
            "not_started_students": not_started_count
        })
            

    # departments
    dept_qs = Dept.objects.all()
    if limit_inst:
        dept_qs = dept_qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        dept_qs = dept_qs.filter(id__in=dept_ids)
    dept_count = dept_qs.count()

    # students
    stu_qs = Student.objects.all()
    if limit_inst:
        stu_qs = stu_qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        stu_qs = stu_qs.filter(dept_id__in=dept_ids)
    stu_count = stu_qs.count()

    pp_stu_count = stu_qs.filter(paid_ind="pp").count()
    np_stu_count = stu_qs.filter(paid_ind="np").count()

    # Active students
    act_stu_count = stu_qs.filter(start_dt__lte=today, end_dt__gte=today).count()

    # active students today
    act_stu_today_count = stu_qs.filter(last_seen__date=today).count()

    # Students who have not logged in since last 5 days
    five_days_ago = now() - timedelta(days=5)
    inactive_students = stu_qs.filter(Q(last_seen__lt=five_days_ago) | Q(last_seen__isnull=True),end_dt__gte=today)
    inactive_students_count = inactive_students.count()

    expired_stu_count = stu_qs.filter(end_dt__lt=today).count()

    # Base expired students
    expired_students_qs = stu_qs.filter(end_dt__lt=today)

    # Completed expired students
    completed_expired_count = expired_students_qs.annotate(
        has_completed=Exists(completed_qs)
    ).filter(has_completed=True).count()

    # Not completed expired students
    not_completed_expired_count = expired_students_qs.annotate(
        has_completed=Exists(completed_qs)
    ).filter(has_completed=False).count()


    # aging
    expiry_qs = Student.objects.filter(
        end_dt__lte=today + timedelta(days=30),
        end_dt__gte=today,
    )
    if limit_inst:
        expiry_qs = expiry_qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        expiry_qs = expiry_qs.filter(dept_id__in=dept_ids)
    expiry_in_30days = expiry_qs.count()

    # Earnings from Order
    earnings = Order.objects.exclude(pg_order_resp=None).aggregate(Sum("final_price"))

    # If only one institution, select it automatically (mainly for inst-admins)
    if inst_count == 1 and not selected_inst_id and limit_inst :
        single_inst = inst_qs.first()
        selected_inst_id = single_inst.id
        request.session["dashboard_selected_inst_id"] = single_inst.id

    # Students expiring in next 30, 15, 7 days
    # 7 days group
    expiry_7_days_students = stu_qs.filter(
        end_dt__gte=today, end_dt__lte=today + timedelta(days=7)
    )

    # 15 days group (exclude 7 days)
    expiry_15_days_students = stu_qs.filter(
        end_dt__gt=today + timedelta(days=7), end_dt__lte=today + timedelta(days=15)
    )

    # 30 days group (exclude 15 days)
    expiry_30_days_students = stu_qs.filter(
        end_dt__gt=today + timedelta(days=15), end_dt__lte=today + timedelta(days=30)
    )

    context = {
        "revenue": revenue,
        "inst_count": inst_count,
        "dept_count": dept_count,
        "stu_count": stu_count,
        "pp_stu_count": pp_stu_count,
        "np_stu_count": np_stu_count,
        "dom_count": dom_count,
        "doms": doms,
        "act_stu_count": act_stu_count,
        "act_stu_today_count": act_stu_today_count,
        "inactive_students_count":inactive_students_count,
        "expired_stu_count": expired_stu_count,
        "completed_expired_count": completed_expired_count,
        "not_completed_expired_count": not_completed_expired_count,
        "expiry_in_30days": expiry_in_30days,
        "years": sorted(revenue_by_year.keys()),
        "year": selected_year,
        "chart_data": chart_data_list,
        "total_revenue": json.dumps(total_revenue),
        "domain_chart_data": json.dumps(domain_chart_data),
        "course_completion_data": json.dumps(overall_data),
        "inst_stu_course_details":inst_stu_course_details,
        "institutions": inst_qs,
        "departments": dept_qs,
        "domains": dom_qs_drop_down,
        "selected_inst_id": int(selected_inst_id) if selected_inst_id else None,
        "selected_domain_id": int(selected_domain_id) if selected_domain_id else None,
        "selected_dept_id": int(selected_dept_id) if selected_dept_id else None,
        "show_revenue": bool(show_revenue or request.user.is_superuser),
        "expiry_7_days_students": expiry_7_days_students.count(),
        "expiry_15_days_students":expiry_15_days_students.count(),
        "expiry_30_days_students":expiry_30_days_students.count(),
    }
    return render(request, "org/home.html", context)

# sales crud ********
@permission_required("hostorg.view_sales", raise_exception=True)
@login_required
def list_sales(request):
    objs = Sales.objects.all()
    context = {"objs": objs}
    return render(request, "hostorg/list_sales.html", context)


class SalesCreateForm(forms.Form):
    full_name = forms.CharField(max_length=100, required=False)
    email = forms.EmailField(max_length=255, required=False)
    ph = forms.CharField(max_length=15, required=False)

    sales_type = forms.ChoiceField(
        choices=[
            ("internal", "Internal"),
            ("external", "External"),
        ],
        required=True,
    )

    internal_emp = forms.ModelChoiceField(
        HostAdm.objects.filter(grp2__name__in=["sales"]), required=False
    )
    # manually entered
    sales_id = forms.CharField(max_length=20, required=False)
    company_name = forms.CharField(max_length=100, required=False)
    line1 = forms.CharField(max_length=255, required=False)
    line2 = forms.CharField(max_length=255, required=False)
    city = forms.CharField(max_length=255, required=False)
    # state_prov = models.CharField(max_length=255, required=False)
    state_prov = forms.ModelChoiceField(
        StateProv.objects.all(), label="State / Province", required=False
    )
    country = forms.CharField(max_length=100, required=False)
    pincode = forms.CharField(max_length=10, required=False)
    pan_no = forms.CharField(max_length=50, required=False)
    gst_no = forms.CharField(max_length=50, required=False)

    password = forms.CharField(
        max_length=32, widget=forms.PasswordInput, required=False
    )
    confirm_password = forms.CharField(
        max_length=32, widget=forms.PasswordInput, required=False
    )

    def clean(self):
        cleaned_data = super().clean()

        sales_type = cleaned_data.get("sales_type")
        internal_emp = cleaned_data.get("internal_emp")

        if sales_type == "internal":
            if not internal_emp:
                self.add_error("internal_emp", "This field is required.")

        elif sales_type == "external":
            full_name = cleaned_data.get("full_name")
            ph = cleaned_data.get("ph")
            company_name = cleaned_data.get("company_name")
            password = cleaned_data.get("password")
            confirm_password = cleaned_data.get("confirm_password")

            if not company_name:
                self.add_error("company_name", "This field is required.")
            if not password:
                self.add_error("password", "This field is required.")
            if not confirm_password:
                self.add_error("confirm_password", "This field is required.")

            if password != confirm_password:
                # Only do something if both fields are valid so far.
                raise forms.ValidationError(
                    "Password and Confirm password are not matching."
                )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


class SalesUpdateForm(forms.Form):
    full_name = forms.CharField(max_length=100, required=True)
    email = forms.EmailField(max_length=255, required=True)
    ph = forms.CharField(max_length=15, required=False)

    sales_type = forms.ChoiceField(
        choices=[
            ("internal", "Internal"),
            ("external", "External"),
        ],
        required=True,
    )

    internal_emp = forms.ModelChoiceField(HostAdm.objects.all(), required=False)
    # manually entered
    sales_id = forms.CharField(max_length=20, required=False)
    company_name = forms.CharField(max_length=100, required=False)
    line1 = forms.CharField(max_length=255, required=False)
    line2 = forms.CharField(max_length=255, required=False)
    city = forms.CharField(max_length=255, required=False)
    # state_prov = models.CharField(max_length=255, required=False)
    state_prov = forms.ModelChoiceField(
        StateProv.objects.all(), label="State / Province", required=False
    )
    country = forms.CharField(max_length=100, required=False)
    pincode = forms.CharField(max_length=10, required=False)
    pan_no = forms.CharField(max_length=50, required=False)
    gst_no = forms.CharField(max_length=50, required=False)

    def clean(self):
        cleaned_data = super().clean()

        sales_type = cleaned_data.get("sales_type")
        internal_emp = cleaned_data.get("internal_emp")

        if sales_type == "internal":
            if not internal_emp:
                self.add_error("internal_emp", "This field is required.")

        elif sales_type == "external":
            company_name = cleaned_data.get("company_name")
            # password = cleaned_data.get("password")
            # confirm_password = cleaned_data.get("confirm_password")

            if not company_name:
                self.add_error("company_name", "This field is required.")
            # if not password:
            #     self.add_error("password", "This field is required.")
            # if not confirm_password:
            #     self.add_error("confirm_password", "This field is required.")

            # if password != confirm_password:
            #     # Only do something if both fields are valid so far.
            #     raise forms.ValidationError(
            #         "Password and Confirm password are not matching."
            #     )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("hostorg.add_sales", raise_exception=True)
@permission_required("hostorg.change_sales", raise_exception=True)
@login_required
def create_sales(request):
    if request.method == "POST":
        form = SalesCreateForm(request.POST)
        if form.is_valid():
            try:
                cd_copy = form.cleaned_data.copy()

                pwd = cd_copy.pop("password")
                confirm_pwd = cd_copy.pop("confirm_password")

                Sales(**cd_copy).create(password=pwd, confirm_password=confirm_pwd)

                messages.success(request, "Sales contact created successfully.")
                return HttpResponseRedirect(reverse("list_sales"))
            except Exception as e:
                logger.exception("Error creating Sales contact.")
                messages.error(request, f"Error creating Sales contact -{e}")

        else:
            logger.debug(form.errors)
    else:
        form = SalesCreateForm()
    context = {
        "form": form,
        "cancel_url": reverse("list_sales"),
    }
    return render(request, "hostorg/create_sales.html", context)


@permission_required("hostorg.view_sales", raise_exception=True)
@login_required
def detail_sales(request, pk):
    obj = Sales.objects.get(pk=pk)
    context = {
        "pk": pk,
        "obj": obj,
        "cancel_url": reverse("list_sales"),
    }
    return render(request, "hostorg/detail_sales.html", context)


@permission_required("hostorg.delete_sales", raise_exception=True)
@login_required
def delete_sales(request, pk):
    obj = Sales.objects.get(pk=pk)
    if request.method == "POST":
        try:
            obj.delete_sales()
            messages.success(request, "Sales contact deleted successfully.")
            return HttpResponseRedirect(reverse("list_sales"))
        except Exception as e:
            logger.exception("Error deleting Sales contact")
            messages.error(request, f"Error deleting Sales contact - {e}")

    context = {
        "pk": pk,
        "obj": obj,
        "cancel_url": reverse("list_sales"),
    }
    return render(request, "hostorg/delete_sales.html", context)


@permission_required("hostorg.add_sales", raise_exception=True)
@permission_required("hostorg.change_sales", raise_exception=True)
@login_required
def update_sales(request, pk):
    obj = Sales.objects.get(pk=pk)
    obj_dict = m_to_d(obj)
    logger.debug(obj_dict)
    if request.method == "POST":
        form = SalesUpdateForm(request.POST)
        if form.is_valid():
            obj.update(**form.cleaned_data)

            messages.success(request, "Sales contact updated successfully.")
            return HttpResponseRedirect(reverse("list_sales"))
        else:
            logger.debug(form.errors)
    else:
        obj_dict["internal_emp"] = obj_dict.get("internal_emp_id")
        obj_dict["state_prov"] = obj_dict.get("state_prov_id")
        form = SalesUpdateForm(initial=obj_dict)

    context = {
        "pk": pk,
        "obj": obj,
        "form": form,
        "cancel_url": reverse("list_sales"),
    }
    return render(request, "hostorg/create_sales.html", context)


@permission_required("hostorg.add_sales", raise_exception=True)
@permission_required("hostorg.change_sales", raise_exception=True)
@login_required
def changepwd_sales_ext(request, pk):
    adm = Sales.objects.get(pk=pk)
    adm_dict = m_to_d(adm)
    logger.debug(adm_dict)
    if request.method == "POST":
        form = AdmChangePwdForm(request.POST)
        if form.is_valid():
            try:
                adm.change_pwd(**form.cleaned_data)

                messages.success(
                    request,
                    "Sales external user password has been changed successfully.",
                )
                return HttpResponseRedirect(reverse("list_sales"))
            except Exception as e:
                logger.exception("Error changing password.")
                messages.error(request, f"Error changing password - {e}")
        else:
            logger.debug(form.errors)
    else:
        form = AdmChangePwdForm(initial=adm_dict)

    context = {
        "pk": pk,
        "adm": adm,
        "form": form,
        "cancel_url": reverse("list_sales"),
    }
    return render(request, "org/change_pwd.html", context)


# tax class ********


@permission_required("hostorg.view_taxclass", raise_exception=True)
@login_required
def list_taxclass(request):
    objs = Taxclass.objects.all()
    context = {"objs": objs}
    return render(request, "hostorg/list_taxclass.html", context)


class TaxclassCreateForm(forms.Form):
    title = forms.CharField(max_length=100, required=True)
    description = forms.CharField(max_length=100, required=False)
    perc = forms.DecimalField(
        label="Percent", max_digits=5, decimal_places=2, required=True
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("hostorg.add_taxclass", raise_exception=True)
@permission_required("hostorg.change_taxclass", raise_exception=True)
@login_required
def create_taxclass(request):
    if request.method == "POST":
        form = TaxclassCreateForm(request.POST)
        if form.is_valid():
            try:
                Taxclass(**form.cleaned_data).create()

                messages.success(request, "Tax class created successfully.")
                return HttpResponseRedirect(reverse("list_taxclass"))
            except Exception as e:
                logger.exception("Error creating Tax class.")
                messages.error(request, f"Error creating Tax class -{e}")

        else:
            logger.debug(form.errors)
    else:
        form = TaxclassCreateForm()
    context = {
        "form": form,
        "cancel_url": reverse("list_taxclass"),
    }
    return render(request, "hostorg/create_taxclass.html", context)


@permission_required("hostorg.view_taxclass", raise_exception=True)
@login_required
def detail_taxclass(request, pk):
    obj = Taxclass.objects.get(pk=pk)
    context = {
        "pk": pk,
        "obj": obj,
        "cancel_url": reverse("list_taxclass"),
    }
    return render(request, "hostorg/detail_taxclass.html", context)


@permission_required("hostorg.delete_taxclass", raise_exception=True)
@login_required
def delete_taxclass(request, pk):
    obj = Taxclass.objects.get(pk=pk)
    if request.method == "POST":
        try:
            obj.delete_taxclass()
            messages.success(request, "Tax class deleted successfully.")
            return HttpResponseRedirect(reverse("list_taxclass"))
        except Exception as e:
            logger.exception("Error deleting Tax class")
            messages.error(request, f"Error deleting Tax class - {e}")

    context = {
        "pk": pk,
        "obj": obj,
        "cancel_url": reverse("list_taxclass"),
    }
    return render(request, "hostorg/delete_taxclass.html", context)


@permission_required("hostorg.add_taxclass", raise_exception=True)
@permission_required("hostorg.change_taxclass", raise_exception=True)
@login_required
def update_taxclass(request, pk):
    obj = Taxclass.objects.get(pk=pk)
    obj_dict = m_to_d(obj)
    logger.debug(obj_dict)
    if request.method == "POST":
        form = TaxclassCreateForm(request.POST)
        if form.is_valid():
            # Mainobj(**form.cleaned_data).update()
            obj.update(**form.cleaned_data)

            messages.success(request, "Tax class updated successfully.")
            return HttpResponseRedirect(reverse("list_taxclass"))
        else:
            logger.debug(form.errors)
    else:
        form = TaxclassCreateForm(initial=obj_dict)

    context = {
        "pk": pk,
        "obj": obj,
        "form": form,
        "cancel_url": reverse("list_taxclass"),
    }
    return render(request, "hostorg/create_taxclass.html", context)


# gst ******


@permission_required("hostorg.view_gst", raise_exception=True)
@login_required
def list_gst(request):
    objs = Gst.objects.all()
    context = {"objs": objs}
    return render(request, "hostorg/list_gst.html", context)


class GstCreateForm(forms.ModelForm):
    class Meta:
        model = Gst
        fields = ("title", "description", "perc", "intra_st_taxes", "inter_st_taxes")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


@permission_required("hostorg.add_gst", raise_exception=True)
@permission_required("hostorg.change_gst", raise_exception=True)
@login_required
def create_gst(request):
    if request.method == "POST":
        form = GstCreateForm(request.POST)
        if form.is_valid():
            try:
                cd_copy = d_copy(
                    form.cleaned_data, ["intra_st_taxes", "inter_st_taxes"]
                )
                Gst(**cd_copy).create(
                    form.cleaned_data["intra_st_taxes"],
                    form.cleaned_data["inter_st_taxes"],
                )

                messages.success(request, "Gst created successfully.")
                return HttpResponseRedirect(reverse("list_gst"))
            except Exception as e:
                logger.exception("Error creating Gst.")
                messages.error(request, f"Error creating Gst -{e}")

        else:
            logger.debug(form.errors)
    else:
        form = GstCreateForm()
    context = {
        "form": form,
        "cancel_url": reverse("list_gst"),
    }
    return render(request, "hostorg/create_gst.html", context)


@permission_required("hostorg.view_gst", raise_exception=True)
@login_required
def detail_gst(request, pk):
    obj = Gst.objects.get(pk=pk)
    context = {
        "pk": pk,
        "obj": obj,
        "cancel_url": reverse("list_gst"),
    }
    return render(request, "hostorg/detail_gst.html", context)


@permission_required("hostorg.delete_gst", raise_exception=True)
@login_required
def delete_gst(request, pk):
    obj = Gst.objects.get(pk=pk)
    if request.method == "POST":
        try:
            obj.delete_gst()
            messages.success(request, "Gst deleted successfully.")
            return HttpResponseRedirect(reverse("list_gst"))
        except Exception as e:
            logger.exception("Error deleting Gst")
            messages.error(request, f"Error deleting Gst - {e}")

    context = {
        "pk": pk,
        "obj": obj,
        "cancel_url": reverse("list_gst"),
    }
    return render(request, "hostorg/delete_gst.html", context)


@permission_required("hostorg.add_gst", raise_exception=True)
@permission_required("hostorg.change_gst", raise_exception=True)
@login_required
def update_gst(request, pk):
    obj = Gst.objects.get(pk=pk)
    obj_dict = m_to_d(obj)
    logger.debug(obj_dict)
    if request.method == "POST":
        form = GstCreateForm(request.POST)
        if form.is_valid():
            # Mainobj(**form.cleaned_data).update()
            obj.update(**form.cleaned_data)

            messages.success(request, "Gst updated successfully.")
            return HttpResponseRedirect(reverse("list_gst"))
        else:
            logger.debug(form.errors)
    else:
        obj_dict["intra_st_taxes"] = obj.intra_st_taxes.all()
        obj_dict["inter_st_taxes"] = obj.inter_st_taxes.all()

        form = GstCreateForm(initial=obj_dict)

    context = {
        "pk": pk,
        "obj": obj,
        "form": form,
        "cancel_url": reverse("list_gst"),
    }
    return render(request, "hostorg/create_gst.html", context)


# inv approval


@permission_required("org.view_invoiceapproval", raise_exception=True)
@login_required
def list_inv(request, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = get_object_or_404(Institution, pk=inst)

    objs = InvoiceApproval.objects.filter(institution_id=inst)
    context = {"objs": objs, "inst": inst, "inst_obj": inst_obj, "curr_tab": "list_inv"}
    return render(request, "org/list_inv.html", context)


# class FileFieldForm(forms.Form):
#     file_field = MultipleFileField(label="Yaml files")
#     def clean(self):
#         cleaned_data = super().clean()
#         file_field = cleaned_data.get("file_field")
#         for file in file_field:
#             if not file.name.endswith("yaml"):
#                 raise forms.ValidationError("invalid file--{}".format(file.name))


class StuOnboardForm(forms.ModelForm):
    # title = forms.CharField(label="Title", max_length=100)
    # dt = forms.DateField(
    #     label="Date",
    #     input_formats=("%d-%m-%Y",),
    #     help_text="please enter date in format dd-mm-yyyy",
    # )

    # contract = forms.FileField(label="Contract")
    # proforma_inv = forms.FileField(label="Proforma invoice")

    dept = forms.ModelChoiceField(queryset=Dept.objects.none())
    # stu_csv_file2 = forms.FileField(label="Student csv file")

    # tax_invs = MultipleFileField(label="Tax invoices")

    def clean_dt(self):
        dt = self.cleaned_data.get("dt")

        today = datetime.now().date()

        if dt > today:
            raise forms.ValidationError(
                "Date value cant be in future. it has to be <= today's date."
            )

        return dt

    def clean_invoice_dt(self):
        invoice_dt = self.cleaned_data.get("invoice_dt")
        today = datetime.now().date()
        if invoice_dt and invoice_dt > today:
            raise forms.ValidationError(
                "Date value cant be in future. it has to be <= today's date."
            )

        return invoice_dt

    class Meta:
        model = InvoiceApproval
        fields = [
            "title",
            "dt",
            "contract",
            "proforma_inv",
            "dept",
            "stu_csv_file",
            "invoice_num",
            "invoice_dt",
            "payment_mode",
            "txn_id",
            "amount",
            "is_part_payment",
            "remarks",
        ]

    def __init__(self, *args, **kwargs):
        inst_id = kwargs.pop("inst_id")
        super().__init__(*args, **kwargs)

        self.fields["dt"].input_formats = ("%d-%m-%Y",)
        self.fields["invoice_dt"].input_formats = ("%d-%m-%Y",)

        self.fields["dt"].widget.format = "%d-%m-%Y"
        self.fields["invoice_dt"].widget.format = "%d-%m-%Y"

        self.fields["dt"].widget.attrs.update(
            {"datepicker": "", "datepicker-format": "dd-mm-yyyy"}
        )
        self.fields["invoice_dt"].widget.attrs.update(
            {"datepicker": "", "datepicker-format": "dd-mm-yyyy"}
        )

        # set required flds
        self.fields["title"].required = True
        self.fields["dt"].required = True
        self.fields["contract"].required = False
        self.fields["proforma_inv"].required = False
        self.fields["dept"].required = True
        self.fields["stu_csv_file"].required = True
        # self.fields["stu_csv_file2"].required = True
        self.fields["invoice_num"].required = False
        self.fields["invoice_dt"].required = False
        self.fields["payment_mode"].required = False
        self.fields["txn_id"].required = False
        self.fields["amount"].required = False
        self.fields["is_part_payment"].required = False
        self.fields["remarks"].required = False

        self.fields["dept"].queryset = Dept.objects.filter(institution_id=inst_id)

        # self.fields["stu_csv_file2"].widget = forms.widgets.FileInput()

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            elif isinstance(self.fields[fld].widget, forms.widgets.CheckboxInput):
                pass
            elif isinstance(self.fields[fld].widget, forms.widgets.RadioSelect):
                pass
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


class UpdateStuOnboardForm(StuOnboardForm):
    status2 = forms.ChoiceField(
        label="Status",
        choices=StuOnboardStatus.CHOICES,
        widget=forms.widgets.RadioSelect,
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["stu_csv_file"].required = False

    def clean(self):
        cleaned_data = super().clean()

        # print(cleaned_data)

        # stu_csv_file = cleaned_data["stu_csv_file"]
        # print(stu_csv_file, self.instance.stu_csv_file)

        # if (stu_csv_file == False) and self.instance.stu_csv_file:
        #     if os.path.isfile(self.instance.stu_csv_file.path):
        #         self.instance.stu_csv_file.delete(False)

        #

        # print(cleaned_data.get("stu_csv_file2"))
        invoice_num = cleaned_data.get("invoice_num")
        invoice_dt = cleaned_data.get("invoice_dt")
        payment_mode = cleaned_data.get("payment_mode")
        txn_id = cleaned_data.get("txn_id")
        amount = cleaned_data.get("amount")
        tax_invs = cleaned_data.get("tax_invs")

        status2 = cleaned_data.get("status2")

        if status2 == "fin_approved":
            # if not invoice_num or not invoice_dt or not payment_mode or not txn_id:
            #     raise forms.ValidationError(
            #         "Invoice Number, Invoice Date, Payment Mode, Transaction Identifier, Amount are required fields."
            #     )

            if not invoice_num:
                self.add_error("invoice_num", "This is a required field.")
            if not invoice_dt:
                self.add_error("invoice_dt", "This is a required field.")
            if not payment_mode:
                self.add_error("payment_mode", "This is a required field.")
            if not txn_id:
                self.add_error("txn_id", "This is a required field.")

            if amount <= decimal.Decimal("0"):
                self.add_error("amount", "Amount should be > 0.")

            # if not tax_invs:
            #     self.add_error("tax_invs", "Tax Invoices are required.")

        return cleaned_data


@permission_required("org.add_invoiceapproval", raise_exception=True)
@permission_required("org.change_invoiceapproval", raise_exception=True)
@login_required
def create_inv(request, inst):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = get_object_or_404(Institution, pk=inst)

    # business rule
    if inst_obj.status == "onboarded":
        pass
    else:
        messages.error(
            request, "Institution needs to be onboarded, before onboarding students."
        )
        # raise Exception("asdf")
        return HttpResponseRedirect(reverse("list_inv", kwargs={"inst": inst}))

    stu_errors = []

    csv_text = None
    TaxInvFormSet = modelformset_factory(InvApprovalDoc, fields=["tax_inv"], extra=3)
    if request.method == "POST":
        form = StuOnboardForm(request.POST, request.FILES, inst_id=inst)

        formset = TaxInvFormSet(request.POST, request.FILES)
        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    cd_copy = form.cleaned_data
                    # tax_invs = cd_copy.pop("tax_invs")
                    stu_csv_file = cd_copy.get("stu_csv_file")

                    invdoc_instances = formset.save(commit=False)
                    tax_invs = [doc.tax_inv for doc in invdoc_instances]

                    # if stu_csv_file:
                    #     cd_copy["stu_csv_file"] = stu_csv_file

                    dept = cd_copy["dept"]

                    if stu_csv_file:
                        csv_text = stu_csv_file.read().decode("utf-8")

                    stu_onboard = InvoiceApproval(
                        **cd_copy, institution=inst_obj
                    ).new_inv(tax_invs=tax_invs)
                    # upload students
                    if csv_text:
                        f = io.StringIO(csv_text)
                        reader = csv.DictReader(f)
                        stu_cleaned_data = []
                        for row in reader:
                            row_copy = {
                                k: v
                                for k, v in row.items()
                                if row
                                and k
                                in [
                                    "full_name",
                                    "email",
                                    "country_code",
                                    "ph",
                                    "gender",
                                    "age_range",
                                    "year_of_study",
                                    "roll_no",
                                ]
                            }

                            logger.debug(row_copy)
                            stu_form = StudentForm(row_copy)
                            if stu_form.is_valid():
                                logger.debug(stu_form.cleaned_data)
                                stu_cleaned_data.append(stu_form.cleaned_data)
                            else:
                                logger.debug(stu_form.errors)
                                stu_errors.append((row_copy, stu_form.errors))
                        # TODO: check for duplicate rollnos
                        #
                        rollnos = [
                            cd.get("roll_no")
                            for cd in stu_cleaned_data
                            if cd.get("roll_no")
                        ]

                        exist_stus = Student.objects.filter(
                            institution_id=inst,
                            stu_onboard__status="onboarded",
                            roll_no__in=rollnos,
                        )
                        if exist_stus:
                            exist_rollnos = [stu.roll_no for stu in exist_stus]
                            exist_stus_err_msg = "The students with following roll nos - {} have already been onboarded. Can't onboard them again.".format(
                                ",".join(exist_rollnos)
                            )
                            # messages.error(request, exist_stus_err_msg)
                            stu_errors.append((None, exist_stus_err_msg))

                            raise StuOnboardError("")

                        #
                        if not stu_errors:
                            (
                                no_stu_created,
                                no_stu_updated,
                            ) = Student.objects.upload_students(
                                stu_cleaned_data,
                                inst=inst_obj,
                                stu_onboard=stu_onboard,
                                dept=form.cleaned_data["dept"],
                            )
                            messages.success(
                                request, f"{no_stu_created} Student records created."
                            )
                            messages.success(
                                request, f"{no_stu_updated} Student records updated."
                            )
                        else:
                            raise StuOnboardError()
                    messages.success(
                        request, "Student onboarding form created successfully."
                    )
                    # raise Exception("asdf")
                    return HttpResponseRedirect(
                        reverse("list_inv", kwargs={"inst": inst})
                    )
            except StuOnboardError:
                messages.error(
                    request,
                    "Please correct below errors related to student csv upload.",
                )
                # raise
            except Exception as e:
                logger.exception("Error creating Student onboarding form.")
                messages.error(request, f"Error creating Student onboarding form -{e}")
                # raise

        else:
            logger.debug(form.errors)
            logger.debug(formset.errors)
    else:
        form = StuOnboardForm(inst_id=inst)
        formset = TaxInvFormSet(queryset=InvApprovalDoc.objects.none())

    context = {
        "form": form,
        "formset": formset,
        "inst_obj": inst_obj,
        "stu_errors": stu_errors,
        "cancel_url": reverse("list_inv", kwargs={"inst": inst}),
    }
    return render(request, "org/create_inv.html", context)


@permission_required("org.view_invoiceapproval", raise_exception=True)
@login_required
def detail_inv(request, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = get_object_or_404(Institution, pk=inst)

    obj = InvoiceApproval.objects.get(pk=pk)
    tax_invs = InvApprovalDoc.objects.filter(inv_approval=obj)
    students = Student.objects.filter(stu_onboard=obj, institution=inst_obj)
    context = {
        "pk": pk,
        "inst_obj": inst_obj,
        "obj": obj,
        "tax_invs": tax_invs,
        "students": students,
        "cancel_url": reverse("list_inv", kwargs={"inst": inst}),
    }
    return render(request, "org/detail_inv.html", context)


@permission_required("org.delete_invoiceapproval", raise_exception=True)
@login_required
def delete_inv(request, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = get_object_or_404(Institution, pk=inst)
    obj = InvoiceApproval.objects.get(pk=pk)
    if request.method == "POST":
        try:
            if obj.status == "onboarded":
                raise Exception(
                    "No Changes allowed after student onboarding form is in onboarded status."
                )
            obj.delete_adm()
            messages.success(request, "Student onboarding form deleted successfully.")
            return HttpResponseRedirect(reverse("list_inv", kwargs={"inst": inst}))
        except Exception as e:
            logger.exception("Error deleting Student onboarding form")
            messages.error(request, f"Error deleting Student onboarding form - {e}")

    context = {
        "pk": pk,
        "inst_obj": inst_obj,
        "obj": obj,
        "cancel_url": reverse("list_inv", kwargs={"inst": inst}),
    }
    return render(request, "org/delete_inv.html", context)


@permission_required("org.add_invoiceapproval", raise_exception=True)
@permission_required("org.change_invoiceapproval", raise_exception=True)
@login_required
def update_inv(request, inst, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)
    if limit_inst and not (int(inst) in inst_ids):
        raise PermissionDenied

    inst_obj = get_object_or_404(Institution, pk=inst)
    inv_obj = InvoiceApproval.objects.get(pk=pk)
    stu_errors = []

    inv_docs = InvApprovalDoc.objects.filter(inv_approval=inv_obj)

    TaxInvFormSet = modelformset_factory(
        InvApprovalDoc, fields=["tax_inv"], can_delete=True, extra=3
    )

    upload_csv = False
    update_stu_coursedur = False

    csv_text = None

    if request.method == "POST":
        form = UpdateStuOnboardForm(
            request.POST, request.FILES, instance=inv_obj, inst_id=inst
        )

        formset = TaxInvFormSet(request.POST, request.FILES, queryset=inv_docs)
        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    if inv_obj.status == "onboarded":
                        raise NoEditAllowedError(
                            "No changes allowed once student onboarding form is in onboarded status"
                        )
                    cd = form.cleaned_data

                    status2 = cd.pop("status2")
                    dept = cd.get("dept")
                    stu_csv_file = cd.get("stu_csv_file")
                    upload_csv = isinstance(stu_csv_file, InMemoryUploadedFile)

                    if stu_csv_file:
                        csv_text = stu_csv_file.read().decode("utf-8")
                    rows=csv_text.strip().split("\n")
                    total_rows=len(rows)-1

                    # Save invoice object changes
                    inv_obj2 = form.save(commit=False)

                    student_price=(inv_obj2.amount)/total_rows

                    # Handle status transition
                    if status2 != inv_obj.status:
                        if status2 == "new":
                            raise InvalidStatusTransition()
                        elif status2 == "fin_approved":
                            if (
                                request.user.groups.filter(name="finance").exists()
                                or request.user.is_superuser
                            ):
                                inv_obj2.stuonboard_finapprove()
                            else:
                                raise NotEnoughPermission()
                        elif status2 == "onboarded":
                            if (
                                request.user.groups.filter(name="super_admin").exists()
                                or request.user.is_superuser
                            ):
                                inv_obj2.stuonboard_onboard()
                                update_stu_coursedur = True

                                # Automatically update the payment type of associated students
                                Student.objects.filter(stu_onboard=inv_obj2).update(
                                    paid_ind="pp",  # Set to Paid
                                    payment_type="cheque_netbanking",  # Set payment type to cheque/netbanking
                                    payment_amount=student_price
                                )
                            else:
                                raise NotEnoughPermission()

                    inv_obj2.save()

                    # Save document changes
                    docs = formset.save(commit=False)
                    for doc in docs:
                        doc.inv_approval = inv_obj2
                        doc.save()

                    if upload_csv:
                        f = io.StringIO(csv_text)
                        reader = csv.DictReader(f)
                        stu_cleaned_data = []
                        for row in reader:
                            row_copy = {
                                k: v
                                for k, v in row.items()
                                if row and k in [
                                    "full_name",
                                    "email",
                                    "ph",
                                    "gender",
                                    "age_range",
                                    "year_of_study",
                                    "roll_no",
                                ]
                            }

                            logger.debug(row_copy)
                            stu_form = StudentForm(row_copy)
                            if stu_form.is_valid():
                                logger.debug(stu_form.cleaned_data)
                                stu_cleaned_data.append(stu_form.cleaned_data)
                            else:
                                logger.debug(stu_form.errors)
                                stu_errors.append((row_copy, stu_form.errors))
                        if not stu_errors:
                            no_stu_created, no_stu_updated = Student.objects.upload_students(
                                stu_cleaned_data,
                                inst=inst_obj,
                                stu_onboard=inv_obj2,
                                dept=form.cleaned_data["dept"],
                            )
                            messages.success(request, f"{no_stu_created} Student records created.")
                            messages.success(request, f"{no_stu_updated} Student records updated.")
                        else:
                            raise StuOnboardError()

                    if update_stu_coursedur:
                        course_duration = get_course_duration(inst_obj,dept)
                        today = datetime.now().date()
                        start_dt = today
                        end_dt = start_dt + timedelta(days=course_duration)
                        duration_in_days = course_duration

                        # Update the course duration and start/end dates
                        Student.objects.filter(stu_onboard=inv_obj2).update(
                            paid_ind="pp",
                            start_dt=start_dt,
                            end_dt=end_dt,
                            duration_in_days=duration_in_days,
                            payment_type="cheque_netbanking",  # Automatically set payment type
                            payment_amount=student_price
                        )

                    messages.success(request, "Student onboarding form created successfully.")
                    return HttpResponseRedirect(reverse("list_inv", kwargs={"inst": inst}))

            except NoEditAllowedError as e2:
                messages.error(request, str(e2))
            except (TransitionNotAllowed, InvalidStatusTransition):
                messages.error(request, "Invalid status transition!")
            except StuOnboardError:
                messages.error(request, "Please correct below errors related to student CSV upload.")
            except Exception as e:
                logger.exception("Error creating Student onboarding form.")
                messages.error(request, f"Error creating Student onboarding form - {e}")

        else:
            logger.debug(form.errors)
    else:
        form = UpdateStuOnboardForm(
            instance=inv_obj,
            inst_id=inst,
            initial={"status2": inv_obj.status},
        )
        formset = TaxInvFormSet(queryset=inv_docs)

    context = {
        "pk": pk,
        "inst_obj": inst_obj,
        "obj": inv_obj,
        "stu_errors": stu_errors,
        "form": form,
        "formset": formset,
        "cancel_url": reverse("list_inv", kwargs={"inst": inst}),
    }
    return render(request, "org/create_inv.html", context)

def normalize_mod_name(x):
    if x.endswith("fas"):
        parts = x.split("fas")
        return "{}m99fas".format(parts[0])

    for n in range(1, 10):
        if x.endswith(str(n)):
            parts = x.split(str(n))
            return "{}0{}".format(parts[0], n)
    return x


def normalize_mod_topic_name(mod_uniq_id, topic_uniq_id):
    mod_part = ""
    if mod_uniq_id.endswith("fas"):
        parts = mod_uniq_id.split("fas")
        mod_part = "{}m99fas".format(parts[0])

        tparts = topic_uniq_id.split(mod_uniq_id)

        topic_part = ""

        if tparts[1] == "t1":
            topic_part = "t01"
        elif tparts[1] == "t2":
            topic_part = "t02"
        elif tparts[1] == "t3":
            topic_part = "t03"
        elif tparts[1] == "pv":
            topic_part = "t04"
        elif tparts[1] == "as":
            topic_part = "t05"

        return f"{mod_part}{topic_part}"

    for n in range(1, 10):
        if mod_uniq_id.endswith(str(n)):
            parts = mod_uniq_id.split(str(n))
            mod_part = "{}0{}".format(parts[0], n)
            #
            topic_part = ""
            tparts = topic_uniq_id.split(mod_uniq_id)

            if tparts[1] == "t1":
                topic_part = "t01"
            elif tparts[1] == "t2":
                topic_part = "t02"
            elif tparts[1] == "t3":
                topic_part = "t03"
            elif tparts[1] == "pv":
                topic_part = "t04"
            elif tparts[1] == "as":
                topic_part = "t05"

            return f"{mod_part}{topic_part}"

    return mod_uniq_id


class RptParamForm(forms.Form):
    # TODO: Define form fields here
    # ✅ New multi-select for column choices
    COLUMN_CHOICES = [
        ("name", "Name"),
        ("roll_number", "Roll Number"),
        ("department", "Department"),
        ("year", "Year of Study"),
        ("registered", "Registered"),
        ("paid", "Paid"),
        ("course_started", "Course started"),
        ("course_completed", "Course Completed"),
        ("start_date", "Start Date"),
        ("expiry_date", "Expiry Date"),
        ("status", "Status (Active/Expired)"),
        ("login","Last Login")
    ]
    Select_columns = forms.MultipleChoiceField(
        choices=COLUMN_CHOICES,
        required=False,
        widget=forms.SelectMultiple(attrs={
            "id": "columns-select",  
            "class": "hidden",  
        }),
    )
    # Single selection
    # select_institution = forms.ModelChoiceField(
    #     queryset=Institution.objects.filter(status="onboarded"), required=False, empty_label="Select Institution",initial=None)

    # select_domain = forms.ModelChoiceField(queryset=Industry.objects.all(), required=False, empty_label="Select Domain",initial=None)

    # select_department = forms.ModelChoiceField(queryset=Dept.objects.all(), required=False, empty_label="Select Department",initial=None)
    
    # Multiple selection
    select_institution = forms.ModelMultipleChoiceField(
        queryset=Institution.objects.filter(status="onboarded"), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))

    select_domain = forms.ModelMultipleChoiceField(queryset=Industry.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))

    select_department = forms.ModelMultipleChoiceField(queryset=Dept.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))
    student_search = forms.CharField(
        required=False, 
        label="Student Name", 
        widget=forms.TextInput(attrs={
            "placeholder": "Search students...",
            "class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"
        })
    )

    STATUS_CHOICES1 = [
        ("all", "All"),
        ("active", "Active"),
        ("inactive", "Inactive"),
    ]

    status_filter1 = forms.ChoiceField(
        choices=STATUS_CHOICES1,
        widget=forms.RadioSelect,
        required=False,
        initial="all",
    )

    STATUS_CHOICES2 = [
        ("all", "All"),
        ("expired", "Expired"),
        ("not_expired", "Not Expired"),
    ]

    status_filter2 = forms.ChoiceField(
        choices=STATUS_CHOICES2,
        widget=forms.RadioSelect,
        required=False,
        initial="all",
    )

    year_of_study = forms.MultipleChoiceField(
        choices=[],
        required=False,
        label="Year of Study",
        widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"})
    )
    
    students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.none(), required=False
    )
    view_mode = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={"class": "h-4 w-4"}),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        inst_id = None
        dom_id = None
        if "institution" in kwargs:
            inst_id = kwargs.pop("institution")
        if "domain" in kwargs:    
            dom_id = kwargs.pop("domain")


        # data owner check
        inst_ids = kwargs.pop("inst_ids")
        dept_ids = kwargs.pop("dept_ids")
        limit_inst = kwargs.pop("limit_inst")
        limit_dept = kwargs.pop("limit_dept")

        super().__init__(*args, **kwargs)
        domains_qs = Industry.objects.all()
        dept_qs = Dept.objects.all()

        if limit_inst:
            inst_qs = self.fields["select_institution"].queryset
            inst_qs = inst_qs.filter(id__in=inst_ids)
            self.fields["select_institution"].queryset = inst_qs

        if inst_id and dom_id:
            domains_qs = Industry.objects.filter(institution__in=inst_id)
            dept_qs = Dept.objects.filter(institution_id__in=inst_id, domain_id__in=dom_id)
            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)
        elif inst_id:
            dept_qs = Dept.objects.filter(institution_id__in=inst_id)
            domains_qs = Industry.objects.filter(institution__in=inst_id)
            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)

            # stu_qs = Student.objects.filter(institution_id=inst_id)
            # if limit_dept:
            #     stu_qs = stu_qs.filter(dept_id__in=dept_ids)
            # self.fields["students"].queryset = stu_qs
        # For Domains
        unique_domain_ids = (
            domains_qs.values('title')
            .annotate(min_id=Min('id'))
            .values_list('min_id', flat=True)
        )
        domains_qs = Industry.objects.filter(id__in=unique_domain_ids)

        # For Departments
        unique_dept_ids = (
            dept_qs.values('title')
            .annotate(min_id=Min('id'))
            .values_list('min_id', flat=True)
        )
        dept_qs = Dept.objects.filter(id__in=unique_dept_ids)

        # Assign to fields
        self.fields["select_domain"].queryset = domains_qs
        self.fields["select_department"].queryset = dept_qs

        
        # Populate year_of_study dynamically from Student table
        year_qs = Student.objects.all().values_list('year_of_study', flat=True).distinct().order_by('year_of_study')
        YEAR_CHOICES = [(y, y) for y in year_qs if y]
        self.fields['year_of_study'].choices = YEAR_CHOICES

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )

class StuAssessScoreForm(forms.Form):
    # TODO: Define form fields here
    # ✅ New multi-select for column choices
    COLUMN_CHOICES = [
        ("name", "Name"),
        ("roll_number", "Roll Number"),
        ("department", "Department"),
        ("current_module", "Current Module"),
        ("current_module_progress", "Current Module Progress"),
        ("lpa_pre", "LPA Pre Assessment"),
        ("m1", "Module 1"),
        ("m2", "Module 2"),
        ("m3", "Module 3"),
        ("m4", "Module 4"),
        ("m5", "Module 5"),
        ("m6", "Module 6"),
        ("m7", "Module 7"),
        ("m8", "Module 8"),
        ("m9", "Module 9"),
        ("m10", "Module 10"),
        ("fas", "Final Assessment"),
        ("lpa_post", "LPA Post Assessment"),
    ]
    Select_columns = forms.MultipleChoiceField(
        choices=COLUMN_CHOICES,
        required=False,
        widget=forms.SelectMultiple(attrs={
            "id": "columns-select",  
            "class": "hidden",  
        }),
    )
    select_institution = forms.ModelMultipleChoiceField(
        queryset=Institution.objects.filter(status="onboarded"), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))
    select_domain = forms.ModelMultipleChoiceField(queryset=Industry.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))
    select_department = forms.ModelMultipleChoiceField(queryset=Dept.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))
    student_search = forms.CharField(
        required=False, 
        label="Student Name", 
        widget=forms.TextInput(attrs={
            "placeholder": "Search students...",
            "class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"
        })
    )

    STATUS_CHOICES1 = [
        ("all", "All"),
        ("active", "Active"),
        ("inactive", "Inactive"),
    ]

    status_filter1 = forms.ChoiceField(
        choices=STATUS_CHOICES1,
        widget=forms.RadioSelect,
        required=False,
        initial="all",
    )

    STATUS_CHOICES2 = [
        ("all", "All"),
        ("expired", "Expired"),
        ("not_expired", "Not Expired"),
    ]

    status_filter2 = forms.ChoiceField(
        choices=STATUS_CHOICES2,
        widget=forms.RadioSelect,
        required=False,
        initial="all",
    )

    year_of_study = forms.MultipleChoiceField(
        choices=[],
        required=False,
        label="Year of Study",
        widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))
    
    students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.none(), required=False
    )

    view_mode = forms.BooleanField(
        widget=forms.CheckboxInput(attrs={"class": "h-4 w-4"}),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        inst_id = None
        dom_id = None
        if "institution" in kwargs:
            inst_id = kwargs.pop("institution")
        if "domain" in kwargs:    
            dom_id = kwargs.pop("domain")


        # data owner check
        inst_ids = kwargs.pop("inst_ids")
        dept_ids = kwargs.pop("dept_ids")
        limit_inst = kwargs.pop("limit_inst")
        limit_dept = kwargs.pop("limit_dept")

        super().__init__(*args, **kwargs)
        domains_qs = Industry.objects.all()
        dept_qs = Dept.objects.all()

        if limit_inst:
            inst_qs = self.fields["select_institution"].queryset
            inst_qs = inst_qs.filter(id__in=inst_ids)
            self.fields["select_institution"].queryset = inst_qs

        if inst_id and dom_id:
            domains_qs = Industry.objects.filter(institution__in=inst_id)
            dept_qs = Dept.objects.filter(institution_id__in=inst_id, domain_id__in=dom_id)

            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)
        elif inst_id:
            dept_qs = Dept.objects.filter(institution_id__in=inst_id)
            domains_qs = Industry.objects.filter(institution__in=inst_id)
            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)

            # stu_qs = Student.objects.filter(institution_id=inst_id)
            # if limit_dept:
            #     stu_qs = stu_qs.filter(dept_id__in=dept_ids)
            # self.fields["students"].queryset = stu_qs

        # For Domains
        unique_domain_ids = (
            domains_qs.values('title')
            .annotate(min_id=Min('id'))
            .values_list('min_id', flat=True)
        )
        domains_qs = Industry.objects.filter(id__in=unique_domain_ids)

        # For Departments
        unique_dept_ids = (
            dept_qs.values('title')
            .annotate(min_id=Min('id'))
            .values_list('min_id', flat=True)
        )
        dept_qs = Dept.objects.filter(id__in=unique_dept_ids)

        # Assign to fields
        self.fields["select_domain"].queryset = domains_qs
        self.fields["select_department"].queryset = dept_qs

        # Populate year_of_study dynamically from Student table
        year_qs = Student.objects.all().values_list('year_of_study', flat=True).distinct().order_by('year_of_study')
        YEAR_CHOICES = [(y, y) for y in year_qs if y]
        self.fields['year_of_study'].choices = YEAR_CHOICES

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )

class StuTimeTakenForm(forms.Form):
    # TODO: Define form fields here
    # ✅ New multi-select for column choices
    COLUMN_CHOICES = [
        ("name", "Name"),
        ("roll_number", "Roll Number"),
        ("department", "Department"),

        ("m1_time_taken", "Module 1 – Time Taken (hrs)"),
        ("m1_attempts", "Module 1 – Attempts"),

        ("m2_time_taken", "Module 2 – Time Taken (hrs)"),
        ("m2_attempts", "Module 2 – Attempts"),

        ("m3_time_taken", "Module 3 – Time Taken (hrs)"),
        ("m3_attempts", "Module 3 – Attempts"),

        ("m4_time_taken", "Module 4 – Time Taken (hrs)"),
        ("m4_attempts", "Module 4 – Attempts"),

        ("m5_time_taken", "Module 5 – Time Taken (hrs)"),
        ("m5_attempts", "Module 5 – Attempts"),

        ("m6_time_taken", "Module 6 – Time Taken (hrs)"),
        ("m6_attempts", "Module 6 – Attempts"),

        ("m7_time_taken", "Module 7 – Time Taken (hrs)"),
        ("m7_attempts", "Module 7 – Attempts"),

        ("m8_time_taken", "Module 8 – Time Taken (hrs)"),
        ("m8_attempts", "Module 8 – Attempts"),

        ("m9_time_taken", "Module 9 – Time Taken (hrs)"),
        ("m9_attempts", "Module 9 – Attempts"),

        ("m10_time_taken", "Module 10 – Time Taken (hrs)"),
        ("m10_attempts", "Module 10 – Attempts"),

        ("fas_time_taken", "Final Assessment – Time Taken (hrs)"),
        ("fas_attempts", "Final Assessment – Attempts"),
    ]
    Select_columns = forms.MultipleChoiceField(
        choices=COLUMN_CHOICES,
        required=False,
        widget=forms.SelectMultiple(attrs={
            "id": "columns-select",  
            "class": "hidden",  
        }),
    )
    select_institution = forms.ModelChoiceField(
        queryset=Institution.objects.filter(status="onboarded"), required=False, empty_label="Select Institution",initial=None)

    select_domain = forms.ModelChoiceField(queryset=Industry.objects.all(), required=False, empty_label="Select Domain",initial=None)

    select_department = forms.ModelChoiceField(queryset=Dept.objects.all(), required=False, empty_label="Select Department",initial=None)
    student_search = forms.CharField(
        required=False, 
        label="Student Name", 
        widget=forms.TextInput(attrs={
            "placeholder": "Search students...",
            "class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"
        })
    )

    STATUS_CHOICES1 = [
        ("all", "All"),
        ("active", "Active"),
        ("inactive", "Inactive"),
    ]

    status_filter1 = forms.ChoiceField(
        choices=STATUS_CHOICES1,
        widget=forms.RadioSelect,
        required=False,
        initial="all",
    )

    STATUS_CHOICES2 = [
        ("all", "All"),
        ("expired", "Expired"),
        ("not_expired", "Not Expired"),
    ]

    status_filter2 = forms.ChoiceField(
        choices=STATUS_CHOICES2,
        widget=forms.RadioSelect,
        required=False,
        initial="all",
    )

    year_of_study = forms.ChoiceField(
        choices=[],
        required=False,
        label="Year of Study",
        widget=forms.Select(attrs={
            "class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"
        })
    )
    
    students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.none(), required=False
    )

    def __init__(self, *args, **kwargs):
        inst_id = None
        dom_id = None
        if "institution" in kwargs:
            inst_id = kwargs.pop("institution")
        if "domain" in kwargs:    
            dom_id = kwargs.pop("domain")


        # data owner check
        inst_ids = kwargs.pop("inst_ids")
        dept_ids = kwargs.pop("dept_ids")
        limit_inst = kwargs.pop("limit_inst")
        limit_dept = kwargs.pop("limit_dept")

        super().__init__(*args, **kwargs)

        if limit_inst:
            inst_qs = self.fields["select_institution"].queryset
            inst_qs = inst_qs.filter(id__in=inst_ids)
            self.fields["select_institution"].queryset = inst_qs

        if inst_id and dom_id:
            domains_qs = Industry.objects.filter(institution=inst_id)
            dept_qs = Dept.objects.filter(institution_id=inst_id, domain_id=dom_id)

            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)
            self.fields["select_domain"].queryset = domains_qs
            self.fields["select_department"].queryset = dept_qs
        elif inst_id:
            dept_qs = Dept.objects.filter(institution_id=inst_id)
            domains_qs = Industry.objects.filter(institution=inst_id)
            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)
            self.fields["select_domain"].queryset = domains_qs
            self.fields["select_department"].queryset = dept_qs

            # stu_qs = Student.objects.filter(institution_id=inst_id)
            # if limit_dept:
            #     stu_qs = stu_qs.filter(dept_id__in=dept_ids)
            # self.fields["students"].queryset = stu_qs

        # Populate year_of_study dynamically from Student table
        year_qs = Student.objects.all().values_list('year_of_study', flat=True).distinct().order_by('year_of_study')
        YEAR_CHOICES = [("", "Select Year")] + [(y, y) for y in year_qs if y]
        self.fields['year_of_study'].choices = YEAR_CHOICES

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


class StuModProgForm(forms.Form):
    select_institution = forms.ModelMultipleChoiceField( queryset=Institution.objects.filter(status="onboarded"), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))
    select_domain = forms.ModelMultipleChoiceField(queryset=Industry.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))
    select_department = forms.ModelMultipleChoiceField(queryset=Dept.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))   
    # student_search = forms.CharField(
    #     required=False, 
    #     label="Student Name", 
    #     widget=forms.TextInput(attrs={
    #         "placeholder": "Search students...",
    #         "class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"
    #     })
    # )

    STATUS_CHOICES1 = [
        ("all", "All"),
        ("active", "Active"),
        ("inactive", "Inactive"),
    ]

    status_filter1 = forms.ChoiceField(
        choices=STATUS_CHOICES1,
        widget=forms.RadioSelect,
        required=False,
        initial="all",
    )

    STATUS_CHOICES2 = [
        ("all", "All"),
        ("expired", "Expired"),
        ("not_expired", "Not Expired"),
    ]

    status_filter2 = forms.ChoiceField(
        choices=STATUS_CHOICES2,
        widget=forms.RadioSelect,
        required=False,
        initial="all",
    )

    year_of_study = forms.MultipleChoiceField(
        choices=[],
        required=False,
        label="Year of Study",
        widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"})
    )

    date_filter = forms.DateField(
        label="Select Date", 
        required=False,
        widget=forms.DateInput(attrs={
            "type": "date",
            "class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"
        }),
        initial=datetime.now().date()
    )
    
    # students = forms.ModelMultipleChoiceField(
    #     queryset=Student.objects.none(), required=False
    # )

    def __init__(self, *args, **kwargs):
        inst_id = None
        dom_id = None
        if "institution" in kwargs:
            inst_id = kwargs.pop("institution")
        if "domain" in kwargs:    
            dom_id = kwargs.pop("domain")


        # data owner check
        inst_ids = kwargs.pop("inst_ids")
        dept_ids = kwargs.pop("dept_ids")
        limit_inst = kwargs.pop("limit_inst")
        limit_dept = kwargs.pop("limit_dept")

        super().__init__(*args, **kwargs)
        domains_qs = Industry.objects.all()
        dept_qs = Dept.objects.all()

        if limit_inst:
            inst_qs = self.fields["select_institution"].queryset
            inst_qs = inst_qs.filter(id__in=inst_ids)
            self.fields["select_institution"].queryset = inst_qs

        if inst_id and dom_id:
            domains_qs = Industry.objects.filter(institution__in=inst_id)
            dept_qs = Dept.objects.filter(institution_id__in=inst_id, domain_id__in=dom_id)

            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)
            
        elif inst_id:
            dept_qs = Dept.objects.filter(institution_id__in=inst_id)
            domains_qs = Industry.objects.filter(institution__in=inst_id)
            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)
            
        # For Domains
        unique_domain_ids = (
            domains_qs.values('title')
            .annotate(min_id=Min('id'))
            .values_list('min_id', flat=True)
        )
        domains_qs = Industry.objects.filter(id__in=unique_domain_ids)

        # For Departments
        unique_dept_ids = (
            dept_qs.values('title')
            .annotate(min_id=Min('id'))
            .values_list('min_id', flat=True)
        )
        dept_qs = Dept.objects.filter(id__in=unique_dept_ids)

        # Assign to fields
        self.fields["select_domain"].queryset = domains_qs
        self.fields["select_department"].queryset = dept_qs

            # stu_qs = Student.objects.filter(institution_id=inst_id)
            # if limit_dept:
            #     stu_qs = stu_qs.filter(dept_id__in=dept_ids)
            # self.fields["students"].queryset = stu_qs

        # Populate year_of_study dynamically from Student table
        year_qs = Student.objects.all().values_list('year_of_study', flat=True).distinct().order_by('year_of_study')
        YEAR_CHOICES = [(y, y) for y in year_qs if y]
        self.fields['year_of_study'].choices = YEAR_CHOICES

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )

class StuScoreForm(forms.Form):
    # TODO: Define form fields here
    # ✅ New multi-select for column choices
    COLUMN_CHOICES = [
        ("name", "Name"),
        ("roll_number", "Roll Number"),
        ("department", "Department"),
        ("preas", "LPA Pre Assessment"),
        ("m1", "Module 1"),
        ("m2", "Module 2"),
        ("m3", "Module 3"),
        ("m4", "Module 4"),
        ("m5", "Module 5"),
        ("m6", "Module 6"),
        ("m7", "Module 7"),
        ("m8", "Module 8"),
        ("m9", "Module 9"),
        ("m10", "Module 10"),
        ("fas", "Final Assessment"),
        ("postas", "LPA Post Assessment"),
    ]
    Select_columns = forms.MultipleChoiceField(
        choices=COLUMN_CHOICES,
        required=False,
        widget=forms.SelectMultiple(attrs={
            "id": "columns-select",  
            "class": "hidden",  
        }),
    )
    select_institution = forms.ModelMultipleChoiceField( queryset=Institution.objects.filter(status="onboarded"), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))
    select_domain = forms.ModelMultipleChoiceField(queryset=Industry.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))
    select_department = forms.ModelMultipleChoiceField(queryset=Dept.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))   
    student_search = forms.CharField(
        required=False, 
        label="Student Name", 
        widget=forms.TextInput(attrs={
            "placeholder": "Search students...",
            "class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"
        })
    )

    STATUS_CHOICES1 = [
        ("all", "All"),
        ("active", "Active"),
        ("inactive", "Inactive"),
    ]

    status_filter1 = forms.ChoiceField(
        choices=STATUS_CHOICES1,
        widget=forms.RadioSelect,
        required=False,
        initial="all",
    )

    STATUS_CHOICES2 = [
        ("all", "All"),
        ("expired", "Expired"),
        ("not_expired", "Not Expired"),
    ]

    status_filter2 = forms.ChoiceField(
        choices=STATUS_CHOICES2,
        widget=forms.RadioSelect,
        required=False,
        initial="all",
    )

    year_of_study = forms.MultipleChoiceField(
        choices=[],
        required=False,
        label="Year of Study",
        widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))

    include_rw_ls = forms.BooleanField(
        required=False,
        label="RW & LS",
        widget=forms.CheckboxInput(attrs={"class": "h-4 w-4"}),
    )
    
    students = forms.ModelMultipleChoiceField(
        queryset=Student.objects.none(), required=False
    )

    def __init__(self, *args, **kwargs):
        inst_id = None
        dom_id = None
        if "institution" in kwargs:
            inst_id = kwargs.pop("institution")
        if "domain" in kwargs:    
            dom_id = kwargs.pop("domain")


        # data owner check
        inst_ids = kwargs.pop("inst_ids")
        dept_ids = kwargs.pop("dept_ids")
        limit_inst = kwargs.pop("limit_inst")
        limit_dept = kwargs.pop("limit_dept")

        super().__init__(*args, **kwargs)
        domains_qs = Industry.objects.all()
        dept_qs = Dept.objects.all()

        if limit_inst:
            inst_qs = self.fields["select_institution"].queryset
            inst_qs = inst_qs.filter(id__in=inst_ids)
            self.fields["select_institution"].queryset = inst_qs

        if inst_id and dom_id:
            domains_qs = Industry.objects.filter(institution__in=inst_id)
            dept_qs = Dept.objects.filter(institution_id__in=inst_id, domain_id__in=dom_id)

            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)
        elif inst_id:
            dept_qs = Dept.objects.filter(institution_id__in=inst_id)
            domains_qs = Industry.objects.filter(institution__in=inst_id)
            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)

            # stu_qs = Student.objects.filter(institution_id=inst_id)
            # if limit_dept:
            #     stu_qs = stu_qs.filter(dept_id__in=dept_ids)
            # self.fields["students"].queryset = stu_qs
        
        # For Domains
        unique_domain_ids = (
            domains_qs.values('title')
            .annotate(min_id=Min('id'))
            .values_list('min_id', flat=True)
        )
        domains_qs = Industry.objects.filter(id__in=unique_domain_ids)

        # For Departments
        unique_dept_ids = (
            dept_qs.values('title')
            .annotate(min_id=Min('id'))
            .values_list('min_id', flat=True)
        )
        dept_qs = Dept.objects.filter(id__in=unique_dept_ids)

        # Assign to fields
        self.fields["select_domain"].queryset = domains_qs
        self.fields["select_department"].queryset = dept_qs

        # Populate year_of_study dynamically from Student table
        year_qs = Student.objects.all().values_list('year_of_study', flat=True).distinct().order_by('year_of_study')
        YEAR_CHOICES = [(y, y) for y in year_qs if y]
        self.fields['year_of_study'].choices = YEAR_CHOICES

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


def prepare_stu_mas(inst_id, dom_id, dept_id, student_search,stu_ids, inst_ids, dept_ids, limit_inst, limit_dept,status_filter1="all",status_filter2="all",year_of_study=None):
    today = datetime.now().date()
    five_days_ago = datetime.now() - timedelta(days=5)
    qs = Student.objects.filter( institution__status="onboarded").select_related(
        "dept"
    ).prefetch_related(
        "mod_progs",
        "mod_topic_progs"
    )

    if limit_inst:
        qs = qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        qs = qs.filter(dept_id__in=dept_ids)
    if inst_id:
        qs = qs.filter(institution_id__in=inst_id)
    if dept_id:
        qs = qs.filter(dept_id__in=dept_id)
    if dom_id:
        qs = qs.filter(dept__domain_id__in=dom_id)
    if stu_ids:
        qs = qs.filter(id__in=stu_ids)
    if student_search:
        qs = qs.filter(full_name__icontains=student_search)
    
    if status_filter2 == "expired":
        qs = qs.filter(end_dt__lt=today)
    elif status_filter2 == "not_expired":
        qs = qs.filter(end_dt__gte=today)

    if status_filter1 == "active":
        qs = qs.filter(end_dt__gte=today, last_seen__gte=five_days_ago)
    elif status_filter1 == "inactive":
        qs = qs.filter(Q(last_seen__lt=five_days_ago) | Q(last_seen__isnull=True) | Q(start_dt__isnull=True))

    if year_of_study:
        qs = qs.filter(year_of_study__in=year_of_study)

    students_list = []
    module_list = [f"m{i}" for i in range(1, 11)] + ["fas"]

    lpa_post_qs = LpaAssessment.objects.filter(student__in=qs)
    lpa_post_by_student = {lpa.student_id: lpa for lpa in lpa_post_qs}

    lpa_pre_qs = StuPreAssProg.objects.filter(student__in=qs)
    lpa_pre_by_student = {lpa.student_id: lpa for lpa in lpa_pre_qs}

    for s in qs:
        mod_progs_list = list(s.mod_progs.all().order_by('-id'))
        topic_progs_list = list(s.mod_topic_progs.all())

        # ---------------- CURRENT MODULE ----------------
        latest = mod_progs_list[0] if mod_progs_list else None

        if s.paid_ind != "pp":
            current_module = "Registered"
        elif latest and latest.mod_uniq_id:
            mod = re.search(r'\d+', latest.mod_uniq_id)
            current_module = f"Module {int(mod.group())}" if mod else "Course Completed"
        else:
            current_module = "Course Not Started"

        # ---------------- CURRENT MODULE PROGRESS ----------------
        mod_percentage = 0
        if latest and latest.mod_uniq_id:
            match = re.search(r'\d+', latest.mod_uniq_id)
            mod = f"m{match.group()}" if match else "fas"

            mod_progress = [
                p for p in topic_progs_list if mod in (p.mod_uniq_id or "")
            ]

            for mp in mod_progress:
                if int(mp.value) >= int(mod_percentage):
                    mod_percentage = mp.value

        # ---------------- MODULE PROGRESS ----------------
        module_progress = {}

        for mod in module_list:
            mod_progress = [
                p for p in topic_progs_list if mod in (p.mod_uniq_id or "")
            ]

            percentage = 0
            for mp in mod_progress:
                if int(mp.value) >= int(percentage):
                    percentage = mp.value

            module_progress[mod] = "" if int(percentage) == 0 else percentage

        # ---------------- LPA ----------------
        def get_lpa_progress(lpa_record):
            if lpa_record is None:
                return ""
            return 100 if lpa_record.status == "completed" else "inprogress"

        student_data = {
            "name": s.full_name,
            "roll_number": getattr(s, "roll_no", ""),
            "department": s.dept.title if s.dept else "",
            "current_module": current_module,
            "current_module_progress": "" if int(mod_percentage) == 0 else mod_percentage,
            "lpa_pre": get_lpa_progress(lpa_pre_by_student.get(s.id)),
            "lpa_post": get_lpa_progress(lpa_post_by_student.get(s.id)),
        }
 
        # Add all module progresses to student_data
        student_data.update(module_progress)
        students_list.append(student_data)


    return students_list



def prepare_revenue(
    inst_id, dom_id, dept_id, stu_ids, inst_ids, dept_ids, limit_inst, limit_dept
):
    inst_qs = Institution.objects.filter(status="onboarded")
    if limit_inst:
        inst_qs = inst_qs.filter(id__in=inst_ids)

    if inst_id:
        inst_qs = inst_qs.filter(id=inst_id)

    #
    inv_qs = InvoiceApproval.objects.filter(status="onboarded").select_related(
        "institution"
    )
    if limit_inst:
        inv_qs = inv_qs.filter(institution_id__in=inst_ids)

    if inst_id:
        inv_qs = inv_qs.filter(institution_id=inst_id)

    if dept_id:
        inv_qs = inv_qs.filter(dept_id=dept_id)

    if dom_id:
        inv_qs = inv_qs.filter(dept__domain_id=dom_id)

    inst_inv = collections.defaultdict(int)
    for inv in inv_qs:
        inst_inv[inv.institution_id] += inv.amount
    #
    # in razorpay --amount is in paise --so div by 100
    ord_qs = (
        Order.objects.filter(
            student__institution__status="onboarded", student__paid_ind="pp"
        )
        .select_related("student")
        .select_related("student__institution")
    )
    if limit_inst:
        ord_qs = ord_qs.filter(student__institution_id__in=inst_ids)

    if inst_id:
        ord_qs = ord_qs.filter(student__institution_id=inst_id)

    if dept_id:
        ord_qs = ord_qs.filter(student__dept_id=dept_id)
    if dom_id:
        ord_qs = ord_qs.filter(student__dept__domain_id=dom_id)

    for o in ord_qs:
        if o.pg_order_resp and o.pg_order_resp.get("status", "") == "created":
            inst_inv[o.student.institution_id] += o.pg_order_resp.get(
                "amount", 0
            ) / decimal.Decimal("100")

    #
    inst_rev = []

    for inst in inst_qs:
        rev = inst_inv.get(inst.id, decimal.Decimal(0))

        inst_rev.append({"id": inst.id, "title": inst.title, "revenue": rev})

    return inst_rev


def prepare_revenue_by_dept(
    inst_id, dom_id, dept_id, stu_ids, inst_ids, dept_ids, limit_inst, limit_dept
):
    dept_qs = Dept.objects.filter(institution__status="onboarded").select_related(
        "institution"
    )
    if limit_inst:
        dept_qs = dept_qs.filter(institution_id__in=inst_ids)

    if inst_id:
        dept_qs = dept_qs.filter(institution_id=inst_id)

    if limit_dept:
        dept_qs = dept_qs.filter(id__in=dept_ids)

    if dept_id:
        dept_qs = dept_qs.filter(id=dept_id)

    #
    inv_qs = InvoiceApproval.objects.filter(status="onboarded").select_related("dept")
    if limit_inst:
        inv_qs = inv_qs.filter(institution_id__in=inst_ids)

    if inst_id:
        inv_qs = inv_qs.filter(institution_id=inst_id)

    if limit_dept:
        inv_qs = inv_qs.filter(dept_id__in=dept_ids)

    if dept_id:
        inv_qs = inv_qs.filter(dept_id=dept_id)

    if dom_id:
        inv_qs = inv_qs.filter(dept__domain_id=dom_id)

    dept_inv = collections.defaultdict(int)
    for inv in inv_qs:
        dept_inv[inv.dept_id] += inv.amount

    #
    # in razorpay --amount is in paise --so div by 100
    ord_qs = (
        Order.objects.filter(
            student__institution__status="onboarded", student__paid_ind="pp"
        )
        .select_related("student")
        .select_related("student__institution")
    )
    if limit_inst:
        ord_qs = ord_qs.filter(student__institution_id__in=inst_ids)

    if inst_id:
        ord_qs = ord_qs.filter(student__institution_id=inst_id)

    if dept_id:
        ord_qs = ord_qs.filter(student__dept_id=dept_id)
    if dom_id:
        ord_qs = ord_qs.filter(student__dept__domain_id=dom_id)

    for o in ord_qs:
        if o.pg_order_resp and o.pg_order_resp.get("status", "") == "created":
            dept_inv[o.student.dept_id] += o.pg_order_resp.get(
                "amount", 0
            ) / decimal.Decimal("100")

    #
    dept_rev = []

    for dept in dept_qs:
        rev = dept_inv.get(dept.id, decimal.Decimal(0))

        dept_rev.append(
            {
                "id": dept.id,
                "inst_title": dept.institution.title,
                "title": dept.title,
                "revenue": rev,
            }
        )

    return dept_rev


def prepare_revenue_by_domain(
    inst_id, dom_id, dept_id, stu_ids, inst_ids, dept_ids, limit_inst, limit_dept
):
    dom_qs = Industry.objects.all()
    if dom_id:
        dom_qs = dom_qs.filter(id=dom_id)
    # if limit_inst:
    #     dept_qs = dept_qs.filter(institution_id__in=inst_ids)
    # if inst_id:
    #     dept_qs = dept_qs.filter(institution_id=inst_id)
    # if limit_dept:
    #     dept_qs = dept_qs.filter(id__in=dept_ids)
    # if dept_id:
    #     dept_qs = dept_qs.filter(id=dept_id)

    #
    inv_qs = InvoiceApproval.objects.filter(status="onboarded").select_related(
        "dept__domain"
    )
    if limit_inst:
        inv_qs = inv_qs.filter(institution_id__in=inst_ids)

    if inst_id:
        inv_qs = inv_qs.filter(institution_id=inst_id)

    if limit_dept:
        inv_qs = inv_qs.filter(dept_id__in=dept_ids)

    if dept_id:
        inv_qs = inv_qs.filter(dept_id=dept_id)

    if dom_id:
        inv_qs = inv_qs.filter(dept__domain_id=dom_id)

    dept_inv = collections.defaultdict(int)
    for inv in inv_qs:
        dept_inv[inv.dept.domain_id] += inv.amount

    #
    # in razorpay --amount is in paise --so div by 100
    ord_qs = (
        Order.objects.filter(
            student__institution__status="onboarded", student__paid_ind="pp"
        )
        .select_related("student")
        .select_related("student__dept__domain")
        .select_related("student__institution")
    )
    if limit_inst:
        ord_qs = ord_qs.filter(student__institution_id__in=inst_ids)

    if inst_id:
        ord_qs = ord_qs.filter(student__institution_id=inst_id)
    if dept_id:
        ord_qs = ord_qs.filter(student__dept_id=dept_id)
    if dom_id:
        ord_qs = ord_qs.filter(student__dept__domain_id=dom_id)

    for o in ord_qs:
        if o.pg_order_resp and o.pg_order_resp.get("status", "") == "created":
            dept_inv[o.student.dept.domain_id] += o.pg_order_resp.get(
                "amount", 0
            ) / decimal.Decimal("100")

    #
    dept_rev = []

    for dom in dom_qs:
        rev = dept_inv.get(dom.id, decimal.Decimal(0))

        dept_rev.append(
            {
                "id": dom.id,
                "title": dom.title,
                "revenue": rev,
            }
        )

    return dept_rev


def flatten(xss):
    return [x for xs in xss for x in xs]


@permission_required("org.view_institution", raise_exception=True)
@login_required
def inst_rev_report(request):
    #
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    user_role_set = set(request.user.groups.values_list("name", flat=True))
    revenue_role_set = set(["super_admin", "finance", "sales", "sales_external"])
    show_revenue = user_role_set & revenue_role_set
    context = {}
    if show_revenue or request.user.is_superuser:
        inst_id = None
        dom_id = None
        dept_id = None
        stu_ids = []

        inst_revs = {}

        if request.method == "POST":
            # this is for chained dropdown
            inst_id = request.POST.get("institution")
            try:
                Institution.objects.get(pk=inst_id)
            except Exception as e:
                inst_id = None
            #
            form = RptParamForm(
                request.POST,
                institution=inst_id,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )
            if form.is_valid():
                cd = form.cleaned_data

                dom = cd.get("domain")
                dept = cd.get("dept")
                students = cd.get("students")
                if dom:
                    dom_id = dom.id

                if dept:
                    dept_id = dept.id

                if students:
                    stu_ids = [s.id for s in students]

                inst_revs = prepare_revenue(
                    inst_id,
                    dom_id,
                    dept_id,
                    stu_ids,
                    inst_ids=inst_ids,
                    dept_ids=dept_ids,
                    limit_inst=limit_inst,
                    limit_dept=limit_dept,
                )

                if request.POST.get("submit", "search") == "Download":

                    def get_header_row(scores):
                        # row1 = ["Student"] + flatten(
                        #     [
                        #         (mod.upper(), mod.upper(), mod.upper())
                        #         for mod in scores.get("uniq_mods", [])
                        #     ]
                        # )

                        # row2 = [""] + flatten(
                        #     [("RW", "LS", "") for mod in scores.get("uniq_mods", [])]
                        # )

                        # return [row1, row2]

                        return [["Institution", "Revenue"]]

                    def get_row(score):
                        # row = [score.get("full_name")] + flatten(
                        #     [
                        #         (
                        #             try_get(s, ["prog", "rwscore"]),
                        #             try_get(s, ["prog", "lsscore"]),
                        #             try_get(s, ["prog", "score"]),
                        #         )
                        #         for s in score.get("reorder_scores", [])
                        #     ]
                        # )

                        return [score.get("title"), score.get("revenue")]

                    return download_csv(
                        {"scores": inst_revs}, "inst_revenue", get_header_row, get_row
                    )

            else:
                pass

        else:
            form = RptParamForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

        context = {"curr_tab": "inst_rev_report", "form": form}
        context.update({"inst_revs": inst_revs})
        # context.update()
    return render(request, "org/revenue_report.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def dept_rev_report(request):
    #
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    user_role_set = set(request.user.groups.values_list("name", flat=True))
    revenue_role_set = set(["super_admin", "finance", "sales", "sales_external"])
    show_revenue = user_role_set & revenue_role_set
    context = {}
    if show_revenue or request.user.is_superuser:
        inst_id = None
        dom_id = None
        dept_id = None
        stu_ids = []

        inst_revs = {}

        if request.method == "POST":
            # this is for chained dropdown
            inst_id = request.POST.get("institution")
            try:
                Institution.objects.get(pk=inst_id)
            except Exception as e:
                inst_id = None
            #
            form = RptParamForm(
                request.POST,
                institution=inst_id,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )
            if form.is_valid():
                cd = form.cleaned_data

                dom = cd.get("domain")
                dept = cd.get("dept")
                students = cd.get("students")
                if dom:
                    dom_id = dom.id

                if dept:
                    dept_id = dept.id

                if students:
                    stu_ids = [s.id for s in students]

                inst_revs = prepare_revenue_by_dept(
                    inst_id,
                    dom_id,
                    dept_id,
                    stu_ids,
                    inst_ids=inst_ids,
                    dept_ids=dept_ids,
                    limit_inst=limit_inst,
                    limit_dept=limit_dept,
                )

                if request.POST.get("submit", "search") == "Download":

                    def get_header_row(scores):
                        # row1 = ["Student"] + flatten(
                        #     [
                        #         (mod.upper(), mod.upper(), mod.upper())
                        #         for mod in scores.get("uniq_mods", [])
                        #     ]
                        # )

                        # row2 = [""] + flatten(
                        #     [("RW", "LS", "") for mod in scores.get("uniq_mods", [])]
                        # )

                        # return [row1, row2]

                        return [["Institution", "Dept", "Revenue"]]

                    def get_row(score):
                        # row = [score.get("full_name")] + flatten(
                        #     [
                        #         (
                        #             try_get(s, ["prog", "rwscore"]),
                        #             try_get(s, ["prog", "lsscore"]),
                        #             try_get(s, ["prog", "score"]),
                        #         )
                        #         for s in score.get("reorder_scores", [])
                        #     ]
                        # )

                        return [
                            score.get("inst_title"),
                            score.get("title"),
                            score.get("revenue"),
                        ]

                    return download_csv(
                        {"scores": inst_revs}, "dept_revenue", get_header_row, get_row
                    )

            else:
                pass

        else:
            form = RptParamForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

        context = {"curr_tab": "dept_rev_report", "form": form}
        context.update({"inst_revs": inst_revs})
        # context.update()
    return render(request, "org/dept_revenue_report.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def dom_rev_report(request):
    #
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    user_role_set = set(request.user.groups.values_list("name", flat=True))
    revenue_role_set = set(["super_admin", "finance", "sales", "sales_external"])
    show_revenue = user_role_set & revenue_role_set
    context = {}
    if show_revenue or request.user.is_superuser:
        inst_id = None
        dom_id = None
        dept_id = None
        stu_ids = []

        inst_revs = {}

        if request.method == "POST":
            # this is for chained dropdown
            inst_id = request.POST.get("institution")
            try:
                Institution.objects.get(pk=inst_id)
            except Exception as e:
                inst_id = None
            #
            form = RptParamForm(
                request.POST,
                institution=inst_id,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )
            if form.is_valid():
                cd = form.cleaned_data

                dom = cd.get("domain")
                dept = cd.get("dept")
                students = cd.get("students")
                if dom:
                    dom_id = dom.id

                if dept:
                    dept_id = dept.id

                if students:
                    stu_ids = [s.id for s in students]

                inst_revs = prepare_revenue_by_domain(
                    inst_id,
                    dom_id,
                    dept_id,
                    stu_ids,
                    inst_ids=inst_ids,
                    dept_ids=dept_ids,
                    limit_inst=limit_inst,
                    limit_dept=limit_dept,
                )

                if request.POST.get("submit", "search") == "Download":

                    def get_header_row(scores):
                        # row1 = ["Student"] + flatten(
                        #     [
                        #         (mod.upper(), mod.upper(), mod.upper())
                        #         for mod in scores.get("uniq_mods", [])
                        #     ]
                        # )

                        # row2 = [""] + flatten(
                        #     [("RW", "LS", "") for mod in scores.get("uniq_mods", [])]
                        # )

                        # return [row1, row2]

                        return [["Domain", "Revenue"]]

                    def get_row(score):
                        # row = [score.get("full_name")] + flatten(
                        #     [
                        #         (
                        #             try_get(s, ["prog", "rwscore"]),
                        #             try_get(s, ["prog", "lsscore"]),
                        #             try_get(s, ["prog", "score"]),
                        #         )
                        #         for s in score.get("reorder_scores", [])
                        #     ]
                        # )

                        return [score.get("title"), score.get("revenue")]

                    return download_csv(
                        {"scores": inst_revs}, "dom_revenue", get_header_row, get_row
                    )

            else:
                pass

        else:
            form = RptParamForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

        context = {"curr_tab": "dom_rev_report", "form": form}
        context.update({"inst_revs": inst_revs})
        # context.update()
    return render(request, "org/dom_revenue_report.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def stu_mas_report(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    inst_id = None
    dom_id = None
    dept_id = None
    stu_ids = []

    selected_columns = []
    students_data = []
    table_data = [] 
    scores = {}
    rollup_table = None
    view_mode = False
    rollup_error=""

    if request.method == "POST":
        action = request.POST.get("submit")
        if action == "Clear Filters":
            selected_columns = request.POST.getlist("Select_columns", [])
            form = StuAssessScoreForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
                initial={"Select_columns": selected_columns},
            )
            students_data = prepare_stu_mas(
                inst_id,
                dom_id,
                dept_id,
                "",
                [],
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
                status_filter1="all",
                status_filter2="all",
            )

            table_data = []
            for stu in students_data:
                row = [stu.get(col, "") for col in selected_columns]
                table_data.append(row)
        elif action == "Clear All Columns":
            form = StuAssessScoreForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )
            selected_columns = []
            students_data = []
            table_data = []
        else:
            inst_id = request.POST.getlist("select_institution")
            dom_id = request.POST.getlist("select_domain")
            dept_id = request.POST.getlist("select_department")
            student_search = request.POST.get("student_search", "").strip()
            status_filter1 = request.POST.get("status_filter1", "all")
            status_filter2 = request.POST.get("status_filter2", "all")
            year_of_study = request.POST.getlist("year_of_study",None)
            student_ids = request.POST.getlist("students")
            view_mode = request.POST.get("view_mode", False)

            form = StuAssessScoreForm(
                request.POST,
                institution=inst_id,
                domain=dom_id,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

            if form.is_valid():
                cd = form.cleaned_data

                dom = cd.get("select_domain")
                dept = cd.get("select_department")
                students = cd.get("students")
                selected_columns = cd.get("Select_columns", [])

                # EXPAND DEPARTMENT IDS (based on title)
                dom_id = []
                if dom:
                    selected_titles = [d.title for d in dom]

                    filter_kwargs = {"title__in": selected_titles}
                    if inst_id:
                        filter_kwargs["institution__in"] = inst_id

                    dom_id = list(
                        Industry.objects.filter(**filter_kwargs)
                        .values_list("id", flat=True)
                    )


                dept_id = []
                if dept:
                    selected_titles = [d.title for d in dept]

                    filter_kwargs = {"title__in": selected_titles}
                    if inst_id:
                        filter_kwargs["institution_id__in"] = inst_id

                    dept_id = list(
                        Dept.objects.filter(**filter_kwargs)
                        .values_list("id", flat=True)
                    )

                if students:
                    stu_ids = [s.id for s in students]

                students_data = prepare_stu_mas(
                    inst_id,
                    dom_id,
                    dept_id,
                    student_search,
                    stu_ids,
                    inst_ids=inst_ids,
                    dept_ids=dept_ids,
                    limit_inst=limit_inst,
                    limit_dept=limit_dept,
                    status_filter1=status_filter1,
                    status_filter2=status_filter2,
                    year_of_study=year_of_study
                )
                for stu in students_data:
                    row = []
                    for col in selected_columns:
                        row.append(stu.get(col, ""))
                    table_data.append(row)
                
                request.session["inactive_students_data"] = make_json_safe(students_data)

                DATE_COLUMNS = {"start_date", "expiry_date", "login"}
                has_date_column = any(col in DATE_COLUMNS for col in selected_columns)

                if view_mode:
                    rollup_table = generate_rollup_table(students_data, selected_columns)
                else:
                    rollup_table = None

                if request.POST.get("submit", "search") == "Download CSV":

                    if view_mode and rollup_table:
                        def get_header_row(_):
                            return [rollup_table[0]]

                        def get_row(row):
                            return row

                        return download_csv(rollup_table[1:], "stu_progress", get_header_row, get_row)
                    else:
                        def get_header_row(students_data):
                            row = []
                            for col in selected_columns:
                                row.append(dict(StuAssessScoreForm.COLUMN_CHOICES).get(col, col))
                            return [row]

                        def get_row(stu):
                            row = []
                            for col in selected_columns:
                                row.append(stu.get(col, ""))
                            return row

                        return download_csv(students_data, "stu_progress", get_header_row, get_row)
                elif request.POST.get("submit") == "Export PDF":
                    buffer = BytesIO()
                    doc = SimpleDocTemplate(
                        buffer,
                        pagesize=landscape(A4),
                        rightMargin=20,
                        leftMargin=20,
                        topMargin=30,
                        bottomMargin=30,
                    )
                    elements = []

                    styles = getSampleStyleSheet()

                    # 🔹 Define a smaller style for table content
                    small_style = styles["Normal"]
                    small_style.fontSize = 8
                    small_style.leading = 10   # line height

                    elements.append(Paragraph("Students Progress Report", styles["Title"]))
                    elements.append(Spacer(1, 20))

                    # Build header + rows
                    if view_mode and rollup_table:
                        header_row = [
                            Paragraph(str(col), styles["Heading5"])
                            for col in rollup_table[0]
                        ]

                        # Rows
                        data_rows = [
                            [Paragraph(str(cell), small_style) for cell in row]
                            for row in rollup_table[1:]
                        ]
                    else:
                        header_row = [Paragraph(dict(StuAssessScoreForm.COLUMN_CHOICES).get(col, col), styles["Heading5"]) for col in selected_columns]
                        data_rows = [
                            [Paragraph(str(stu.get(col, "")), small_style) for col in selected_columns]
                            for stu in students_data
                        ]

                    table_data = [header_row] + data_rows

                    # 🔹 Calculate available width
                    page_width, page_height = landscape(A4)
                    available_width = page_width - doc.leftMargin - doc.rightMargin
                    col_count = len(header_row) if header_row else 1
                    col_widths = [available_width / col_count] * col_count

                    # 🔹 Create table with repeat header rows
                    table = Table(table_data, colWidths=col_widths, repeatRows=1)

                    # 🔹 Styling
                    table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 1), (-1, -1), 8),  # reduce font size for content
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ]))

                    elements.append(table)

                    doc.build(elements)
                    pdf = buffer.getvalue()
                    buffer.close()

                    response = HttpResponse(content_type="application/pdf")
                    response["Content-Disposition"] = 'attachment; filename="student_report.pdf"'
                    response.write(pdf)
                    return response

    else:
        form = StuAssessScoreForm(
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )

    context = {
        "curr_tab": "stu_mas_report",
        "form": form,
        "selected_columns": selected_columns,
        "students_data": students_data,
        "table_data": table_data, 
        "rollup_table": rollup_table,
        "view_mode" : view_mode,
    }
    return render(request, "org/stu_mas_report.html", context)



def prepare_stu_mod_progress(inst_id, dom_id, dept_id, stu_ids, inst_ids, dept_ids, limit_inst, limit_dept, status_filter1="all",status_filter2="all",year_of_study=None,selected_date=None):
    today = datetime.now().date()
    five_days_ago = datetime.now() - timedelta(days=5)
    qs = Student.objects.filter(paid_ind="pp", institution__status="onboarded")
    if selected_date:
        qs = qs.filter(start_dt__lte=selected_date)

    if limit_inst:
        qs = qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        qs = qs.filter(dept_id__in=dept_ids)
    if inst_id:
        qs = qs.filter(institution_id__in=inst_id)
    if dom_id:
        qs = qs.filter(dept__domain_id__in=dom_id)
    if dept_id:
        qs = qs.filter(dept_id__in=dept_id)
    if stu_ids:
        qs = qs.filter(id__in=stu_ids)

    if status_filter2 == "expired":
        qs = qs.filter(end_dt__lt=today)
    elif status_filter2 == "not_expired":
        qs = qs.filter(end_dt__gte=today)

    if status_filter1 == "active":
        qs = qs.filter(end_dt__gte=today, last_seen__gte=five_days_ago)
    elif status_filter1 == "inactive":
        qs = qs.filter(Q(last_seen__lt=five_days_ago) | Q(last_seen__isnull=True) | Q(start_dt__isnull=True))

    if year_of_study:
        qs = qs.filter(year_of_study__in=year_of_study)


    total_students = qs.count()
    modules = [f"module-{i}" for i in range(1, 11)] + ["final assessment"]
    table_data = []

    # Total students enrolled row
    table_data.append({"module": "Total Students Enrolled", "status": None, "count": total_students, "bg_module": "", "bg_row": "bg-pink-100","colspan": 2})

    # Empty row after total students
    table_data.append({"module": "", "status": "", "count": "", "bg_module": ""})

    # LPA Pre-Assessment
    completed_qs = qs.filter(
        stu_pre_ass_prog__status = "completed"
    ).distinct()
    completed_count = completed_qs.count()

    inprogress_qs = qs.filter(
        stu_pre_ass_prog__status = "in_progress"
    ).distinct()
    inprogress_count = inprogress_qs.count()

    yet_to_start_count = qs.exclude(
        id__in = completed_qs
    ).exclude(
        id__in = inprogress_qs
    ).count()

    table_data.append({"module": "LPA Pre Assessment", "status": "yet to start", "count": yet_to_start_count, "bg_module": "bg-green-100", "rowspan": 3,"bg_row": ""})
    table_data.append({"module": None, "status": "inprogress", "count": inprogress_count, "bg_module": "","bg_row": ""})
    table_data.append({"module": None, "status": "completed", "count": completed_count, "bg_module": "","bg_row": ""})
    table_data.append({"module": "", "status": "", "count": "", "bg_module": ""})

    # Modules from 1 to 10 and Final Assessment
    for i, mod in enumerate(modules):
        suffix = f"m{i+1}" if mod != "final assessment" else "fas"

        # Apply date-based filter to module progress if date is selected
        progress_filter = Q(mod_progs__mod_uniq_id__endswith=suffix)
        completed_filter = (
            Q(mod_topic_progs__mod_uniq_id__endswith="fas")
            if mod == "final assessment"
            else Q(mod_topic_progs__topic_uniq_id__endswith=f"m{i+1}as")
        )
        
        if selected_date:
            progress_filter &= Q(mod_progs__created__date__lte=selected_date)
            completed_filter &= Q(mod_topic_progs__created__date__lte=selected_date)

        # Completed students
        completed_qs = qs.filter(completed_filter).distinct()
        completed_count = completed_qs.count()

        # In progress (started but not completed)
        inprogress_qs = qs.filter(progress_filter).distinct().exclude(id__in=completed_qs)
        inprogress_count = inprogress_qs.count()

        # Yet to start (not in progress or completed)
        yet_to_start_count = qs.exclude(id__in=inprogress_qs).exclude(id__in=completed_qs).count()

        # Table data (unchanged)
        table_data.append({"module": mod, "status": "yet to start", "count": yet_to_start_count, "bg_module": "bg-green-100", "rowspan": 3,"bg_row": ""})
        table_data.append({"module": None, "status": "inprogress", "count": inprogress_count, "bg_module": "","bg_row": ""})
        table_data.append({"module": None, "status": "completed", "count": completed_count, "bg_module": "","bg_row": ""})
        table_data.append({"module": "", "status": "", "count": "", "bg_module": ""})

    # LPA Post-Assessment
    completed_qs = qs.filter(
        lpa_assessment__status="completed"
    ).distinct()
    completed_count = completed_qs.count()

    inprogress_qs = qs.filter(
        lpa_assessment__status="in_progress"
    ).exclude(id__in=completed_qs).distinct()
    inprogress_count = inprogress_qs.count()

    yet_to_start_count = qs.exclude(
        id__in=completed_qs
    ).exclude(
        id__in=inprogress_qs
    ).count()

    table_data.append({"module": "LPA Post Assessment", "status": "yet to start", "count": yet_to_start_count, "bg_module": "bg-green-100", "rowspan": 3,"bg_row": ""})
    table_data.append({"module": None, "status": "inprogress", "count": inprogress_count, "bg_module": "","bg_row": ""})
    table_data.append({"module": None, "status": "completed", "count": completed_count, "bg_module": "","bg_row": ""})
    table_data.append({"module": "", "status": "", "count": "", "bg_module": ""})


    return table_data


def prepare_inactive_stu_login(inst_id, dom_id, dept_id, student_search,stu_ids, inst_ids, dept_ids, limit_inst, limit_dept,status_filter1="all",status_filter2="all",year_of_study=None):
    today = datetime.now().date()
    five_days_ago = datetime.now() - timedelta(days=5)
    qs = Student.objects.filter(institution__status="onboarded")

    if limit_inst:
        qs = qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        qs = qs.filter(dept_id__in=dept_ids)
    if inst_id:
        qs = qs.filter(institution_id__in=inst_id)
    if dept_id:
        qs = qs.filter(dept_id__in=dept_id)
    if dom_id:
        qs = qs.filter(dept__domain_id__in=dom_id)
    if stu_ids:
        qs = qs.filter(id__in=stu_ids)
    if student_search:
        qs = qs.filter(full_name__icontains=student_search)
  
    if status_filter2 == "expired":
        qs = qs.filter(end_dt__lt=today)
    elif status_filter2 == "not_expired":
        qs = qs.filter(end_dt__gte=today)

    if status_filter1 == "active":
        qs = qs.filter(end_dt__gte=today, last_seen__gte=five_days_ago)
    elif status_filter1 == "inactive":
        qs = qs.filter(Q(last_seen__lt=five_days_ago) | Q(last_seen__isnull=True) | Q(start_dt__isnull=True))

    if year_of_study:
        qs = qs.filter(year_of_study__in=year_of_study)


    students_list = []
    for s in qs:
        students_list.append({
            "name": s.full_name,
            "roll_number": getattr(s, "roll_no", ""),
            "department": s.dept.title if s.dept else "",
            "year": getattr(s, "year_of_study", ""),
            "registered": "Yes" if s.user_id else "No",
            "paid": "Yes" if s.paid_ind == "pp" else "No",
            "course_started": "Yes" if s.mod_progs.exists() else "No",
            "course_completed": "Yes" if s.mod_topic_progs.filter(topic_uniq_id__endswith="fas").exists() else "No",
            "start_date":getattr(s, "start_dt", ""),
            "expiry_date": s.end_dt,
            "status": "Active" if s.end_dt and s.end_dt >= today else "Expired",
            "login": s.last_seen if s.last_seen else "",
        })

    return students_list


@permission_required("org.view_institution", raise_exception=True)
@login_required
def stu_mod_progress_report(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    inst_id = None
    dom_id = None
    dept_id = None
    selected_date = None
    year_of_study = None
    stu_ids = []

    form = StuModProgForm(
        inst_ids=inst_ids,
        dept_ids=dept_ids,
        limit_inst=limit_inst,
        limit_dept=limit_dept,
    )
    status_filter1 = "all"
    status_filter2 = "all"

    students_data = []
    table_data = [] 
    scores = {}

    if request.method == "POST":
        action = request.POST.get("submit")
        if action == "Clear Filters":
            table_data = prepare_stu_mod_progress(
                    inst_id,
                    dom_id,
                    dept_id,
                    # student_search,
                    stu_ids,
                    "",
                    "",
                    limit_inst=limit_inst,
                    limit_dept=limit_dept,
                    status_filter1="all",
                    status_filter2="all",
                    year_of_study= None,
                    selected_date= None,
                )

        else:
            inst_id = request.POST.getlist("select_institution")
            dom_id = request.POST.getlist("select_domain")
            dept_id = request.POST.getlist("select_department")
            # student_search = request.POST.get("student_search", "").strip()
            status_filter1 = request.POST.get("status_filter1", "all")
            status_filter2 = request.POST.get("status_filter2", "all")
            year_of_study = request.POST.getlist("year_of_study",None)
            selected_date = request.POST.get("date_filter", None)
            # student_ids = request.POST.getlist("students")

            form = StuModProgForm(
                request.POST,
                institution=inst_id,
                domain=dom_id,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

            if form.is_valid():
                cd = form.cleaned_data

                dom = cd.get("select_domain")
                dept = cd.get("select_department")
                students = cd.get("students")
                # selected_columns = cd.get("Select_columns", [])

                # EXPAND DEPARTMENT IDS (based on title)
                dom_id = []
                if dom:
                    selected_titles = [d.title for d in dom]

                    filter_kwargs = {"title__in": selected_titles}
                    if inst_id:
                        filter_kwargs["institution__in"] = inst_id

                    dom_id = list(
                        Industry.objects.filter(**filter_kwargs)
                        .values_list("id", flat=True)
                    )


                dept_id = []
                if dept:
                    selected_titles = [d.title for d in dept]

                    filter_kwargs = {"title__in": selected_titles}
                    if inst_id:
                        filter_kwargs["institution_id__in"] = inst_id

                    dept_id = list(
                        Dept.objects.filter(**filter_kwargs)
                        .values_list("id", flat=True)
                    )
                if students:
                    stu_ids = [s.id for s in students]

                table_data = prepare_stu_mod_progress(
                    inst_id,
                    dom_id,
                    dept_id,
                    # student_search,
                    stu_ids,
                    inst_ids=inst_ids,
                    dept_ids=dept_ids,
                    limit_inst=limit_inst,
                    limit_dept=limit_dept,
                    status_filter1=status_filter1,
                    status_filter2=status_filter2,
                    year_of_study=year_of_study,
                    selected_date=selected_date
                )
                
                if request.POST.get("submit", "search") == "Download CSV":
                    def get_header_row(table_data):
                        return [["Module No.", "Status", "Count"]]

                    def get_row(row):
                        return [
                            row.get("module") if row.get("module") is not None else "",
                            row.get("status"),
                            row.get("count"),
                        ]

                    return download_csv(table_data, f"Module Progress Weekly Update {selected_date}", get_header_row, get_row)
                elif request.POST.get("submit") == "Export PDF":
                    buffer = BytesIO()
                    doc = SimpleDocTemplate(
                        buffer,
                        pagesize=landscape(A4),
                        rightMargin=20,
                        leftMargin=20,
                        topMargin=30,
                        bottomMargin=30,
                    )
                    elements = []

                    styles = getSampleStyleSheet()

                    # 🔹 Define a smaller style for table content
                    small_style = styles["Normal"]
                    small_style.fontSize = 8
                    small_style.leading = 10   # line height

                    elements.append(Paragraph("Students Progress Report", styles["Title"]))
                    elements.append(Spacer(1, 20))

                    # Build header + rows
                    header_row = [Paragraph(h, styles["Heading5"]) for h in ["Module No.", "Status", "Count"]]
                    data_rows = [
                        [
                            Paragraph(str(row.get("module") if row.get("module") is not None else ""), small_style),
                            Paragraph(str(row.get("status")), small_style),
                            Paragraph(str(row.get("count")), small_style)
                        ]
                        for row in table_data
                    ]

                    table_data = [header_row] + data_rows

                    # 🔹 Calculate available width
                    page_width, page_height = landscape(A4)
                    available_width = page_width - doc.leftMargin - doc.rightMargin
                    col_count = len(header_row) if header_row else 1
                    col_widths = [available_width / col_count] * col_count

                    # 🔹 Create table with repeat header rows
                    table = Table(table_data, colWidths=col_widths, repeatRows=1)

                    # 🔹 Styling
                    table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 1), (-1, -1), 8),  # reduce font size for content
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ]))

                    elements.append(table)

                    doc.build(elements)
                    pdf = buffer.getvalue()
                    buffer.close()

                    response = HttpResponse(content_type="application/pdf")
                    response["Content-Disposition"] = 'attachment; filename="student_report.pdf"'
                    response.write(pdf)
                    return response

    else:
        table_data = prepare_stu_mod_progress(
            inst_id,
            dom_id,
            dept_id,
            stu_ids,
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
            status_filter1=status_filter1,
            status_filter2=status_filter2,
        )


    context = {
        "curr_tab": "stu_mod_progress_report",
        "form": form,
        "table_data": table_data,
        "today_date": datetime.now().strftime("%d-%b-%Y"),
    }
    return render(request, "org/stu_mod_progress_report.html", context)

from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from io import BytesIO
from django.http import HttpResponse
from datetime import datetime, timedelta,date

def make_json_safe(data):
    """Convert all date/datetime objects to ISO strings recursively."""
    if isinstance(data, dict):
        return {k: make_json_safe(v) for k, v in data.items()}
    elif isinstance(data, list):
        return [make_json_safe(v) for v in data]
    elif isinstance(data, (date, datetime)):
        return data.isoformat()
    return data

def generate_rollup_table(students_data, selected_columns):
    """
    students_data = list of dicts returned from prepare_inactive_stu_login()
    selected_columns = user-selected columns
    """

    from collections import defaultdict
    

    # Find the first text column (ex: department, domain, year, etc.)
    # This becomes the LEFT SIDE category column
    main_col = selected_columns[0] if selected_columns else None

    if not main_col:
        return []

    # single selected column case
    if len(selected_columns) == 1:
        count_dict = defaultdict(int)

        for stu in students_data:
            val = stu.get(main_col, "-")
            count_dict[val] += 1

        # Build table: header + rows
        header = [main_col, "Count"]
        rows = [header]

        for val, cnt in sorted(count_dict.items()):
            rows.append([val, cnt])

        return rows

    # If there are multiple columns, we will pivot the data
    # Remaining columns become pivot-like rollup columns
    other_cols = selected_columns[1:]

    rollup_dict = defaultdict(lambda: defaultdict(int))

    # Collect unique values per column
    unique_values = {col: set() for col in other_cols}

    for stu in students_data:
        main_value = stu.get(main_col, "-")

        for col in other_cols:
            val = stu.get(col, "-")
            rollup_dict[main_value][(col, val)] += 1
            unique_values[col].add(val)

    # Build header row
    header = [main_col]

    for col in other_cols:
        for val in sorted(unique_values[col], key=lambda col: str(col)):
            if val == "-" or val == "":
                val = "not started"
            header.append(f"{col} - {val}")

    # Build rows
    rows = [header]

    for main_val, details in rollup_dict.items():
        row = [main_val]
        for col in other_cols:
            for val in sorted(unique_values[col], key=lambda col: str(col)):
                row.append(details.get((col, val), 0))
        rows.append(row)

    return rows

@permission_required("org.view_institution", raise_exception=True)
@login_required
def inactive_stu_login_report(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    inst_id = None
    dom_id = None
    dept_id = None
    stu_ids = []

    selected_columns = []
    students_data = []
    table_data = [] 
    scores = {}
    rollup_table = None
    view_mode = False
    rollup_error=""

    if request.method == "POST":
        action = request.POST.get("submit")
        if action == "Clear Filters":
            selected_columns = request.POST.getlist("Select_columns", [])
            form = RptParamForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
                initial={"Select_columns": selected_columns},
            )
            students_data = prepare_inactive_stu_login(
                inst_id,
                dom_id,
                dept_id,
                "",
                [],
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
                status_filter1="all",
                status_filter2="all",
                year_of_study = None,
            )

            table_data = []
            for stu in students_data:
                row = [stu.get(col, "") for col in selected_columns]
                table_data.append(row)
        elif action == "Clear All Columns":
            form = RptParamForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )
            selected_columns = []
            students_data = []
            table_data = []

        else:
            inst_id = request.POST.getlist("select_institution")
            dom_id = request.POST.getlist("select_domain")
            dept_id = request.POST.getlist("select_department")
            student_search = request.POST.get("student_search", "").strip()
            status_filter1 = request.POST.get("status_filter1", "all")
            status_filter2 = request.POST.get("status_filter2", "all")
            year_of_study = request.POST.getlist("year_of_study",None)
            student_ids = request.POST.getlist("students")
            view_mode = request.POST.get("view_mode", False)

            form = RptParamForm(
                request.POST,
                institution=inst_id,
                domain=dom_id,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

            if form.is_valid():
                cd = form.cleaned_data

                dom = cd.get("select_domain")
                dept = cd.get("select_department")
                students = cd.get("students")
                selected_columns = cd.get("Select_columns", [])

                # EXPAND DEPARTMENT IDS (based on title)
                dom_id = []
                if dom:
                    selected_titles = [d.title for d in dom]

                    filter_kwargs = {"title__in": selected_titles}
                    if inst_id:
                        filter_kwargs["institution__in"] = inst_id

                    dom_id = list(
                        Industry.objects.filter(**filter_kwargs)
                        .values_list("id", flat=True)
                    )

                
                dept_id = []
                if dept:
                    selected_titles = [d.title for d in dept]

                    filter_kwargs = {"title__in": selected_titles}
                    if inst_id:
                        filter_kwargs["institution_id__in"] = inst_id

                    dept_id = list(
                        Dept.objects.filter(**filter_kwargs)
                        .values_list("id", flat=True)
                    )
                if students:
                    stu_ids = [s.id for s in students]

                students_data = prepare_inactive_stu_login(
                    inst_id,
                    dom_id,
                    dept_id,
                    student_search,
                    stu_ids,
                    inst_ids=inst_ids,
                    dept_ids=dept_ids,
                    limit_inst=limit_inst,
                    limit_dept=limit_dept,
                    status_filter1=status_filter1,
                    status_filter2=status_filter2,
                    year_of_study=year_of_study
                )
                for stu in students_data:
                    row = []
                    for col in selected_columns:
                        row.append(stu.get(col, ""))
                    table_data.append(row)

                request.session["inactive_students_data"] = make_json_safe(students_data)

                DATE_COLUMNS = {"start_date", "expiry_date", "login"}
                has_date_column = any(col in DATE_COLUMNS for col in selected_columns)

                if view_mode and has_date_column:
                    # Send flag to template
                    rollup_error = "Rollup is not supported for date-related fields."
                    rollup_table = None
                    view_mode = False 
                elif view_mode:
                    rollup_error = ""
                    rollup_table = generate_rollup_table(students_data, selected_columns)
                else:
                    rollup_error = ""
                    rollup_table = None

                if request.POST.get("submit", "search") == "Download CSV":

                    if view_mode and rollup_table:
                        def get_header_row(_):
                            return [rollup_table[0]]

                        def get_row(row):
                            return row

                        return download_csv(rollup_table[1:], "stu_login", get_header_row, get_row)
                    else:

                        def get_header_row(students_data):
                            row = []
                            for col in selected_columns:
                                row.append(dict(RptParamForm.COLUMN_CHOICES).get(col, col))
                            return [row]

                        def get_row(stu):
                            row = []
                            for col in selected_columns:
                                row.append(stu.get(col, ""))
                            return row

                        return download_csv(students_data, "stu_login", get_header_row, get_row)
                elif request.POST.get("submit") == "Export PDF":
                    buffer = BytesIO()
                    doc = SimpleDocTemplate(
                        buffer,
                        pagesize=landscape(A4),
                        rightMargin=20,
                        leftMargin=20,
                        topMargin=30,
                        bottomMargin=30,
                    )
                    elements = []

                    styles = getSampleStyleSheet()

                    # 🔹 Define a smaller style for table content
                    small_style = styles["Normal"]
                    small_style.fontSize = 8
                    small_style.leading = 10   # line height

                    elements.append(Paragraph("Student Login Status Report", styles["Title"]))
                    elements.append(Spacer(1, 20))

                    # Build header + rows
                    if view_mode and rollup_table:
                        header_row = [
                            Paragraph(str(col), styles["Heading5"])
                            for col in rollup_table[0]
                        ]

                        # Rows
                        data_rows = [
                            [Paragraph(str(cell), small_style) for cell in row]
                            for row in rollup_table[1:]
                        ]
                    else:
                        header_row = [Paragraph(dict(RptParamForm.COLUMN_CHOICES).get(col, col), styles["Heading5"]) for col in selected_columns]
                        data_rows = [
                            [Paragraph(str(stu.get(col, "")), small_style) for col in selected_columns]
                            for stu in students_data
                        ]

                    table_data = [header_row] + data_rows

                    # 🔹 Calculate available width
                    page_width, page_height = landscape(A4)
                    available_width = page_width - doc.leftMargin - doc.rightMargin
                    col_count = len(header_row) if header_row else 1
                    col_widths = [available_width / col_count] * col_count

                    # 🔹 Create table with repeat header rows
                    table = Table(table_data, colWidths=col_widths, repeatRows=1)

                    # 🔹 Styling
                    table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 1), (-1, -1), 8),  # reduce font size for content
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ]))

                    elements.append(table)

                    doc.build(elements)
                    pdf = buffer.getvalue()
                    buffer.close()

                    response = HttpResponse(content_type="application/pdf")
                    response["Content-Disposition"] = 'attachment; filename="student_report.pdf"'
                    response.write(pdf)
                    return response

    else:
        form = RptParamForm(
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )

    context = {
        "curr_tab": "inactive_stu_login_report",
        "form": form,
        "selected_columns": selected_columns,
        "students_data": students_data,
        "table_data": table_data, 
        "rollup_table": rollup_table,
        "view_mode" : view_mode,
        "rollup_error": rollup_error if 'rollup_error' in locals() else "",
    }
    return render(request, "org/stu_login_report.html", context)


def prepare_stu_score_report(inst_id, dom_id, dept_id, student_search,stu_ids, inst_ids, dept_ids, limit_inst, limit_dept,status_filter1="all",status_filter2="all",year_of_study=None,split_rw_ls=False):
    today = datetime.now().date()
    five_days_ago = datetime.now() - timedelta(days=5)
    qs = Student.objects.filter(paid_ind="pp", institution__status="onboarded").select_related(
        "dept", "institution"
    ).prefetch_related(
        "mod_topic_progs",
        "pre_ass_lsrw_scores",
        "lpa_lsrw_scores"
    )

    if limit_inst:
        qs = qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        qs = qs.filter(dept_id__in=dept_ids)
    if inst_id:
        qs = qs.filter(institution_id__in=inst_id)
    if dept_id:
        qs = qs.filter(dept_id__in=dept_id)
    if dom_id:
        qs = qs.filter(dept__domain_id__in=dom_id)
    if stu_ids:
        qs = qs.filter(id__in=stu_ids)
    if student_search:
        qs = qs.filter(full_name__icontains=student_search)
    
    if status_filter2 == "expired":
        qs = qs.filter(end_dt__lt=today)
    elif status_filter2 == "not_expired":
        qs = qs.filter(end_dt__gte=today)

    if status_filter1 == "active":
        qs = qs.filter(end_dt__gte=today, last_seen__gte=five_days_ago)
    elif status_filter1 == "inactive":
        qs = qs.filter(Q(last_seen__lt=five_days_ago) | Q(last_seen__isnull=True) | Q(start_dt__isnull=True))

    if year_of_study:
        qs = qs.filter(year_of_study__in=year_of_study)

    students_list = []
    # define the suffixes you care about
    module_suffixes = ["m1as", "m2as", "m3as", "m4as", "m5as","m6as", "m7as", "m8as", "m9as", "m10as", "fas"]
    # def get_current_module(student):
    #     latest = student.mod_progs.filter(
    #         topic_uniq_id__isnull=False
    #     ).order_by("-created").first()

    #     if latest and latest.mod_uniq_id:
    #         mod = re.search(r'\d+',latest.mod_uniq_id)
    #         if mod:
    #             return f"Module {int(mod.group())}"
    #         else:
    #             return "Final Assessment"
    #     else:
    #         return "Course not started"
            

    for s in qs:
        topic_progs = list(s.mod_topic_progs.all())
        preas_list = list(s.pre_ass_lsrw_scores.all())
        postas_list = list(s.lpa_lsrw_scores.all())

        student_data = {
            "name": s.full_name,
            "roll_number": getattr(s, "roll_no", ""),
            "department": s.dept.title if s.dept else "",
        }

        # LPA- Pre Assessment
        preas_obj = preas_list[0] if preas_list else None
        preas_key = "preas"
        lscore = sscore = rscore = wscore = overallscore = cefr_grade = ""
        if preas_obj:
            lscore = preas_obj.listening_score
            sscore = preas_obj.speaking_score
            rscore = preas_obj.reading_score
            wscore = preas_obj.writing_score
            overallscore = preas_obj.overall_score
            cefr_grade = preas_obj.cefr_grade

        if split_rw_ls:
            if preas_obj:
                ls_score = (lscore * Decimal("0.38")) + (sscore * Decimal("0.31"))
                rw_score = (rscore * Decimal("0.12")) + (wscore * Decimal("0.19"))
            else:
                ls_score = rw_score = ""

            student_data.update({
                f"{preas_key}_RW": rw_score,
                f"{preas_key}_LS": ls_score,
                f"{preas_key}_Total": f"{overallscore} - {cefr_grade}" if (overallscore and cefr_grade) else "",
            })
        else:
            student_data[preas_key] = f"{overallscore} - {cefr_grade}" if (overallscore and cefr_grade) else ""
        
        # Modules from M1 to M10 and Fas
        for suffix in module_suffixes:
            prog = next(
                (p for p in topic_progs if p.topic_uniq_id and p.topic_uniq_id.endswith(suffix)),
                None
            )
            total_score = prog.score if prog else ""
            rw_score = prog.rwscore if prog else ""
            ls_score = prog.lsscore if prog else ""

            if split_rw_ls:
                key_base = suffix.replace("as", "") if suffix != "fas" else "fas"
                student_data[f"{key_base}_RW"] = rw_score
                student_data[f"{key_base}_LS"] = ls_score
                student_data[f"{key_base}_Total"] = total_score
            else:
                key = suffix.replace("as", "") if suffix != "fas" else "fas"
                student_data[key] = total_score
        
        # LPA- Post Assessment
        postas_obj = postas_list[0] if postas_list else None
        postas_key = "postas"
        lscore = sscore = rscore = wscore = overallscore = cefr_grade = ""
        if postas_obj:
            lscore = postas_obj.listening_score
            sscore = postas_obj.speaking_score
            rscore = postas_obj.reading_score
            wscore = postas_obj.writing_score
            overallscore = postas_obj.overall_score
            cefr_grade = postas_obj.cefr_grade

        if split_rw_ls:
            if postas_obj:
                ls_score = (lscore * Decimal("0.38")) + (sscore * Decimal("0.31"))
                rw_score = (rscore * Decimal("0.12")) + (wscore * Decimal("0.19"))
            else:
                ls_score = rw_score = ""

            student_data.update({
                f"{postas_key}_RW": rw_score,
                f"{postas_key}_LS": ls_score,
                f"{postas_key}_Total": f"{overallscore} - {cefr_grade}" if (overallscore and cefr_grade) else ""
            })
        else:
            student_data[postas_key] = f"{overallscore} - {cefr_grade}" if (overallscore and cefr_grade) else ""

        students_list.append(student_data)


    return students_list



def prepare_stu_time_taken_report(inst_id, dom_id, dept_id, student_search,stu_ids, inst_ids, dept_ids, limit_inst, limit_dept,status_filter1="all",status_filter2="all",year_of_study=None):
    today = datetime.now().date()
    five_days_ago = datetime.now() - timedelta(days=5)
    qs = Student.objects.filter( institution__status="onboarded")

    if limit_inst:
        qs = qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        qs = qs.filter(dept_id__in=dept_ids)
    if inst_id:
        qs = qs.filter(institution_id=inst_id)
    if dept_id:
        qs = qs.filter(dept_id=dept_id)
    if dom_id:
        qs = qs.filter(dept__domain_id=dom_id)
    if stu_ids:
        qs = qs.filter(id__in=stu_ids)
    if student_search:
        qs = qs.filter(full_name__icontains=student_search)
    
    if status_filter2 == "expired":
        qs = qs.filter(end_dt__lt=today)
    elif status_filter2 == "not_expired":
        qs = qs.filter(end_dt__gte=today)

    if status_filter1 == "active":
        qs = qs.filter(end_dt__gte=today, last_seen__gte=five_days_ago)
    elif status_filter1 == "inactive":
        qs = qs.filter(Q(last_seen__lt=five_days_ago) | Q(last_seen__isnull=True) | Q(start_dt__isnull=True))

    if year_of_study:
        qs = qs.filter(year_of_study=year_of_study)

    students_list = []
    # modules to consider (m1..m10 + final assessment 'fas')
    module_list = [f"m{i}" for i in range(1, 11)] + ["fas"]

    for s in qs:
        student_data = {
            "name": s.full_name,
            "roll_number": getattr(s, "roll_no", ""),
            "department": s.dept.title if s.dept else "",
        }

        # --- New: add time_taken (hours) and attempts for each module ---
        for mod in module_list:
            time_key = f"{mod}_time_taken"
            attempts_key = f"{mod}_attempts"

            # default values
            student_data[time_key] = ""
            student_data[attempts_key] = 0

            # Time taken calculation:
            # start: topic_uniq_id endswith 't1'
            # end: topic_uniq_id endswith 'fas'
            try:
                # Use related_name on StuModProg: s.mod_progs
                # Use case-insensitive endswith - emulate by filtering using __iendswith if available
                start_rec = s.mod_progs.filter(mod_uniq_id__endswith=mod, topic_uniq_id__endswith=f"{mod}t1").order_by("created").first()
                end_rec = s.mod_progs.filter(mod_uniq_id__endswith=mod, topic_uniq_id__endswith=f"{mod}as").order_by("created").first()

                if start_rec and end_rec and getattr(start_rec, "created", None) and getattr(end_rec, "created", None):
                    delta = end_rec.created - start_rec.created
                    total_minutes = int(delta.total_seconds() // 60)

                    hours = total_minutes // 60
                    minutes = total_minutes % 60

                    if hours > 0 and minutes > 0:
                        student_data[time_key] = f"{hours} hours {minutes} min"
                    elif hours > 0:
                        student_data[time_key] = f"{hours} hours"
                    else:
                        student_data[time_key] = f"{minutes} min"
                else:
                    student_data[time_key] = ""

            except Exception:
                # if anything goes wrong, keep blank
                student_data[time_key] = ""

            # Attempts calculation:
            # Use related_name mod_assess (StuModAssess) attached to Student as s.mod_assess
            # Attempts calculation
            max_retake = 0
            try:
                assess_qs = s.mod_assess.filter(stu_mod_prog__mod_uniq_id__icontains=mod)

                # fallback
                if not assess_qs.exists():
                    assess_qs = s.mod_assess.filter(
                        Q(assess_uniq_id__icontains=mod) |
                        Q(uniq_id__icontains=mod)
                    )

                for a in assess_qs:
                    retake_val = 0
                    try:
                        # if assess JSON exists
                        if a.assess:
                            if isinstance(a.assess, dict):
                                retake_val = (
                                    a.assess.get("retakeCount")
                                    or a.assess.get("retakecount")
                                    or a.assess.get("retake_count")
                                    or 0
                                )
                            elif isinstance(a.assess, list):
                                for item in a.assess:
                                    if isinstance(item, dict):
                                        candidate = (
                                            item.get("retakeCount")
                                            or item.get("retakecount")
                                            or item.get("retake_count")
                                        )
                                        if candidate is not None:
                                            retake_val = candidate
                                            break
                    except Exception:
                        retake_val = 0

                    # check model field retakeCount if exists
                    if hasattr(a, "retakeCount"):
                        try:
                            rc = int(getattr(a, "retakeCount") or 0)
                            if rc > (retake_val or 0):
                                retake_val = rc
                        except Exception:
                            pass

                    # convert to int safely
                    try:
                        rint = int(retake_val or 0)
                    except Exception:
                        try:
                            rint = int(float(retake_val))
                        except Exception:
                            rint = 0

                    if rint > max_retake:
                        max_retake = rint

            except Exception:
                max_retake = 0

            # ✅ If no attempts → show EMPTY STRING instead of 0
            student_data[attempts_key] = max_retake if max_retake > 0 else ""

        students_list.append(student_data)

    return students_list


def prepare_stu_mod_comp_inst_wise(
    inst_id,
    dom_id,
    dept_id,
    stu_ids,
    inst_ids,
    dept_ids,
    limit_inst,
    limit_dept,
):
    def get_trim_mod_uniq_id(mod_uniq_id):
        trim_mod_uniq_id = ""
        print(trim_mod_uniq_id)
        pattern = r"^[a-z]m(\d{1,2})|[a-z]fas$"
        result = re.search(pattern, mod_uniq_id)
        if result and result.group(1):
            trim_mod_uniq_id = f"m{result.group(1)}"
        else:
            trim_mod_uniq_id = "fas"
        return trim_mod_uniq_id
            
    spec = [
        "id",
        "full_name",
        {"institution": ["id", "title", "uniq_id"]},
        {"dept": ["id", "title", {"domain": ["title"]}]},
        {
            "mod_topic_progs": [
                pairs.filter(topic_uniq_id__endswith="as", value="100"),
                "mod_uniq_id",
                "topic_uniq_id",
                "value",
                "score",
                "rwscore",
                "lsscore",
            ]
        },
    ]

    today = datetime.now().date()

    qs = Student.objects.filter(
        paid_ind="pp",
        start_dt__lte=today,
        end_dt__gte=today,
        institution__status="onboarded",
    )
    if limit_inst:
        qs = qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        qs = qs.filter(dept_id__in=dept_ids)

    if inst_id:
        qs = qs.filter(institution_id=inst_id)
    if dept_id:
        qs = qs.filter(dept_id=dept_id)
    if dom_id:
        qs = qs.filter(dept__domain_id=dom_id)
    if stu_ids:
        qs = qs.filter(id__in=stu_ids)

    prepare, project = specs.process(spec)
    queryset = prepare(qs)

    scores = {
        "scores": [project(instance) for instance in queryset],
    }
    # *********

    stu_count_dict = collections.defaultdict(int)

    for s in scores.get("scores"):
        stu_count_dict[s["institution"]["id"]] += 1

    # dept_qs = Dept.objects.all()
    # if inst_id:
    #     dept_qs = dept_qs.filter(institution_id=inst_id)
    # dept_qs = dept_qs.annotate(Count("student"))

    inst_dict = {}

    uniq_inst_set = set()
    for s in scores.get("scores"):
        # s["m_dict"] = {}
        tmp_set = set()

        for m in s.get("mod_topic_progs", []):
            tmp_tup = (
                m.get("mod_uniq_id"),
                m.get("topic_uniq_id"),
                m.get("value"),
            )

            if tmp_tup not in tmp_set:
                tmp_set.add(
                    (
                        m.get("mod_uniq_id"),
                        m.get("topic_uniq_id"),
                        m.get("value"),
                    )
                )

                mod_uniq_id = m.get("mod_uniq_id")

                #
                pattern = r"^[a-z]m(\d{1,2})|[a-z]fas$"
                result = re.search(pattern, mod_uniq_id)
                if result.group(1):
                    trim_mod_uniq_id = f"m{result.group(1)}"
                else:
                    trim_mod_uniq_id = "fas"

                # if mod_uniq_id:
                #     s["m_dict"][mod_uniq_id] = m
                inst_id = s["institution"]["id"]
                if not inst_dict.get(inst_id):
                    inst_dict[inst_id] = {}
                    inst_dict[inst_id][trim_mod_uniq_id] = [m]
                else:
                    try:
                        inst_dict[inst_id][trim_mod_uniq_id].append(m)
                    except Exception as e:
                        inst_dict[inst_id][trim_mod_uniq_id] = [m]

            uniq_inst_set.add((s["institution"]["id"], s["institution"]["title"]))

    # dept list in y direction
    uniq_insts = sorted(list(uniq_inst_set), key=lambda x: x[0])
    logger.info(uniq_insts)

    # mod list in x direction
    uniq_mod_set = set()
    for s in scores.get("scores"):
        for m in s.get("mod_topic_progs", []):
            mod_uniq_id = m.get("mod_uniq_id")

            #
            pattern = r"^[a-z]m(\d{1,2})|[a-z]fas$"
            result = re.search(pattern, mod_uniq_id)
            # print("0")
            if result.group(1):
                # print(result)
                # print("1")
                trim_mod_uniq_id = f"m{result.group(1)}"
            else:
                # print("2")
                trim_mod_uniq_id = "fas"
            uniq_mod_set.add(trim_mod_uniq_id)
            # print(trim_mod_uniq_id)
            # if m.get("mod_uniq_id"):
            #     uniq_mod_set.add(m.get("mod_uniq_id"))

    uniq_mods = sorted(list(uniq_mod_set), key=normalize_mod_name)
    logger.info(uniq_mods)

    inst_data = []
    for inst_id, inst_title in uniq_insts:
        inst_data.append(
            {
                "id": inst_id,
                "title": inst_title,
                "reorder_scores": [
                    {
                        "mod": mod_uniq_id,
                        "count": round(
                            (
                                len(inst_dict[inst_id].get(mod_uniq_id, []))
                                / stu_count_dict[inst_id]
                            )
                            * 100,
                            0,
                        ),
                    }
                    for mod_uniq_id in uniq_mods
                ],
            }
        )

    # for s in scores.get("scores"):
    #     s["reorder_scores"] = [
    #         {"mod": uniq_mod_id, "prog": {}} for uniq_mod_id in uniq_mods
    #     ]
    #     for mod_score in s["reorder_scores"]:
    #         mod_score["prog"] = s["m_dict"].get(mod_score["mod"])

    resp = {}

    # ************
    resp.update(
        {
            "uniq_mods": uniq_mods,
            # "uniq_depts": uniq_depts,
            # "dept_dict": dept_dict,
            "scores": inst_data,
        }
    )

    return resp


def try_get_int_or_blank(val):
    if val and val > 0:
        return val
    else:
        return ""


def load_domains_departments(request):
    inst_ids = request.GET.getlist("institution_ids[]")
    dom_ids = request.GET.getlist("domain_ids[]")

    # ---------- DOMAINS ----------
    domains = Industry.objects.all()

    if inst_ids:
        domains = domains.filter(institution__in=inst_ids)

    # Remove duplicate domains (same title)
    unique_domain_ids = (
        domains.values('title')
        .annotate(min_id=Min('id'))
        .values_list('min_id', flat=True)
    )
    domains = Industry.objects.filter(id__in=unique_domain_ids)

    # ---------- DEPARTMENTS ----------
    depts = Dept.objects.all()

    if inst_ids:
        depts = depts.filter(institution_id__in=inst_ids)

    if dom_ids:
        depts = depts.filter(domain_id__in=dom_ids)

    # Remove duplicate departments
    unique_dept_ids = (
        depts.values('title')
        .annotate(min_id=Min('id'))
        .values_list('min_id', flat=True)
    )
    depts = Dept.objects.filter(id__in=unique_dept_ids)

    return JsonResponse({
        "domains": list(domains.values("id", "title")),
        "departments": list(depts.values("id", "title")),
    })

@permission_required("org.view_institution", raise_exception=True)
@login_required
def stu_score_report(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    inst_id = None
    dom_id = None
    dept_id = None
    stu_ids = []

    selected_columns = []
    students_data = []
    table_data = [] 
    table_headers = []
    split_rw_ls = None
    scores = {}
    module_map = {
        "preas": "LPA Pre Assessment",
        "m1": "Module 1",
        "m2": "Module 2",
        "m3": "Module 3",
        "m4": "Module 4",
        "m5": "Module 5",
        "m6": "Module 6",
        "m7": "Module 7",
        "m8": "Module 8",
        "m9": "Module 9",
        "m10": "Module 10",
        "fas": "Final Assessment",
        "postas": "LPA Post Assessment",
    }

    if request.method == "POST":
        action = request.POST.get("submit")
        split_rw_ls = request.POST.get("split_rw_ls") == "on"
        if action == "Clear Filters":
            selected_columns = request.POST.getlist("Select_columns", [])
            form = StuScoreForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
                initial={"Select_columns": selected_columns},
            )
            students_data = prepare_stu_score_report(
                inst_id,
                dom_id,
                dept_id,
                "",
                [],
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,         
            )

            for col in selected_columns:    
                table_headers.append(dict(StuScoreForm.COLUMN_CHOICES).get(col, col).title())

            for stu in students_data:
                row = []
                for col in selected_columns:
                    if split_rw_ls and col in module_map:
                        row.extend([stu.get(f"{col}_RW",""), stu.get(f"{col}_LS",""), stu.get(f"{col}_Total","")])
                    else:
                        row.append(stu.get(col,""))
                table_data.append(row)
        elif action == "Clear All Columns":
            form = StuScoreForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )
            selected_columns = []
            students_data = []
            table_data = []
        else:
            inst_id = request.POST.getlist("select_institution")
            dom_id = request.POST.getlist("select_domain")
            dept_id = request.POST.getlist("select_department")
            student_search = request.POST.get("student_search", "").strip()
            status_filter1 = request.POST.get("status_filter1", "all")
            status_filter2 = request.POST.get("status_filter2", "all")
            year_of_study = request.POST.getlist("year_of_study",None)
            split_rw_ls = request.POST.get("include_rw_ls", False)
            student_ids = request.POST.getlist("students")

            form = StuScoreForm(
                request.POST,
                institution=inst_id,
                domain=dom_id,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

            if form.is_valid():
                cd = form.cleaned_data

                dom = cd.get("select_domain")
                dept = cd.get("select_department")
                students = cd.get("students")
                selected_columns = cd.get("Select_columns", [])

                # EXPAND DEPARTMENT IDS (based on title)
                dom_id = []
                if dom:
                    selected_titles = [d.title for d in dom]

                    filter_kwargs = {"title__in": selected_titles}
                    if inst_id:
                        filter_kwargs["institution__in"] = inst_id

                    dom_id = list(
                        Industry.objects.filter(**filter_kwargs)
                        .values_list("id", flat=True)
                    )


                dept_id = []
                if dept:
                    selected_titles = [d.title for d in dept]

                    filter_kwargs = {"title__in": selected_titles}
                    if inst_id:
                        filter_kwargs["institution_id__in"] = inst_id

                    dept_id = list(
                        Dept.objects.filter(**filter_kwargs)
                        .values_list("id", flat=True)
                    )
                if students:
                    stu_ids = [s.id for s in students]

                students_data = prepare_stu_score_report(
                    inst_id,
                    dom_id,
                    dept_id,
                    student_search,
                    stu_ids,
                    inst_ids=inst_ids,
                    dept_ids=dept_ids,
                    limit_inst=limit_inst,
                    limit_dept=limit_dept,
                    status_filter1=status_filter1,
                    status_filter2=status_filter2,
                    year_of_study=year_of_study,
                    split_rw_ls=split_rw_ls
                )
                
                # Build table_data and headers
                for col in selected_columns:
                    if split_rw_ls and col in module_map:
                        table_headers.extend([f"{module_map[col]} (RW)", f"{module_map[col]} (LS)", f"{module_map[col]} (Total)",])
                    else:
                        table_headers.append(dict(StuScoreForm.COLUMN_CHOICES).get(col, col).title())

                for stu in students_data:
                    row = []
                    for col in selected_columns:
                        if split_rw_ls and col in module_map:
                            row.extend([stu.get(f"{col}_RW",""), stu.get(f"{col}_LS",""), stu.get(f"{col}_Total","")])
                        else:
                            row.append(stu.get(col,""))
                    table_data.append(row)

                if request.POST.get("submit", "search") == "Download CSV":

                    def get_header_row(students_data):
                        row = []
                        for col in selected_columns:
                            if split_rw_ls and col in module_map:
                                row.extend([
                                    f"{module_map[col]} (RW)",
                                    f"{module_map[col]} (LS)",
                                    f"{module_map[col]} (Total)"
                                ])
                            else:
                                row.append(dict(StuScoreForm.COLUMN_CHOICES).get(col, col))
                        return [row]

                    def get_row(stu):
                        row = []
                        for col in selected_columns:
                            if split_rw_ls and col in module_map:
                                row.extend([
                                    stu.get(f"{col}_RW", ""),
                                    stu.get(f"{col}_LS", ""),
                                    stu.get(f"{col}_Total", "")
                                ])
                            else:
                                row.append(stu.get(col, ""))
                        return row

                    return download_csv(students_data, "stu_score_report", get_header_row, get_row)
                elif request.POST.get("submit") == "Export PDF":
                    buffer = BytesIO()
                    doc = SimpleDocTemplate(
                        buffer,
                        pagesize=landscape(A4),
                        rightMargin=10,
                        leftMargin=10,
                        topMargin=15,
                        bottomMargin=15,
                    )
                    elements = []

                    styles = getSampleStyleSheet()

                    # ---------- TITLE ----------
                    title_style = ParagraphStyle(
                        name="Title",
                        parent=styles["Title"],
                        fontSize=16,
                        alignment=1,  # center
                        spaceAfter=10,
                    )
                    elements.append(Paragraph("Students Score Report", title_style))

                    # ---------- SMALL CONTENT STYLE ----------
                    small_style = ParagraphStyle(
                        name="SmallContent",
                        parent=styles["Normal"],
                        fontSize=6.5,
                        leading=7.5,
                    )

                    header_style = ParagraphStyle(
                        name="HeaderStyle",
                        parent=styles["Heading5"],
                        fontSize=7,
                        leading=8,
                        alignment=1  # center
                    )

                    # Build header + rows
                    header_row = []
                    for col in selected_columns:
                        if split_rw_ls and col in module_map:
                            header_row.extend([
                                Paragraph(f"{module_map[col]} (RW)", header_style),
                                Paragraph(f"{module_map[col]} (LS)", header_style),
                                Paragraph(f"{module_map[col]} (Total)", header_style),
                            ])
                        else:
                            header_row.append(
                                Paragraph(dict(StuScoreForm.COLUMN_CHOICES).get(col, col), header_style)
                            )

                    # Build data rows
                    data_rows = []
                    for stu in students_data:
                        row = []
                        for col in selected_columns:
                            if split_rw_ls and col in module_map:
                                row.extend([
                                    Paragraph(str(stu.get(f"{col}_RW", "")), small_style),
                                    Paragraph(str(stu.get(f"{col}_LS", "")), small_style),
                                    Paragraph(str(stu.get(f"{col}_Total", "")), small_style),
                                ])
                            else:
                                row.append(Paragraph(str(stu.get(col, "")), small_style))
                        data_rows.append(row)

                    table_data = [header_row] + data_rows

                    # ---------- FIX COLUMN WIDTHS ----------
                    page_width, _ = landscape(A4)
                    usable_width = page_width - (10 + 10)  # margins

                    col_count = len(header_row)
                    min_col_width = 15  # prevents shrink to unreadable sizes
                    col_width = max(min_col_width, usable_width / col_count)

                    col_widths = [col_width] * col_count

                    # ---------- BUILD TABLE ----------
                    table = Table(
                        table_data,
                        colWidths=col_widths,
                        repeatRows=1,   # repeat header on each page
                    )

                    # ---------- STYLING ----------
                    table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),

                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

                        # REMOVE extra padding (this solves missing data!)
                        ("LEFTPADDING", (0, 0), (-1, -1), 1),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 1),
                        ("TOPPADDING", (0, 0), (-1, -1), 1),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),

                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, 0), 7),
                        ("FONTSIZE", (0, 1), (-1, -1), 6.3),

                        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ]))


                    elements.append(table)

                    doc.build(elements)
                    pdf = buffer.getvalue()
                    buffer.close()

                    response = HttpResponse(content_type="application/pdf")
                    response["Content-Disposition"] = 'attachment; filename="student_report.pdf"'
                    response.write(pdf)
                    return response

    else:
        form = StuScoreForm(
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )
    
    context = {
        "curr_tab": "stu_score_report",
        "form": form,
        "selected_columns": selected_columns,
        "students_data": students_data,
        "table_data": table_data,
        "table_headers": table_headers,
    }
    return render(request, "org/stu_score_report.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def stu_time_taken_report(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    inst_id = None
    dom_id = None
    dept_id = None
    stu_ids = []

    selected_columns = []
    students_data = []
    table_data = [] 
    scores = {}
    module_list = [f"m{i}" for i in range(1, 11)] + ["fas"]

    def expand_selected_columns(cols):
        expanded = []
        for c in cols:
            if c in module_list:
                expanded.append(f"{c}_time_taken")
                expanded.append(f"{c}_attempts")
            else:
                expanded.append(c)
        return expanded

    def pretty_label(col):
        # human readable header for CSV/PDF
        if col.endswith("_time_taken"):
            mod = col.split("_")[0]
            if mod == "fas":
                return "Final Assessment time taken (hrs)"
            return f"Module {mod[1:]} time taken (hrs)" if mod.startswith("m") else f"{mod} time taken (hrs)"
        if col.endswith("_attempts"):
            mod = col.split("_")[0]
            if mod == "fas":
                return "Final Assessment no. of attempts"
            return f"Module {mod[1:]} no. of attempts" if mod.startswith("m") else f"{mod} no. of attempts"
        # fallback to label from form choices
        return dict(StuTimeTakenForm.COLUMN_CHOICES).get(col, col)

    if request.method == "POST":
        action = request.POST.get("submit")
        if action == "Clear Filters":
            selected_columns = request.POST.getlist("Select_columns", [])
            form = StuTimeTakenForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
                initial={"Select_columns": selected_columns},
            )
            students_data = prepare_stu_time_taken_report(
                inst_id,
                dom_id,
                dept_id,
                "",
                [],
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
                status_filter1="all",
                status_filter2="all",
            )

            # use expanded columns for table display
            expanded_cols = expand_selected_columns(selected_columns)
            table_data = []
            for stu in students_data:
                row = [stu.get(col, "") for col in expanded_cols]
                table_data.append(row)
            selected_columns = expanded_cols
        elif action == "Clear All Columns":
            form = StuTimeTakenForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )
            selected_columns = []
            students_data = []
            table_data = []
        else:
            inst_id = request.POST.get("select_institution")
            dom_id = request.POST.get("select_domain")
            dept_id = request.POST.get("select_department")
            student_search = request.POST.get("student_search", "").strip()
            status_filter1 = request.POST.get("status_filter1", "all")
            status_filter2 = request.POST.get("status_filter2", "all")
            year_of_study = request.POST.get("year_of_study",None)
            student_ids = request.POST.getlist("students")

            form = StuTimeTakenForm(
                request.POST,
                institution=inst_id,
                domain=dom_id,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

            if form.is_valid():
                cd = form.cleaned_data

                dom = cd.get("select_domain")
                dept = cd.get("select_department")
                students = cd.get("students")
                selected_columns = cd.get("Select_columns", [])

                if dom and dom.id:
                    dom_id = dom.id
                if dept:
                    dept_id = dept.id
                if students:
                    stu_ids = [s.id for s in students]

                students_data = prepare_stu_time_taken_report(
                    inst_id,
                    dom_id,
                    dept_id,
                    student_search,
                    stu_ids,
                    inst_ids=inst_ids,
                    dept_ids=dept_ids,
                    limit_inst=limit_inst,
                    limit_dept=limit_dept,
                    status_filter1=status_filter1,
                    status_filter2=status_filter2,
                    year_of_study=year_of_study
                )
                # expand the selected module columns into 2 columns each
                expanded_cols = expand_selected_columns(selected_columns)

                table_data = []
                for stu in students_data:
                    row = []
                    for col in expanded_cols:
                        val = stu.get(col, "")
                        # format floats nicely (two decimal places)
                        if isinstance(val, float):
                            try:
                                val = round(val, 2)
                            except Exception:
                                pass
                        row.append(val)
                    table_data.append(row)

                if request.POST.get("submit", "search") == "Download CSV":

                    def get_header_row(students_data):
                        row = []
                        for col in selected_columns:
                            row.append(dict(StuTimeTakenForm.COLUMN_CHOICES).get(col, col))
                        return [row]

                    def get_row(stu):
                        row = []
                        for col in selected_columns:
                            row.append(stu.get(col, ""))
                        return row

                    return download_csv(students_data, "students_time_taken_and_number_of_attempts_report", get_header_row, get_row)
                elif request.POST.get("submit") == "Export PDF":
                    buffer = BytesIO()
                    doc = SimpleDocTemplate(
                        buffer,
                        pagesize=landscape(A4),
                        rightMargin=10,
                        leftMargin=10,
                        topMargin=15,
                        bottomMargin=15,
                    )
                    elements = []

                    styles = getSampleStyleSheet()

                    # ---------- TITLE ----------
                    title_style = ParagraphStyle(
                        name="Title",
                        parent=styles["Title"],
                        fontSize=16,
                        alignment=1,  # center
                        spaceAfter=10,
                    )
                    elements.append(Paragraph("Students Time Taken and Number Of Attempts Report", title_style))

                    # ---------- SMALL CONTENT STYLE ----------
                    small_style = ParagraphStyle(
                        name="SmallContent",
                        parent=styles["Normal"],
                        fontSize=6.5,
                        leading=7.5,
                    )

                    header_style = ParagraphStyle(
                        name="HeaderStyle",
                        parent=styles["Heading5"],
                        fontSize=7,
                        leading=8,
                        alignment=1  # center
                    )

                    # Build header + rows
                    header_row = [Paragraph(dict(StuTimeTakenForm.COLUMN_CHOICES).get(col, col), styles["Heading5"]) for col in selected_columns]
                    data_rows = [
                        [Paragraph(str(stu.get(col, "")), small_style) for col in selected_columns]
                        for stu in students_data
                    ]

                    table_data = [header_row] + data_rows

                    # ---------- FIX COLUMN WIDTHS ----------
                    page_width, _ = landscape(A4)
                    usable_width = page_width - (10 + 10)  # margins

                    col_count = len(header_row)
                    min_col_width = 15  # prevents shrink to unreadable sizes
                    col_width = max(min_col_width, usable_width / col_count)

                    col_widths = [col_width] * col_count

                    # 🔹 Create table with repeat header rows
                    table = Table(table_data, colWidths=col_widths, repeatRows=1)

                    # 🔹 Styling
                    table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),

                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

                        # REMOVE extra padding (this solves missing data!)
                        ("LEFTPADDING", (0, 0), (-1, -1), 1),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 1),
                        ("TOPPADDING", (0, 0), (-1, -1), 1),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 1),

                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 0), (-1, 0), 7),
                        ("FONTSIZE", (0, 1), (-1, -1), 6.3),

                        ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
                    ]))

                    elements.append(table)

                    doc.build(elements)
                    pdf = buffer.getvalue()
                    buffer.close()

                    response = HttpResponse(content_type="application/pdf")
                    response["Content-Disposition"] = 'attachment; filename="student_report.pdf"'
                    response.write(pdf)
                    return response
                # for UI rendering, set selected_columns to expanded_cols so template headers match table_data
                selected_columns = expanded_cols

    else:
        form = StuTimeTakenForm(
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )

    context = {
        "curr_tab": "stu_time_taken_report",
        "form": form,
        "selected_columns": selected_columns,
        "students_data": students_data,
        "table_data": table_data, 
    }
    return render(request, "org/student_time_taken_and_no_of_attempts_report.html", context)

class StuPerformanceForm(forms.Form):
    # TODO: Define form fields here
    # New multi-select for column choices
    COLUMN_CHOICES = [
        ("name", "Name"),
        ("roll_number", "Roll Number"),
        ("department", "Department"),
        ("login","Login Status"),
        ("pre_lpa_status", "Pre LPA Status"),
        ("pre_lpa_score", "Pre LPA Score"),
        ("post_lpa_status", "Post LPA Status"),
        ("post_lpa_score", "Post LPA Score"),
        ("module", "Current Module"),
        ("module_progress", "Current Module Progress"),
        ("module_score", "Current Module Score")
    ]
    Select_columns = forms.MultipleChoiceField(
        choices=COLUMN_CHOICES,
        required=False,
        widget=forms.SelectMultiple(attrs={
            "id": "columns-select",  
            "class": "hidden",  
        }),
    )
    # Single selection
    # select_institution = forms.ModelChoiceField(
    #     queryset=Institution.objects.filter(status="onboarded"), required=False, empty_label="Select Institution",initial=None)

    # select_domain = forms.ModelChoiceField(queryset=Industry.objects.all(), required=False, empty_label="Select Domain",initial=None)

    # select_department = forms.ModelChoiceField(queryset=Dept.objects.all(), required=False, empty_label="Select Department",initial=None)
    
    # Multiple selection
    select_institution = forms.ModelMultipleChoiceField(
        queryset=Institution.objects.filter(status="onboarded"), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))

    select_domain = forms.ModelMultipleChoiceField(queryset=Industry.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))

    select_department = forms.ModelMultipleChoiceField(queryset=Dept.objects.all(), required=False, widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"}))
    # student_search = forms.CharField(
    #     required=False, 
    #     label="Student Name", 
    #     widget=forms.TextInput(attrs={
    #         "placeholder": "Search students...",
    #         "class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"
    #     })
    # )

    # STATUS_CHOICES1 = [
    #     ("all", "All"),
    #     ("active", "Active"),
    #     ("inactive", "Inactive"),
    # ]

    # status_filter1 = forms.ChoiceField(
    #     choices=STATUS_CHOICES1,
    #     widget=forms.RadioSelect,
    #     required=False,
    #     initial="all",
    # )

    # STATUS_CHOICES2 = [
    #     ("all", "All"),
    #     ("expired", "Expired"),
    #     ("not_expired", "Not Expired"),
    # ]

    # status_filter2 = forms.ChoiceField(
    #     choices=STATUS_CHOICES2,
    #     widget=forms.RadioSelect,
    #     required=False,
    #     initial="all",
    # )

    # year_of_study = forms.MultipleChoiceField(
    #     choices=[],
    #     required=False,
    #     label="Year of Study",
    #     widget=forms.SelectMultiple(attrs={"size": 4, "style": "height: 80px;"})
    # )
    
    # students = forms.ModelMultipleChoiceField(
    #     queryset=Student.objects.none(), required=False
    # )
    # view_mode = forms.BooleanField(
    #     widget=forms.CheckboxInput(attrs={"class": "h-4 w-4"}),
    #     required=False,
    # )

    def __init__(self, *args, **kwargs):
        inst_id = None
        dom_id = None
        if "institution" in kwargs:
            inst_id = kwargs.pop("institution")
        if "domain" in kwargs:    
            dom_id = kwargs.pop("domain")


        # data owner check
        inst_ids = kwargs.pop("inst_ids")
        dept_ids = kwargs.pop("dept_ids")
        limit_inst = kwargs.pop("limit_inst")
        limit_dept = kwargs.pop("limit_dept")

        super().__init__(*args, **kwargs)
        domains_qs = Industry.objects.all()
        dept_qs = Dept.objects.all()

        if limit_inst:
            inst_qs = self.fields["select_institution"].queryset
            inst_qs = inst_qs.filter(id__in=inst_ids)
            self.fields["select_institution"].queryset = inst_qs

        if inst_id and dom_id:
            domains_qs = Industry.objects.filter(institution__in=inst_id)
            dept_qs = Dept.objects.filter(institution_id__in=inst_id, domain_id__in=dom_id)
            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)
        elif inst_id:
            dept_qs = Dept.objects.filter(institution_id__in=inst_id)
            domains_qs = Industry.objects.filter(institution__in=inst_id)
            if limit_dept:
                dept_qs = dept_qs.filter(id__in=dept_ids)

            # stu_qs = Student.objects.filter(institution_id=inst_id)
            # if limit_dept:
            #     stu_qs = stu_qs.filter(dept_id__in=dept_ids)
            # self.fields["students"].queryset = stu_qs
        # For Domains
        unique_domain_ids = (
            domains_qs.values('title')
            .annotate(min_id=Min('id'))
            .values_list('min_id', flat=True)
        )
        domains_qs = Industry.objects.filter(id__in=unique_domain_ids)

        # For Departments
        unique_dept_ids = (
            dept_qs.values('title')
            .annotate(min_id=Min('id'))
            .values_list('min_id', flat=True)
        )
        dept_qs = Dept.objects.filter(id__in=unique_dept_ids)

        # Assign to fields
        self.fields["select_domain"].queryset = domains_qs
        self.fields["select_department"].queryset = dept_qs

        
        # Populate year_of_study dynamically from Student table
        # year_qs = Student.objects.all().values_list('year_of_study', flat=True).distinct().order_by('year_of_study')
        # YEAR_CHOICES = [(y, y) for y in year_qs if y]
        # self.fields['year_of_study'].choices = YEAR_CHOICES

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )

def prepare_stu_perpormance(inst_id, dom_id, dept_id, inst_ids, dept_ids, limit_inst, limit_dept):
    qs = Student.objects.filter(institution__status="onboarded")

    if limit_inst:
        qs = qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        qs = qs.filter(dept_id__in=dept_ids)
    if inst_id:
        qs = qs.filter(institution_id__in=inst_id)
    if dept_id:
        qs = qs.filter(dept_id__in=dept_id)
    if dom_id:
        qs = qs.filter(dept__domain_id__in=dom_id)
    
    # ---------------- OPTIMIZATION ----------------
    qs = qs.select_related("dept").prefetch_related(
        "stu_pre_ass_prog",
        "lpa_assessment",
        "mod_progs",
        "mod_topic_progs"
    )

    students_list = []
    for s in qs:

        login_status = s.last_seen if s.last_seen else ""

        # PRE-ASSESSMENT
        pre_list = list(s.stu_pre_ass_prog.all())
        pre_obj = max(pre_list, key=lambda x: x.started_at) if pre_list else None

        if not pre_obj:
            pre_status = "Not Started"
            pre_score = ""
        else:
            pre_status = (
                "Completed" if pre_obj.status == "completed"
                else "In Progress" if pre_obj.status == "in_progress"
                else "Not Started"
            )

            pre_score = f"{pre_obj.overall_score} ({pre_obj.cefr_grade})" if pre_obj.overall_score else ""

        # POST-ASSESSMENT
        post_list = list(s.lpa_assessment.all())
        post_obj = max(post_list, key=lambda x: x.started_at) if post_list else None

        if not post_obj:
            post_status = "Not Started"
            post_score = ""
        else:
            post_status = (
                "Completed" if post_obj.status == "completed"
                else "In Progress" if post_obj.status == "in_progress"
                else "Not Started"
            )
            post_score = f"{post_obj.overall_score} ({post_obj.cefr_grade})" if post_obj.overall_score else ""

        # CURRENT MODULE
        mod_list = list(s.mod_progs.all())
        mod_obj = max(mod_list, key=lambda x: x.created) if mod_list else None

        if s.paid_ind != "pp":
            current_module = "Registered"
        elif mod_obj and mod_obj.mod_uniq_id:
            mod = re.search(r'\d+', mod_obj.mod_uniq_id)
            current_module = f"Module {int(mod.group())}" if mod else "Course Completed"
            current_module_id = mod_obj.mod_uniq_id
        else:
            current_module = "Course Not Started"

        # MODULE PROGRESS
        module_progress = 0
        module_score = ""

        if current_module == "Registered" or current_module == "Course Not Started":
            module_progress = ""
            module_score = ""
        elif current_module_id:
            topic_list = [
                t for t in s.mod_topic_progs.all()
                if t.mod_uniq_id == current_module_id
            ]

            if topic_list:
                values = [
                    int(t.value) for t in topic_list
                    if t.value and t.value.isdigit()
                ]
                module_progress = max(values) if values else 0

                if module_progress == 100:
                    scores = [
                        int(t.score) for t in topic_list
                        if t.score and t.score.isdigit()
                    ]
                    module_score = max(scores) if scores else ""

        # FINAL DICT
        students_list.append({
            "name": s.full_name,
            "roll_number": getattr(s, "roll_no", ""),
            "department": s.dept.title if s.dept else "",

            "login": login_status,

            "pre_lpa_status": pre_status,
            "pre_lpa_score": pre_score,

            "post_lpa_status": post_status,
            "post_lpa_score": post_score,

            "module": current_module,
            "module_progress": module_progress,
            "module_score": module_score,
        })

    return students_list



@permission_required("org.view_institution", raise_exception=True)
@login_required
def stu_performance_report(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    inst_id = None
    dom_id = None
    dept_id = None
    stu_ids = []

    selected_columns = []
    students_data = []
    table_data = [] 
    scores = {}
    # rollup_table = None
    # view_mode = False
    # rollup_error=""

    if request.method == "POST":
        action = request.POST.get("submit")
        if action == "Clear Filters":
            selected_columns = request.POST.getlist("Select_columns", [])
            form = StuPerformanceForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
                initial={"Select_columns": selected_columns},
            )
            students_data = prepare_stu_perpormance(
                inst_id,
                dom_id,
                dept_id,
                # "",
                # [],
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

            table_data = []
            for stu in students_data:
                row = [stu.get(col, "") for col in selected_columns]
                table_data.append(row)
        elif action == "Clear All Columns":
            form = StuPerformanceForm(
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )
            selected_columns = []
            students_data = []
            table_data = []

        else:
            inst_id = request.POST.getlist("select_institution")
            dom_id = request.POST.getlist("select_domain")
            dept_id = request.POST.getlist("select_department")
            # student_search = request.POST.get("student_search", "").strip()
            # status_filter1 = request.POST.get("status_filter1", "all")
            # status_filter2 = request.POST.get("status_filter2", "all")
            # year_of_study = request.POST.getlist("year_of_study",None)
            # student_ids = request.POST.getlist("students")
            # view_mode = request.POST.get("view_mode", False)

            form = StuPerformanceForm(
                request.POST,
                institution=inst_id,
                domain=dom_id,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

            if form.is_valid():
                cd = form.cleaned_data

                dom = cd.get("select_domain")
                dept = cd.get("select_department")
                students = cd.get("students")
                selected_columns = cd.get("Select_columns", [])

                # EXPAND DEPARTMENT IDS (based on title)
                dom_id = []
                if dom:
                    selected_titles = [d.title for d in dom]

                    filter_kwargs = {"title__in": selected_titles}
                    if inst_id:
                        filter_kwargs["institution__in"] = inst_id

                    dom_id = list(
                        Industry.objects.filter(**filter_kwargs)
                        .values_list("id", flat=True)
                    )

                
                dept_id = []
                if dept:
                    selected_titles = [d.title for d in dept]

                    filter_kwargs = {"title__in": selected_titles}
                    if inst_id:
                        filter_kwargs["institution_id__in"] = inst_id

                    dept_id = list(
                        Dept.objects.filter(**filter_kwargs)
                        .values_list("id", flat=True)
                    )
                # if students:
                #     stu_ids = [s.id for s in students]

                students_data = prepare_stu_perpormance(
                    inst_id,
                    dom_id,
                    dept_id,
                    # student_search,
                    # stu_ids,
                    inst_ids=inst_ids,
                    dept_ids=dept_ids,
                    limit_inst=limit_inst,
                    limit_dept=limit_dept,
                    # status_filter1=status_filter1,
                    # status_filter2=status_filter2,
                    # year_of_study=year_of_study
                )
                for stu in students_data:
                    row = []
                    for col in selected_columns:
                        row.append(stu.get(col, ""))
                    table_data.append(row)

                if request.POST.get("submit", "search") == "Download CSV":
                    def get_header_row(students_data):
                        row = []
                        for col in selected_columns:
                            row.append(dict(StuPerformanceForm.COLUMN_CHOICES).get(col, col))
                        return [row]

                    def get_row(stu):
                        row = []
                        for col in selected_columns:
                            row.append(stu.get(col, ""))
                        return row

                    return download_csv(students_data, "stu_login", get_header_row, get_row)
                elif request.POST.get("submit") == "Export PDF":
                    buffer = BytesIO()
                    doc = SimpleDocTemplate(
                        buffer,
                        pagesize=landscape(A4),
                        rightMargin=20,
                        leftMargin=20,
                        topMargin=30,
                        bottomMargin=30,
                    )
                    elements = []

                    styles = getSampleStyleSheet()

                    # 🔹 Define a smaller style for table content
                    small_style = styles["Normal"]
                    small_style.fontSize = 8
                    small_style.leading = 10   # line height

                    elements.append(Paragraph("Student Login Status Report", styles["Title"]))
                    elements.append(Spacer(1, 20))
 
                    header_row = [Paragraph(dict(StuPerformanceForm.COLUMN_CHOICES).get(col, col), styles["Heading5"]) for col in selected_columns]
                    data_rows = [
                        [Paragraph(str(stu.get(col, "")), small_style) for col in selected_columns]
                        for stu in students_data
                    ]

                    table_data = [header_row] + data_rows

                    # 🔹 Calculate available width
                    page_width, page_height = landscape(A4)
                    available_width = page_width - doc.leftMargin - doc.rightMargin
                    col_count = len(header_row) if header_row else 1
                    col_widths = [available_width / col_count] * col_count

                    # 🔹 Create table with repeat header rows
                    table = Table(table_data, colWidths=col_widths, repeatRows=1)

                    # 🔹 Styling
                    table.setStyle(TableStyle([
                        ("BACKGROUND", (0, 0), (-1, 0), colors.lightblue),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("FONTSIZE", (0, 1), (-1, -1), 8),  # reduce font size for content
                        ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                        ("BACKGROUND", (0, 1), (-1, -1), colors.whitesmoke),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ]))

                    elements.append(table)

                    doc.build(elements)
                    pdf = buffer.getvalue()
                    buffer.close()

                    response = HttpResponse(content_type="application/pdf")
                    response["Content-Disposition"] = 'attachment; filename="student_report.pdf"'
                    response.write(pdf)
                    return response

    else:
        form = StuPerformanceForm(
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )

    context = {
        "curr_tab": "stu_performance_report",
        "form": form,
        "selected_columns": selected_columns,
        "students_data": students_data,
        "table_data": table_data
    }
    return render(request, "org/stu_performance_report.html", context)


@permission_required("org.view_institution", raise_exception=True)
@login_required
def stu_mod_comp_report_inst_wise(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    inst_id = None
    dom_id = None
    dept_id = None
    stu_ids = []

    scores = {}
    # print("test 0")
    if request.method == "POST":
        # this is for chained dropdown
        inst_id = request.POST.get("institution")
        try:
            Institution.objects.get(pk=inst_id)
        except Exception as e:
            inst_id = None
        #
        form = RptParamForm(
            request.POST,
            institution=inst_id,
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )
        if form.is_valid():
            # print("test 1")
            cd = form.cleaned_data

            dom = cd.get("domain")
            dept = cd.get("dept")
            students = cd.get("students")
            if dom:
                dom_id = dom.id

            if dept:
                dept_id = dept.id

            if students:
                stu_ids = [s.id for s in students]

            scores = prepare_stu_mod_comp_inst_wise(
                inst_id,
                dom_id,
                dept_id,
                stu_ids,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )
            if request.POST.get("submit", "search") == "Download":

                def get_header_row(scores):
                    row = ["Institution"] + [
                        mod.upper() for mod in scores.get("uniq_mods", [])
                    ]

                    return [row]

                def get_row(score):
                    row = [score.get("title")] + [
                        s.get("count", 0) if s.get("count", 0) > 0 else ""
                        for s in score.get("reorder_scores", [])
                    ]

                    return row

                return download_csv(
                    scores, "stu_mod_comp_inst_wise", get_header_row, get_row
                )

        else:
            pass

    else:
        form = RptParamForm(
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )

    context = {"curr_tab": "stu_mod_comp_report_inst_wise", "form": form}
    context.update(scores)
    return render(request, "org/stu_mod_comp_report_inst_wise.html", context)


def prepare_stu_mod_prog(
    inst_id,
    dom_id,
    dept_id,
    stu_ids,
    inst_ids,
    dept_ids,
    limit_inst,
    limit_dept,
):
    spec = [
        "id",
        "full_name",
        {"institution": ["title", "uniq_id"]},
        {"dept": ["title", {"domain": "title"}]},
        {
            "mod_topic_progs": [
                "mod_uniq_id",
                "topic_uniq_id",
                "value",
                "score",
                "rwscore",
                "lsscore",
            ]
        },
    ]

    today = datetime.now().date()

    qs = Student.objects.filter(
        paid_ind="pp",
        start_dt__lte=today,
        end_dt__gte=today,
        institution__status="onboarded",
    )
    if limit_inst:
        qs = qs.filter(institution_id__in=inst_ids)
    if limit_dept:
        qs = qs.filter(dept_id__in=dept_ids)

    # qs = Student.objects.all()
    if inst_id:
        qs = qs.filter(institution_id=inst_id)
    if dept_id:
        qs = qs.filter(dept_id=dept_id)
    if dom_id:
        qs = qs.filter(dept__domain_id=dom_id)
    if stu_ids:
        qs = qs.filter(id__in=stu_ids)

    prepare, project = specs.process(spec)
    queryset = prepare(qs)

    scores = {
        "scores": [project(instance) for instance in queryset],
    }
    # *********

    for s in scores.get("scores"):
        s["m_dict"] = {}
        for m in s.get("mod_topic_progs", []):
            mod_uniq_id = m.get("mod_uniq_id")

            if mod_uniq_id:
                exist_m = s["m_dict"].get(mod_uniq_id)
                if not exist_m:
                    s["m_dict"][mod_uniq_id] = m
                else:
                    try:
                        m_val = int(m.get("value", 0))
                    except Exception as e:
                        m_val = 0
                    try:
                        exist_m_val = int(exist_m.get("value", 0))
                    except Exception as e:
                        exist_m_val = 0
                    if m_val > exist_m_val:
                        s["m_dict"][mod_uniq_id] = m

    uniq_mod_set = set()
    for s in scores.get("scores"):
        for m in s.get("mod_topic_progs", []):
            if m.get("mod_uniq_id"):
                uniq_mod_set.add(m.get("mod_uniq_id"))

    uniq_mods = sorted(list(uniq_mod_set), key=normalize_mod_name)
    logger.info(uniq_mods)

    for s in scores.get("scores"):
        s["reorder_scores"] = [
            {"mod": uniq_mod_id, "prog": {}} for uniq_mod_id in uniq_mods
        ]

        for mod_score in s["reorder_scores"]:
            mod_score["prog"] = s["m_dict"].get(mod_score["mod"])

    # ************

    scores.update(
        {
            "uniq_mods": uniq_mods,
        }
    )

    return scores


@permission_required("org.view_institution", raise_exception=True)
@login_required
def stu_mod_prog_report(request):
    #
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    inst_id = None
    dom_id = None
    dept_id = None
    stu_ids = []

    scores = {}

    if request.method == "POST":
        # this is for chained dropdown
        inst_id = request.POST.get("institution")
        try:
            Institution.objects.get(pk=inst_id)
        except Exception as e:
            inst_id = None

        print(request.POST)
        #
        form = RptParamForm(
            request.POST,
            institution=inst_id,
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )
        if form.is_valid():
            cd = form.cleaned_data

            dom = cd.get("domain")
            dept = cd.get("dept")
            students = cd.get("students")
            if dom:
                dom_id = dom.id

            if dept:
                dept_id = dept.id

            if students:
                stu_ids = [s.id for s in students]

            scores = prepare_stu_mod_prog(
                inst_id,
                dom_id,
                dept_id,
                stu_ids,
                inst_ids=inst_ids,
                dept_ids=dept_ids,
                limit_inst=limit_inst,
                limit_dept=limit_dept,
            )

            if request.POST.get("submit", "search") == "Download":

                def get_header_row(scores):
                    row = ["Student"] + [
                        mod.upper() for mod in scores.get("uniq_mods", [])
                    ]

                    return [row]

                def get_row(score):
                    row = [score.get("full_name")] + [
                        try_get(s, ["prog", "value"])
                        for s in score.get("reorder_scores", [])
                    ]

                    return row

                return download_csv(scores, "stu_prog", get_header_row, get_row)
        else:
            pass

    else:
        form = RptParamForm(
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )

    context = {"curr_tab": "stu_mod_prog_report", "form": form}
    context.update(scores)
    return render(request, "org/stu_mod_prog_report.html", context)


class BinaryFileRenderer(BaseRenderer):
    media_type = "application/octet-stream"
    format = None
    charset = "utf-8"
    render_style = "binary"

    def render(self, data, media_type=None, renderer_context=None):
        return data


@api_view(("GET",))
# @permission_classes((AllowAny,))
@renderer_classes((BinaryFileRenderer,))
def download_cert(request, pk):
    today = datetime.now().date()
    stu = get_object_or_404(Student, pk=pk)

    # get pass percent ****
    pp = None
    try:
        pp = PassPercent.objects.get(institution=stu.institution)
    except PassPercent.DoesNotExist:
        qs = PassPercent.objects.filter(institution=None)
        if qs:
            pp = qs[0]
        else:
            # raise Http404("Pass percent needs to be setup!")
            return Response(
                "Pass percent needs to be setup!", status=status.HTTP_400_BAD_REQUEST
            )

    # get cert template***********

    qs = CertTmpl.objects.all()
    part_tmpl = None
    appr_tmpl = None
    cert_tmpl = None
    if qs.count() >= 2:
        if qs[0].cert_type == "participation":
            part_tmpl = qs[0]
        else:
            appr_tmpl = qs[0]
        if qs[1].cert_type == "appreciation":
            appr_tmpl = qs[1]
        else:
            part_tmpl = qs[1]
    fas_qs = StuModTopicProg.objects.filter(student=stu, mod_uniq_id__endswith="fas")
    if not fas_qs:
        return Response(
            "Final assessment needs to be completed to download Course completion certificate !",
            status=status.HTTP_400_BAD_REQUEST,
        )
    fas = fas_qs.first()
    try:
        score = int(fas.score)
    except Exception as e:
        score = 0

    course_cmpl_dt = fas.created.date()
    if score >= pp.percent:
        cert_tmpl = appr_tmpl

    else:
        cert_tmpl = part_tmpl

    if not cert_tmpl:
        return Response(
            "Certificate Templates need to be setup !",
            status=status.HTTP_400_BAD_REQUEST,
        )

    sig01_png = None
    sig02_png = None
    logo01_png = None
    bg_cover_png = None
    img01_png = None
    img02_png = None
    img03_png = None
    img04_png = None
    img05_png = None
    img06_png = None
    img07_png = None
    img08_png = None
    img09_png = None

    if cert_tmpl.sig01_png:
        sig01_png = re.sub(r'_[^_]+\.', '.',cert_tmpl.sig01_png.url.split("?")[0])
    if cert_tmpl.sig02_png:
        sig02_png = re.sub(r'_[^_]+\.', '.', cert_tmpl.sig02_png.url.split("?")[0])
    if cert_tmpl.logo01_png:
        logo01_png = re.sub(r'_[^_]+\.', '.', cert_tmpl.logo01_png.url.split("?")[0])
    if cert_tmpl.bg_cover_png:
        bg_cover_png = re.sub(r'_[^_]+\.', '.',cert_tmpl.bg_cover_png.url.split("?")[0])

    if cert_tmpl.img01_png:
        img01_png = re.sub(r'_[^_]+\.', '.',cert_tmpl.img01_png.url.split("?")[0])
    if cert_tmpl.img02_png:
        img02_png = re.sub(r'_[^_]+\.', '.',cert_tmpl.img02_png.url.split("?")[0])
        # cert_tmpl.img02_png.url
    if cert_tmpl.img03_png:
        img03_png = cert_tmpl.img03_png.url
    if cert_tmpl.img04_png:
        img04_png = cert_tmpl.img04_png.url
    if cert_tmpl.img05_png:
        img05_png = cert_tmpl.img05_png.url
    if cert_tmpl.img06_png:
        img06_png = cert_tmpl.img06_png.url
    if cert_tmpl.img07_png:
        img07_png = cert_tmpl.img07_png.url
    if cert_tmpl.img08_png:
        img08_png = cert_tmpl.img08_png.url
    if cert_tmpl.img09_png:
        img09_png = cert_tmpl.img09_png.url
    
    inst=Institution.objects.get(title=stu.institution)
    inst_logo = None
    if inst.logo:
        inst_logo=inst.logo.url

    #
    #
    # https://codingislove.com/custom-font-pdfkit-wkhtmltopdf/
    # https://amio.github.io/embedded-google-fonts/

    from django.template import Context, Template
    from django.templatetags.static import static

    if inst_logo:
        img_tag = (
            f"""
            <div>
                <img src="{inst_logo}" class="inst_image">
            </div>
            """
        )
    else:
        img_tag = (
        f"""
            <div style="height: 90px;width: 100%;"></div>
        """
    )
        
    # Institution logo on certificate
    # if inst_logo:
    #     img_tag = (
    #         f"""
    #         <div class="panel04">
    #             <div class="row">                              
    #                 <div class="col4 empty-div">
    #                     null block
    #                 </div>
    #                 <div class="col4">
    #                     <img src={img01_png} class="img-fluid borderNone" alt="">
    #                 </div>
    #                 <div class="col4" style="height: 90px;">
    #                     <img src={inst_logo} style="border: none;float: inline-end;height: inherit; object-fit: contain; max-width: 250px;" alt="">
    #                 </div>                              
    #             </div>
    #         </div>
    #         """
    #     )
    # else:
    #     img_tag = (
    #     f"""
    #         <div style="padding: 20px 0px;">
    #             <img src="{img01_png}"  alt="">
    #         </div>
    #     """
    # )

    # Load the template and replace the placeholder with the image tag
    tmpl_with_image = cert_tmpl.tmpl.replace("<!-- IMAGE_PLACEHOLDER -->", img_tag)

    # Render the template with the context data
    t = Template(tmpl_with_image)


    # t = Template(tmpl)
    # t = Template(cert_tmpl.tmpl)
    d = {
        "stu_name": stu.full_name,
        "stu_score": score,
        "dt": course_cmpl_dt,
        "bg_cover_png": bg_cover_png,
        "img01_png": img01_png,
        "sig01_png": sig01_png,
        "logo01_png": logo01_png,
        "sig02_png": sig02_png,
        "inst_logo":inst_logo,
        "img02_png": img02_png,
    }
    # d = {
    #     "stu_name": stu.full_name,
    #     "stu_score": score,
    #     "dt": today,
    #     "bg_cover_png": "https://fluenc.blr1.digitaloceanspaces.com/Dev/staticfiles/bg_cover2.png",  # static("bg_cover2.png"),
    #     "img01_png": static("divider.png"),
    #     "sig01_png": static("sig01.png"),
    #     "logo01_png": static("logo01.png"),
    #     "sig02_png": static("sig02.png"),
    # }
    html = t.render(Context(d))
    # print(html)


    # html to pdf **************

    filepath = f"/tmp/cert_{stu.id}.pdf"
    # filepath= "cert.pdf"


    pdfkit.from_string(
        html,
        filepath,
        options={
            "page-height": "6.2in",
            "page-width": "8.27in",
        },
    )

    # stu_full_name = slugify(stu.full_name)

    # stream pdf file ******************
    with open(filepath, "rb") as cert_file:
        return Response(
            cert_file.read(),
            headers={
                "Content-Disposition": f'attachment; filename="cert_{stu.id}.pdf"'
            },
            content_type="application/pdf", 
        )


# obsolete***
@permission_required("org.view_institution", raise_exception=True)
@login_required
def gen_cert(request, pk):
    today = datetime.now().date()
    stu = get_object_or_404(Student, pk=pk)
    pp = None
    try:
        pp = PassPercent.objects.get(institution=stu.institution)
    except PassPercent.DoesNotExist:
        qs = PassPercent.objects.filter(institution=None)
        if qs:
            pp = qs[0]
        else:
            raise Http404("Pass percent needs to be setup!")
    # ***********

    qs = CertTmpl.objects.all()
    part_tmpl = None
    appr_tmpl = None
    if qs.count() >= 2:
        if qs[0].cert_type == "participation":
            part_tmpl = qs[0].tmpl
        else:
            appr_tmpl = qs[0].tmpl
        if qs[1].cert_type == "appreciation":
            part_tmpl = qs[1].tmpl
        else:
            appr_tmpl = qs[1].tmpl
    score = 70
    if score >= pp.percent:
        tmpl = appr_tmpl

    else:
        tmpl = part_tmpl

    from django.template import Context, Template

    t = Template(tmpl)
    d = {
        "stu_name": stu.full_name,
        "stu_score": score,
        "dt": today,
    }
    html = t.render(Context(d))

    pdfkit.from_string(html, f"/tmp/cert_{stu.id}.pdf")

    # tmpl_name = ""
    # score = 70
    # if score >= pp.percent:
    #     tmpl_name = "org/appr_cert.html"
    # else:
    #     tmpl_name = "org/part_cert.html"
    # context = {
    #     "curr_tab": "gen_cert",
    #     "stu_name": stu.full_name,
    #     "stu_score": score,
    #     "dt": today,
    # }
    # return render(request, tmpl_name, context)

    return HttpResponse("ok")


def try_get(d, keys=[]):
    val = ""

    tmp_d = d

    if tmp_d:
        try:
            for k in keys:
                tmp_d = tmp_d[k]

            val = tmp_d
        except Exception as e:
            pass

    return val


def download_csv(scores, rpt, get_header_row, get_row):
    # Create the HttpResponse object with the appropriate CSV header.
    dt = datetime.now().date().strftime("%d%m%Y")
    response = HttpResponse(
        content_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{rpt}_report_{dt}.csv"'
        },
    )

    writer = csv.writer(response)

    for row in get_header_row(scores):
        writer.writerow(row)
    
    if isinstance(scores, dict) and "scores" in scores:
        iterable = scores["scores"]
    else:
        # Otherwise assume it's already a list of dicts (like students_data)
        iterable = scores

    # Write data rows
    for item in iterable:
        writer.writerow(get_row(item))

    # for score in scores.get("scores", []):
    #     writer.writerow(get_row(score))

    # writer.writerow(["First row", "Foo", "Bar", "Baz"])
    # writer.writerow(["Second row", "A", "B", "C", '"Testing"', "Here's a quote"])

    return response


@permission_required("org.add_suadmchangenotify", raise_exception=True)
@login_required
def mark_notification_as_read(request, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    user_role_set = set(request.user.groups.values_list("name", flat=True))
    suadm_role_set = set(
        [
            "super_admin",
        ]
    )
    is_suadm = user_role_set & suadm_role_set
    if is_suadm or request.user.is_superuser:
        pass
    else:
        raise PermissionDenied()

    # if request.method == "POST":

    SuAdmChangeNotify.objects.filter(pk=pk).update(status="read")

    return HttpResponseRedirect(reverse("list_suadm_notifications"))

    # form = TaxclassCreateForm(request.POST)
    # if form.is_valid():
    #     try:
    #         Taxclass(**form.cleaned_data).create()

    #         messages.success(request, "Tax class created successfully.")
    #         return HttpResponseRedirect(reverse("list_taxclass"))
    #     except Exception as e:
    #         logger.exception("Error creating Tax class.")
    #         messages.error(request, f"Error creating Tax class -{e}")

    # else:
    #     logger.debug(form.errors)
    # else:
    #     form = TaxclassCreateForm()

    # context = {
    #     "form": form,
    #     "cancel_url": reverse("list_taxclass"),
    # }
    # return render(request, "hostorg/create_taxclass.html", context)


@permission_required("org.view_suadmchangenotify", raise_exception=True)
@login_required
def list_suadm_notifications(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    user_role_set = set(request.user.groups.values_list("name", flat=True))
    suadm_role_set = set(
        [
            "super_admin",
        ]
    )
    is_suadm = user_role_set & suadm_role_set
    if is_suadm or request.user.is_superuser:
        pass
    else:
        raise PermissionDenied()

    if request.user.is_superuser:
        qs = SuAdmChangeNotify.objects.none()
    else:
        adm = HostAdm.objects.get(user=request.user)

        qs = (
            SuAdmChangeNotify.objects.filter(host_adm=adm, status="new")
            .select_related("notify")
            .select_related("notify__user")
            .order_by("-created")
        )

    # pagination
    paginator = Paginator(qs, 20)

    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)
    # return render(request, "list.html", {"page_obj": page_obj})

    context = {
        "page_obj": page_obj,
    }
    return render(request, "org/list_suadm_notifications.html", context)


class DataDumpFilterForm(forms.Form):
    Select_columns = forms.MultipleChoiceField(
        choices=[
                ("institution", "Institution Name"),
                ("student_name", "Student Name"),
                ("roll_number", "Roll Number"),
                ("email", "Email"),
                ("phone", "Phone"),
                ("age_range", "Age Range"),
                ("year_of_study", "Year of Study"),
                ("gender", "Gender"),
                ("area", "Area"),
                ("city", "City"),
                ("state", "State"),
                ("pincode", "Pincode"),
                ("paid_ind", "Paid ind"),
                ("start_dt", "Start Dt"),
                ("end_dt", "End Dt"),
                ("duration", "Duration"),
                ("pass_percentage", "Pass Percentage"),
                ("login_status", "Login Status"),
                ("started_course", "Started Course"),
                ("final_price", "Final Price"),
                ("department", "Department"),
                ("domain", "Domain"),
                ("brand_name", "Brand Name"),
                ("model_num", "Model Num"),
                ("os_name", "OS Name"),
                ("os_version", "OS version"),
                ("company_name", "Company Name"),
                ("sales_name", "Sales Name"),
                ("sales_id", "Sales ID"),
                ("sales_type", "Sales Type"),
                ("lpa_status", "LPA Status"),
                ("lpa_score", "LPA Overall Score"),
                ("lpa_grade", "LPA CEFR Grade")
        ],
        required=False,
        widget=forms.SelectMultiple(
            attrs={
                "id": "columns-select",
                "class": "bg-gray-50 border text-sm rounded w-full p-2.5",
            }
        ),
    )
    # institution = forms.ModelChoiceField(
    #     queryset=Institution.objects.filter(status="onboarded").order_by("title"),
    #     required=False,
    #     empty_label="All Institutions",
    #     widget=forms.Select(attrs={
    #         "class": "bg-gray-50 border text-sm rounded w-full p-2.5"
    #     })
    # )
    institution = forms.ModelMultipleChoiceField(
        queryset=Institution.objects.filter(status="onboarded").order_by("title"),
        required=False,
        widget=forms.SelectMultiple(attrs={
            "id": "id_institution",
            "class": "bg-gray-50 border text-sm rounded w-full p-2.5",
        })
    )

    department = forms.ModelMultipleChoiceField(
        queryset=Dept.objects.select_related("domain").order_by("title"),
        required=False,
        widget=forms.SelectMultiple(attrs={
            "id": "id_department",
            "class": "bg-gray-50 border text-sm rounded w-full p-2.5",
        })
    )

    year_of_study = forms.MultipleChoiceField(
        required=False,
        choices=[],
        widget=forms.SelectMultiple(attrs={
            "id": "id_year_of_study",
            "class": "bg-gray-50 border text-sm rounded w-full p-2.5",
        })
    )

    # year_of_study = forms.ChoiceField(
    #     required=False,
    #     choices=[],
    #     widget=forms.Select(attrs={
    #         "class": "bg-gray-50 border text-sm rounded w-full p-2.5"
    #     })
    # )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Dynamic Year of Study values
        years = (
            Student.objects
            .filter(institution__status="onboarded")
            .values_list("year_of_study", flat=True)
            .distinct()
            .order_by("year_of_study")
        )

        year_choices = [("", "All Years")]
        year_choices += [(year, year) for year in years if year]

        self.fields["year_of_study"].choices = [(y, y) for y in years if y]

@permission_required("org.view_datadump", raise_exception=True)
@login_required
def data_dump(request):
    # S.No
    # INSTITUTION NAME
    # AREA
    # CITY
    # STATE
    # PINCODE
    # NAME OF STUDENT
    # ROLL NUMBER
    # EMAIL
    # PH
    # AGE RANGE
    # YEAR OF STUDY
    # GENDER
    # PAID IND
    # START DT
    # END DT
    # DURATION
    # PASS PERCENTAGE
    # LOGIN STATUS
    # STARTED COURSE
    # FINAL PRICE
    # DEPARTMENT
    # DOMAIN
    # STU MOD PROG
    # LS MA SCORE
    # RW MA SCORE
    # MODULE ASSESSMENT SCORE
    # STU MOD PROG
    # LS MA SCORE
    # RW MA SCORE
    # MODULE ASSESSMENT SCORE
    # STU MOD PROG
    # LS MA SCORE
    # RW MA SCORE
    # MODULE ASSESSMENT SCORE
    # STU MOD PROG
    # LS MA SCORE
    # RW MA SCORE
    # MODULE ASSESSMENT SCORE
    # STU MOD PROG
    # LS MA SCORE
    # RW MA SCORE
    # MODULE ASSESSMENT SCORE
    # STU MOD PROG
    # LS MA SCORE
    # RW MA SCORE
    # MODULE ASSESSMENT SCORE
    # STU MOD PROG
    # LS MA SCORE
    # RW MA SCORE
    # MODULE ASSESSMENT SCORE
    # STU MOD PROG
    # LS MA SCORE
    # RW MA SCORE
    # MODULE ASSESSMENT SCORE
    # STU MOD PROG
    # LS MA SCORE
    # RW MA SCORE
    # MODULE ASSESSMENT SCORE
    # STU MOD PROG
    # LS MA SCORE
    # RW MA SCORE
    # MODULE ASSESSMENT SCORE
    # BRAND NAME
    # MODEL NUM
    # OS NAME
    # OS VERSION
    # COMPANY NAME
    # SALES NAME
    # SALES ID
    # SALES TYPE

    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    inst_id = None
    dom_id = None
    dept_id = None
    stu_ids = []

    scores = {}

    form = DataDumpFilterForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        selected_columns = form.cleaned_data.get("Select_columns")

        if not selected_columns:
            selected_columns = [
                "institution",
                "student_name",
                "roll_number",
                "email",
                "phone",
                "age_range",
                "year_of_study",
                "gender",
            ]        
        # inst = form.cleaned_data.get("institution")
        # year = form.cleaned_data.get("year_of_study")
        # scores = prepare_data_dump(
        #     inst_id=inst.id if inst else None,
        #     year_of_study=year
        # )
        inst_qs  = form.cleaned_data.get("institution")
        dept_qs  = form.cleaned_data.get("department")
        years    = form.cleaned_data.get("year_of_study")

        inst_ids = list(inst_qs.values_list("id", flat=True)) if inst_qs else None
        dept_ids = list(dept_qs.values_list("id", flat=True)) if dept_qs else None

        scores = prepare_data_dump(
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            year_of_study=years if years else None,
        )
        # print(scores)
        all_fixed_cols = [
            ("institution", "INSTITUTION NAME"),
            ("area", "AREA"),
            ("city", "CITY"),
            ("state", "STATE"),
            ("pincode", "PINCODE"),
            ("student_name", "NAME OF STUDENT"),
            ("roll_number", "ROLL NUMBER"),
            ("email", "EMAIL"),
            ("phone", "PH"),
            ("age_range", "AGE RANGE"),
            ("year_of_study", "YEAR OF STUDY"),
            ("gender", "GENDER"),
            ("paid_ind", "PAID IND"),
            ("start_dt", "START DT"),
            ("end_dt", "END DT"),
            ("duration", "DURATION"),
            ("pass_percentage", "PASS PERCENTAGE"),
            ("login_status", "LOGIN STATUS"),
            ("started_course", "STARTED COURSE"),
            ("final_price", "FINAL PRICE"),
            ("department", "DEPARTMENT"),
            ("domain", "DOMAIN"),
            ("brand_name", "BRAND NAME"),
            ("model_num", "MODEL NUM"),
            ("os_name", "OS NAME"),
            ("os_version", "OS VERSION"),
            ("company_name", "COMPANY NAME"),
            ("sales_name", "SALES NAME"),
            ("sales_id", "SALES ID"),
            ("sales_type", "SALES TYPE"),
            ("lpa_status", "LPA STATUS"),
            ("lpa_score", "LPA OVERALL SCORE"),
            ("lpa_grade", "LPA CEFR GRADE"),
        ]
        def get_header_row(scores):
            # fixed_cols = [
            #     "INSTITUTION NAME",
            #     "AREA",
            #     "CITY",
            #     "STATE",
            #     "PINCODE",
            #     "NAME OF STUDENT",
            #     "ROLL NUMBER",
            #     "EMAIL",
            #     "PH",
            #     "AGE RANGE",
            #     "YEAR OF STUDY",
            #     "GENDER",
            #     "PAID IND",
            #     "START DT",
            #     "END DT",
            #     "DURATION",
            #     "PASS PERCENTAGE ",
            #     "LOGIN STATUS",
            #     "STARTED COURSE",
            #     "FINAL PRICE",
            #     "DEPARTMENT",
            #     "DOMAIN",
            #     "BRAND NAME",
            #     "MODEL NUM",
            #     "OS NAME",
            #     "OS VERSION",
            #     "COMPANY NAME",
            #     "SALES NAME",
            #     "SALES ID",
            #     "SALES TYPE",
            #     # LPA columns
            #     "LPA STATUS",
            #     "LPA OVERALL SCORE",
            #     "LPA CEFR GRADE",
            # ]
            
            fixed_cols = [label for key, label in all_fixed_cols if key in selected_columns]
            row1 = fixed_cols + flatten(
                [
                    (mod.upper(), mod.upper(), mod.upper(), mod.upper(),mod.upper(),mod.upper(),mod.upper())
                    for mod in scores.get("uniq_mods", [])
                ]
            )

            row2 = ["" for c in fixed_cols] + flatten(
                [
                    (
                        "START DATE",
                        "END DATE",
                        "STU MOD PROG",
                        "LS MA SCORE",
                        "RW MA SCORE",
                        "MODULE ASSESSMENT SCORE",
                        "RETAKE COUNT"
                    )
                    for mod in scores.get("uniq_mods", [])
                ]
            )

            return [row1, row2]
        
        def get_row(score):
            # row = [
            #     score["institution"]["title"],
            #     score["institution"]["area"],
            #     score["institution"]["city"],
            #     score["institution"]["state_prov"]["title"]
            #     if score["institution"].get("state_prov")
            #     else "",
            #     score["institution"]["pincode"],
            #     score["full_name"],
            #     score["roll_no"],
            #     score["email"],
            #     score["ph"],
            #     score["age_range"],
            #     score["year_of_study"],
            #     score["gender"],
            #     score["paid_ind"],
            #     score["start_dt"],
            #     score["end_dt"],
            #     score["duration_in_days"],
            #     score["pass_percent"],
            #     "yes" if score["user_id"] else "no",
            #     "yes" if score["mod_topic_progs"] else "no",
            #     score["final_price"],
            #     score["dept"]["title"],
            #     score["dept"]["domain"]["title"],
            #     score["brand_name"],
            #     score["model_num"],
            #     score["os_name"],
            #     score["os_version"],
            #     score["institution"]["sales"].get("company_name")
            #     if score["institution"].get("sales")
            #     else "",
            #     score["institution"]["sales"].get("full_name")
            #     if score["institution"].get("sales")
            #     else "",
            #     score["institution"]["sales"].get("sales_id")
            #     if score["institution"].get("sales")
            #     else "",
            #     score["institution"]["sales"].get("sales_type")
            #     if score["institution"].get("sales")
            #     else "",
            #     score.get("lpa_status", ""),
            #     score.get("lpa_overall_score", ""),
            #     score.get("lpa_cefr_grade", ""),
            # ] + flatten(
            #     [
            #         (
            #             try_get(s, ["start_date"]),
            #             try_get(s, ["end_date"]),
            #             try_get(s, ["prog", "value"]),
            #             try_get(s, ["prog", "lsscore"]),
            #             try_get(s, ["prog", "rwscore"]),
            #             try_get(s, ["prog", "score"]),
            #             try_get(s, ["retake_count"]),
            #         )
            #         for s in score.get("reorder_scores", [])
            #     ]
            # )
            row_map = {
    "institution": score["institution"]["title"],
    "area": score["institution"]["area"],
    "city": score["institution"]["city"],
    "state": score["institution"]["state_prov"]["title"] if score["institution"].get("state_prov") else "",
    "pincode": score["institution"]["pincode"],
    "student_name": score["full_name"],
    "roll_number": score["roll_no"],
    "email": score["email"],
    "phone": score["ph"],
    "age_range": score["age_range"],
    "year_of_study": score["year_of_study"],
    "gender": score["gender"],
    "paid_ind": score["paid_ind"],
    "start_dt": score["start_dt"],
    "end_dt": score["end_dt"],
    "duration": score["duration_in_days"],
    "pass_percentage": score["pass_percent"],
    "login_status": "yes" if score["user_id"] else "no",
    "started_course": "yes" if score["mod_topic_progs"] else "no",
    "final_price": score["final_price"],
    "department": score["dept"]["title"],
    "domain": score["dept"]["domain"]["title"],
    "brand_name": score["brand_name"],
    "model_num": score["model_num"],
    "os_name": score["os_name"],
    "os_version": score["os_version"],
    "company_name": score["institution"]["sales"].get("company_name") if score["institution"].get("sales") else "",
    "sales_name": score["institution"]["sales"].get("full_name") if score["institution"].get("sales") else "",
    "sales_id": score["institution"]["sales"].get("sales_id") if score["institution"].get("sales") else "",
    "sales_type": score["institution"]["sales"].get("sales_type") if score["institution"].get("sales") else "",
    "lpa_status": score.get("lpa_status", ""),
    "lpa_score": score.get("lpa_overall_score", ""),
    "lpa_grade": score.get("lpa_cefr_grade", ""),
}
            row = [row_map[key] for key, label in all_fixed_cols if key in selected_columns]
            module_data = flatten(
                [
                    (
                        try_get(s, ["start_date"]),
                        try_get(s, ["end_date"]),
                        try_get(s, ["prog", "value"]),
                        try_get(s, ["prog", "lsscore"]),
                        try_get(s, ["prog", "rwscore"]),
                        try_get(s, ["prog", "score"]),
                        try_get(s, ["retake_count"]),
                    )
                    for s in score.get("reorder_scores", [])
                ]
            )

            return row + module_data
        # if inst:
        #     file_name = f"{inst.title.replace(' ', '_')}_data_dump"
        # new
        # if inst_ids:
        #     file_name = "_".join(
        #         Institution.objects.filter(id__in=inst_ids).values_list("title", flat=True)
        #     ).replace(" ", "_") + "_data_dump"
        # else:
        #     file_name = "data_dump"
        file_name = "data_dump_report_multi"
        return download_csv(scores, file_name, get_header_row, get_row)

    return render(request, "org/data_dump.html", {"curr_tab": "data_dump", "form": form})

    # this is for chained dropdown
    # inst_id = request.POST.get("institution")
    # try:
    #     Institution.objects.get(pk=inst_id)
    # except Exception as e:
    #     inst_id = None
    # #
    # form = RptParamForm(
    #     request.POST,
    #     institution=inst_id,
    #     inst_ids=inst_ids,
    #     dept_ids=dept_ids,
    #     limit_inst=limit_inst,
    #     limit_dept=limit_dept,
    # )
    #     if form.is_valid():
    #         # cd = form.cleaned_data

    #         # dom = cd.get("domain")
    #         # dept = cd.get("dept")
    #         # students = cd.get("students")
    #         # if dom:
    #         #     dom_id = dom.id

    #         # if dept:
    #         #     dept_id = dept.id

    #         # if students:
    #         #     stu_ids = [s.id for s in students]

    #     else:
    #         pass

    # else:
    #     form = RptParamForm(
    #         inst_ids=inst_ids,
    #         dept_ids=dept_ids,
    #         limit_inst=limit_inst,
    #         limit_dept=limit_dept,
    #     )

    # context = {"curr_tab": "stu_mas_report", "form": form}
    # context.update(scores)
    # # context.update()
    # return render(request, "org/data_dump.html", context)


from decimal import ROUND_HALF_UP, ROUND_HALF_DOWN, ROUND_HALF_EVEN


def round_to_0dec(value):
    rounded_value = value.quantize(decimal.Decimal("1"), rounding=ROUND_HALF_UP)

    return rounded_value


def calc_price(p):
    price = decimal.Decimal(0)

    # discounted price
    price = round_to_0dec(p.price - (p.price * p.disc_perc / decimal.Decimal(100)))

    # gst
    gst = decimal.Decimal(0)
    for tax in p.intra_st_taxes.all():
        gst += price * tax.perc / decimal.Decimal(100)

    # + gst
    price = price + round_to_0dec(gst)

    return price

def prepare_data_dump(inst_ids=None, dept_ids=None, year_of_study=None):
    # prcing
    p_qs = Pricing.objects.all()
    price_lst = list(filter(lambda x: x.institution is None and x.dept is None, p_qs))
    platform_pricing = price_lst[0]
    pricing_dict = {p.institution_id: p for p in p_qs if p.institution is not None}
    inst_qs = Institution.objects.filter(status="onboarded")
    inst_pricing_dict = {}
    for inst in inst_qs:
        p = pricing_dict.get(inst.id)
        if not p:
            p = platform_pricing
        inst_pricing_dict[inst.id] = calc_price(p)

    # pass percent
    pp_qs = PassPercent.objects.all()
    pp_lst = list(filter(lambda x: x.institution is None, pp_qs))

    platform_pp = pp_lst[0]

    pp_dict = {p.institution_id: p for p in pp_qs if p.institution is not None}
    inst_pp_dict = {}
    for inst in inst_qs:
        p = pp_dict.get(inst.id)
        if not p:
            p = platform_pp
        inst_pp_dict[inst.id] = p.percent

    # student data
    spec = [
        {
            "institution": [
                "id",
                "title",
                "area",
                "city",
                {"state_prov": ["title"]},
                "pincode",
                {"sales": ["company_name", "full_name", "sales_id", "sales_type"]},
            ]
        },
        "id",
        "full_name",
        "roll_no",
        "email",
        "ph",
        "age_range",
        "year_of_study",
        "gender",
        "paid_ind",
        "start_dt",
        "end_dt",
        "duration_in_days",  # PASS PERCENTAGE   LOGIN STATUS    STARTED COURSE FINAL PRICE
        {"dept": ["title", {"domain": ["title"]}]},
        {
            "mod_topic_progs": [
                # pairs.filter(topic_uniq_id__endswith="as"),
                "mod_uniq_id",
                "topic_uniq_id",
                "value",
                "score",
                "rwscore",
                "lsscore",
            ]
        },
        "brand_name",
        "model_num",
        "os_name",
        "os_version",
        "user_id",  # started course
        {
            "mod_progs":[
                "created",
                "mod_uniq_id",
                "topic_uniq_id",
                "section_uniq_id",
            ]
        },
        {
            "mod_assess":[
                "uniq_id",
                "assess_uniq_id",
                "assess",
            ]
        }
    ]
    # today = datetime.now().date()

    qs = Student.objects.filter(
        # paid_ind="pp",
        # start_dt__lte=today,
        # end_dt__gte=today,
        institution__status="onboarded",
    )
    # Apply filters
    # if inst_id:
    #     qs = qs.filter(institution_id=inst_id)

    # if year_of_study:
    #     qs = qs.filter(year_of_study=year_of_study)
    if inst_ids:
        qs = qs.filter(institution_id__in=inst_ids)

    if dept_ids:
        qs = qs.filter(dept_id__in=dept_ids)

    if year_of_study:
        qs = qs.filter(year_of_study__in=year_of_study)
    # if limit_inst:
    #     qs = qs.filter(institution_id__in=inst_ids)

    # if limit_dept:
    #     qs = qs.filter(dept_id__in=dept_ids)

    # # qs = Student.objects.all()
    # if inst_id:
    #     qs = qs.filter(institution_id=inst_id)
    # if dept_id:
    #     qs = qs.filter(dept_id=dept_id)
    # if dom_id:
    #     qs = qs.filter(dept__domain_id=dom_id)
    # if stu_ids:
    #     qs = qs.filter(id__in=stu_ids)

    prepare, project = specs.process(spec)
    queryset = prepare(qs)

    scores = {
        "scores": [project(instance) for instance in queryset],
    }
    # *********

    lpa_qs = LpaAssessment.objects.select_related("student")
    lpa_by_student = {lpa.student_id: lpa for lpa in lpa_qs}

    for s in scores.get("scores"):
        lpa = lpa_by_student.get(s["id"])
        if lpa:
            s["lpa_status"] = lpa.status
            s["lpa_overall_score"] = lpa.overall_score
            s["lpa_cefr_grade"] = lpa.cefr_grade
        else:
            s["lpa_status"] = ""
            s["lpa_overall_score"] = ""
            s["lpa_cefr_grade"] = ""
        # build curr prog
        s["m_prog_dict"] = {}
        s["module_dates"] = {}
        for m in s.get("mod_topic_progs", []):
            if m.get("mod_uniq_id"):
                curr_prog = s["m_prog_dict"].get(m.get("mod_uniq_id"))
                if not curr_prog:
                    s["m_prog_dict"][m.get("mod_uniq_id")] = m.get("value")
                else:
                    if m.get("value", 0) > curr_prog:
                        s["m_prog_dict"][m.get("mod_uniq_id")] = m.get("value")
        
        for m in s.get("mod_progs", []):
            mod_id = m.get("mod_uniq_id")
            topic_id = m.get("topic_uniq_id")
            created_date = m.get("created")

            if mod_id:
                if mod_id not in s["module_dates"]:
                    s["module_dates"][mod_id] = {"start_date": None, "end_date": None}

                if topic_id.endswith("t1") and topic_id.startswith(mod_id) and s["module_dates"][mod_id]["start_date"] is None:
                    s["module_dates"][mod_id]["start_date"] = created_date.date()
                # For module assessments
                if topic_id.endswith("as") and topic_id.startswith(mod_id):
                    s["module_dates"][mod_id]["end_date"] = created_date.date()
                # For final assessments  
                if topic_id == mod_id:
                    s["module_dates"][mod_id]["start_date"] = created_date.date()
    
        for m in s.get("mod_assess", []):
            
            mod_id = m.get("uniq_id")
            assess_id = m.get("assess_uniq_id")
            ass = m.get("assess")

            # Ensure s["mod_assess"] is a dictionary
            if not isinstance(s.get("mod_assess"), dict):
                s["mod_assess"] = {}

            if mod_id:
                if mod_id not in s["mod_assess"]:
                    s["mod_assess"][mod_id] = {"retaken": None, "retakeCount": 0}
                
                if assess_id and assess_id.endswith("as") and assess_id.startswith(mod_id):
                    if isinstance(ass, dict): 
                        new_retake_count = ass.get("retakeCount", 0)

                        if new_retake_count > s["mod_assess"][mod_id]["retakeCount"]:
                            s["mod_assess"][mod_id]["retakeCount"] = new_retake_count

        s["m_dict"] = {}
        for m in filter(
            lambda x: x.get("topic_uniq_id").endswith("as"),    
            s.get("mod_topic_progs", []),
        ):
            if m.get("mod_uniq_id"):
                s["m_dict"][m.get("mod_uniq_id")] = m

    uniq_mod_set = set()
    for s in scores.get("scores"):
        for m in s.get("mod_progs", []):
            if m.get("mod_uniq_id"):
                uniq_mod_set.add(m.get("mod_uniq_id"))

    uniq_mods = sorted(list(uniq_mod_set), key=normalize_mod_name)
    logger.info(uniq_mods)

    for s in scores.get("scores"):
        # price
        price = inst_pricing_dict.get(s["institution"]["id"], 0)
        s["final_price"] = price

        # pass percent
        pp = inst_pp_dict.get(s["institution"]["id"], 0)
        s["pass_percent"] = pp

        if not isinstance(s.get("mod_assess"), dict):
            s["mod_assess"] = {}
        # mod assess and prog
        s["reorder_scores"] = [
            {
                "mod": uniq_mod_id,
                "prog": s["m_dict"].get(uniq_mod_id, {}),
                "start_date": s["module_dates"].get(uniq_mod_id, {}).get("start_date"),
                "end_date": s["module_dates"].get(uniq_mod_id, {}).get("end_date"),
                "retake_count":s["mod_assess"].get(uniq_mod_id, {}).get("retakeCount")
            }
            for uniq_mod_id in uniq_mods
        ]
        for mod_score in s["reorder_scores"]:
            if s["m_dict"].get(mod_score["mod"]):
                mod_score["prog"] = s["m_dict"].get(mod_score["mod"])
            else:
                curr_prog = s["m_prog_dict"].get(mod_score["mod"])
                if curr_prog:
                    mod_score["prog"].update({"value": curr_prog})

    # ************

    scores.update(
        {
            "uniq_mods": uniq_mods,
        }
    )

    return scores
# email otp feature
def send_email_with_callback_token(user, mobile_token, **kwargs):
        try:
            student_email = Student.objects.get(
                user=user
            ) 
            email_service = EmailService()
            to_email = student_email.email.lower().strip()
            subject = "Your OTP for FluenC App login"
            html_body = f"""
                    <p>Dear {student_email.full_name},</p> 
                    <p>Please use the OTP <b>{mobile_token}</b> to log into the FluenC App.</p> 
                    <p>Note - the OTP is valid for only 10 minutes, and can be used only once.</p> 
                    <p>Regards,<br>Team FluenC</p>
            """
                
            # body = "Dear " + {student_email.full_name }+ "\n\nPlease use the OTP " + {mobile_token} + " to log into the FluenC App." + "\n\nNote - the OTP is valid for only 15 minutes, and can be used only once." + "\n\nRegards,\nTeam FluenC"
            body = (
                f"Dear {student_email.full_name},\n\n"
                f"Please use the OTP {mobile_token} to log into the FluenC App.\n\n"
                "Note - the OTP is valid for only 10 minutes, and can be used only once.\n\n"
                "Regards,\nTeam FluenC"
            )
            email_service.send_email(to_email,subject,body, html_body=html_body)
            return Response({"message": "OTP sent to your registered Email Id"}, status=status.HTTP_200_OK)
        except Student.DoesNotExist:
            logger.error("No Student associated with this user - %s.", user.email)
            raise Exception("no_student_assoc")
        except:
            logger.exception("Error while sending email via aws.")
            return False
        
@api_view(["POST"])   
def device_token(request):
    if request.method == "POST":
        serializer = devicetoken(data=request.data)
        if serializer.is_valid():
            try:
                response_data = serializer.device_token_serializer(user=request.user)
                return Response({"success": "Device token updated successfully."}, status=status.HTTP_200_OK)
            except serializers.ValidationError as e:
                return Response({"error": [str(e.detail[0])]}, status=status.HTTP_400_BAD_REQUEST)
        else:
            error_messages = [str(error[0]) for error in serializer.errors.values()]
            return Response({"error": error_messages}, status=status.HTTP_400_BAD_REQUEST)

@api_view(["POST", "GET"])
def verify_qrcode_payment(request):
    """
    Verify payment status using Razorpay's inbuilt methods.
    """
    qr_id = request.query_params.get("qr_id") if request.method == "GET" else request.data.get("qr_id")
    if not qr_id:
        return Response({"error": "qr_id is required."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        logger.info(f"Received qr_id: {qr_id}")
        response = validate_qr_payment(qr_id)
        if response.status_code != 200:
            return Response({"error": "Error fetching payment details from Razorpay"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        payments = response.json()
        print("successs")
        successful_payment = next(
            (p for p in payments.get("items", []) if p.get("status") == "captured"), None
        )

        if successful_payment:
            print("if condition")
            payment_id = successful_payment.get("id")
            amount = successful_payment.get("amount") / 100  # Convert paise to INR
            # Update database records based on successful payment
            Order.objects.filter(qr_id=qr_id).update(
                pg_payment_state="captured",
                razorpay_payment_id=payment_id,
            )
            student = Student.objects.get(user=request.user)
            if student.paid_ind =="np":
                inst = Institution.objects.get(id=student.institution_id)
                dur = get_course_duration(inst,student.dept)
                # logger.info(f"{dur}")
                today = datetime.now().date()
                end_dt = today + timedelta(days=dur)
                Student.objects.filter(id=student.id).update(
                    start_dt=today,
                    end_dt=end_dt,
                    duration_in_days=dur,
                    paid_ind="pp",
                    payment_type = "scanner",
                    payment_amount = amount,
                )
            # Close the QR code after successful payment
            close_qr_code(qr_id)
            return Response({"status": "success", "message": "Payment verified and QR code closed."}, status=status.HTTP_200_OK)
        return Response({"error": "The payment is still pending and has not been completed yet."}, status=status.HTTP_400_BAD_REQUEST)

    except razorpay.errors.BadRequestError as e:
        return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({"error": "Something went wrong. " + str(e)},status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        # dashboard total revenue : 327
        
@api_view(["POST"])
def close_qrcode(request):
    """
    Close QR code 
    """
    qr_id = request.data.get("qr_id")
    if not qr_id:
        return Response({"error": "qr_id is required."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        logger.info(f"Received qr_id: {qr_id}")
        response = validate_qr_payment(qr_id)
        if response.status_code != 200:
            return Response({"error": "Error fetching payment details from Razorpay"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        payments = response.json()
        print("successs")
        successful_payment = next(
            (p for p in payments.get("items", []) if p.get("status") == "captured"), None
        )

        if successful_payment:
            payment_id = successful_payment.get("id")
            amount = successful_payment.get("amount") / 100  # Convert paise to INR
            # Update database records based on successful payment
            Order.objects.filter(qr_id=qr_id).update(
                pg_payment_state="captured",
                razorpay_payment_id=payment_id,
            )
            student = Student.objects.get(user=request.user)
            if student.paid_ind =="np":
                inst = Institution.objects.get(id=student.institution_id)
                dur = get_course_duration(inst,student.dept)
                # logger.info(f"{dur}")
                today = datetime.now().date()
                end_dt = today + timedelta(days=dur)
                Student.objects.filter(id=student.id).update(
                    start_dt=today,
                    end_dt=end_dt,
                    duration_in_days=dur,
                    paid_ind="pp",
                    payment_type = "scanner",
                    payment_amount = amount,
                )
            # Close the QR code after successful payment
            close_qr_code(qr_id)
            return Response({"status" : "success","amount": "paid", "message": "The payment has been received, and the QR code has been successfully closed."}, status=status.HTTP_200_OK)
        else:
            logger.error(f"Failed to close QR code {qr_id}. Response: {payments}")
            return Response({"status" : "success", "amount": "not paid", "message": "The QR code has been successfully closed, but no payment was received."}, status=status.HTTP_200_OK)
    except Exception as e:
        return Response({"error": "Something went wrong. " + str(e)},status=status.HTTP_500_INTERNAL_SERVER_ERROR)

def grammar_correction(input_sentence):
    correction_prompt = f"""
                You are an expert editor tasked with identifying and correcting vocabulary errors in English text.
                1. Identify grammar mistakes,  sentence structure vocabulary mistakes and incorrect word usage.
                2. Count the **total number of words** in the sentence.
                3. Count the **total number of grammar errors** found.
                4. Correct the sentence while highlighting the corrected words using the following format:
                - Wrap each corrected word in `<span style="background-color: yellow; color: red;">corrected_word</span>`.
                5. Return the response in **valid JSON format**.

                ### JSON Output Format:
                {{
                    "total_words": <total_word_count>,
                    "total_errors": <total_error_count>,
                    "corrected_sentence": "Updated sentence with highlighted corrections",
                    # "changes": [
                    #     {{
                    #         "original": "word/phrase",
                    #         "corrected": "word/phrase",
                    #         "explanation": "Brief explanation",
                    #     }}
                    # ]
                }}
                Here is the input text:
                "{input_sentence}"
                Ensure the response is **valid JSON format** ,Do NOT provide any explanation.
                """
    return correction_prompt
def arrayCorrection(instruction,array):
    correction_prompt = f"""
                You are a precise evaluator with a specific task.
                Analyze each item in this array: {array}
                For each item, determine:
                {instruction}

                Return ONLY a JSON array of boolean values where each element is true ONLY if the corresponding item meets ALL criteria specified above, otherwise false.Do NOT provide any explanation.

                Example desired output format: [true, false, ...]
                {{
                        "total_words": <total_word_count>,
                        "total_errors": <total_error_count>,
                        "corrected_sentence" : [true, false, ...]
                }}
                """
    return correction_prompt


from anthropic._exceptions import APIStatusError, RateLimitError, APIConnectionError
import random

def safe_claude_call(client, prompt, system_msg, max_tokens=500, messages=None):
    max_retries = 3
    if messages is None:
        messages = [{"role": "user", "content": prompt}]
    
    for attempt in range(max_retries):
        try:
            response = client.messages.create(
                # model="claude-3-5-sonnet-20240620", #response time good- 7s,performance-good -> NO deprecated
                # model="claude-3-5-sonnet-20241022",  #response time bad- 17s , performance-good  -> No
                # model = "claude-3-7-sonnet-20250219", #response time good- 7s,performance-good, compare to other models less tokens-No
                model = "claude-sonnet-4-20250514", #response time good-8s,performance-good -> Better
                max_tokens=max_tokens,
                temperature=0,
                system=system_msg,
                messages= messages
            )
            # print("sonnet-success")
            return response
        except (APIStatusError, RateLimitError, APIConnectionError) as e:
            status = getattr(e, 'status_code', None)
            if status == 429:
                # Retry only on 429 (Too Many Requests)
                if attempt < max_retries:
                    wait_time = (2 ** min(attempt, 6)) + random.uniform(0.5, 1.5)
                    # print(f"Retryable error 429. Waiting {wait_time:.2f}s before retry...")
                    time.sleep(wait_time)
                else:
                    print(f"Sonnet failed after {max_retries} retries due to 429. Falling back to Haiku.")
                    break 
            else:
                # print("Falling back to haiku")
                break  # exit retry loop and fallback
                
        except Exception as unknown_error:
            print("Unknown error:", str(unknown_error))
            break
    
    for attempt in range(max_retries):
        try:
            response = client.messages.create(
                model="claude-3-5-haiku-20241022",
                max_tokens=max_tokens,
                temperature=0,
                system=system_msg,
                messages=messages
            )
            # print("haiku-success")
            return response
        except Exception as e:
            logger.error({"error": str(e)})
            if attempt < max_retries-1:
                wait_time = (2 ** min(attempt, 6)) + random.uniform(0.5, 1.5)
                time.sleep(wait_time)
            else :
                # print(f"Haiku failed after {max_retries} retries. Returning error response.")
                return JsonResponse({"error": "Retry after a minute"}, status=500, headers={"Retry-After": "60"})


@api_view(["POST"])
@permission_classes((AllowAny,))
def analyze_text(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            input_sentence = data.get("input_sentence", "")
            topic = data.get("topic", "")
            client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

            if input_sentence and not topic:   
                correction_prompt = grammar_correction(input_sentence)   
            elif isinstance(input_sentence,list) and not isinstance(topic, list):
                correction_prompt = arrayCorrection(topic,input_sentence) 
            elif isinstance(input_sentence,list) and isinstance(topic, list):
                try:
                    if isinstance(topic, list) and len(topic) == len(input_sentence):
                        results = []
                        total_errors = 0
                        total_words = len(input_sentence)
                        for t, s in zip(topic, input_sentence):
                            relevance_prompt = f"""
                            You are a strict validator. 

                            Instruction: "{t}" 
                            Apply the instruction above to the following term: "{s}" 

                            Rules: 
                            - Do NOT accept phonetic similarities or near-matches 
                            - Do NOT guess or assume — if uncertain, reject 
                            - The term must exactly satisfy the instruction criteria 

                            Respond ONLY with "Relevant" or "Not Relevant". No extra explanation. 
                            """
                            # relevance_response = client.messages.create(
                            #     model="claude-3-5-sonnet-20240620",
                            #     # model="claude-3-haiku-20240307",
                            #     max_tokens=100,
                            #     temperature=0,
                            #     system="Strictly respond with 'Relevant' or 'Not Relevant'.",
                            #     messages=[{"role": "user", "content": relevance_prompt}]
                            # )
                            relevance_response = safe_claude_call(
                                client,
                                relevance_prompt.strip(),
                                system_msg="Strictly respond with 'Relevant' or 'Not Relevant'.",
                                max_tokens=100
                            )
                            if isinstance(relevance_response, JsonResponse):
                                return relevance_response 
                            result_text = relevance_response.content[0].text.strip().lower()
                            results.append(result_text == "relevant")
                            if result_text != "relevant":
                                total_errors +=1

                        return JsonResponse({
                            "total_words": total_words,
                            "total_errors": total_errors,
                            "error_percentage": round((total_errors / total_words) * 100, 2) if total_words > 0 else 0.0,
                            "corrected_text": results, 
                        })
                    else:
                        return JsonResponse({"success": False,"error": "Both topic and input_sentence length should be equal."},status=400)
                except Exception as e:
                    return JsonResponse({"error": str(e)}, status=500)
            else:                              
                if not input_sentence:
                    return JsonResponse({"success": False, "error": "input_sentence is required."}, status=400)
                # Step 1: Check Topic Relevance
                relevance_prompt = f"""
                You are a language expert. Determine if the following sentence is relevant to the given topic.
                Topic: "{topic}"
                Sentence: "{input_sentence}"
                Respond ONLY with "Relevant" or "Not Relevant". Do NOT provide any explanation.
                """
                # relevance_response = client.messages.create(
                #     model="claude-3-5-sonnet-20240620",
                #     # model="claude-3-haiku-20240307",
                #     max_tokens=100,
                #     temperature=0,
                #     system="Determine relevance with precision. Reply ONLY with 'Relevant' or 'Not Relevant'.",
                #     messages=[{"role": "user", "content": relevance_prompt}]
                # )
                relevance_response = safe_claude_call(
                    client,
                    relevance_prompt.strip(),
                    system_msg="Determine relevance with precision. Reply ONLY with 'Relevant' or 'Not Relevant'.",
                    max_tokens=100
                )
                if isinstance(relevance_response, JsonResponse):
                    return relevance_response 
                relevance_result = relevance_response.content[0].text.strip()
                if relevance_result.lower() == "not relevant":
                    return JsonResponse({"success": False, "message": "The input sentence is not relevant to the topic."})
                # Step 2: Correct Sentence with Highlighted Words
                correction_prompt = grammar_correction(input_sentence)

            # correction_response = client.messages.create(
            #     model="claude-3-5-sonnet-20240620",
            #     # model="claude-3-haiku-20240307",
            #     max_tokens=1000,
            #     temperature=0,
            #     system="You are a precise and formal English vocabulary corrector. STRICTLY return JSON.",
            #     messages=[{"role": "user", "content": correction_prompt}]
            # )
            correction_response = safe_claude_call(
                client,
                correction_prompt.strip(),
                system_msg="You are a precise and formal English vocabulary corrector. STRICTLY return JSON.",
                max_tokens=1000
            )
            if isinstance(correction_response, JsonResponse):
                return correction_response 
            raw_response = correction_response.content[0].text.strip()
            try:
                if raw_response.startswith("```"):
                    # Remove starting and ending triple backticks and any language tag
                    raw_response = raw_response.strip('`')
                    # If "json" is present at the start after removing backticks
                    if raw_response.lower().startswith("json"):
                        raw_response = raw_response[4:].strip()

                # Optionally, ensure only the JSON object remains
                # Find the first '{' and last '}'
                start_idx = raw_response.find('{')
                end_idx = raw_response.rfind('}')
                if start_idx != -1 and end_idx != -1:
                    raw_response = raw_response[start_idx:end_idx+1]

                # Now safely parse
                corrections = json.loads(raw_response)
            except json.JSONDecodeError:
                return JsonResponse({"success": False, "error": "Claude AI returned an invalid JSON response."}, status=500)
            return JsonResponse({
                "total_words": corrections["total_words"],
                "total_errors": corrections["total_errors"],
                "error_percentage": round((corrections["total_errors"] / corrections["total_words"]) * 100, 2) if corrections["total_words"] > 0 else 0.0,
                "corrected_text": corrections["corrected_sentence"],  # Now includes highlighted corrections
                # "corrections": corrections["changes"]
            })
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)
    return JsonResponse({"error": "Only POST method is allowed"}, status=405)

@api_view(["POST"])
def start_lpa_assessment(request):
    """
    Start LPA Assessment:
    - Creates LpaAssessment
    - Creates LpaQuestionResponse entries for all questions
    """

    student_roll = request.data.get("student_roll")

    if not student_roll:
        return Response(
            {"error": "student_roll is required"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        student = Student.objects.get(roll_no=student_roll)
    except Student.DoesNotExist:
        return Response(
            {"error": "Invalid student_roll"},
            status=status.HTTP_404_NOT_FOUND
        )

    with transaction.atomic():
        # Create Assessment
        assessment, _ = LpaAssessment.objects.update_or_create(
            student=student,
            defaults={
                "status": "in_progress",
                "scoring_status": "pending",
                # "overall_score": None,
                # "cefr_grade": None,
                "completed_at": None
            }
        )
        
        # Fetch active questions
        questions = LpaQuestionsMaster.objects.filter(is_active=True)

        # Create or update response records (fresh values every time)
        for question in questions:
            LpaQuestionResponse.objects.update_or_create(
                assessment=assessment,
                question=question,
                defaults={
                    "student": student,
                    "processing_status": "pending",
                    "user_response_text": None,
                    "user_audio_url": None,
                    "question_score": None,
                    "exact_match_score": 0,
                    "pronunciation_score": 0,
                    "relevance_score": 0,
                    "spelling_score": 0,
                    "puncuations_score": 0,
                    "updated_at": None
                }
            )
        
        # Reset section scores if assessment existed      
        # section_qs = LpaSectionScores.objects.filter(
        #     student=student,
        #     assessment=assessment
        # )

        # if section_qs.exists():
        #     section_qs.update(
        #         section_score=0,
        #         total_questions=0,
        #         questions_attempted=0,
        #         updated_at=timezone.now()
        #     )
        
        # Reset LSWR Scores if assessment existed
        # lsrw_qs = LpaLsrwScores.objects.filter(
        #     student=student,
        #     assessment=assessment
        # )

        # if lsrw_qs.exists():
        #     lsrw_qs.update(
        #         listening_score=0,
        #         speaking_score=0,
        #         reading_score=0,
        #         writing_score=0,
        #         overall_score=0,
        #         cefr_grade="NA",
        #         updated_at=timezone.now()
        #     )

    return Response(
        {
            "message": "LPA assessment started successfully",
            "assessment_id": assessment.id,
            "total_questions": questions.count(),
            "status": assessment.status,
            "scoring_status": assessment.scoring_status
        },
        status=status.HTTP_201_CREATED
    )

@api_view(["POST"])
def stu_lpa_write_api(request):
    try:
        student_roll = request.data.get("student_roll")
        question_id = request.data.get("question_uniq_id")
        user_ans = request.data.get("user_ans")

        # Update LPA score responses
        pronunciation_score = 0
        exact_match_score = 0
        relevance_score = 0
        spelling_score = 0
        puncuations_score = 0   
        final_score = 0

        if not student_roll or not question_id:
            return Response(
                {"error": "student_roll and question_uniq_id are required."},
                status=status.HTTP_400_BAD_REQUEST
            )
        student = Student.objects.get(roll_no=student_roll)      
        assessment = LpaAssessment.objects.filter(
            student=student,
            # status="in_progress"
        ).order_by("-started_at").first()

        if assessment:
            question = LpaQuestionsMaster.objects.filter(
                question_uniq_id=question_id,
                is_active=True
            ).first()

            if question:
                # Question data
                question_uniq_id = question.question_uniq_id
                section_name = question.section
                scoring_type = question.scoring_type
                question_text = question.question_text
                exact_match_weight = question.exact_match_weight
                pronounciation_weight = question.pronunciation_weight
                relevance_weight = question.relevance_weight
                spelling_weight = question.spelling_weight
                puncuations_weight = question.puncuations_weight

                if section_name == "D":
                    relevance_score, spelling_score = get_relevance_score(
                        question = question_text,
                        user_answer = user_ans,
                        sec_name = section_name
                    )

                    final_score = (
                        (relevance_score * float(relevance_weight)) +
                        (spelling_score * float(spelling_weight))
                    ) / max(
                        float(relevance_weight + spelling_weight), 1
                    )
                elif section_name == "E":
                    exact_match_score, spelling_score, puncuations_score = get_relevance_score(
                        question = question_text,
                        user_answer = user_ans,
                        sec_name = section_name
                    )
                    final_score = (
                        (exact_match_score * float(exact_match_weight)) +
                        (spelling_score * float(spelling_weight)) +
                        (puncuations_score * float(puncuations_weight))
                    ) / max(
                        float(exact_match_weight + spelling_weight + puncuations_weight), 1
                    )
                elif section_name == "F":
                    relevance_score, spelling_score, puncuations_score = get_relevance_score(
                        question = question_text,
                        user_answer = user_ans,
                        sec_name = section_name
                    )
                    final_score = (
                        (relevance_score * float(relevance_weight)) +
                        (spelling_score * float(spelling_weight)) +
                        (puncuations_score * float(puncuations_weight))
                    ) / max(
                        float(relevance_weight + spelling_weight + puncuations_weight), 1
                    )
                elif section_name == "H":
                    exact_match_score, spelling_score = get_relevance_score(
                        question = question_text,
                        user_answer = user_ans, 
                        sec_name = section_name
                    )
                    final_score = (
                        (exact_match_score * float(exact_match_weight)) +
                        (spelling_score * float(spelling_weight))
                    ) / max(
                        float(exact_match_weight + spelling_weight), 1
                    )

                else: 
                    return Response(
                        {"error": "Invalid section name."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                LpaQuestionResponse.objects.filter(
                    assessment=assessment,
                    question=question,
                    student=student
                ).update(
                    user_audio_url= None,
                    user_response_text=user_ans,
                    exact_match_score = exact_match_score,
                    pronunciation_score = pronunciation_score,
                    relevance_score = relevance_score,
                    spelling_score = spelling_score,
                    puncuations_score = puncuations_score,
                    question_score=round(final_score, 2),
                    processing_status="completed",
                    updated_at=timezone.now()
                )
                return Response(
                    {
                        "status": "success",
                        "student": student_roll,
                        "question": question_text,
                        "user_ans": user_ans,
                        "lpa_pronounciation_score": pronunciation_score,
                        "lpa_accuracy_score": exact_match_score,
                        "lpa_relevance_score": relevance_score,
                        "lpa_spelling_score": spelling_score,
                        "lpa_puncuations_score": puncuations_score,
                        "lpa_final_score": round(final_score, 2)
                    },
                    status=status.HTTP_201_CREATED
                )
            else:
                return Response(
                    {"error": "Question not found."},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            return Response(
                {"error": "This student have already completed the assessment or assessment not found."},
                status=status.HTTP_404_NOT_FOUND
            )
    except Student.DoesNotExist:
        return Response(
            {"error": "Invalid student_roll"},
            status=status.HTTP_404_NOT_FOUND
        )
    except Exception as e:
        logger.error(f"Error in stu_lpa_write_api: {str(e)}")
        return Response(
            {"error": "An error occurred while processing the request."},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


# LEVEL MAPPING
def get_level_from_grade(grade):
    return {
        "A1": "Beginner",
        "A2": "Elementary",
        "B1": "Intermediate",
        "B2": "Competent",
        "C1": "Advanced",
        "C2": "Proficient",
    }.get(grade, "NA")

def build_claude_prompt(lsrw):
    return f"""
    You are an English language assessment expert.

    CEFR to Level mapping (DO NOT CHANGE):
    A1 = Beginner
    A2 = Elementary
    B1 = Intermediate
    B2 = Competent
    C1 = Advanced
    C2 = Proficient

    Student scores:
    Listening: {lsrw.listening_score}
    Speaking: {lsrw.speaking_score}
    Reading: {lsrw.reading_score}
    Writing: {lsrw.writing_score}
    CEFR Grade: {lsrw.cefr_grade}

    Rules:
    1. Use ONLY the CEFR mapping above.
    2. Give ONE strength (best skill or skills) and why it works
    3. Give ONE improvement (weakest skill) its real-world impact and a concrete strategy.
    4. Keep all messages VERY short and crisp.
    5. Do NOT mention scores, CEFR labels, or levels.
    6. Output STRICT JSON only.
    7. Follow the exact structure below.

    Required response format:
    {{
    "feedback": {{
        "strengths": [
        {{
            "type": "success",
            "message": "<short strength message (max 12 words)>"
        }}
        ],
        "improvements": [
        {{
            "type": "warning",
            "message": "<short improvement message (max 12 words)>"
        }}
        ]
    }},
    "summary": "<short summary (max 12 words)>"
    }}
    """

def generate_ai_feedback(lsrw):
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    prompt = build_claude_prompt(lsrw)

    response = safe_claude_call(
        client,
        prompt.strip(),
        system_msg="You are an English assessment expert. STRICTLY return JSON only.",
        max_tokens=350
    )

    if response is None or hasattr(response, "status_code"):
        return None, None

    raw_text = response.content[0].text.strip()

    # --- JSON cleanup (important for Claude) ---
    if raw_text.startswith("```"):
        raw_text = raw_text.strip("`")
        if raw_text.lower().startswith("json"):
            raw_text = raw_text[4:].strip()

    start = raw_text.find("{")
    end = raw_text.rfind("}")
    raw_text = raw_text[start:end + 1]

    data = json.loads(raw_text)

    return data.get("feedback", {}), data.get("summary", "")


@api_view(["GET"])
def get_lpa_assessment_result(request):
    try:
        student_roll = request.query_params.get("student_roll")

        if not student_roll:
            return Response(
                {"error": "student_roll is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        student = Student.objects.get(roll_no=student_roll)

        # Get latest assessment (completed or latest)
        assessment = (
            LpaAssessment.objects
            .filter(student=student)
            .order_by("-started_at")
            .first()
        )

        if not assessment:
            return Response(
                {"error": "No assessment found for this student"},
                status=status.HTTP_404_NOT_FOUND
            )

        # Get LSRW scores
        try:
            lsrw = LpaLsrwScores.objects.get(
                student=student,
                assessment=assessment
            )
        except LpaLsrwScores.DoesNotExist:
            return Response(
                {"error": "Assessment scoring not completed yet"},
                status=status.HTTP_409_CONFLICT
            )

        # Get section scores
        sections = (
            LpaSectionScores.objects
            .filter(student=student, assessment=assessment)
            .order_by("id")
        )

        detailed_sections = [
            {
                "name": section.section_title,
                "score": float(section.section_score),
                "maxScore": 100
            }
            for section in sections
        ]

        # Feedback & summary
        feedback, summary = generate_ai_feedback(lsrw)

        # Final response
        response_data = {
            "userId": student.roll_no,
            "overall": {
                "score": float(lsrw.overall_score),
                "maxScore": 100,
                "grade": lsrw.cefr_grade,
                "level": get_level_from_grade(lsrw.cefr_grade),
                "summary": summary,
            },
            "skills": {
                "listening": {"score": float(lsrw.listening_score), "maxScore": 100},
                "speaking": {"score": float(lsrw.speaking_score), "maxScore": 100},
                "reading": {"score": float(lsrw.reading_score), "maxScore": 100},
                "writing": {"score": float(lsrw.writing_score), "maxScore": 100},
            },
            "detailedSections": detailed_sections,
            "feedback": feedback
        }

        return Response(response_data, status=status.HTTP_200_OK)

    except Student.DoesNotExist:
        return Response(
            {"error": "Invalid student_roll"},
            status=status.HTTP_404_NOT_FOUND
        )

    except Exception as e:
        logger.error(f"Error in get_lpa_assessment_result: {str(e)}")
        return Response(
            {"error": "An error occurred while fetching assessment results"},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

#new view
@api_view(["POST"])
def student_pv_audio_evaluation(request):
    student = Student.objects.get(user=request.user)

    serializer = PVSectionSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    validated = serializer.validated_data
    file_data = validated.pop("file_data")
    mod_uniq_id = validated.get("mod_uniq_id")
    topic_uniq_id = validated.get("topic_uniq_id")
    section_uniq_id = validated.get("section_uniq_id")
    correct_ans = validated.pop("correct_ans", None)
    accent = validated.pop("accent", None)
    sec_type = validated.pop("section_type", None)
    client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    audio_stream = None
    audio_url = None
    transcription_text = ""
    wpm = 0
    bad_pauses = 0
    ACCENT_TO_DIALECT = {
        "us": "en-us",
        "uk": "en-gb",
        "neutral": "en-us",
    }

    if sec_type == "listen-repeat":
        accent = accent.lower()

    dialect = ACCENT_TO_DIALECT.get(accent, "en-us")

    try:
        # Decode audio
        audio_bytes = base64.b64decode(file_data.split(",")[1])
        audio_stream = BytesIO(audio_bytes)

        # --- Transcription ---
        response = post_with_retry(
            LEMONFOX_API_URL,
            headers={"Authorization": f"Bearer {LEMONFOX_API_KEY}"},
            files={"file": ("audio.aac", audio_stream, "audio/aac")},
            data={"language": "english"},
            timeout=120
        )

        if response.status_code != 200:
            return Response({"error": "Transcription failed"}, status=500)

        transcription_text = response.json().get("text", "").strip()

        # relevance check
        is_relevant = claude_pv_section_prompt_evaluation(
            client,
            user_text=transcription_text,
            correct_text=correct_ans,
            section_type = sec_type
        )

        if is_relevant == False:
            return Response(
                {
                    "transcription": transcription_text,
                    "is_relevant": False,
                    "message": "User response is not relevant to the given topic"
                },
                status=200
            )

        if sec_type == "listen-paraphrase":
            # --- SpeechAce detailed scoring for listen-paraphrase sections---
            speechace_result = speechace_for_wpm_bad_pauses(
                audio_bytes,
                reference_text=transcription_text,
                dialect=dialect
            )
        else:
            # --- SpeechAce detailed scoring ---
            speechace_result = speechace_for_wpm_bad_pauses(
                audio_bytes,
                reference_text=correct_ans,
                dialect=dialect
            )

        # print("speechace_result", speechace_result)

        #words per minute
        wpm = calculate_wpm(speechace_result)
        # print("words per minute", wpm)

        wpm_feedback = get_wpm_feedback(wpm)

        #bad pauses
        bad_pause_count, bad_pause_map = calculate_bad_pauses(speechace_result)
        # print("bad pause count:", bad_pause_count)
        # print("bad pause map:", bad_pause_map)


        # pronunciation quality per word
        word_quality_map = extract_word_quality_scores(speechace_result)

        # print("------word quality map", word_quality_map)

        if sec_type == "listen-paraphrase" or sec_type =="sentence-puzzle":
            # corrected text with colored words
            corrected_text = build_corrected_text(
                transcription_text,
                word_quality_map,
                bad_pause_map,
                threshold=80
            )
        else:
            # corrected text with colored words
            corrected_text = build_corrected_text(
                correct_ans,
                word_quality_map,
                bad_pause_map,
                threshold=80
            )

        if sec_type != "listen-paraphrase":
            word_results = apply_missing_word_grey(
                correct_ans,
                transcription_text,
                corrected_text
            )
            # inject grey into HTML
            corrected_text = inject_grey_words_into_html(
                corrected_text,
                word_results,
                correct_ans,
            )


        # Save audio
        file_upload = (
                        StuFileUpload.objects
                        .filter(
                            student=student,
                            mod_uniq_id=mod_uniq_id, 
                            topic_uniq_id=topic_uniq_id,
                            section_uniq_id=section_uniq_id,
                        )
                        .order_by("-modified")
                        .first()
                    )

        if file_upload:
            file_upload.replace_audio_file(audio_bytes, file_data)
        else:
            file_upload = StuFileUpload(student=student, **validated)
            file_upload.upload_audio_file(audio_bytes, file_data)
        file_upload.save()

        if file_upload and file_upload.audio:
            audio_url = request.build_absolute_uri(file_upload.audio.url)

        return Response({
            "transcription": transcription_text,
            "audio": audio_url,
            "wpm": wpm,
            "wpm_feedback": wpm_feedback,
            "bad_pause_count": bad_pause_count,
            "bad_pauses": bad_pause_map,
            "corrected_hilighted_text": corrected_text,
            # "word_results": word_results,
            "pronunciation_words": word_quality_map
        }, status=201)

    except Exception as e:
        logger.error(f"PV audio evaluation failed: {str(e)}")
        return Response({"error": "PV audio evaluation failed"}, status=500)

    finally:
        if audio_stream:
            audio_stream.close()

def speechace_for_wpm_bad_pauses(audio_bytes, reference_text, dialect="en-us"):
    """
    Returns raw SpeechAce response containing:
    - word timings
    - fluency data
    """

    if not reference_text or not reference_text.strip():
        return {
            "words": [],
            "audio_duration": 0
        }

    try:
        files = {
            "user_audio_file": ("audio.wav", audio_bytes, "audio/wav")
        }

        params = {
            "key": settings.SPEECHACE_API_KEY
        }

        data = {
            "dialect": dialect,
            "text": reference_text.strip(),
            "include_fluency": 1
        }

        response = post_with_retry(
            settings.SPEECHACE_API_URL,
            params=params,
            data=data,
            files=files,
            timeout=60,
            max_retries=3,
        )

        result = response.json()
        # print("SpeechAce result:", result)

        if result.get("status") != "success":
            raise Exception(result)

        return result

    except Exception as e:
        # print("SpeechAce Error:", e)
        logging.error(f"SpeechAce Error: {str(e)}")
        return {
            "words": [],
            "audio_duration": 0
        }

def calculate_wpm(speechace_result):
    try:
        fluency = speechace_result.get("text_score", {}).get("fluency", {})
        overall = fluency.get("overall_metrics", {})

        word_count = overall.get("word_count", 0)
        duration_sec = overall.get("duration", 0)

        if duration_sec == 0:
            return 0

        wpm = round((word_count / duration_sec) * 60, 2)
        return wpm

    except Exception as e:
        # print("WPM calculation error:", e)
        return 0

def get_wpm_feedback(wpm: float) -> str:
    """
    Returns pace feedback message based on Words Per Minute (WPM)
    """

    if 100 <= wpm <= 140:
        return "Good flow, keep up the pace."

    elif 75 <= wpm < 100:
        return "Slow pace, speed up."

    elif 140 < wpm <= 160:
        return "Fast pace, slow down and add pauses."

    elif wpm < 75:
        return "Slow pace, speed up."

    else:  # wpm > 160
        return "Fast pace, slow down and add pauses."

def calculate_bad_pauses(speechace_result, pause_threshold_sec=0.8):
    """
    Returns:
    - total bad pause count
    - list of all words with:
        - bad_pause_count (each 0.8 sec = 1)
        - pause_duration (actual duration in seconds)
    """
 
    words = []
    word_list = (
        speechace_result
        .get("text_score", {})
        .get("word_score_list", [])
    )
 
    # Build word timeline
    for idx, w in enumerate(word_list):
        syllables = w.get("syllable_score_list", [])
        if not syllables:
            continue
 
        start, end = syllables[0]["extent"]
 
        words.append({
            "word_index": idx,
            "word": w.get("word"),
            "start": start,
            "end": end,
            "pause_duration": 0.0,
            "bad_pause_count": 0
        })
 
    if not words:
        return 0, []
 
    pause_list = (
        speechace_result
        .get("text_score", {})
        .get("fluency", {})
        .get("overall_metrics", {})
        .get("all_pause_list", [])
    )
 
    total_bad_pauses = 0
 
    # Assign pauses to words
    for pause_start, pause_end in pause_list:
        pause_duration = (pause_end - pause_start) / 100  # ms → sec
 
        if pause_duration < pause_threshold_sec:
            continue
 
        for i in range(len(words) - 1):
            curr_word = words[i]
            next_word = words[i + 1]
 
            if curr_word["end"] <= pause_start < next_word["start"]:
                curr_word["pause_duration"] += pause_duration
 
                # Split pause into 0.8 sec units
                count = math.floor(curr_word["pause_duration"] / pause_threshold_sec)
                curr_word["bad_pause_count"] = count
 
                break
 
    # Calculate total bad pauses
    total_bad_pauses = sum(w["bad_pause_count"] for w in words)
 
    # UI response
    bad_pause_map = [
        {
            "word": w["word"],
            "bad_pause_count": w["bad_pause_count"],
            "pause_duration": round(w["pause_duration"], 2)
        }
        for w in words
    ]
 
    return total_bad_pauses, bad_pause_map

def extract_word_quality_scores(speechace_result):
    """
    Returns list of words with pronunciation quality score
    """
    results = []

    word_list = (
        speechace_result
        .get("text_score", {})
        .get("word_score_list", [])
    )

    for idx, w in enumerate(word_list):
        quality = w.get("quality_score", 0)

        results.append({
            "word": w.get("word"),
            "quality_score": quality,
        })
    return results

def build_corrected_text(passage_text, word_quality_list, bad_pause_map,threshold=80):
    pause_values = normalize_pause_values(bad_pause_map)
    pause_idx = 0  

    score_values = normalize_score_values(word_quality_list)
    score_idx = 0

    tokens = re.compile(r"\w+|[^\w\s]").findall(passage_text)
    result = []
    def html_pause_symbol(count):
        """
        Inline PAUSE symbol (⏸)
        """
        pause_symbol = (
            '<span style="'
            'font-size:14px;'
            'position:relative;'
            'top:2px;'           
            'margin-left:4px;'
            'color:orange;'
            '">'
            '&#9208;'
            '</span>'
        )

        return pause_symbol * count

    i = 0
    while i < len(tokens):
        token = tokens[i]

        # Merge contractions: Today ' s → Today's
        if (
            i + 2 < len(tokens)
            and tokens[i + 1] in ("'", "’")
            and tokens[i + 2].lower() in ("s", "t", "re", "ve", "ll", "d")
        ):
            merged_word = token + "'" + tokens[i + 2]

            pauses = 0
            if pause_idx < len(pause_values):
                pauses = pause_values[pause_idx]
                pause_idx += 1

            pause_html = html_pause_symbol(pauses)

            score = 100
            if score_idx < len(score_values):
                score = score_values[score_idx]
                score_idx += 1

            color = "red" if score < threshold else "green"

            result.append(
                f"<span style='color:{color}'>{escape(merged_word)}</span>{pause_html}"
            )

            i += 3
            continue

        # Normal word
        if token.isalnum():
            pauses = 0
            if pause_idx < len(pause_values):
                pauses = pause_values[pause_idx]
                pause_idx += 1
            pause_html = html_pause_symbol(pauses)

            score = 100
            if score_idx < len(score_values):
                score = score_values[score_idx]
                score_idx += 1
            color = "red" if score < threshold else "green"

            result.append(
                f"<span style='color:{color}'>{escape(token)}</span>{pause_html}"
            )

        else:
            # punctuation → keep as-is
            result.append(escape(token))

        i += 1

    html = ""
    for part in result:
        if html and part and part[0] in ".,!?;:)":
            html += part          # no space before punctuation
        else:
            html += (" " if html else "") + part

    return html

import re
from collections import Counter

def normalize_words(text):
    return re.findall(r"\b\w+\b", text.lower())


def apply_missing_word_grey(reference_text, transcribed_text, corrected_text):
    """
    Returns a list of words that are missing in transcription
    AND exist in corrected_text.
    """

    ref_words = normalize_words(reference_text)
    trans_words = normalize_words(transcribed_text)

    trans_counter = Counter(trans_words)
    used_counter = Counter()

    missing_words = []

    for word in ref_words:
        if used_counter[word] >= trans_counter[word]:
            missing_words.append({
                "word": word,
                "color": "grey"
            })
        else:
            used_counter[word] += 1

    return missing_words


from html import unescape

def inject_grey_words_into_html(corrected_html, missing_words, reference_text=None):
    """
    Recolors existing GREEN words to GREY
    ONLY if the word already exists in corrected_html.
    RED words are never overridden.
    """

    if not missing_words:
        return corrected_html

    grey_words = Counter(
        w["word"].lower() for w in missing_words
    )

    span_pattern = re.compile(
        r"<span style='color:(red|green)'>([^<]+)</span>",
        re.IGNORECASE
    )

    def replacer(match):
        color = match.group(1).lower()
        word = unescape(match.group(2))
        word_l = word.lower()

        # green always stays green
        if color == "green":
            return match.group(0)

        # red → grey only if missing
        if grey_words[word_l] > 0:
            grey_words[word_l] -= 1
            return f"<span style='color:grey'>{escape(word)}</span>"

        return match.group(0)

    return span_pattern.sub(replacer, corrected_html)



def normalize_pause_values(bad_pause_map):
    """
    Normalize pause input into a flat list of integers (pause counts)
    """
    if isinstance(bad_pause_map, list):
        # [{"bad_pause_count": 3, ...}]
        if all(isinstance(x, dict) and "bad_pause_count" in x for x in bad_pause_map):
            return [x["bad_pause_count"] for x in bad_pause_map]

    raise ValueError(
        f"Unsupported bad_pause_map format: {type(bad_pause_map)} → {bad_pause_map}"
    )

def normalize_score_values(word_quality_list):
    """
    Extract scores in spoken-word order from word_quality_list
    """

    if not isinstance(word_quality_list, list):
        raise ValueError("word_quality_list must be a list")

    scores = []

    for item in word_quality_list:
        if not isinstance(item, dict):
            raise ValueError(f"Invalid word_quality_list item: {item}")

        if "quality_score" in item:  
            scores.append(item["quality_score"])
        else:
            raise ValueError(f"No score field found in item: {item}")

    return scores

def claude_pv_section_prompt_evaluation(client, user_text, correct_text, section_type):
    # print(section_type)
    if section_type == "read-repeat":
        system_msg = """
        You are an evaluator for a READ & REPEAT speaking assessment

        Task: 
        Decide whether the learner has repeated the sentence closely enough to be considered correct.

        Evaluation Criteria:
        - The learner’s response should capture the overall meaning and main ideas of the reference sentence. 
        - Aim for roughly 70% or higher content similarity rather than exact wording. 
        - Natural variations such as small word changes, minor omissions, plural/singular shifts, fillers, or slight reordering are acceptable.
        - Minor grammatical, pronunciation, or transcription errors are acceptable. 
        - Do NOT penalise small structural changes if the sentence still sounds natural and conveys the same intent.
        - Consider the response incorrect only if:
            - Large portions of content are missing,
            - Key ideas are removed or replaced,
            - The meaning significantly changes,
            -The sentence becomes largely unrelated to the reference.

        Decision Rule:
        - Mark true if the response keeps the main message and most of the content, even with small differences.
        - Mark false only when substantial content is missing or the meaning is clearly altered.

        Respond with ONLY one word:
        true or false
        """

        prompt = f"""
        Reference Passage:
        {correct_text}

        Learner Spoken Response:
        {user_text}

        Question:
        Does the response match the reference well enough (70%+ similarity, same meaning)?
        """
    
    elif section_type == "listen-repeat":
        system_msg = """
        You are an evaluator for a LISTEN & REPEAT speaking assessment.

        Task: 
        Decide whether the learner has repeated the sentence closely enough to be considered correct. 

        Evaluation Guidelines: 

        - The learner's response should preserve the main content and structure of the original audio sentence. 
        - Aim for roughly 70% or higher content similarity. 
        - Word order and sentence structure should remain largely the same.  
        - Minor pronunciation, fluency, or transcription errors are acceptable. 
        - Small omissions of non-essential words may be allowed if the structure remains intact. 
        - Do NOT allow paraphrasing, major rewording, or significant restructuring.
        - Consider the response incorrect only if: 
            - Large portions of the sentence are missing, 
            - Sentence structure is significantly changed, 
            - Key words or phrases are replaced, 
            - The meaning is altered or unclear, 
            - The learner creates a noticeably different sentence. 

        Decision Rule: 
        - Mark true if the learner keeps most of the original wording, structure, and meaning with only minor errors.
        - Mark false if there is clear paraphrasing, restructuring, or loss of major content.  

        Respond with ONLY one word:
        true or false
        """

        prompt = f"""
        Expected Sentence:
        {correct_text}

        Learner Spoken Sentence:
        {user_text}

        Question:
        Does the learner's response preserve the main content and structure with 70% or higher similarity?       
        """

    
    elif section_type == "sentence-puzzle":
        system_msg = """
        You are an evaluator for a SENTENCE PUZZLE speaking assessment for early learners.

        Task:
        Decide whether the learner has arranged and spoken the sentences closely enough to be acceptable for their level.

        Evaluation Guidelines:
        - Focus on whether the learner attempts to use the given sentences in a recognisable logical order.
        - Accept responses with roughly 65–70% content similarity.
        - Encourage use of the original sentences but allow small developmental errors.

        Allow:
        - Minor word omissions or additions within sentences
        - Small grammar simplifications
        - Singular/plural differences
        - Minor pronunciation or transcription errors
        - Slight hesitations or repeated words

        Do NOT allow:
        - Completely new or unrelated sentences
        - Missing most of the provided sentences
        - A fully incorrect logical order
        - Major meaning changes

        Mark incorrect ONLY if:
        - Most sentences are missing or changed
        - Order makes the message unclear
        - The learner creates mostly new content
        - The overall meaning becomes confusing or unrelated

        Decision Rule:
        - Mark true if the learner uses recognisable versions of most sentences in a generally correct sequence.
        - Mark false only when the response clearly fails to reflect the intended sentence set or order.

        Respond with ONLY one word:
        true or false
        """

        prompt = f"""
        Reference (Correct Order):
        {correct_text}

        Learner Said:
        {user_text}

        Does the learner's response demonstrate an acceptable attempt 
        at using the provided sentences with approximately 65-70% content similarity 
        and reasonable logical flow?
        """
    
    elif section_type == "listen-paraphrase":
        system_msg = """
        You are an evaluator for a LISTEN & PARAPHRASE speaking assessment.

        Task: 
        Decide whether the learner has paraphrased the audio passage accurately enough to be considered correct. 

        Evaluation Guidelines: 
        - The learner's response should preserve the core meaning, key ideas, logical flow, and overall intent of the audio
        - Exact repetition or near-verbatim responses are acceptable. 
        - Wording may differ as long as the message remains faithful.
        - Minor grammar, pronunciation, or transcription errors are acceptable. 
        - Natural rephrasing and sentence restructuring are allowed. 
        - Do NOT allow:
            - Missing major ideas 
            - Incorrect or invented information 
            - Broken logical sequence 
            - Significant meaning change
        - Consider the response incorrect only if:
            - Key points are removed, 
            - The main message changes, 
            - The response becomes unclear or unrelated. 

        Decision Rule: 
        - Mark true if the learner preserves the main meaning, major ideas, and logical flow despite wording differences. 
        - Mark false if the meaning, key ideas, or intended message are clearly altered or incomplete. 
        
        Respond with ONLY one word:
        true or false
        """

        prompt = f"""
        Original Audio Content:
        {correct_text}

        Learner Said:
        {user_text}

        Does the learner's paraphrase keep the main meaning, key ideas, and logical flow intact?
        """

    response = safe_claude_call(
        client=client,
        prompt=prompt,
        system_msg=system_msg,
        max_tokens=10
    )

    answer = response.content[0].text.strip().lower()
    # print("Relevance evaluation answer:", answer)
    return answer == "true"
