"""Authentication backend allowing login with a username OR an email."""

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend


class UsernameOrEmailBackend(ModelBackend):
    """Authenticate against ``username`` first, then fall back to ``email``.

    Django's ``AuthenticationForm`` posts the identifier in a field named
    ``username``; this backend treats that value as either a username or an
    email address. A username match always takes precedence, which keeps
    behaviour deterministic if a username happens to look like another
    user's email.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        UserModel = get_user_model()

        if username is None:
            username = kwargs.get(UserModel.USERNAME_FIELD)

        if username is None or password is None:
            return None

        identifier = username.strip()
        if not identifier:
            return None

        user = UserModel._default_manager.filter(username__iexact=identifier).first()
        if user is None:
            user = UserModel._default_manager.filter(email__iexact=identifier).first()

        if user is None:
            # Run the password hasher once to reduce the timing difference
            # between a missing user and a wrong password.
            UserModel().set_password(password)
            return None

        if user.check_password(password) and self.user_can_authenticate(user):
            return user

        return None
