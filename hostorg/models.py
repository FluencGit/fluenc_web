from django.db import models, transaction
from django.contrib.auth.models import Group
from django.contrib.auth import get_user_model
from django.conf import settings
from django.db import models
from django_extensions.db.models import (
    TimeStampedModel,
    TitleDescriptionModel,
    TitleSlugDescriptionModel,
)
from simple_history.models import HistoricalRecords


class StateProv(TimeStampedModel):
    code = models.CharField(max_length=10)
    title = models.CharField(max_length=255)

    class Meta:
        verbose_name = "State / Province"
        verbose_name_plural = "State / Provinces"

    def __str__(self):
        return self.title


class HostOrg(TitleSlugDescriptionModel, TimeStampedModel):
    # address
    # statutory info
    # email
    # ph
    line1 = models.CharField(max_length=255, blank=True, null=True)
    line2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=255, blank=True, null=True)
    # state_prov = models.CharField(max_length=255, blank=True, null=True)
    state_prov = models.ForeignKey(
        StateProv,
        verbose_name="State / Province",
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    country = models.CharField(max_length=100, blank=True, null=True)
    pincode = models.CharField(max_length=10, blank=True, null=True)
    pan_no = models.CharField(max_length=50, blank=True, null=True)
    gst_no = models.CharField(max_length=50, blank=True, null=True)
    contact = models.CharField(max_length=100, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)
    ph = models.CharField(max_length=15, blank=True, null=True)
    # custom path
    logo = models.ImageField(upload_to="fluenc_logo/", blank=True, null=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Host Organization"
        verbose_name_plural = "Host Organizations"

    def __str__(self):
        return self.title


# # obsolete
# class SuperAdmin(TimeStampedModel):
#     # is this required ? or we use django admin superuser ?
#     full_name = models.CharField(max_length=255)
#     email = models.EmailField(blank=True, null=True)
#     # phone number field
#     ph = models.CharField(max_length=50, blank=True, null=True)
#     # auth user-- superuser?
#     user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
#     history = HistoricalRecords()

#     class Meta:
#         verbose_name = "Super Admin"
#         verbose_name_plural = "Super Admins"

#     def __str__(self):
#         return self.full_name


class TermsAndCond(TimeStampedModel):
    terms = models.TextField()
    start = models.DateTimeField(blank=True, null=True)
    end = models.DateTimeField(blank=True, null=True)

    class Meta:
        verbose_name = "Terms and Conditions"
        verbose_name_plural = "Terms and Conditions"

    # def __str__(self):
    #     return self.terms


class Taxclass(TitleSlugDescriptionModel, TimeStampedModel):
    #
    #
    perc = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    @transaction.atomic
    def create(self):
        self.save()

    @transaction.atomic
    def update(self, **kwargs):
        for k, v in kwargs.items():
            if k in ["title", "description", "perc"]:
                setattr(self, k, v)

        self.save()

    @transaction.atomic
    def delete_taxclass(self):
        self.delete()

    class Meta:
        verbose_name = "Tax class"
        verbose_name_plural = "Tax classes"

    def __str__(self):
        return self.title


class Gst(TitleSlugDescriptionModel, TimeStampedModel):
    perc = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    intra_st_taxes = models.ManyToManyField(Taxclass, related_name="intra_st")
    inter_st_taxes = models.ManyToManyField(Taxclass, related_name="inter_st")

    @transaction.atomic
    def create(self, intra_st_taxes=[], inter_st_taxes=[]):
        self.save()

        self.intra_st_taxes.set(intra_st_taxes)
        self.inter_st_taxes.set(inter_st_taxes)

    @transaction.atomic
    def update(self, **kwargs):
        for k, v in kwargs.items():
            if k in ["title", "description", "perc"]:
                setattr(self, k, v)

        self.save()
        self.intra_st_taxes.set(kwargs.get("intra_st_taxes"))
        self.inter_st_taxes.set(kwargs.get("inter_st_taxes"))

    @transaction.atomic
    def delete_gst(self):
        self.delete()

    class Meta:
        verbose_name = "Gst"
        verbose_name_plural = "Gst"

    def __str__(self):
        return self.title


# # obsolete
# class Pricing(TimeStampedModel):
#     start = models.DateTimeField(blank=True, null=True)
#     end = models.DateTimeField(blank=True, null=True)

#     price = models.DecimalField(max_digits=15, decimal_places=2, default=0)
#     disc_perc = models.DecimalField(max_digits=15, decimal_places=2, default=0)

#     # sgst/cgst
#     intra_st_taxes = models.ManyToManyField(Taxclass, related_name="+")
#     # igst
#     inter_st_taxes = models.ManyToManyField(Taxclass, related_name="+")

#     # disc_amt = models.DecimalField(max_digits=15, decimal_places=2, default=0)
#     # tax = models.DecimalField(max_digits=15, decimal_places=2, default=0)
#     # final_price = models.DecimalField(max_digits=15, decimal_places=2, default=0)

#     class Meta:
#         verbose_name = "Pricing"
#         verbose_name_plural = "Pricing"


# TODO -- external sales people -- also need a login right ? yes


class Sales(TimeStampedModel):
    full_name = models.CharField(max_length=100, blank=True, null=True)
    ph = models.CharField(max_length=20, blank=True, null=True)
    email = models.EmailField(blank=True, null=True)

    sales_type = models.CharField(
        choices=[
            ("internal", "Internal"),
            ("external", "External"),
        ],
        max_length=10,
        blank=True,
        null=True,
    )
    internal_emp = models.ForeignKey(
        "HostAdm", related_name="+", on_delete=models.PROTECT, blank=True, null=True
    )
    # manually entered
    sales_id = models.CharField(max_length=20, blank=True, null=True)
    company_name = models.CharField(max_length=100, blank=True, null=True)
    line1 = models.CharField(max_length=255, blank=True, null=True)
    line2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=255, blank=True, null=True)
    # state_prov = models.CharField(max_length=255, blank=True, null=True)
    state_prov = models.ForeignKey(
        StateProv,
        verbose_name="State / Province",
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    country = models.CharField(max_length=100, blank=True, null=True)
    pincode = models.CharField(max_length=10, blank=True, null=True)
    pan_no = models.CharField(max_length=50, blank=True, null=True)
    gst_no = models.CharField(max_length=50, blank=True, null=True)
    aadhaar = models.CharField(max_length=50, blank=True, null=True)

    contract = models.FileField(upload_to="sales_contract/", blank=True, null=True)

    external_user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
    )

    @transaction.atomic
    def create(self, password, confirm_password):
        if self.sales_type == "internal":
            # this info is already in host admin/emp rec, so copy from there
            self.full_name = self.internal_emp.full_name
            self.email = self.internal_emp.email
            self.save()

        elif self.sales_type == "external":
            UserMdl = get_user_model()
            user = UserMdl(email=self.email, mobile=self.ph, username=self.email)
            user.set_password(password)
            user.is_active = True
            user.save()
            # add to group inst admin
            grp = Group.objects.get(name="sales_external")
            user.groups.add(grp)
            self.external_user = user
            self.save()

        else:
            raise Exception("Invalid sales type-{self.sales_type} !")

        # create inst admin

    @transaction.atomic
    def update(self, **kwargs):
        for k, v in kwargs.items():
            if k in [
                "full_name",
                "email",
                "ph",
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
                # "external_user",
            ]:
                setattr(self, k, v)

        self.save()

    @transaction.atomic
    def delete_sales(self):
        if self.sales_type == "external" and self.external_user:
            self.external_user.delete()
        self.delete()

    @transaction.atomic
    def change_pwd(self, password, confirm_password):
        if self.sales_type == "external" and self.external_user:
            self.external_user.set_password(password)
            self.external_user.save()

    class Meta:
        verbose_name = "Sales"
        verbose_name_plural = "Sales"

    def __str__(self):
        return self.full_name


class HostAdm(TimeStampedModel):
    full_name = models.CharField(max_length=255)
    # need to migrate from grp to grp2 field
    grp2 = models.ForeignKey(
        Group, related_name="+", on_delete=models.PROTECT, blank=True, null=True
    )
    # obsolete
    grp = models.CharField(
        max_length=50,
        choices=[
            ("sales", "sales"),
            ("ops", "ops"),
            ("content_admin", "content_admin"),
            ("super_admin", "super_admin"),
        ],
        blank=True,
        null=True,
    )
    # desig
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

    # employment info
    # TODO: add unique constraint
    emp_id = models.CharField(max_length=50, blank=True, null=True)
    # identity
    aadhaar = models.CharField(max_length=50, blank=True, null=True)
    pan_no = models.CharField(max_length=50, blank=True, null=True)
    # address
    line1 = models.CharField(max_length=255, blank=True, null=True)
    line2 = models.CharField(max_length=255, blank=True, null=True)
    city = models.CharField(max_length=255, blank=True, null=True)
    state_prov = models.ForeignKey(
        StateProv,
        verbose_name="State / Province",
        related_name="+",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    country = models.CharField(max_length=100, blank=True, null=True)
    pincode = models.CharField(max_length=10, blank=True, null=True)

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
        # grp = Group.objects.get(name=self.grp)
        user.groups.add(self.grp2)

        # create inst admin
        self.user = user
        self.save()

    @transaction.atomic
    def update(self, **kwargs):
        for k, v in kwargs.items():
            if k in [
                "full_name",
                "email",
                "position",
                "ph",
                "grp2",
                "emp_id",
                "aadhaar",
                "pan_no",
                "line1",
                "line2",
                "city",
                "state_prov",
                "country",
                "pincode",
            ]:
                setattr(self, k, v)

        self.save()

        self.user.email = kwargs.get("email")
        self.user.username = kwargs.get("email")
        self.user.mobile = kwargs.get("ph")

        grp2 = kwargs.get("grp2")
        self.user.groups.set([grp2])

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
        verbose_name = "Fluenc Admin"
        verbose_name_plural = "Fluenc Admins"

    def __str__(self):
        return self.full_name


class Manual(TimeStampedModel):
    user_manual = models.FileField(upload_to="manuals/")
    course_summary = models.FileField(upload_to="summary/", blank=True, null=True)
    course_overview = models.FileField(upload_to="overview/", blank=True, null=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "Manual"
        verbose_name_plural = "Manuals"
