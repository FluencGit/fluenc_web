# -*- coding: utf-8 -*-
from django.contrib import admin

from .models import NewUser


@admin.register(NewUser)
class NewUserAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'password',
        'last_login',
        'is_superuser',
        'email',
        'username',
        'mobile',
        'phone_number',
        'is_staff',
        'is_active',
    )
    list_filter = ('last_login', 'is_superuser', 'is_staff', 'is_active')
    search_fields = ('email','username','mobile','phone_number')
