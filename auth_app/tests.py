"""Tests for the custom user model and username/email authentication."""

from django.contrib.auth import authenticate, get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class UserManagerTests(TestCase):
    def test_create_user_normalises_email_and_username(self):
        user = User.objects.create_user(
            username="  Alice  ",
            email="  Alice@Example.COM ",
            password="s3cret-pass",
        )
        self.assertEqual(user.username, "Alice")
        self.assertEqual(user.email, "alice@example.com")
        self.assertTrue(user.check_password("s3cret-pass"))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_create_superuser_flags(self):
        admin = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="s3cret-pass",
        )
        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)

    def test_email_required(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(
                username="bob", email="", password="s3cret-pass"
            )


class AuthenticationBackendTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="carol",
            email="carol@example.com",
            password="s3cret-pass",
        )

    def test_login_with_username(self):
        user = authenticate(username="carol", password="s3cret-pass")
        self.assertEqual(user, self.user)

    def test_login_with_email(self):
        user = authenticate(username="carol@example.com", password="s3cret-pass")
        self.assertEqual(user, self.user)

    def test_login_is_case_insensitive(self):
        self.assertEqual(
            authenticate(username="CAROL", password="s3cret-pass"), self.user
        )
        self.assertEqual(
            authenticate(username="Carol@Example.com", password="s3cret-pass"),
            self.user,
        )

    def test_wrong_password_is_rejected(self):
        self.assertIsNone(authenticate(username="carol", password="wrong"))

    def test_unknown_identifier_is_rejected(self):
        self.assertIsNone(authenticate(username="nobody", password="s3cret-pass"))


class AuthViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="dave",
            email="dave@example.com",
            password="s3cret-pass",
        )

    def test_login_with_email_via_view(self):
        response = self.client.post(
            reverse("auth_app:login"),
            {"username": "dave@example.com", "password": "s3cret-pass"},
        )
        self.assertRedirects(response, reverse("auth_app:home"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_signup_creates_and_logs_in_user(self):
        response = self.client.post(
            reverse("auth_app:signup"),
            {
                "username": "erin",
                "email": "erin@example.com",
                "first_name": "Erin",
                "last_name": "Stone",
                "password1": "a-very-strong-pass-1",
                "password2": "a-very-strong-pass-1",
            },
        )
        self.assertRedirects(response, reverse("auth_app:home"))
        self.assertTrue(User.objects.filter(username="erin").exists())
        self.assertEqual(int(self.client.session["_auth_user_id"]), User.objects.get(username="erin").pk)

    def test_signup_rejects_duplicate_email_case_insensitively(self):
        response = self.client.post(
            reverse("auth_app:signup"),
            {
                "username": "frank",
                "email": "DAVE@example.com",
                "password1": "a-very-strong-pass-1",
                "password2": "a-very-strong-pass-1",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["form"],
            "email",
            "A user with that email address already exists.",
        )

    def test_profile_requires_login(self):
        response = self.client.get(reverse("auth_app:profile"))
        self.assertRedirects(
            response,
            f"{reverse('auth_app:login')}?next={reverse('auth_app:profile')}",
        )
