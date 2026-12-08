"""Custom User model with a required, unique username and email."""

from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone

from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin):
    """User that can authenticate with either username or email.

    Both ``username`` and ``email`` are required and unique. Values are
    normalised before saving (username trimmed, email lower-cased), and
    case-insensitive unique constraints protect against duplicates such as
    ``John`` / ``john`` or ``A@x.com`` / ``a@x.com``.
    """

    username = models.CharField(
        "username",
        max_length=150,
        unique=True,
        help_text="Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.",
        validators=[UnicodeUsernameValidator()],
        error_messages={
            "unique": "A user with that username already exists.",
        },
    )
    email = models.EmailField(
        "email address",
        unique=True,
        error_messages={
            "unique": "A user with that email address already exists.",
        },
    )
    first_name = models.CharField("first name", max_length=150, blank=True)
    last_name = models.CharField("last name", max_length=150, blank=True)
    is_staff = models.BooleanField(
        "staff status",
        default=False,
        help_text="Designates whether the user can log into this admin site.",
    )
    is_active = models.BooleanField(
        "active",
        default=True,
        help_text=(
            "Designates whether this user should be treated as active. "
            "Unselect this instead of deleting accounts."
        ),
    )
    date_joined = models.DateTimeField("date joined", default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = ["email"]

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"
        ordering = ["username"]
        constraints = [
            models.UniqueConstraint(
                Lower("username"),
                name="unique_username_case_insensitive",
            ),
            models.UniqueConstraint(
                Lower("email"),
                name="unique_email_case_insensitive",
            ),
        ]

    def __str__(self) -> str:
        return self.username

    def clean(self):
        super().clean()
        self.username = (self.username or "").strip()
        self.email = (self.email or "").strip().lower()

    def save(self, *args, **kwargs):
        # Normalise before every save so the database stays consistent even
        # when objects are created outside of the manager.
        self.username = (self.username or "").strip()
        self.email = (self.email or "").strip().lower()
        super().save(*args, **kwargs)

    def get_full_name(self) -> str:
        full_name = f"{self.first_name} {self.last_name}".strip()
        return full_name or self.username

    def get_short_name(self) -> str:
        return self.first_name or self.username
