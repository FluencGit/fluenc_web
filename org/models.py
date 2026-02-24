import decimal
from django_fsm import FSMField, transition
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from datetime import datetime, timedelta

from django.conf import settings
from django.db import models, transaction
from django.db.models import F
from django_extensions.db.models import (
    TimeStampedModel,
    TitleDescriptionModel,
    TitleSlugDescriptionModel,
)
from model_utils import Choices
from model_utils.models import StatusModel
from simple_history.models import HistoricalRecords

from hostorg.models import Sales, StateProv, Taxclass, Gst, HostAdm
from module.models import Industry

import logging
import os
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from PIL import Image
from django.utils.timezone import now

logger = logging.getLogger(__name__)


# is role required, since we have separate models for diff user categories??
class InstSeqId(TimeStampedModel):
    """
    It consist of 14 digits which includes 2-state,3-city,3-Area/Branch,1-Domain
    type,3-College number,2 – Indicates Paid/not paid
    """

    pattern = models.CharField(
        max_length=1024,
        default="{state_code}{city_code}{area_code}{seq_no}",
    )
    no_of_digits_to_pad = models.PositiveSmallIntegerField(default=3)
    last_created_seq_no = models.IntegerField(default=0)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Institution Sequence Id"
        verbose_name_plural = "Institution Sequence Ids"

    def __str__(self):
        return self.pattern


def get_inst_doc_file_path(instance, filename):
    path = "/".join(
        [
            str(instance.id),
            "contract",
            filename,
        ]
    )

    return path


def get_inv_doc_file_path(instance, filename):
    path = "/".join(
        [
            str(instance.institution_id),
            "contract",
            filename,
        ]
    )

    return path


def get_stu_csv_file_path(instance, filename):
    path = "/".join(
        [
            str(instance.institution_id),
            "stu_upload",
            filename,
        ]
    )

    return path


def get_taxinv_doc_file_path(instance, filename):
    path = "/".join(
        [
            str(instance.inv_approval.institution_id),
            "contract",
            filename,
        ]
    )

    return path


class InstStatus(object):
    """
    Constants to represent the `state`s of the PublishableModel
    """

    NEW = "new"  # Early stages of content editing
    # FIN_APPROVED = "fin_approved"  # Soft delete state
    ONBOARDED = "onboarded"  # Soft delete state
    DEACTIVATED = "deactivated"  # Soft delete state

    CHOICES = (
        (NEW, NEW),
        # (FIN_APPROVED, FIN_APPROVED),
        (ONBOARDED, ONBOARDED),
        (DEACTIVATED, DEACTIVATED),
    )


