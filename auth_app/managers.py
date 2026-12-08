"""Custom manager for the User model."""

from django.contrib.auth.base_user import BaseUserManager
from django.utils import timezone


class UserManager(BaseUserManager):
    """Manager that requires both a username and an email address."""

    use_in_migrations = True

    def _normalize(self, username: str, email: str) -> tuple[str, str]:
        username = (username or "").strip()
        email = (email or "").strip().lower()
        if not username:
            raise ValueError("The username must be set.")
        if not email:
            raise ValueError("The email must be set.")
        return username, self.normalize_email(email)

    def _create_user(self, username, email, password, **extra_fields):
        username, email = self._normalize(username, email)
        user = self.model(username=username, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(username, email, password, **extra_fields)

    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        extra_fields.setdefault("date_joined", timezone.now())

        return self._create_user(username, email, password, **extra_fields)
