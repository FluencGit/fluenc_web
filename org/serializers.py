from datetime import datetime, timedelta
from django.db import transaction
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from hostorg.models import StateProv, Taxclass, TermsAndCond, Manual
from django.db.models.functions import JSONObject, Upper, Lower
from .models import (
    Dept,
    Institution,
    Order,
    OrderTaxLine,
    Student,
    StuFileUpload,
    StuModAssess,
    StuModProg,
    StuModTopicProg,
    StuTopicAssess,
)

from rest_framework.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _
from datetime import timedelta
from django.utils import timezone
class ManualSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manual
        fields = ["user_manual"]


class CourseSummSerializer(serializers.ModelSerializer):
    class Meta:
        model = Manual
        fields = ["course_summary"]


class StuModTopicProgSerializer(serializers.ModelSerializer):
    student = serializers.SlugRelatedField(read_only=True, slug_field="roll_no")

    class Meta:
        model = StuModTopicProg
        fields = [
            "id",
            "mod_uniq_id",
            "topic_uniq_id",
            "value",
            "score",
            "rwscore",
            "lsscore",
            "student",
            "created",
            "modified",
        ]


class NewStuModTopicProgSerializer(serializers.Serializer):
    # student = serializers.SlugRelatedField( slug_field="roll_no")

    mod_uniq_id = serializers.CharField(required=True, allow_blank=False)
    topic_uniq_id = serializers.CharField(required=True, allow_blank=False)
    value = serializers.CharField(required=False)
    score = serializers.CharField(required=False)
    rwscore = serializers.CharField(required=False)
    lsscore = serializers.CharField(required=False)
    # student = serializers.CharField(required=True, allow_blank=False)

    # def validate(self, attrs):
    #     attrs["student"] = Student.objects.get(roll_no=attrs["student"])

    #     return attrs


# student mod progress
class StuModProgSerializer(serializers.ModelSerializer):
    student = serializers.SlugRelatedField(read_only=True, slug_field="roll_no")

    class Meta:
        model = StuModProg
        fields = [
            "id",
            "mod_uniq_id",
            "topic_uniq_id",
            "section_uniq_id",
            "student",
            "created",
            "modified",
        ]


class NewStuModProgSerializer(serializers.Serializer):
    # student = serializers.SlugRelatedField( slug_field="roll_no")

    mod_uniq_id = serializers.CharField(required=True, allow_blank=False)
    topic_uniq_id = serializers.CharField(required=True, allow_blank=False)
    section_uniq_id = serializers.CharField(required=False)
    # student = serializers.CharField(required=True, allow_blank=False)

    # def validate(self, attrs):
    #     attrs["student"] = Student.objects.get(roll_no=attrs["student"])

    #     return attrs


# mod assess
class StuModAssessSerializer(serializers.ModelSerializer):
    student = serializers.SlugRelatedField(read_only=True, slug_field="roll_no")

    class Meta:
        model = StuModAssess
        fields = [
            "id",
            "uniq_id",
            # "topic_uniq_id",
            # "section_uniq_id",
            "student",
            "assess",
            "score",
            "percentage",
            "created",
            "modified",
        ]


class NewStuModAssessSerializer(serializers.Serializer):
    # student = serializers.SlugRelatedField( slug_field="roll_no")

    uniq_id = serializers.CharField(required=True, allow_blank=False)
    assess_uniq_id = serializers.CharField(required=True, allow_blank=False)
    # topic_uniq_id = serializers.CharField(required=True, allow_blank=False)
    # section_uniq_id = serializers.CharField(required=False)
    # student = serializers.CharField(required=True, allow_blank=False)

    assess = serializers.JSONField(required=True)
    score = serializers.DecimalField(max_digits=15, decimal_places=2, default=0)
    percentage = serializers.DecimalField(max_digits=15, decimal_places=2, default=0)

    def validate(self, attrs):
        # attrs["student"] = Student.objects.get(roll_no=attrs["student"])

        import json

        try:
            attrs["assess"] = json.loads(attrs["assess"])
        except Exception as e:
            # raise e
            raise serializers.ValidationError("Invalid Json- assess")

        return attrs


