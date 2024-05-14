from django.shortcuts import render
from datetime import datetime
from django.contrib import messages

# Create your views here.
from .models import Ticket, TicketComment, TicketStatus, TicketCat
from django.contrib.auth.decorators import (
    login_required,
    permission_required,
    user_passes_test,
)
from django import forms
from django.shortcuts import render, reverse
from hostorg.models import HostAdm
from org.models import Institution, Dept, Student, MainAdm, DeptAdm
from django.http import HttpResponseRedirect
from django_fsm import TransitionNotAllowed
import logging

logger = logging.getLogger(__name__)

import django_filters


class TicketFilter(django_filters.FilterSet):
    issue_summ = django_filters.CharFilter(lookup_expr="icontains")
    issue_dt = django_filters.DateFilter(
        field_name="issue_dt", lookup_expr="gte", input_formats=["%d-%m-%Y"]
    )

    status = django_filters.MultipleChoiceFilter(
        field_name="status",
        choices=[
            ("new", "new"),
            ("assigned", "assigned"),
            ("reassigned", "reassigned"),
            ("wip", "work in progress"),
            ("fixed", "fixed"),
            ("closed", "closed"),
            ("cancelled", "cancelled"),
        ],
    )

    class Meta:
        model = Ticket
        # form = TicketFilterForm
        fields = ["issue_summ", "issue_dt", "status"]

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


from django.core.paginator import Paginator
from fluenc_web.utils import get_inst_by_role


@permission_required("ops.view_ticket", raise_exception=True)
@login_required
def list_ticket(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    qs = Ticket.objects.all()

    if limit_inst:
        qs = qs.filter(institution_id__in=inst_ids)

    qs = (
        qs.order_by("-created")
        .select_related("cat")
        .select_related("institution")
        .select_related("dept")
        .select_related("inst_adm")
        .select_related("dept_adm")
        .select_related("student")
        .select_related("assigned_to")
        .select_related("logged_by")
    )

    # if limit_dept:
    #     qs =qs.filter(dept_id__in = dept_ids)

    if not request.GET:
        f = TicketFilter(
            {"status": ["new", "assigned", "reassigned", "wip", "fixed"]},
            queryset=qs,
        )
    else:
        f = TicketFilter(
            request.GET,
            queryset=qs,
        )

    paginator = Paginator(f.qs, 25)  # Show 25 contacts per page.

    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    context = {
        "filter": f,
        "page_obj": page_obj,
    }
    return render(request, "ops/list_ticket.html", context)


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


class TicketCreateForm(forms.Form):
    # ticket raised by
    institution = forms.ModelChoiceField(
        queryset=Institution.objects.all(), required=True
    )

    institution.widget.attrs.update(
        {"hx-post": ".", "hx-target": "body", "hx-trigger": "change"}
    )
    dept = forms.ModelChoiceField(queryset=Dept.objects.none(), required=False)
    inst_adm = forms.ModelChoiceField(
        label="Institution Admin", queryset=MainAdm.objects.none(), required=False
    )
    dept_adm = forms.ModelChoiceField(
        label="Dept Admin", queryset=DeptAdm.objects.none(), required=False
    )
    student = forms.ModelChoiceField(
        label="Student", queryset=Student.objects.none(), required=False
    )

    # issue details
    cat = forms.ModelChoiceField(
        label="Category", queryset=TicketCat.objects.all(), required=True
    )
    issue_summ = forms.CharField(label="Issue Summary", max_length=100, required=True)
    issue_desc = forms.CharField(
        label="Issue Description", max_length=255, required=False, widget=forms.Textarea
    )
    issue_dt = forms.DateField(
        label="Issue Date",
        required=True,
        input_formats=("%d-%m-%Y",),
        help_text="please enter date in format dd-mm-yyyy",
    )
    # assigned_to = forms.ModelChoiceField(queryset=HostAdm.objects.all(), required=False)

    # comment = forms.CharField(max_length=255, required=False)

    def __init__(self, *args, **kwargs):
        inst_id = None
        if "institution" in kwargs:
            inst_id = kwargs.pop("institution")

        inst_ids = []
        dept_ids = []
        limit_inst = False
        limit_dept = False
        if "inst_ids" in kwargs:
            inst_ids = kwargs.pop("inst_ids")
        if "dept_ids" in kwargs:
            dept_ids = kwargs.pop("dept_ids")
        if "limit_inst" in kwargs:
            limit_inst = kwargs.pop("limit_inst")
        if "limit_dept" in kwargs:
            limit_dept = kwargs.pop("limit_dept")

        super().__init__(*args, **kwargs)

        self.fields["issue_dt"].widget.format = "%d-%m-%Y"
        self.fields["issue_dt"].widget.attrs.update(
            {"datepicker": "", "datepicker-format": "dd-mm-yyyy"}
        )

        inst_qs = Institution.objects.all()
        if limit_inst:
            inst_qs = inst_qs.filter(id__in=inst_ids)
        self.fields["institution"].queryset = inst_qs

        # if provided as initial , then initial takes precedence
        if self.initial:
            inst_id = self.initial.get("institution")

        if inst_id:
            self.fields["dept"].queryset = Dept.objects.filter(institution_id=inst_id)
            self.fields["dept_adm"].queryset = DeptAdm.objects.filter(
                dept__institution_id=inst_id
            )
            self.fields["inst_adm"].queryset = MainAdm.objects.filter(
                institution_id=inst_id
            )
            self.fields["student"].queryset = Student.objects.filter(
                institution_id=inst_id
            )

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            elif isinstance(self.fields[fld].widget, forms.widgets.RadioSelect):
                pass
            elif isinstance(self.fields[fld].widget, forms.widgets.Textarea):
                self.fields[fld].widget.attrs.update(
                    {"class": "border mt-1 rounded px-4 w-full bg-gray-50"}
                )

            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )

    def clean_issue_dt(self):
        issue_dt = self.cleaned_data.get("issue_dt")
        today = datetime.now().date()
        if issue_dt > today:
            raise forms.ValidationError("issue date cant be > today's date")

        return issue_dt