# class Institution(TitleSlugDescriptionModel, StatusModel, TimeStampedModel):
class Institution(TitleSlugDescriptionModel, TimeStampedModel):
    """
    StatusModel
    Pulls together StatusField, MonitorField and QueryManager into an abstract base class for any model with a “status.”
    Just provide a STATUS class-attribute (a Choices object or a list of two-tuples), and your model will have a status field with those choices, a status_changed field containing the date-time the status was last changed, and a manager for each status that returns objects with that status only:
    from model_utils.models import StatusModel
    from model_utils import Choices
    class Article(StatusModel):
        STATUS = Choices('draft', 'published')
    # ...
    a = Article()
    a.status = Article.STATUS.published
    # this save will update a.status_changed
    a.save()
    # this query will only return published articles:
    Article.published.all()
    """

    # STATUS = Choices(
    #     "submitted",
    #     "approved",
    #     "rejected",
    #     "cancelled",
    #     "new",
    #     "fin_approved",
    #     "onboarded",
    # )

    # industry = models.ForeignKey(Industry, on_delete=models.PROTECT, related_name="+")
    # address
    line1 = models.CharField(max_length=255)
    line2 = models.CharField(max_length=255, blank=True, null=True)
    area = models.CharField(max_length=255, blank=True, null=True)
    area_code = models.CharField(max_length=10, blank=True, null=True)
    city = models.CharField(max_length=255, blank=True, null=True)
    city_code = models.CharField(max_length=10, blank=True, null=True)
    state_prov = models.ForeignKey(
        StateProv,
        verbose_name="State / Province",
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    pincode = models.CharField(max_length=10, blank=True, null=True)
    # statutory info
    pan_no = models.CharField(max_length=50, blank=True, null=True)
    gst_no = models.CharField(max_length=50, blank=True, null=True)
    # contact info
    contact = models.CharField(max_length=100, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    # phone number field
    ph = models.CharField(max_length=50, blank=True, null=True)
    # custom path
    logo = models.ImageField(upload_to="inst_logo/", blank=True, null=True, validators=[FileExtensionValidator(allowed_extensions=["jpg","jpeg", "png", "webp"])])
    domains = models.ManyToManyField(Industry, blank=True)
    uniq_id = models.CharField(max_length=50, blank=True, null=True, unique=True)

    contract = models.FileField(upload_to=get_inst_doc_file_path, blank=True, null=True)
    proforma_inv = models.FileField(
        verbose_name="Proforma Invoice",
        upload_to=get_inst_doc_file_path,
        blank=True,
        null=True,
    )

    sales = models.ForeignKey(
        Sales, on_delete=models.PROTECT, related_name="+", blank=True, null=True
    )
    # obsolete fld
    paid_ind = models.CharField(
        choices=[
            ("pp", "Paid"),
            ("np", "Not Paid"),
        ],
        max_length=50,
        blank=True,
        null=True,
    )

    status = FSMField(
        default=InstStatus.NEW, choices=InstStatus.CHOICES, blank=True, null=True
    )

    mobile_input = models.BooleanField(default=True, blank=True, null=True)
    lpa_module = models.BooleanField(default=False, blank=True, null=True)
    pre_assessment = models.BooleanField(default=False,blank=True, null=True)

    # history = HistoricalRecords()

    def is_finance_approval_pending(self):
        return self.status in ["new"]

    def is_superadm_approval_pending(self):
        return self.status in ["fin_approved"]

    # @transition(
    #     field=status,
    #     source=[InstStatus.NEW],
    #     target=InstStatus.FIN_APPROVED,
    # )
    # def inst_finapprove(self):
    #     pass

    #
    @transition(
        field=status,
        source=[InstStatus.NEW],
        target=InstStatus.ONBOARDED,
    )
    def inst_onboard(self):
        pass

    @transition(
        field=status,
        source=[InstStatus.NEW, InstStatus.ONBOARDED],
        target=InstStatus.DEACTIVATED,
    )
    def deactivate_inst(self):
        pass

    # @transaction.atomic
    # def fin_approve(self):
    #     # TODO: check for finane role

    #     # TODO: check for curr status and if this is a valid transition

    #     self.status = Institution.STATUS.fin_approved
    #     self.save()

    @transaction.atomic
    def superadm_approve(self):
        # TODO: check for super admin role
        # TODO: check for curr status and if this is a valid transition
        self.status = Institution.STATUS.onboarded
        self.save()

    @transaction.atomic
    def onboard(self, dept_formset=[], domains=[], contract=None, proforma_inv=None):
        # figure out institution id.
        seq = InstSeqId.objects.latest("created")
        last_seq_no = seq.last_created_seq_no
        seq_no = seq.last_created_seq_no + 1
        data = {
            "state_code": self.state_prov.code,
            "city_code": self.city_code,
            "area_code": self.area_code,
            "seq_no": str(seq_no).rjust(seq.no_of_digits_to_pad, "0"),
            # "paid_ind": self.cleaned_data["paid_ind"],
        }
        uniq_id = seq.pattern.format(**data)
        assert uniq_id, "uniq_id is none"
        # print(uniq_id)

        # initial state
        # self.status = Institution.STATUS.new

        self.uniq_id = uniq_id.upper()
        self.save()

        # save separately since id needs to be available
        self.contract = contract
        self.proforma_inv = proforma_inv
        self.save()

        # save domains
        if domains:
            self.domains.set(domains)
        for frm in dept_formset:
            Dept.objects.create(**frm.cleaned_data, institution=self)

        # update sequence no.
        nos_row_updated = InstSeqId.objects.filter(
            last_created_seq_no=last_seq_no
        ).update(last_created_seq_no=F("last_created_seq_no") + 1)
        if nos_row_updated == 0:
            raise Exception("Sequence no. is already taken up. Please try again.")

    @transaction.atomic
    def update(self, **kwargs):
        domains = kwargs.pop("domains")
        status = kwargs.pop("status")
        logo = kwargs.pop("logo")
        contract = kwargs.pop("contract")
        proforma_inv = kwargs.pop("proforma_inv")

        print(status)

        if self.status != status:
            if status == "fin_approved":
                self.inst_finapprove()
            elif status == "onboarded":
                self.inst_onboard()
            elif status == "deactivated":
                self.deactivate_inst()

        for k, v in kwargs.items():
            setattr(self, k, v)

        self.save()

        self.domains.set(domains)

        self.logo.save(logo.name, logo)
    
    def clean(self):
        super().clean()

        if self.logo:
            max_file_size = 204800  # 200 KB (200 * 1024 = 204800 bytes)
            if self.logo.size > max_file_size:
                raise ValidationError(f"Logo size must not exceed 200 KB. Current size: {self.logo.size // 1024} KB.")

            try:
                image = Image.open(self.logo)
                width, height = image.size
                if width > 720 or height > 240:
                    raise ValidationError(
                        f"Logo dimensions must not exceed 720×240 px. Current dimensions: {width}×{height} px."
                    )
            except Exception as e:
                raise ValidationError(f"Invalid image file. Ensure the logo is a valid image format. Error: {e}")


    class Meta:
        verbose_name = "Institution"
        verbose_name_plural = "Institutions"

    def __str__(self):
        return self.title


class Dept(TitleSlugDescriptionModel, TimeStampedModel):
    institution = models.ForeignKey(
        Institution, on_delete=models.CASCADE, related_name="depts"
    )
    domain = models.ForeignKey(
        Industry, related_name="dept", on_delete=models.PROTECT, blank=True, null=True
    )
    # obsolete fld
    paid_ind = models.CharField(
        choices=[
            ("pp", "Paid"),
            ("np", "Not Paid"),
        ],
        max_length=50,
        blank=True,
        null=True,
    )
    duration_in_days = models.PositiveSmallIntegerField(default=0)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Department"
        verbose_name_plural = "Departments"

    def __str__(self):
        return self.title


class DeptAdm(TimeStampedModel):
    dept = models.ForeignKey(Dept, on_delete=models.CASCADE, related_name="+")
    full_name = models.CharField(max_length=255)
    position = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True)
    # phone number field
    ph = models.CharField(max_length=50, blank=True, null=True)
    # can only see curr dept data
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        unique=True,
    )
    history = HistoricalRecords()

    @transaction.atomic
    def create(self, pwd, confirm_pwd):
        # create auth user
        UserMdl = get_user_model()
        user = UserMdl(email=self.email, mobile=self.ph, username=self.email)
        user.set_password(pwd)
        user.is_active = True
        user.save()
        # add to group inst admin
        grp = Group.objects.get(name="dept_admin")
        user.groups.add(grp)

        # create inst admin
        self.user = user
        self.save()

    @transaction.atomic
    def update(self, **kwargs):
        for k, v in kwargs.items():
            if k in ["full_name", "email", "position", "ph"]:
                setattr(self, k, v)

        self.save()

        self.user.email = kwargs.get("email")
        self.user.username = kwargs.get("email")
        self.user.mobile = kwargs.get("ph")

        self.user.save()

    @transaction.atomic
    def change_pwd(self, password, confirm_password):
        self.user.set_password(password)
        self.user.save()

    @transaction.atomic
    def delete_adm(self):
        self.user.delete()
        self.delete()

    class Meta:
        verbose_name = "Department Admin"
        verbose_name_plural = "Department Admins"

    def __str__(self):
        return self.full_name