# topic assess
class StuTopicAssessSerializer(serializers.ModelSerializer):
    student = serializers.SlugRelatedField(read_only=True, slug_field="roll_no")

    class Meta:
        model = StuTopicAssess
        fields = [
            "id",
            "mod_uniq_id",
            "topic_uniq_id",
            # "section_uniq_id",
            "student",
            "assess",
            "score",
            "percentage",
            "created",
            "modified",
        ]


class NewStuTopicAssessSerializer(serializers.Serializer):
    # student = serializers.SlugRelatedField( slug_field="roll_no")

    mod_uniq_id = serializers.CharField(required=True, allow_blank=False)
    topic_uniq_id = serializers.CharField(required=True, allow_blank=False)
    # section_uniq_id = serializers.CharField(required=False)
    # student = serializers.CharField(required=True, allow_blank=False)

    assess = serializers.JSONField(required=True)
    score = serializers.DecimalField(max_digits=15, decimal_places=2, default=0)
    percentage = serializers.DecimalField(max_digits=15, decimal_places=2, default=0)

    def validate(self, attrs):
        # attrs["student"] = Student.objects.get(roll_no=attrs["student"])

        import json

        try:
            attrs["assess"] = json.loads(attrs["assess"])
        except Exception as e:
            # raise e
            raise serializers.ValidationError("Invalid Json- assess")

        return attrs


class DeptSerializer(serializers.ModelSerializer):
    domain = serializers.SlugRelatedField(read_only=True, slug_field="title")

    class Meta:
        model = Dept
        fields = ["id", "title", "domain"]


class StudentSerializer(serializers.ModelSerializer):
    # dept = serializers.SlugRelatedField(read_only=True, slug_field="title")
    dept = DeptSerializer()
    institution = serializers.SlugRelatedField(read_only=True, slug_field="title")
    institution_id = serializers.PrimaryKeyRelatedField(read_only=True)
    roll_no = serializers.CharField(read_only=True)

    class Meta:
        model = Student
        fields = [
            "id",
            "full_name",
            "email",
            "ph",
            "gender",
            "age_range",
            "year_of_study",
            "roll_no",
            "institution",
            "institution_id",
            "dept",
            "start_dt",
            "end_dt",
            "paid_ind",
            "payment_type",
            "payment_amount",
            "duration_in_days",
            "is_intro_video",
            "created",
            "modified",
        ]

    def to_representation(self, instance):
        representation = super().to_representation(instance)
        representation["pass_percent"] = self.context["pass_percent"]

        return representation


class TermsSerializer(serializers.ModelSerializer):
    class Meta:
        model = TermsAndCond
        fields = [
            "terms",
            "created",
            "modified",
        ]


class InstitutionSerializer(serializers.ModelSerializer):
    title = serializers.SlugRelatedField(read_only=True, slug_field="title")

    class Meta:
        model = Institution
        fields = [
            "id",
            "title",
            "status",
            "status_changed",
            "created",
            "modified",
        ]


class StuFileUploadSerializer(serializers.ModelSerializer):
    # mod_uniq_id = serializers.CharField(required=True, allow_blank=False)
    # topic_uniq_id = serializers.CharField(required=True, allow_blank=False)
    # section_uniq_id = serializers.CharField(required=False)
    # file_data = serializers.CharField(required=True, allow_blank=False)

    # seq = serializers.IntegerField(required=False)

    # audio = serializers.FileField(required=False)
    # created = serializers.DateTimeField(required=False)
    # modified = serializers.DateTimeField(required=False)

    class Meta:
        model = StuFileUpload
        fields = [
            # "student",
            "audio",
            "seq",
            "mod_uniq_id",
            "topic_uniq_id",
            "section_uniq_id",
            "created",
            "modified",
        ]


