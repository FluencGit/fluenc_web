from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from .models import ChangeNotify, SuAdmChangeNotify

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
    InvoiceApproval,
    InvApprovalDoc,
    CertTmpl,
    StuOnboardStatus,
)

from hostorg.models import (
    StateProv,
    Taxclass,
    TermsAndCond,
    HostAdm,
    Sales,
    Gst,
    Manual,
)
from module.models import (
    Industry,
    ModTmpl,
    ModTmplUpload,
    ModTmplDownloadHist,
    ModuleMedia,
)

from verification.models import NewUser

from datetime import datetime

import logging

logger = logging.getLogger(__name__)


#
mdl_title_dict = {
    NewUser: {"title": "User", "fields": ["email", "mobile"]},
    Dept: {"title": "Dept", "fields": ["title", "institution_id"]},
    StateProv: {"title": "State / Province", "fields": ["title"]},
    Taxclass: {"title": "Taxclass", "fields": ["title", "perc"]},
    TermsAndCond: {"title": "Terms And Conditions", "fields": []},
    HostAdm: {"title": "Host Admin/ Employee", "fields": ["full_name"]},
    Sales: {"title": "Sales", "fields": ["full_name"]},
    Manual: {"title": "Manual", "fields": []},
    Industry: {"title": "Domain", "fields": ["title"]},
    CourseDuration: {
        "title": "CourseDuration",
        "fields": ["duration_in_days", "institution_id"],
    },
    PassPercent: {"title": "PassPercent", "fields": ["percent", "institution_id"]},
    DeptAdm: {"title": "Dept Admin", "fields": ["full_name", "dept_id"]},
    Institution: {"title": "Institution", "fields": ["title", "status"]},
    InstModMap: {
        "title": "Institution Module Mapping",
        "fields": ["mod_uniq_id", "institution_id"],
    },
    MainAdm: {"title": "Institution Admin", "fields": ["full_name", "institution_id"]},
    Pricing: {"title": "Pricing", "fields": ["price", "institution_id", "dept_id"]},
    InvoiceApproval: {
        "title": "Student Onboarding",
        "fields": ["title", "institution_id", "dept_id", "status"],
    },
    CertTmpl: {"title": "Certificate Template", "fields": ["cert_type"]},
    ModTmpl: {"title": "Content (yaml files)", "fields": ["mod_uniq_id"]},
    ModTmplUpload: {
        "title": "Content Upload (yaml files)",
        "fields": ["description", "status"],
    },
    ModTmplDownloadHist: {
        "title": "Content Download History",
        "fields": ["mod_uniq_id"],
    },
    ModuleMedia: {
        "title": "Media",
        "fields": [
            "mod_uniq_id",
            "topic_uniq_id",
            "section_uniq_id",
            "filepath",
            "filename",
        ],
    },
}


#
def m_to_d(m, excl_addn=[]):
    # print("__dict__", m.__dict__)
    excl = ["_state"] + excl_addn
    return {k: v for k, v in m.__dict__.items() if k not in excl}


#


@receiver(post_save, sender=NewUser)
@receiver(post_save, sender=ModTmpl)
@receiver(post_save, sender=ModTmplUpload)
@receiver(post_save, sender=ModTmplDownloadHist)
@receiver(post_save, sender=ModuleMedia)
@receiver(post_save, sender=StateProv)
@receiver(post_save, sender=Taxclass)
@receiver(post_save, sender=TermsAndCond)
@receiver(post_save, sender=HostAdm)
@receiver(post_save, sender=Sales)
@receiver(post_save, sender=Manual)
@receiver(post_save, sender=Industry)
@receiver(post_save, sender=CourseDuration)
@receiver(post_save, sender=PassPercent)
@receiver(post_save, sender=Dept)
@receiver(post_save, sender=DeptAdm)
@receiver(post_save, sender=Institution)
@receiver(post_save, sender=InstModMap)
@receiver(post_save, sender=MainAdm)
@receiver(post_save, sender=Pricing)
@receiver(post_save, sender=InvoiceApproval)
@receiver(post_save, sender=CertTmpl)
def notify_su_on_save(sender, created, instance, **kwargs):
    try:
        # get request user
        import inspect

        request = None
        try:
            request = next(
                (
                    frame[0].f_locals["request"]
                    for frame in inspect.stack()
                    if frame[3] == "get_response"
                ),
                None,
            )
        except StopIteration:
            pass

        user = request.user if request else None
        user_email = user.email if user else "<unknown user>"

        #
        # print(sender, type(sender), created, instance, user, kwargs)

        #
        inst_qs = Institution.objects.all()
        inst_dict = {k.id: k.title for k in inst_qs}

        dept_qs = Dept.objects.all()
        dept_dict = {k.id: k.title for k in dept_qs}
        #
        sender_dict = mdl_title_dict.get(sender)

        sender_title = ""
        fields_to_cap = []

        sender_data = ""

        if sender_dict:
            sender_title = sender_dict["title"]
            fields_to_cap = sender_dict["fields"]

        #
        instance_dump = {}
        try:
            instance_dump = m_to_d(instance)
            print(instance_dump)
        except Exception as e:
            pass

        if not fields_to_cap:
            fields_to_cap = instance_dump.keys()

        # timestamp fields are always present
        # fields_to_cap += ["created", "modified"]

        # remove dups
        fields_to_cap = list(set(fields_to_cap))

        for fld in fields_to_cap:
            val = instance_dump.get(fld, "")

            # get fks
            if fld in ["institution_id", "dept_id"]:
                if fld == "institution_id":
                    inst_id = val
                    val = inst_dict.get(inst_id)
                elif fld == "dept_id":
                    dept_id = val
                    val = dept_dict.get(dept_id)

            else:
                # get flds other than fks
                try:
                    # print(type(val), val)
                    if not val:
                        val = ""

                    elif isinstance(val, datetime):
                        val = val.strftime("%d-%m-%Y %H:%M:%S")

                    else:
                        val = str(val)
                except Exception as e:
                    logger.exception(f"error parsing val-- {val}")
                    val = str(val)

            sender_data += "{}:{}, ".format(fld, val)

        # op = ""
        if created:
            op = "added"
        else:
            op = "updated"
        #
        msg = f"{user_email} has {op} {sender_title} -- {sender_data}"
        # print(msg)

        #
        notify = ChangeNotify.objects.create(desc=msg, user=user)
        sups = HostAdm.objects.filter(grp2__name="super_admin").exclude(user=user)
        for sup in sups:
            SuAdmChangeNotify.objects.create(notify=notify, host_adm=sup)
    except Exception as e:
        # raise e
        logger.exception("error creating notification")


