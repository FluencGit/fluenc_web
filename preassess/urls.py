"""
URL configuration for fluenc_web project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""


from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("stupreas/", views.stupreassess, name="stupreassess"),
    path("start_pre_assessment/", views.start_pre_assessment, name="start_pre_assessment"),
    path("pre_assess_speak_resp/", views.pre_assess_speak_resp, name="pre_assess_speak_resp"),
    path("pre_assess_write_resp/", views.pre_assess_write_resp, name="pre_assess_write_resp"),
    path("get_pre_assess_scores/",views.get_pre_assess_scores, name= "get_pre_assess_scores"),
]