class StuNewFileUploadSerializer(serializers.Serializer):
    mod_uniq_id = serializers.CharField(required=True, allow_blank=False)
    topic_uniq_id = serializers.CharField(required=True, allow_blank=False)
    section_uniq_id = serializers.CharField(required=False)
    file_data = serializers.CharField(required=True, allow_blank=False)

    seq = serializers.IntegerField(required=False)

    audio = serializers.FileField(required=False)
    created = serializers.DateTimeField(required=False)
    modified = serializers.DateTimeField(required=False)


from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

from module.models import Industry

CUST_USER = get_user_model()


class StudentRegSerializer(serializers.Serializer):
    college = serializers.SlugRelatedField(
        slug_field="uniq_id", queryset=Institution.objects.all()
    )
    # student = serializers.SlugRelatedField(
    #     slug_field="roll_no", queryset=Student.objects.all()
    # )

    roll_no = serializers.CharField()
    agreed_to_terms = serializers.BooleanField(default=False)

    def validate(self, data):
        # is student present?
        stu = None
        try:
            stu = Student.objects.get(
                institution=data["college"], roll_no=data["roll_no"]
            )

        except Student.DoesNotExist:
            raise serializers.ValidationError("Invalid RollNo.")

        # # has student paid for the course?
        # if (not stu.paid_ind) or stu.paid_ind == "np":
        #     raise serializers.ValidationError(
        #         "User needs to make payment for the course to proceed further."
        #     )

        # has student agreed for the terms and conditions of the course?
        if not data["agreed_to_terms"]:
            raise serializers.ValidationError(
                "User needs to agree to terms and conditions to proceed further."
            )

        return data

    @transaction.atomic
    def save(self):
        stu = Student.objects.get(
            institution=self.validated_data["college"],
            roll_no=self.validated_data["roll_no"],
        )

        # create user for student
        student_grp = Group.objects.get(name="student")
        stu_user = None
        try:
            stu_user = CUST_USER.objects.get(email=stu.email)
        except CUST_USER.DoesNotExist:
            # print(e)
            stu_user = CUST_USER.objects.create_user(
                stu.email,
                email=stu.email,
                password="2GksoWN3",
                is_active=1,
                phone_number=stu.ph,
            )
            # add user to student group
            stu_user.groups.add(student_grp)

        stu_user.is_active = 1
        stu_user.save()
        stu.user = stu_user
        stu.save()


class StudentRegAltSerializer(serializers.Serializer):
    college = serializers.SlugRelatedField(
        slug_field="uniq_id", queryset=Institution.objects.all()
    )

    roll_no = serializers.CharField()

    full_name = serializers.CharField()
    email = serializers.EmailField()
    ph = serializers.CharField()
    gender = serializers.ChoiceField(
        choices=[
            ("m", "Male"),
            ("f", "Female"),
        ],
    )
    age_range = serializers.ChoiceField(
        choices=[
            ("11-15", "11-15"),
            ("16-20", "16-20"),
            ("21-25", "21-25"),
            ("26-30", "26-30"),
            ("31-35", "31-35"),
            ("36-40", "36-40"),
            ("40+", "40+"),
        ],
    )
    year_of_study = serializers.IntegerField()
    dept = serializers.PrimaryKeyRelatedField(queryset=Dept.objects.all())
    # paid_ind = serializers.CharField()

    agreed_to_terms = serializers.BooleanField(default=False)

    def validate(self, data):
        # does dept belongs to correct college?
        try:
            Dept.objects.get(pk=data["dept"].id, institution=data["college"])
        except Dept.DoesNotExist:
            # raise e
            raise serializers.ValidationError("Invalid Dept")

        # has student agreed for the terms and conditions of the course?
        if not data["agreed_to_terms"]:
            raise serializers.ValidationError(
                "User needs to agree to terms and conditions to proceed further."
            )

        return data

    @transaction.atomic
    def save(self):
        # create user for student
        student_grp = Group.objects.get(name="student")
        stu_user = None
        try:
            stu_user = CUST_USER.objects.get(email=self.validated_data["email"])
        except CUST_USER.DoesNotExist:
            # print(e)
            stu_user = CUST_USER.objects.create_user(
                self.validated_data["email"],
                email=self.validated_data["email"],
                password="2GksoWN3",
                is_active=1,
                phone_number=self.validated_data["ph"],
            )
            # add user to student group

            stu_user.is_active = 1
            stu_user.save()
            stu_user.groups.add(student_grp)

        stu = Student.objects.get_or_create(
            institution=self.validated_data["college"],
            roll_no=self.validated_data["roll_no"],
            dept=self.validated_data["dept"],
            defaults={
                "full_name": self.validated_data["full_name"],
                "ph": self.validated_data["ph"],
                "email": self.validated_data["email"],
                "gender": self.validated_data["gender"],
                "year_of_study": self.validated_data["year_of_study"],
                "age_range": self.validated_data["age_range"],
                "agreed_to_terms": self.validated_data["agreed_to_terms"],
                "user": stu_user,
            },
        )


