from rest_framework import serializers
from org.models import (
    Student,
)


class NewStuPreAssessSerializer(serializers.Serializer):
    student = serializers.SlugRelatedField(
        slug_field="roll_no",
        queryset=Student.objects.all()
    )

    uniq_id = serializers.CharField(required=True, allow_blank=False)
    lpa = serializers.JSONField(required=True)

    def validate(self, attrs):

        import json

        try:
            attrs["lpa"] = json.loads(attrs["lpa"])
        except Exception as e:
            # raise e
            raise serializers.ValidationError("Invalid Json- lpa")

        return attrs
