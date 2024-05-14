from django.forms import ModelForm
from .models import UserNotification

# from crispy_forms.helper import FormHelper
# from crispy_forms.layout import Submit

from django import forms


class UserNotificationForm(ModelForm):
    class Meta:
        model = UserNotification
        fields = ["title", "message", "institution", "domain", "roll"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["title"].required = True
        self.fields["message"].required = True
        self.fields["institution"].required = True

        for fld in self.fields:
            if isinstance(self.fields[fld].widget, forms.widgets.Textarea):
                self.fields[fld].widget.attrs.update(
                    {"class": "border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            elif isinstance(self.fields[fld].widget, forms.widgets.SelectMultiple):
                self.fields[fld].widget.attrs.update(
                    {"class": "h-40 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
            else:
                self.fields[fld].widget.attrs.update(
                    {"class": "h-10 border mt-1 rounded px-4 w-full bg-gray-50"}
                )