class OrderTaxLineSerializer(serializers.ModelSerializer):
    taxclass = serializers.PrimaryKeyRelatedField(queryset=Taxclass.objects.all())

    class Meta:
        model = OrderTaxLine
        fields = ["taxclass", "tax"]


class PlaceOrderSerializer(serializers.ModelSerializer):
    shp_same_as_blg = serializers.BooleanField(default=False)
    payment_type = serializers.CharField(required=False, allow_null=True, write_only=True)
    blg_line2 = serializers.CharField(required=False, allow_blank=True)
    shp_line1 = serializers.CharField(required=False)
    shp_line2 = serializers.CharField(required=False, allow_blank=True)
    shp_city = serializers.CharField(required=False)
    shp_state_prov = serializers.PrimaryKeyRelatedField(
        required=False, queryset=StateProv.objects.all()
    )
    shp_pincode = serializers.CharField(required=False)

    tax_split = OrderTaxLineSerializer(many=True)

    class Meta:
        model = Order
        fields = [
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
            "pg_order_resp",
            "pg_order_err_resp",
            "pg_order_id",
            "pg_order_state",
            "pg_payment_state",
            "razorpay_order_id",
            "shp_same_as_blg",
            "razorpay_payment_id",
            "razorpay_signature",
            "tax_split",
            "payment_type",
            "qr_id",
        ]
        read_only_fields = [
            "student",
            "txn_id",
            "pg_order_resp",
            "pg_order_err_resp",
            "pg_order_id",
            "pg_order_state",
            "pg_payment_state",
            "razorpay_order_id",
            "razorpay_payment_id",
            "razorpay_signature",
            "paid_ind",
            "qr_id"
        ]

    @transaction.atomic
    def save(self, **kwargs):
        # super().save(**kwargs)

        # create order on razor pay adn return orderid
        # student = self.context.get("student")
        # self.validated_data["student"] = student
        self.validated_data.update(kwargs)
        shp_same_as_blg = self.validated_data.pop("shp_same_as_blg")
        if shp_same_as_blg:
            self.validated_data["shp_line1"] = self.validated_data["blg_line1"]
            self.validated_data["shp_line2"] = self.validated_data["blg_line2"]
            self.validated_data["shp_city"] = self.validated_data["blg_city"]
            self.validated_data["shp_state_prov"] = self.validated_data[
                "blg_state_prov"
            ]
            self.validated_data["shp_pincode"] = self.validated_data["blg_pincode"]

        splits = self.validated_data.pop("tax_split")
        # print("splits", splits)

        # order = Order.objects.create(**self.validated_data)
        # Check if an order exists for this student
        student = self.validated_data.get("student")
        order, created = Order.objects.update_or_create(
            student=student,
            defaults=self.validated_data
        )

        # Clear and re-add order tax lines if updating
        if not created:
            order.tax_split.all().delete()  # Assuming a related_name of 'tax_split' in Order model for tax lines


        # print("validated_data", self.validated_data)

        olines = []

        for line in splits:
            # print("line", line)
            oline = OrderTaxLine.objects.create(order=order, **line)

            olines.append(oline)

        self.validated_data["tax_split"] = olines


