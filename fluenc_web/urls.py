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
from django.contrib.auth import views as auth_views
from django.urls import include, path

# from rest_framework.authtoken.views import obtain_auth_token  # <-- Here
from org.views import home_page, send_otp, verify_otp, device_token

from notification.views import (
    send_notification,
    user_notification_detail_firestore,
    user_notification_detail_delete,
    user_notification_detail_update,
    user_all_notification_delete,
    load_domains,
    load_students,
)

# from verification.views import (
#     register_page,
#     home_page,
#     login_page,
#     generate_otp,
#     check_otp,
#     HelloView,
# )


from django.contrib.auth import views as auth_views

urlpatterns = [
    path(
        "qQGxSzEbgwzJeR1Y/password_reset/",
        auth_views.PasswordResetView.as_view(),
        name="admin_password_reset",
    ),
    path(
        "qQGxSzEbgwzJeR1Y/password_reset/done/",
        auth_views.PasswordResetDoneView.as_view(),
        name="password_reset_done",
    ),
    path(
        "qQGxSzEbgwzJeR1Y/reset/<uidb64>/<token>/",
        auth_views.PasswordResetConfirmView.as_view(),
        name="password_reset_confirm",
    ),
    path(
        "qQGxSzEbgwzJeR1Y/reset/done/",
        auth_views.PasswordResetCompleteView.as_view(),
        name="password_reset_complete",
    ),
    path("qQGxSzEbgwzJeR1Y/", admin.site.urls),
    path("", include("drfpasswordless.urls")),
    path("mod/", include("module.urls")),
    path("org/", include("org.urls")),
    path("ops/", include("ops.urls")),
    path("hostorg/", include("hostorg.urls")),
    path("", include("accounts.urls")),
    path("notifications/", send_notification, name="send_notification"),
    path(
        "notifications/<str:roll>/",
        user_notification_detail_firestore,
        name="user_notification_detail_firestore",
    ),
    path(
        "notifications_delete/<str:roll>/<str:notification>/",
        user_notification_detail_delete,
        name="user_notification_detail_delete",
    ),
    path(
        "notifications_update/<str:roll>/<str:notification>/",
        user_notification_detail_update,
        name="user_notification_detail_update",
    ),
    path(
        "notifications_delete/<str:roll>/",
        user_all_notification_delete,
        name="user_all_notification_delete",
    ),
    # path("api/auth/", include("knox.urls")),
    # path("register/", register_page, name="register"),
    # path("check/", check_otp, name="check_otp"),
    # path("login/", login_page, name="login"),
    # path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    # path("otp/<int:pk>/<uuid>/", generate_otp),
    path("", home_page, name="home"),
    # path("hello/", HelloView.as_view(), name="hello"),
    # path("api-token-auth/", obtain_auth_token, name="api_token_auth"),  # <-- And here
    path("auth/send_otp/",send_otp,  name="sendotp"),
    path("auth/verify_otp/",verify_otp,  name="verifyotp"),
    path("device_token/",device_token,  name="devicetoken"),
    path('load-domains/', load_domains, name='load_domains'),
    path('load-students/', load_students, name='load_students'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
