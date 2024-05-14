from rest_framework import serializers

from .models import ModTmpl  # , ModTmpl2


class ModTmplSerializer(serializers.ModelSerializer):
    domain = serializers.SlugRelatedField(read_only=True, slug_field="slug")

    class Meta:
        model = ModTmpl
        fields = [
            "id",
            "mod_uniq_id",
            "tmpl",
            "domain",
            "start",
            "end",
            "status",
            "created",
            "modified",
        ]