class MainAdm(TimeStampedModel):
    institution = models.ForeignKey(
        Institution, on_delete=models.CASCADE, related_name="+"
    )
    full_name = models.CharField(max_length=255)
    position = models.CharField(max_length=100)
    email = models.EmailField(blank=True, null=True)
    # phone number field
    ph = models.CharField(max_length=50, blank=True, null=True)
    # can see curr institution data
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        unique=True,
        blank=True,
        null=True,
    )
    history = HistoricalRecords()

    @transaction.atomic
    def create(self, pwd, confirm_pwd):
        # create auth user
        UserMdl = get_user_model()
        user = UserMdl(email=self.email, mobile=self.ph, username=self.email)
        user.set_password(pwd)
        user.is_active = True
        user.save()
        # add to group inst admin
        grp = Group.objects.get(name="main_admin")
        user.groups.add(grp)

        # create inst admin
        self.user = user
        self.save()

    @transaction.atomic
    def update(self, **kwargs):
        for k, v in kwargs.items():
            if k in ["full_name", "email", "position", "ph"]:
                setattr(self, k, v)

        self.save()

        self.user.email = kwargs.get("email")
        self.user.username = kwargs.get("email")
        self.user.mobile = kwargs.get("ph")

        self.user.save()

    @transaction.atomic
    def change_pwd(self, password, confirm_password):
        self.user.set_password(password)
        self.user.save()

    @transaction.atomic
    def delete_adm(self):
        self.user.delete()
        self.delete()

    class Meta:
        verbose_name = "Main Admin"
        verbose_name_plural = "Main Admins"

    def __str__(self):
        return self.full_name


class StudentManager(models.Manager):
    def upload_students(self, stu_cleaned_data, inst, dept, stu_onboard=None):
        upload_students = []
        for cd in stu_cleaned_data:
            del cd["dept"]
            stu = Student(**cd, institution=inst, dept=dept, stu_onboard=stu_onboard)
            # stu.prepare_upload(course_duration=course_duration)
            upload_students.append(stu)

        # import pprint
        # pprint.pprint(stu_cleaned_data)

        exist_stu_qs = self.filter(institution=inst)
        exist_stu_dict = {x.roll_no: x for x in exist_stu_qs}
        exist_stu_set = set(exist_stu_dict.keys())

        upload_stu_set = set([stu.roll_no for stu in upload_students])

        new_stu_set = upload_stu_set - exist_stu_set
        upd_stu_set = upload_stu_set & exist_stu_set

        # create

        new_stus = [stu for stu in upload_students if stu.roll_no in new_stu_set]
        if new_stus:
            self.bulk_create(new_stus)

        fin_upd_stus = []
        # update
        upd_stus = [stu for stu in upload_students if stu.roll_no in upd_stu_set]
        if upd_stus:
            for stu in upd_stus:
                exist_stu = exist_stu_dict[stu.roll_no]

                exist_s = {
                    k: v for k, v in exist_stu.__dict__.items() if k not in ["_state"]
                }
                upd_s = {
                    k: v
                    for k, v in stu.__dict__.items()
                    if k
                    in [
                        "full_name",
                        "email",
                        "ph",
                        "gender",
                        "age_range",
                        "year_of_study",
                        "dept",
                        # "paid_ind",
                        # "start_dt",
                        # "end_dt",
                        # "duration_in_days",
                    ]
                }

                exist_s.update(upd_s)

                s = Student(**exist_s)
                fin_upd_stus.append(s)

            self.bulk_update(
                fin_upd_stus,
                fields=[
                    "full_name",
                    "email",
                    "ph",
                    "gender",
                    "age_range",
                    "year_of_study",
                    "dept",
                    # "paid_ind",
                    # "start_dt",
                    # "end_dt",
                    # "duration_in_days",
                ],
            )

        return len(new_stus), len(fin_upd_stus)

class CashPayments(models.Model):
    student = models.ForeignKey('Student', on_delete=models.SET_NULL, null=True, blank=True,related_name="cash_payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(default=now)
    full_name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, null=True)
    ph = models.CharField(max_length=50, blank=True, null=True, unique=True)
    roll_no = models.CharField(max_length=50, blank=True, null=True)
    class Meta:
        verbose_name = "Cash Payment"
        verbose_name_plural = "Cash Payments" 
    

