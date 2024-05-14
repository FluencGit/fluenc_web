from import_export import resources

from .models import ModuleMedia


class ModuleMediaResource(resources.ModelResource):
    class Meta:
        model = ModuleMedia
