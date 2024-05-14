from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from . import views

urlpatterns = [
    path("ticket/", views.list_ticket, name="list_ticket"),
    path("ticket/new/", views.create_ticket, name="create_ticket"),
    path("ticket/dtl/<int:pk>/", views.detail_ticket, name="detail_ticket"),
    path("ticket/upd/<int:pk>/", views.update_ticket, name="update_ticket"),
]