class Student(TimeStampedModel):
    objects = StudentManager()
    full_name = models.CharField(max_length=255)
    # email id not mandatory only for student
    email = models.EmailField(blank=True, null=True)
    # phone number field
    ph = models.CharField(max_length=50, blank=True, null=True, unique=True)
    # imei
    gender = models.CharField(
        choices=[
            ("m", "Male"),
            ("f", "Female"),
            ("o", "Others"),
        ],
        max_length=10,
        blank=True,
        null=True,
    )
    age_range = models.CharField(
        choices=[
            ("11-15", "11-15"),
            ("16-20", "16-20"),
            ("21-25", "21-25"),
            ("26-30", "26-30"),
            ("31-35", "31-35"),
            ("36-40", "36-40"),
            ("40+", "40+"),
        ],
        max_length=10,
        blank=True,
        null=True,
    )
    # can only see his data
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, blank=True, null=True
    )
    year_of_study = models.PositiveSmallIntegerField(blank=True, null=True)
    roll_no = models.CharField(max_length=50, blank=True, null=True)
    institution = models.ForeignKey(
        Institution,
        related_name="students",
        on_delete=models.CASCADE,
        blank=True,
        null=True,
    )
    dept = models.ForeignKey(
        Dept, related_name="stu_dept", on_delete=models.CASCADE, blank=True, null=True
    )
    agreed_to_terms = models.BooleanField(default=False, blank=True, null=True)

    app_deviceid = models.CharField(max_length=250, blank=True, null=True)
    os_name = models.CharField(max_length=150, blank=True, null=True)
    os_version = models.CharField(max_length=50, blank=True, null=True)
    model_num = models.CharField(max_length=250, blank=True, null=True)
    brand_name = models.CharField(max_length=250, blank=True, null=True)
    playerid = models.CharField(max_length=250, blank=True, null=True)
    is_sim_verified = models.BooleanField(default=False, blank=True, null=True)
    is_intro_video = models.BooleanField(default=False, blank=True, null=True)
    device_token = models.CharField(max_length=255, null=True, blank=True)  # FCM token
    # on placing order, update this to pp
    paid_ind = models.CharField(
        choices=[
            ("pp", "Paid"),
            ("np", "Not Paid"),
        ],
        max_length=50,
        blank=True,
        null=True,
        default="np",
    )
    PAYMENT_TYPE_CHOICES = [
        ('none', 'None'),
        ('cash', 'Cash'),
        ('razorpay', 'Razorpay'),
        ('cheque_netbanking', 'Cheque/Netbanking'),
        ('scanner', 'Scanner')
    ]
    
    payment_type = models.CharField(
        choices=PAYMENT_TYPE_CHOICES,
        max_length=20,
        default='none',
        blank=True,
        null=True
    )
    payment_amount = models.DecimalField(max_digits=10, decimal_places=2, blank=True, null=True)    # otp fields
    # course duration
    start_dt = models.DateField(blank=True, null=True)
    end_dt = models.DateField(blank=True, null=True)
    duration_in_days = models.PositiveSmallIntegerField(default=0)

    # TODO: delete invoice, students also get deleted ?? is this expected
    stu_onboard = models.ForeignKey(
        "InvoiceApproval", on_delete=models.CASCADE, blank=True, null=True
    )
    last_seen = models.DateTimeField(null=True, blank=True)

    history = HistoricalRecords()

    def mark_seen(self):
        """Update student last seen timestamp"""
        self.last_seen = now()
        self.save(update_fields=["last_seen"])


    def save(self, *args, **kwargs):
        """Automatically calculate and store the duration in days."""
        if self.start_dt and self.end_dt:
            self.duration_in_days = (self.end_dt - self.start_dt).days
        else:
            self.duration_in_days = 0  
        super().save(*args, **kwargs)

    def prepare_upload(self, course_duration):
        today = datetime.now().date()

        if self.paid_ind == "pp":
            if not self.start_dt:
                self.start_dt = today
            self.end_dt = self.start_dt + timedelta(days=course_duration)
            self.duration_in_days = course_duration
            
            # Automatically select payment type based on conditions
            if self.stu_onboard is not None and not self.payment_amount:
                self.payment_type = 'cheque_netbanking'
            elif Order.objects.filter(student=self).exists() and Order.objects.filter(student=self).first().razorpay_payment_id:
                self.payment_type = 'razorpay'
            else:
                self.payment_type = 'cash'

    class Meta:
        verbose_name = "Student"
        verbose_name_plural = "Students"
        unique_together = (("institution", "roll_no"),)

    def __str__(self):
        return self.full_name


class StuModTopicProg(TimeStampedModel):
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name="mod_topic_progs"
    )
    mod_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    topic_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    # progress indicator
    value = models.CharField(max_length=50, blank=True, null=True)
    # ??
    score = models.CharField(max_length=50, blank=True, null=True)
    rwscore = models.CharField(max_length=50, blank=True, null=True)
    lsscore = models.CharField(max_length=50, blank=True, null=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Student Module Topic Progress"
        verbose_name_plural = "Student Module Topic Progress"


# using now ***
class StuModProg(TimeStampedModel):
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, related_name="mod_progs"
    )
    # mod = models.ForeignKey(
    #     Module, on_delete=models.PROTECT, related_name="+", blank=True, null=True
    # )
    # topic = models.ForeignKey(
    #     Topic, on_delete=models.PROTECT, related_name="+", blank=True, null=True
    # )
    mod_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    topic_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    section_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    enter_ts = models.DateTimeField(blank=True, null=True)
    exit_ts = models.DateTimeField(blank=True, null=True)
    duration = models.DurationField(blank=True, null=True)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Student Module Progress"
        verbose_name_plural = "Student Module Progress"


