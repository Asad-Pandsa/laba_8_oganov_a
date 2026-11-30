from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.shortcuts import redirect, render

from .forms import CaptchaAuthenticationForm, RegistrationForm, issue_captcha


class CaptchaLoginView(LoginView):
    form_class = CaptchaAuthenticationForm
    template_name = "users/login.html"

    def form_invalid(self, form):
        form.captcha_question = issue_captcha(
            self.request,
            previous_answer=form.previous_captcha_answer,
        )
        return super().form_invalid(form)


def register(request):
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Регистрация прошла успешно.")
        return redirect("blog:list")
    return render(request, "users/register.html", {"form": form})


@login_required
def profile(request):
    return render(request, "users/profile.html")
