from .models import Sales, HostAdm, StateProv
from import_export import resources
from import_export import fields, resources
from import_export.widgets import ForeignKeyWidget, ManyToManyWidget


class SalesResource(resources.ModelResource):
    state_prov = fields.Field(
        column_name="state_prov",
        attribute="state_prov",
        widget=ForeignKeyWidget(StateProv, field="title"),
    )

    class Meta:
        model = Sales


class HostAdmResource(resources.ModelResource):
    state_prov = fields.Field(
        column_name="state_prov",
        attribute="state_prov",
        widget=ForeignKeyWidget(StateProv, field="title"),
    )

    class Meta:
        model = HostAdm