class StuModAssess(TimeStampedModel):
    student = models.ForeignKey(
        Student,
        related_name="mod_assess",
        blank=True,
        null=True,
        on_delete=models.CASCADE,
    )
    stu_mod_prog = models.ForeignKey(
        StuModProg, on_delete=models.CASCADE, related_name="+", blank=True, null=True
    )
    # mod_assess = models.ForeignKey(
    #     ModAssess, on_delete=models.PROTECT, related_name="+", blank=True, null=True
    # )
    uniq_id = models.CharField(max_length=50, blank=True, null=True)

    assess_uniq_id = models.CharField(max_length=50, blank=True, null=True)

    # required?
    answer = models.CharField(max_length=255, blank=True, null=True)
    # required?
    is_correct = models.BooleanField(default=False)

    assess = models.JSONField(blank=True, null=True)

    score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    #
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Student Module Assessment"
        verbose_name_plural = "Student Module Assessment"

class StuPostAssess(TimeStampedModel):
    student = models.ForeignKey(
        Student,
        related_name="post_assess",
        blank=True,
        null=True,
        on_delete=models.CASCADE,
    )
    uniq_id = models.CharField(max_length=50, blank=True, null=True)

    lpa = models.JSONField(blank=True, null=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "Student Language Proficiency  Assessment"
        verbose_name_plural = "Student Language Proficiency  Assessment"

# using now
class StuTopicProg(TimeStampedModel):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="topic_progs",
        blank=True,
        null=True,
    )
    # mod = models.ForeignKey(Module, on_delete=models.PROTECT, related_name="+")
    stu_mod_prog = models.ForeignKey(
        StuModProg, on_delete=models.CASCADE, related_name="+", blank=True, null=True
    )
    # topic = models.ForeignKey(
    #     Topic, on_delete=models.PROTECT, related_name="+", blank=True, null=True
    # )

    mod_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    topic_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    assess = models.JSONField(blank=True, null=True)
    score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    enter_ts = models.DateTimeField(blank=True, null=True)
    exit_ts = models.DateTimeField(blank=True, null=True)
    duration = models.DurationField(blank=True, null=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Student Topic Progress"
        verbose_name_plural = "Student Topic Progress"


class StuTopicAssess(TimeStampedModel):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="topic_assess",
        blank=True,
        null=True,
    )

    # required?
    stu_topic_prog = models.ForeignKey(
        StuTopicProg, on_delete=models.CASCADE, related_name="+", blank=True, null=True
    )
    # topic_assess = models.ForeignKey(
    #     TopicAssess, on_delete=models.PROTECT, related_name="+", blank=True, null=True
    # )
    answer = models.CharField(max_length=255, blank=True, null=True)
    is_correct = models.BooleanField(default=False)

    mod_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    topic_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    assess = models.JSONField(blank=True, null=True)
    score = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "Student Topic Assessment"
        verbose_name_plural = "Student Topic Assessment"


