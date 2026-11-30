from django.urls import path

from django.contrib.auth.views import LogoutView

from .views import CaptchaLoginView, profile, register


app_name = "users"

urlpatterns = [
    path("register/", register, name="register"),
    path("login/", CaptchaLoginView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("profile/", profile, name="profile"),
]
