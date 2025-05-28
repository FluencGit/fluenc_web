from django.db import models
from django_extensions.db.models import (
    TimeStampedModel,
    TitleDescriptionModel,
    TitleSlugDescriptionModel,
)
from model_utils import Choices
from model_utils.models import StatusModel, TimeFramedModel
from simple_history.models import HistoricalRecords
from django.conf import settings


# history ?
# timeframe ?
class IntroVideo(TitleSlugDescriptionModel, TimeStampedModel):
    intro_video = models.FileField(upload_to="intro/", blank=True, null=True)
    uniq_id = models.CharField(max_length=20, blank=True, null=True)

    history = HistoricalRecords()

    class Meta:
        verbose_name = "Introductory Video"
        verbose_name_plural = "Introductory Videos"

    def __str__(self):
        return self.title


class Industry(TitleSlugDescriptionModel, TimeStampedModel):
    code = models.CharField(max_length=3, blank=True, null=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Domain"
        verbose_name_plural = "Domains"

    def __str__(self):
        return self.title


class ModTmpl(StatusModel, TimeStampedModel, TimeFramedModel):
    """
    StatusModel
    Pulls together StatusField, MonitorField and QueryManager into an abstract base class for any model with a “status.”
    Just provide a STATUS class-attribute (a Choices object or a list of two-tuples), and your model will have a status field with those choices, a status_changed field containing the date-time the status was last changed, and a manager for each status that returns objects with that status only:
    from model_utils.models import StatusModel
    from model_utils import Choices
    class Article(StatusModel):
        STATUS = Choices('draft', 'published')
    # ...
    a = Article()
    a.status = Article.STATUS.published
    # this save will update a.status_changed
    a.save()
    # this query will only return published articles:
    Article.published.all()
    """

    STATUS = Choices("draft", "published")
    # mod = models.ForeignKey(
    #     Module, related_name="+", on_delete=models.CASCADE, blank=True, null=True
    # )
    mod_uniq_id = models.CharField(max_length=50, blank=True, null=True, unique=True)
    # granularity is module and not topic or topic section

    # do we require this ??
    # topic = models.ForeignKey(
    #     Topic, related_name="+", on_delete=models.CASCADE, blank=True, null=True
    # )
    topic_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    tmpl = models.JSONField()
    domain = models.ForeignKey(
        Industry, related_name="+", on_delete=models.PROTECT, blank=True, null=True
    )
    # history = HistoricalRecords()

    class Meta:
        verbose_name = "Module Metadata"
        verbose_name_plural = "Module Metadata"


# now this is a 2 step process, first upload file and then on approval update content in modtmpl model
class ModTmplUpload(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    description = models.CharField(max_length=255)

    status = models.CharField(
        choices=[("new", "new"), ("approved", "approved")], max_length=10, default="new"
    )

    class Meta:
        verbose_name = "Module Upload"
        verbose_name_plural = "Module Uploads"


class ModTmplUploadFile(TimeStampedModel):
    upload = models.ForeignKey(
        ModTmplUpload, on_delete=models.CASCADE, related_name="+"
    )
    file = models.FileField(upload_to="yaml_files/")

    class Meta:
        verbose_name = "Module Upload Yaml File"
        verbose_name_plural = "Module Upload Yaml Files"


class ModTmplDownloadHist(TimeStampedModel):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    mod_uniq_id = models.CharField(max_length=10)

    class Meta:
        verbose_name = "Module Download History"
        verbose_name_plural = "Module Download History"


class ModuleMedia(TimeStampedModel):
    def get_file_path(self, filename):
        # thru script
        if self.mod_uniq_id:
            filepath = f"{self.mod_uniq_id}"
            if self.topic_uniq_id:
                filepath = f"{filepath}/{self.topic_uniq_id}"

            filepath = f"{filepath}/{filename}"
        else:
            # manual upload
            filepath = filename

        # print(filepath)
        return filepath

    mod_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    topic_uniq_id = models.CharField(max_length=50, blank=True, null=True)
    section_uniq_id = models.CharField(max_length=50, blank=True, null=True)

    img = models.ImageField(upload_to=get_file_path, blank=True, null=True)
    audio = models.FileField(upload_to=get_file_path, blank=True, null=True)
    video = models.FileField(upload_to=get_file_path, blank=True, null=True)

    filepath = models.CharField(max_length=1024, blank=True, null=True)
    filename = models.CharField(max_length=1024, blank=True, null=True)

    upload_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True
    )

    class Meta:
        verbose_name = "Module Media"
        verbose_name_plural = "Module Medias"

    def __str__(self):
        return f"{self.mod_uniq_id}-{self.topic_uniq_id}"

class ModQues(models.Model):
    uniq_id = models.CharField(max_length=255, unique=True)
    file_name = models.CharField(max_length=255)
    data = models.JSONField()
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.uniq_id} ({self.file_name})"