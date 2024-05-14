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
    path("modtmpl/<str:pk>/", views.modtmpl_detail),
    path("import/", views.import_mod, name="import_mod"),
    path(
        "import/mod/approve/<int:pk>",
        views.approve_mod_upload,
        name="approve_mod_upload",
    ),
    path("media/upload/", views.upload_media, name="upload_media"),
    path("media/", views.list_media, name="list_media"),
    # obsolete
    path("download/", views.download_mod, name="download_mod"),
    path("modtmpl/", views.list_mod, name="list_mod"),
    path("modtmplupload/", views.list_modtmplupload, name="list_modtmplupload"),
    path("download/<int:pk>/", views.download_mod2, name="download_mod2"),
]