#
@receiver(post_delete, sender=NewUser)
@receiver(post_delete, sender=ModTmpl)
@receiver(post_delete, sender=ModTmplUpload)
@receiver(post_delete, sender=ModTmplDownloadHist)
@receiver(post_delete, sender=ModuleMedia)
@receiver(post_delete, sender=StateProv)
@receiver(post_delete, sender=Taxclass)
@receiver(post_delete, sender=TermsAndCond)
@receiver(post_delete, sender=HostAdm)
@receiver(post_delete, sender=Sales)
@receiver(post_delete, sender=Manual)
@receiver(post_delete, sender=Industry)
@receiver(post_delete, sender=CourseDuration)
@receiver(post_delete, sender=PassPercent)
@receiver(post_delete, sender=Dept)
@receiver(post_delete, sender=DeptAdm)
@receiver(post_delete, sender=Institution)
@receiver(post_delete, sender=InstModMap)
@receiver(post_delete, sender=MainAdm)
@receiver(post_delete, sender=Pricing)
@receiver(post_delete, sender=InvoiceApproval)
@receiver(post_delete, sender=CertTmpl)
def notify_su_on_delete(sender, instance, **kwargs):
    try:
        # get request user
        import inspect

        request = None
        try:
            request = next(
                (
                    frame[0].f_locals["request"]
                    for frame in inspect.stack()
                    if frame[3] == "get_response"
                ),
                None,
            )
        except StopIteration:
            pass

        user = request.user if request else None
        user_email = user.email if user else "<unknown user>"

        #
        # print(sender, type(sender), instance, user, kwargs)

        #
        inst_qs = Institution.objects.all()
        inst_dict = {k.id: k.title for k in inst_qs}

        dept_qs = Dept.objects.all()
        dept_dict = {k.id: k.title for k in dept_qs}

        #
        sender_dict = mdl_title_dict.get(sender)

        sender_title = ""
        fields_to_cap = []

        sender_data = ""

        if sender_dict:
            sender_title = sender_dict["title"]
            fields_to_cap = sender_dict["fields"]

        #
        instance_dump = {}
        try:
            instance_dump = m_to_d(instance)
        except Exception as e:
            pass

        if not fields_to_cap:
            fields_to_cap = instance_dump.keys()

        # timestamp fields are always present
        # fields_to_cap += ["created", "modified"]

        # remove dups
        fields_to_cap = list(set(fields_to_cap))

        for fld in fields_to_cap:
            val = instance_dump.get(fld, "")

            # get fks
            if fld in ["institution_id", "dept_id"]:
                if fld == "institution_id":
                    inst_id = val
                    val = inst_dict.get(inst_id)
                elif fld == "dept_id":
                    dept_id = val
                    val = dept_dict.get(dept_id)
            else:
                try:
                    # print(type(val), val)
                    if not val:
                        val = ""

                    elif isinstance(val, datetime):
                        val = val.strftime("%d-%m-%Y %H:%M:%S")

                    else:
                        val = str(val)
                except Exception as e:
                    logger.exception(f"error parsing val-- {val}")
                    val = str(val)

            sender_data += "{}:{}, ".format(fld, val)

        op = "deleted"
        #
        msg = f"{user_email} has {op} {sender_title} -- {sender_data}"
        # print(msg)

        #
        notify = ChangeNotify.objects.create(desc=msg, user=user)
        sups = HostAdm.objects.filter(grp2__name="super_admin").exclude(user=user)
        for sup in sups:
            SuAdmChangeNotify.objects.create(notify=notify, host_adm=sup)

    except Exception as e:
        # raise e
        logger.exception("error creating notification")