class Order(TimeStampedModel):
    student = models.ForeignKey(
        Student, related_name="stu_orders", on_delete=models.SET_NULL ,null=True, blank=True
    )
    dt = models.DateTimeField()

    price = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    disc_perc = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    disc_amt = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    tax = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    final_price = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    full_name = models.CharField(max_length=255)
    email = models.EmailField(blank=True, null=True)
    ph = models.CharField(max_length=50, blank=True, null=True)

    blg_line1 = models.CharField(max_length=255)
    blg_line2 = models.CharField(max_length=255, blank=True, null=True)
    blg_city = models.CharField(max_length=255, blank=True, null=True)
    blg_state_prov = models.ForeignKey(
        StateProv,
        verbose_name="State / Province",
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    blg_pincode = models.CharField(max_length=10, blank=True, null=True)

    shp_line1 = models.CharField(max_length=255)
    shp_line2 = models.CharField(max_length=255, blank=True, null=True)
    shp_city = models.CharField(max_length=255, blank=True, null=True)
    shp_state_prov = models.ForeignKey(
        StateProv,
        verbose_name="State / Province",
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )

    shp_pincode = models.CharField(max_length=10, blank=True, null=True)

    txn_id = models.CharField(max_length=50, blank=True, null=True)

    # payment gateway details ***
    pg_order_id = models.CharField(max_length=50, blank=True, null=True)
    # enums -- created, attempted, paid
    pg_order_state = models.CharField(max_length=20, blank=True, null=True)
    # enums -- created, authorized, captured,failed, refunded
    pg_payment_state = models.CharField(max_length=20, blank=True, null=True)
    razorpay_order_id = models.CharField(max_length=255, blank=True, null=True)
    razorpay_payment_id = models.CharField(max_length=255, blank=True, null=True)
    razorpay_signature = models.CharField(max_length=1024, blank=True, null=True)
    razorpay_payment_err = models.JSONField(blank=True, null=True)

    pg_order_resp = models.JSONField(blank=True, null=True)
    pg_order_err_resp = models.JSONField(blank=True, null=True)

    gst = models.ForeignKey(
        Gst, related_name="+", blank=True, null=True, on_delete=models.PROTECT
    )
    sale_type = models.CharField(
        choices=[
            ("intra_st", "Intra State Sale"),
            ("inter_st", "Inter State Sale"),
        ],
        max_length=10,
        blank=True,
        null=True,
    )
    qr_id = models.CharField(max_length=50, blank=True, null=True)
    class Meta:
        verbose_name = "Order"
        verbose_name_plural = "Orders"

    def save(self, *args, **kwargs):
        with transaction.atomic():
            super().save(*args, **kwargs)

            # If the student exists, set the 'paid_ind' field to 'pp' (Paid)
            # if self.student:
            #     self.student.paid_ind = 'pp'  # Set to 'Paid'
            #     self.student.save()


class OrderTaxLine(TimeStampedModel):
    order = models.ForeignKey(Order, related_name="tax_split", on_delete=models.CASCADE)
    taxclass = models.ForeignKey(Taxclass, related_name="+", on_delete=models.PROTECT)
    tax = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    class Meta:
        verbose_name = "Order Tax Line"
        verbose_name_plural = "Order Tax Lines"


def get_stu_file_path(instance, filename):
    path = "/".join(
        [
            str(instance.student.dept.institution_id),
            instance.student.roll_no,
            "student_audio",
            filename,
        ]
    )

    return path


class StuFileUpload(TimeStampedModel):
    student = models.ForeignKey(
        Student, related_name="file_uploads", on_delete=models.CASCADE
    )
    audio = models.FileField(upload_to=get_stu_file_path)
    # audio = models.FileField(upload_to="student_audio/")
    seq = models.PositiveSmallIntegerField(default=0)
    mod_uniq_id = models.CharField(max_length=20)
    topic_uniq_id = models.CharField(max_length=20)
    section_uniq_id = models.CharField(max_length=20, blank=True, null=True)
    # previous logic for file uploading
    # def upload_audio_file(self, file_data):
    #     import base64
    #     from django.core.files.base import ContentFile

    #     fmt, audio_str = file_data.split(";base64,")
    #     ext = fmt.split("/")[-1]
    #     parts = [
    #         self.student.roll_no,
    #         self.mod_uniq_id,
    #         self.topic_uniq_id,
    #         self.section_uniq_id,
    #         str(self.seq),
    #     ]
    #     file_path = "_".join([p for p in parts if p])
    #     file_name = f"{file_path}.{ext}"
    #     audio_file = ContentFile(base64.b64decode(audio_str), name=file_name)
    #     self.audio.save(file_name, audio_file)
    #     self.save()
    def upload_audio_file(self, audio_bytes, file_data):
        from django.core.files.base import ContentFile

        """
        Saves the decoded audio file to the specified location.
        """
        fmt, _ = file_data.split(";base64,")
        ext = fmt.split("/")[-1]
        parts = [
            self.student.roll_no,
            self.mod_uniq_id,
            self.topic_uniq_id,
            self.section_uniq_id,
            str(self.seq),
        ]
        file_path = "_".join([p for p in parts if p])
        file_name = f"{file_path}.{ext}"
        audio_file = ContentFile(audio_bytes, name=file_name)
        self.audio.save(file_name, audio_file)
        self.save()
    
    def replace_audio_file(self, audio_bytes, file_data):
        """
        Replace existing audio (EPAS only)
        """
        if self.audio:
            self.audio.delete(save=False)

        self.upload_audio_file(audio_bytes, file_data)
        
    def get_file_path(self):
        if settings.USE_SPACES:
            return self.audio.url  # URL for cloud storage
        return self.audio.path  # Local file path
    class Meta:
        verbose_name = "Student File Upload"
        verbose_name_plural = "Student File Uploads"


class Pricing(TimeStampedModel):
    institution = models.ForeignKey(
        Institution,
        on_delete=models.CASCADE,
        related_name="inst_pricing",
        blank=True,
        null=True,
    )
    dept = models.ForeignKey(
        Dept,
        on_delete=models.CASCADE,
        related_name="dept_pricing",
        blank=True,
        null=True,
    )
    start = models.DateTimeField(blank=True, null=True)
    end = models.DateTimeField(blank=True, null=True)

    price = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    disc_perc = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    # sgst/cgst
    intra_st_taxes = models.ManyToManyField(Taxclass, related_name="+")
    # igst
    inter_st_taxes = models.ManyToManyField(Taxclass, related_name="+")

    gst = models.ForeignKey(
        Gst, on_delete=models.PROTECT, related_name="+", blank=True, null=True
    )

    def get_price_incl_gst(self):
        p = self.price - (self.price * self.disc_perc / decimal.Decimal(100))
        gst = decimal.Decimal(0)
        for tax in self.intra_st_taxes.all():
            gst += p * tax.perc / decimal.Decimal(100)

        p_incl_gst = round(p + gst)

        return p_incl_gst

    def setup(self, intra_st_taxes=[], inter_st_taxes=[]):
        self.save()

        self.intra_st_taxes.set(intra_st_taxes)
        self.inter_st_taxes.set(inter_st_taxes)

    class Meta:
        verbose_name = "Pricing"
        verbose_name_plural = "Pricing"


class CourseDuration(TimeStampedModel):
    institution = models.ForeignKey(
        Institution, on_delete=models.CASCADE, blank=True, null=True
    )

    duration_in_days = models.PositiveSmallIntegerField(default=90)

    @transaction.atomic
    def create(self):
        self.save()

    @transaction.atomic
    def update(self, **kwargs):
        self.duration_in_days = kwargs.get("duration_in_days")
        self.save()

    class Meta:
        verbose_name = "Course Duration"
        verbose_name_plural = "Course Durations"

    def __str__(self):
        return str(self.duration_in_days)


class PassPercent(TimeStampedModel):
    institution = models.ForeignKey(
        Institution, on_delete=models.CASCADE, blank=True, null=True
    )

    percent = models.PositiveSmallIntegerField(default=60)
    module_pass_percent = models.PositiveSmallIntegerField(default=40)
    @transaction.atomic
    def create(self):
        self.save()

    @transaction.atomic
    def update(self, **kwargs):
        self.percent = kwargs.get("percent")
        self.module_pass_percent = kwargs.get("module_pass_percent")
        self.save()

    class Meta:
        verbose_name = "Pass Percentage"
        verbose_name_plural = "Pass Percentages"

    def __str__(self):
        return f"{self.percent}, {self.module_pass_percent}"


class InstModMap(TimeStampedModel):
    institution = models.ForeignKey(
        Institution, on_delete=models.CASCADE, blank=True, null=True
    )

    mod_uniq_id = models.CharField(max_length=10)

    class Meta:
        verbose_name = "Institute Module Mapping"
        verbose_name_plural = "Institute Module Mappings"


class StuModMap(TimeStampedModel):
    student = models.ForeignKey(
        Student, on_delete=models.CASCADE, blank=True, null=True
    )

    mod_uniq_id = models.CharField(max_length=10)

    start_dt = models.DateField(blank=True, null=True)

    class Meta:
        verbose_name = "Student Module Mapping"
        verbose_name_plural = "Student Module Mappings"


class Dashboard(TimeStampedModel):

    """
    placeholder model for authorization purpose for users whether they need to access dash or not
    """

    class Meta:
        verbose_name = "Dashboard"
        verbose_name_plural = "Dashboards"


class StuOnboardStatus(object):
    """
    Constants to represent the `state`s of the PublishableModel
    """

    NEW = "new"  # Early stages of content editing
    FIN_APPROVED = "fin_approved"  # Soft delete state
    ONBOARDED = "onboarded"  # Soft delete state

    CHOICES = (
        (NEW, NEW),
        (FIN_APPROVED, FIN_APPROVED),
        (ONBOARDED, ONBOARDED),
    )


# class InvoiceApproval(TimeStampedModel, StatusModel):
class InvoiceApproval(TimeStampedModel):
    # proforma inv details
    institution = models.ForeignKey(
        Institution, related_name="inst_invs", on_delete=models.CASCADE
    )
    title = models.CharField(max_length=100)
    dt = models.DateField(verbose_name="Date")
    contract = models.FileField(upload_to=get_inv_doc_file_path, blank=True, null=True)
    proforma_inv = models.FileField(
        verbose_name="Proforma Invoice",
        upload_to=get_inv_doc_file_path,
        blank=True,
        null=True,
    )

    # status details
    status = FSMField(
        default=StuOnboardStatus.NEW, choices=StuOnboardStatus.CHOICES, protected=True
    )

    # student csv upload details
    dept = models.ForeignKey(Dept, on_delete=models.CASCADE, blank=True, null=True)
    stu_csv_file = models.FileField(
        verbose_name="Student CSV File",
        upload_to=get_stu_csv_file_path,
        blank=True,
        null=True,
    )

    # invoice details
    invoice_num = models.CharField(
        verbose_name="Invoice No.", max_length=50, blank=True, null=True
    )
    invoice_dt = models.DateField(verbose_name="Invoice Date", blank=True, null=True)
    payment_mode = models.CharField(
        choices=[
            ("netbanking", "Net banking"),
            ("cheque", "Cheque"),
        ],
        max_length=20,
        blank=True,
        null=True,
    )
    txn_id = models.CharField(
        verbose_name="Transaction Identifier", max_length=50, blank=True, null=True
    )
    amount = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    is_part_payment = models.BooleanField(default=False)

    remarks = models.CharField(max_length=255, blank=True, null=True)

    #
    @transition(
        field=status,
        source=[StuOnboardStatus.NEW],
        target=StuOnboardStatus.FIN_APPROVED,
    )
    def stuonboard_finapprove(self):
        pass

    #
    @transition(
        field=status,
        source=[StuOnboardStatus.FIN_APPROVED],
        target=StuOnboardStatus.ONBOARDED,
    )
    def stuonboard_onboard(self):
        pass

    @transaction.atomic
    def new_inv(self, tax_invs):
        # self.status = InvoiceApproval.STATUS.new
        self.save()

        for doc in tax_invs:
            InvApprovalDoc(tax_inv=doc, inv_approval=self).save()

        return self

    # obsolete
    @transaction.atomic
    def fin_approve(self, d_pay, tax_invs):
        self.status = InvoiceApproval.STATUS.fin_approved
        self.save()

        # payment
        Payment(**d_pay, inv_approval=self).save()

        # upload tax inv docs
        for doc in tax_invs:
            InvApprovalDoc(tax_inv=doc, inv_approval=self).save()

    # obsolete
    @transaction.atomic
    def superadm_approve(self):
        self.status = InvoiceApproval.STATUS.onboarded
        self.save()

    @transaction.atomic
    def update(self, **kwargs):
        for k, v in kwargs.items():
            if k in []:
                setattr(self, k, v)

        self.save()

    @transaction.atomic
    def delete_adm(self):
        self.delete()
        InvApprovalDoc.objects.filter(inv_approval=self).delete()

    class Meta:
        verbose_name = "Student Onboarding"
        verbose_name_plural = "Student Onboarding"


class InvApprovalDoc(TimeStampedModel):
    inv_approval = models.ForeignKey(
        InvoiceApproval, related_name="+", on_delete=models.CASCADE
    )

    tax_inv = models.FileField(upload_to=get_taxinv_doc_file_path)

    class Meta:
        verbose_name = "Student Onboarding Document"
        verbose_name_plural = "Student Onboarding Documents"


class CertTmpl(TimeStampedModel):
    tmpl = models.TextField()

    cert_type = models.CharField(
        choices=[
            ("appreciation", "Appreciation"),
            ("participation", "Participation"),
        ],
        max_length=20,
        unique=True,
    )

    bg_cover_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    sig01_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    sig02_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    logo01_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    img01_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    img02_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    img03_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    img04_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    img05_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    img06_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    img07_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    img08_png = models.ImageField(upload_to="cert/", blank=True, null=True)
    img09_png = models.ImageField(upload_to="cert/", blank=True, null=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "Certificate Template"
        verbose_name_plural = "Certificate Templates"

    def __str__(self):
        return self.cert_type


UserMdl = get_user_model()


class ChangeNotify(TimeStampedModel):
    # desc = models.CharField(max_length=255)
    desc = models.TextField()
    user = models.ForeignKey(UserMdl, on_delete=models.CASCADE)

    class Meta:
        verbose_name = "Change Notify"
        verbose_name_plural = "Change Notify"


class SuAdmChangeNotify(TimeStampedModel):
    status = models.CharField(
        choices=[
            ("new", "new"),
            ("read", "read"),
        ],
        max_length=50,
        default="new",
    )

    notify = models.ForeignKey(ChangeNotify, on_delete=models.CASCADE)
    host_adm = models.ForeignKey(HostAdm, on_delete=models.PROTECT)

    class Meta:
        verbose_name = "Super Admin Change Notify"
        verbose_name_plural = "Super Admin Change Notify"


class Datadump(TimeStampedModel):
    # placeholder model for permission

    class Meta:
        verbose_name = "Data dump"
        verbose_name_plural = "Data dump"
    
class LpaQuestionsMaster(models.Model):
    SECTION_CHOICES = [(c, c) for c in "ABCDEFGH"]

    section = models.CharField(max_length=1, choices=SECTION_CHOICES, db_index=True)
    section_title = models.CharField(max_length=100)
    question_uniq_id = models.CharField(max_length=10)
    question_text = models.TextField()
    correct_answer = models.TextField(null=True, blank=True)

    scoring_type = models.CharField(max_length=50)

    exact_match_weight = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    pronunciation_weight = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    relevance_weight = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    spelling_weight = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    puncuations_weight = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "LPA Question Master"
        verbose_name_plural = "LPA Questions Master"

class LpaAssessment(models.Model):
    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('completed', 'Completed')
    ]

    SCORING_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('error', 'Error')
    ]

    student = models.ForeignKey('Student', on_delete=models.CASCADE, null=True, blank=True, related_name="lpa_assessment")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress', db_index=True)
    scoring_status = models.CharField(max_length=20, choices=SCORING_CHOICES, default='pending', db_index=True)

    overall_score = models.DecimalField(max_digits=5, decimal_places=2, null=True)
    cefr_grade = models.CharField(max_length=2, null=True)

    previous_attempt_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    previous_attempt_cefr_grade = models.CharField(max_length=2, null=True, blank=True)

    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True)

    class Meta:
        verbose_name = "LPA Assessment"
        verbose_name_plural = "LPA Assessment"

