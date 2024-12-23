from django.db import models

# Create your models here.


class UserNotification(models.Model):
    title = models.CharField(max_length=225, blank=True, null=True)
    message = models.TextField(blank=True, null=True)
    institution = models.CharField(max_length=225, blank=True, null=True)
    domain = models.CharField(max_length=225, blank=True, null=True)
    roll = models.TextField(blank=True, null=True)
    # roll = models.CharField(max_length=225, blank=True, null=True)
    image_url = models.ImageField(upload_to="notifications/", blank=True, null=True)
    read_status = models.BooleanField(default=False)