class TaxclassSerializer(serializers.ModelSerializer):
    class Meta:
        model = Taxclass
        fields = ["id", "title", "perc"]


class UpdatePaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = [
            # "student",
            "txn_id",
            "razorpay_order_id",
            "razorpay_payment_id",
            "razorpay_signature",
            # "razorpay_payment_err",
        ]
    @transaction.atomic
    def save(self, **kwargs):
        # update course duration and payment status ***
        student = kwargs.get("student")
        duration_in_days = kwargs.get("duration_in_days")
        final_price = kwargs.get("final_price")
        today = datetime.now().date()
        end_dt = today + timedelta(days=duration_in_days)
        Student.objects.filter(id=student.id).update(
            start_dt=today,
            end_dt=end_dt,
            duration_in_days=duration_in_days,
            paid_ind="pp",
            payment_type = "razorpay",
            payment_amount = final_price
        )
        txn_id = self.validated_data.pop("txn_id")
        Order.objects.filter(student=student, txn_id=txn_id).update(
            **self.validated_data
        )

        # paid ind and course duration need to be updated in student here


class UpdatePaymentErrSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = [
            # "student",
            "txn_id",
            # "razorpay_order_id",
            # "razorpay_payment_id",
            # "razorpay_signature",
            "razorpay_payment_err",
        ]

    @transaction.atomic
    def save(self, **kwargs):
        student = kwargs.get("student")

        txn_id = self.validated_data.pop("txn_id")
        Order.objects.filter(student=student, txn_id=txn_id).update(
            **self.validated_data
        )
class Sendotp(serializers.Serializer):
    email = serializers.CharField(max_length=100)
    app_deviceid = serializers.CharField(max_length=200)
    def send_otp(self):
        try:
            email = self.validated_data['email'].strip().lower()
            app_deviceid = self.validated_data['app_deviceid']
            student = Student.objects.get(email__iexact = email)
            if student.app_deviceid and student.app_deviceid != app_deviceid:
                msg = _("DeviceId and Email combination is not matching.")
                raise serializers.ValidationError(msg)
            return student.id
        except Student.DoesNotExist:
            msg = _("No student found with this email.")
            raise serializers.ValidationError(msg)
        
class verifyotp(serializers.Serializer):
    email = serializers.CharField(max_length=100)
    otp = serializers.CharField(max_length=100)
    def verify_otp(self):
        try:
            email = self.validated_data['email'].strip().lower()
            otp = self.validated_data['otp']
            student = Student.objects.get(email__iexact = email)
            if student.otp != otp:
                msg = _("Invalid OTP.")
                raise serializers.ValidationError(msg)
            # Check if OTP has expired
            if timezone.now() > student.otp_timestamp + timedelta(minutes=15):
                student.otp = None  # Clear expired OTP
                student.otp_timestamp = None
                student.save(update_fields=['otp', 'otp_timestamp'])
                msg = _("OTP has expired.")
                raise serializers.ValidationError(msg)
            return {"student" : student.id, "otp": otp}
        except Student.DoesNotExist:
            msg = _("No student found with this email number.")
            raise serializers.ValidationError(msg)
        
class devicetoken(serializers.Serializer):
    device_token = serializers.CharField(max_length=255)
    def device_token_serializer(self,user):
        try:
            device_token = self.validated_data['device_token']
            student = Student.objects.get(user=user)
            # Update the student's device token
            student.device_token = device_token
            student.save(update_fields=['device_token'])
            return {"student" : student}
        except Student.DoesNotExist:
            msg = _("Student not found.")
            raise serializers.ValidationError(msg)
        except Exception as e:
            msg = _(e)
            raise serializers.ValidationError(msg)