class TicketUpdateForm(TicketCreateForm):
    # controlled by ui?
    status = forms.ChoiceField(choices=TicketStatus.CHOICES, widget=forms.RadioSelect)
    assigned_to = forms.ModelChoiceField(queryset=HostAdm.objects.all(), required=False)

    comment = forms.CharField(max_length=255, required=True)


@permission_required("ops.add_ticket", raise_exception=True)
@permission_required("ops.change_ticket", raise_exception=True)
@login_required
def create_ticket(request):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    if request.method == "POST":
        # this is for chained dropdown
        inst_id = request.POST.get("institution")
        try:
            Institution.objects.get(pk=inst_id)
        except Exception as e:
            inst_id = None
        #
        form = TicketCreateForm(
            request.POST,
            institution=inst_id,
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )
        if form.is_valid():
            try:
                cd_copy = form.cleaned_data.copy()
                # comment = cd_copy.pop("comment")
                Ticket(**cd_copy).new(user=request.user)

                messages.success(request, "Ticket created successfully.")
                return HttpResponseRedirect(reverse("list_ticket"))
            except Exception as e:
                logger.exception("Error creating Ticket.")
                messages.error(request, f"Error creating Ticket -{e}")

        else:
            logger.debug(form.errors)
    else:
        form = TicketCreateForm(
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )
    context = {
        "form": form,
        "cancel_url": reverse("list_ticket"),
    }
    return render(request, "ops/create_ticket.html", context)


@permission_required("ops.view_ticket", raise_exception=True)
@login_required
def detail_ticket(request, pk):
    obj = Ticket.objects.get(pk=pk)
    comments = TicketComment.objects.filter(ticket=obj).order_by("-created")
    context = {
        "pk": pk,
        "obj": obj,
        "comments": comments,
        "cancel_url": reverse("list_ticket"),
    }
    return render(request, "ops/detail_ticket.html", context)


@permission_required("ops.add_ticket", raise_exception=True)
@permission_required("ops.change_ticket", raise_exception=True)
@login_required
def update_ticket(request, pk):
    inst_ids, dept_ids, limit_inst, limit_dept = get_inst_by_role(request.user)

    obj = Ticket.objects.get(pk=pk)
    comments = TicketComment.objects.filter(ticket=obj).order_by("-created")
    obj_dict = m_to_d(obj)
    logger.info(obj_dict)
    if request.method == "POST":
        # this is for chained/dependent dropdown
        inst_id = request.POST.get("institution")
        try:
            Institution.objects.get(pk=inst_id)
        except Exception as e:
            inst_id = None

        form = TicketUpdateForm(
            request.POST,
            institution=inst_id,
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )
        if form.is_valid():
            try:
                cd_copy = form.cleaned_data.copy()
                comment = cd_copy.pop("comment")
                obj.update(**cd_copy, comment=comment, user=request.user)

                messages.success(request, "Ticket updated successfully.")
                return HttpResponseRedirect(reverse("list_ticket"))

            except TransitionNotAllowed as e:
                messages.error(request, "Invalid Status Transition.")
            except Exception as e2:
                messages.error(request, f"Error- {e2}")
                logger.exception("error while updating ticket.")
        else:
            logger.info(form.errors)
    else:
        # this is for fk selection
        obj_dict["cat"] = obj_dict.get("cat_id")
        obj_dict["institution"] = obj_dict.get("institution_id")
        obj_dict["dept"] = obj_dict.get("dept_id")
        obj_dict["dept_adm"] = obj_dict.get("dept_adm_id")
        obj_dict["inst_adm"] = obj_dict.get("inst_adm_id")
        obj_dict["student"] = obj_dict.get("student_id")
        obj_dict["assigned_to"] = obj_dict.get("assigned_to_id")
        form = TicketUpdateForm(
            initial=obj_dict,
            inst_ids=inst_ids,
            dept_ids=dept_ids,
            limit_inst=limit_inst,
            limit_dept=limit_dept,
        )

    context = {
        "pk": pk,
        "obj": obj,
        "comments": comments,
        "form": form,
        "cancel_url": reverse("list_ticket"),
    }
    return render(request, "ops/create_ticket.html", context)
