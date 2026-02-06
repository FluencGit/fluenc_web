from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.core.validators import RegexValidator
from django.db import models
from django_extensions.db.models import TimeStampedModel


class NewUserAccountManager(BaseUserManager):
    def create_superuser(self, username, email, mobile, password, **other_fields):
        other_fields.setdefault("is_staff", True)
        other_fields.setdefault("is_superuser", True)
        other_fields.setdefault("is_active", True)

        if other_fields.get("is_staff") is not True:
            raise ValueError("Superuser must be assigned to is_staff=True")

        if other_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must be assigned to is_superuser=True")
        user = self.create_user(username, email, mobile, password, **other_fields)
        user.set_password(password)
        user.save()
        return user

    def create_user(self, username, email, phone_number, password, **other_fields):
        # print(email,phone_number,"emailphone")
        # if not email:
        #     raise ValueError("Email address is required!")
        if email:
            email = self.normalize_email(email)

        if password is not None:
            user = self.model(
                username=username,
                email=email,
                phone_number=phone_number,
                mobile=phone_number,
                password=password,
                **other_fields
            )
            user.save()
        else:
            user = self.model(
                username=username,
                email=email,
                phone_number=phone_number,
                mobile=phone_number,
                password=password,
                **other_fields
            )
            user.set_unusable_password()
            user.save()

        return user


class NewUser(AbstractBaseUser, PermissionsMixin):
    email = models.EmailField(unique=True, null=True, blank=True)
    username = models.CharField(max_length=150, unique=True)
    phone_regex = RegexValidator(
        regex=r"^\+\d{1,3}\d{4,14}$", 
        message="Please enter a valid phone number with the country code"
    )
    mobile = models.CharField(validators=[], max_length=17, blank=True, unique=True,null=True)
    # need to deprecate phone_number
    phone_number = models.CharField(validators=[], max_length=17, blank=True, null=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=False)

    objects = NewUserAccountManager()
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username", "mobile"]

    def __str__(self):
        if self.mobile:
            return self.mobile
        elif self.email:
            return self.email
        elif self.username:
            return self.username
        else:
            return ""


# class Phone(TimeStampedModel):
#     mobile = models.CharField(max_length=15)
#     is_verified = models.BooleanField(default=False)
#     counter = models.IntegerField(default=0)
#     def __str__(self):
#         return self.mobile
