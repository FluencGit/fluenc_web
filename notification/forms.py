from django.forms import ModelForm
from .models import UserNotification

# from crispy_forms.helper import FormHelper
# from crispy_forms.layout import Submit

from django import forms
from org.models import Institution, Student
from django.utils import timezone
from django.core.validators import MaxLengthValidator 
# class UserNotificationForm(ModelForm):
#     class Meta:
#         model = UserNotification
#         fields = ["title", "message", "institution", "domain", "roll"]

#     def __init__(self, *args, **kwargs):
#         super().__init__(*args, **kwargs)

#         self.fields["title"].required = True
#         self.fields["message"].required = True
#         self.fields["institution"].required = True

#         for fld in self.fields:
#             if isinstance(self.fields[fld].widget, forms.widgets.Textarea):
#                 self.fields[fld].widget.attrs.update(
#                     {"class": "border mt-1 rounded px-4 w-full bg-gray-50"}
#                 )
#             elif isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
#                 self.fields[fld].widget.attrs.update(
#                     {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
#                 )
#             else:
#                 self.fields[fld].widget.attrs.update(
#                     {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
#                 )
from org.models import Dept,Industry
class UserNotificationForm(forms.ModelForm):
    expiry_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date", "class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50" ,"min": timezone.now().date()}),
        label="Expiry Date"
    )
    class Meta:
        model = UserNotification
        fields = ["title", "message", "institution", "domain", "expiry_date", "roll"]

    def __init__(self, *args, **kwargs):
        institution_ids = kwargs.pop('institution_ids', None)
        domain_ids = kwargs.pop('domain_ids', None)
        super().__init__(*args, **kwargs)

        # Set required fields and classes for styling
        self.fields["title"].required = True
        self.fields["message"].required = True
        self.fields["institution"].required = True
        self.fields["message"].validators.append(MaxLengthValidator(500))
        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.Textarea):
                self.fields[fld].widget.attrs.update({"class": "border mt-1 rounded px-4 w-full bg-gray-50"})
            elif isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update({"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"})
            else:
                self.fields[fld].widget.attrs.update({"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"})

        # Set initial queryset based on institution and domain selection
        self.fields['institution'] = forms.ModelMultipleChoiceField(
            queryset=Institution.objects.filter(status="onboarded"),
            widget=forms.SelectMultiple(attrs={"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"})
        )

        # Load domain queryset based on selected institutions
        if institution_ids:
            domain_list = Dept.objects.filter(institution_id__in=institution_ids).select_related('domain').distinct('domain_id')
            self.fields['domain'] = forms.ModelMultipleChoiceField(
                queryset=Industry.objects.filter(id__in=domain_list.values_list('domain_id', flat=True)),
                widget=forms.SelectMultiple(attrs={"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"})
            )
        else:
            self.fields['domain'] = forms.ModelMultipleChoiceField(
                queryset=Industry.objects.none(),
                widget=forms.SelectMultiple(attrs={"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"})
            )
        self.fields['domain'].required = False

        # Load student queryset based on selected institutions and domains
        if institution_ids:
            students_queryset = Student.objects.filter(institution_id__in=institution_ids)
            if domain_ids:
                students_queryset = students_queryset.filter(dept__domain_id__in=domain_ids)
            self.fields['roll'] = forms.ModelMultipleChoiceField(
                queryset=students_queryset,
                widget=forms.SelectMultiple(attrs={"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"})
                
            )
        else:
            self.fields['roll'] = forms.ModelMultipleChoiceField(
                queryset=Student.objects.none(),
                widget=forms.SelectMultiple(attrs={"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"})
                
            )
        self.fields['roll'].required = False  # Set 'roll' as not required