import secrets
from hmac import compare_digest

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.http import HttpRequest


User = get_user_model()
CAPTCHA_ANSWER_SESSION_KEY = "login_captcha_answer"
CAPTCHA_QUESTION_SESSION_KEY = "login_captcha_question"


def issue_captcha(request, previous_answer=None):
    if previous_answer is None:
        previous_answer = request.session.get(CAPTCHA_ANSWER_SESSION_KEY)
    while True:
        first = secrets.randbelow(8) + 2
        second = secrets.randbelow(8) + 2
        answer = str(first + second)
        if answer != previous_answer:
            break
    question = f"{first} + {second}"
    request.session[CAPTCHA_QUESTION_SESSION_KEY] = question
    request.session[CAPTCHA_ANSWER_SESSION_KEY] = answer
    return question


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(label="Электронная почта")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email")


class CaptchaAuthenticationForm(AuthenticationForm):
    captcha = forms.CharField(
        label="Ответ на CAPTCHA",
        max_length=2,
        widget=forms.TextInput(attrs={"autocomplete": "off"}),
    )

    def __init__(self, request: HttpRequest | None = None, *args, **kwargs):
        super().__init__(request, *args, **kwargs)
        if request is not None:
            if request.method == "GET" or CAPTCHA_ANSWER_SESSION_KEY not in request.session:
                issue_captcha(request)
            self.captcha_question = request.session.get(CAPTCHA_QUESTION_SESSION_KEY, "")
        else:
            self.captcha_question = ""

    def clean(self):
        captcha = self.cleaned_data.get("captcha")
        expected = None
        if self.request is not None:
            expected = self.request.session.pop(CAPTCHA_ANSWER_SESSION_KEY, None)
            self.request.session.pop(CAPTCHA_QUESTION_SESSION_KEY, None)
        self.previous_captcha_answer = expected

        if not captcha:
            return self.cleaned_data
        if expected is None or not compare_digest(captcha.strip(), expected):
            self.add_error("captcha", ValidationError("Неверный ответ на CAPTCHA."))
            return self.cleaned_data
        return super().clean()
