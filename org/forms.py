import os
from django import forms
from django.db import transaction
from django.db.models import F
from django.forms import formset_factory

from module.models import Industry
from hostorg.models import StateProv


from .models import Dept, Institution, InstSeqId, InstStatus, Sales, Student


class CreateInstForm(forms.ModelForm):
    error_css_class = "text-sm text-red-500"

    class Meta:
        model = Institution
        fields = (
            "title",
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
            "mobile_input",
            "lpa_module",
            "pre_assessment",
            "domains",
            "sales",
            "contract",
            "proforma_inv",
        )
        required_css_class = "bold"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # h-10 border mt-1 rounded px-4 w-full bg-gray-50

        self.fields["title"].required = True
        self.fields["line1"].required = True
        self.fields["line2"].required = False
        self.fields["area"].required = False
        self.fields["area_code"].required = True
        self.fields["city"].required = True
        self.fields["city_code"].required = True
        self.fields["state_prov"].required = True
        self.fields["pincode"].required = True
        self.fields["pan_no"].required = False
        self.fields["gst_no"].required = False
        self.fields["contact"].required = False
        self.fields["email"].required = True
        self.fields["ph"].required = True
        self.fields["logo"].required = False
        self.fields["mobile_input"].required = False
        self.fields["lpa_module"].required = False
        self.fields["pre_assessment"].required = False
        self.fields["domains"].required = True
        self.fields["sales"].required = True
        self.fields["contract"].required = False
        self.fields["proforma_inv"].required = False

        self.fields["domains"].widget.attrs.update(
            {
                "hx-post": ".",
                "hx-target": "body",
                "hx-trigger": "change",
                "hx-vals": '{"dom_trigger" : "yes"}',
            }
        )

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            elif isinstance(self.fields[fld].widget, forms.widgets.RadioSelect):
                pass

            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


class UpdateInstForm(CreateInstForm):
    status2 = forms.ChoiceField(
        label="Status",
        choices=InstStatus.CHOICES,
        widget=forms.widgets.RadioSelect,
        required=False,
    )


class DeptMdlForm(forms.ModelForm):
    domain = forms.ModelChoiceField(queryset=Industry.objects.none())

    class Meta:
        model = Dept
        fields = ("title", "description", "domain")

    def __init__(self, *args, **kwargs):
        sel_doms = []
        if "sel_doms" in kwargs:
            sel_doms = kwargs.pop("sel_doms")

        super().__init__(*args, **kwargs)

        self.fields["domain"].queryset = Industry.objects.filter(id__in=sel_doms)

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


class DeptForm(forms.Form):
    # TODO: Define form fields here
    title = forms.CharField()
    description = forms.CharField(required=False)
    domain = forms.ModelChoiceField(queryset=Industry.objects.none())
    error_css_class = "text-sm text-red-500"
    # paid_ind = forms.ChoiceField(
    #     choices=[
    #         ("", "---------"),
    #         ("pp", "Paid"),
    #         ("np", "Not Paid"),
    #     ],
    # )

    def __init__(self, *args, **kwargs):
        sel_doms = []
        if "sel_doms" in kwargs:
            sel_doms = kwargs.pop("sel_doms")

        super().__init__(*args, **kwargs)

        if not sel_doms:
            sel_doms = []

        dom_qs = Industry.objects.filter(id__in=sel_doms)
        self.fields["domain"].queryset = dom_qs

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )


DeptFormset = formset_factory(DeptForm, extra=5)

# class CustomModelChoiceField(forms.ModelChoiceField):
#     def label_from_instance(self, student):
#         return f"{student.roll_no} - {student.full_name}"
    
# class GenerateScannerForm(forms.Form):
#     roll_no = CustomModelChoiceField(
#         queryset=Student.objects.filter(paid_ind="np"),  # Fetch student roll numbers
#         empty_label="Select a roll number",  # Default option
#         widget=forms.Select(attrs={'class': 'form-control'}),
#     )