class LpaQuestionResponse(models.Model):
    PROCESSING_CHOICES = [
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('error', 'Error')
    ]

    assessment = models.ForeignKey(
        LpaAssessment,
        on_delete=models.CASCADE,
        related_name='responses'
    )
    student = models.ForeignKey('Student', on_delete=models.CASCADE, null=True, blank=True, related_name="lpa_questionresponse")
    question = models.ForeignKey(LpaQuestionsMaster, on_delete=models.CASCADE)

    user_response_text = models.TextField(null=True, blank=True)
    user_audio_url = models.CharField(max_length=500, null=True, blank=True)
    exact_match_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    pronunciation_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    relevance_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    spelling_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    puncuations_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    question_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    processing_status = models.CharField(
        max_length=20,
        choices=PROCESSING_CHOICES,
        default='pending',
        db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(null=True)

    class Meta:
        verbose_name = "LPA Qestion Response"
        verbose_name_plural = "LPA Question Response"

class LpaSectionScores(models.Model):
    student = models.ForeignKey('Student', on_delete=models.CASCADE, null=True, blank=True, related_name="lpa_section_scores")
    assessment = models.ForeignKey(LpaAssessment, on_delete=models.CASCADE)
    section = models.CharField(max_length=1)
    section_title = models.CharField(max_length=100)
    section_score = models.DecimalField(max_digits=5, decimal_places=2)
    total_questions = models.IntegerField()
    questions_attempted = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "LPA Section Score"
        verbose_name_plural = "LPA Section Score"

class LpaLsrwScores(models.Model):
    student = models.ForeignKey('Student', on_delete=models.CASCADE, null=True, blank=True, related_name="lpa_lsrw_scores")
    assessment = models.OneToOneField(LpaAssessment, on_delete=models.CASCADE)

    listening_score = models.DecimalField(max_digits=5, decimal_places=2)
    speaking_score = models.DecimalField(max_digits=5, decimal_places=2)
    reading_score = models.DecimalField(max_digits=5, decimal_places=2)
    writing_score = models.DecimalField(max_digits=5, decimal_places=2)

    overall_score = models.DecimalField(max_digits=5, decimal_places=2)
    cefr_grade = models.CharField(max_length=2)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        verbose_name = "LPA LSRW Score"
        verbose_name_plural = "LPA LSRW Score"