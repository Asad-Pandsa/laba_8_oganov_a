from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .forms import CAPTCHA_ANSWER_SESSION_KEY, CAPTCHA_QUESTION_SESSION_KEY


User = get_user_model()


class RegistrationTests(TestCase):
    def test_valid_registration_creates_and_authenticates_user(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "username": "newuser",
                "email": "newuser@example.com",
                "password1": "StrongPassword!42",
                "password2": "StrongPassword!42",
            },
        )

        user = User.objects.get(username="newuser")
        self.assertRedirects(response, reverse("blog:list"))
        self.assertEqual(user.email, "newuser@example.com")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_invalid_registration_does_not_create_user(self):
        response = self.client.post(
            reverse("users:register"),
            {
                "username": "",
                "email": "not-an-email",
                "password1": "short",
                "password2": "different",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["form"].errors)
        self.assertEqual(User.objects.count(), 0)


class LoginCaptchaTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="existing",
            email="existing@example.com",
            password="CorrectPassword!42",
        )
        self.login_url = reverse("users:login")

    def test_login_page_issues_captcha_in_session(self):
        response = self.client.get(self.login_url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Решите пример")
        self.assertTrue(response.context["form"].captcha_question)
        self.assertIn(CAPTCHA_ANSWER_SESSION_KEY, self.client.session)

    def test_correct_credentials_without_correct_captcha_are_rejected(self):
        self.client.get(self.login_url)

        response = self.client.post(
            self.login_url,
            {
                "username": "existing",
                "password": "CorrectPassword!42",
                "captcha": "0",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertTrue(response.context["form"].has_error("captcha"))
        self.assertIn(CAPTCHA_ANSWER_SESSION_KEY, self.client.session)

    def test_correct_captcha_and_credentials_authenticate_user(self):
        self.client.get(self.login_url)
        session = self.client.session
        answer = session[CAPTCHA_ANSWER_SESSION_KEY]
        self.assertTrue(session[CAPTCHA_QUESTION_SESSION_KEY])

        response = self.client.post(
            self.login_url,
            {
                "username": "existing",
                "password": "CorrectPassword!42",
                "captcha": answer,
            },
        )

        self.assertRedirects(response, reverse("blog:list"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)
        self.assertNotIn(CAPTCHA_ANSWER_SESSION_KEY, self.client.session)

    def test_captcha_is_one_time_and_rotated_after_failed_attempt(self):
        self.client.get(self.login_url)
        first_answer = self.client.session[CAPTCHA_ANSWER_SESSION_KEY]

        response = self.client.post(
            self.login_url,
            {
                "username": "existing",
                "password": "WrongPassword!42",
                "captcha": first_answer,
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(
            self.client.session[CAPTCHA_ANSWER_SESSION_KEY],
            first_answer,
        )
        self.assertNotIn("_auth_user_id", self.client.session)


class ProfileTests(TestCase):
    def test_anonymous_user_is_redirected_from_profile(self):
        response = self.client.get(reverse("users:profile"))

        self.assertRedirects(
            response,
            f"{reverse('users:login')}?next={reverse('users:profile')}",
        )

    def test_authenticated_user_can_view_personal_cabinet(self):
        user = User.objects.create_user(
            username="cabinetuser",
            email="cabinet@example.com",
            password="StrongPassword!42",
        )
        self.client.force_login(user)

        response = self.client.get(reverse("users:profile"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, user.username)
        self.assertContains(response, user.email)

    def test_logout_ends_authenticated_session(self):
        user = User.objects.create_user(
            username="logoutuser",
            password="StrongPassword!42",
        )
        self.client.force_login(user)

        response = self.client.post(reverse("users:logout"))

        self.assertRedirects(response, reverse("blog:list"))
        self.assertNotIn("_auth_user_id", self.client.session)
