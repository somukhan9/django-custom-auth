"""Views for the custom authentication app."""

from __future__ import annotations

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from django.views.generic import FormView, TemplateView

from .forms import LoginForm, ProfileForm, SignupForm
from .ratelimit import get_client_ip, hit, peek, reset


class HomeView(TemplateView):
    """Public landing page."""

    template_name = "auth_app/home.html"


def _login_rate_limit_key(request) -> str:
    """Build a rate-limit key for login attempts.

    The key combines the client IP and the submitted identifier (username or
    email, normalized) so that repeated failures for the same account from the
    same client are locked together, without blocking unrelated users.
    """
    identifier = (request.POST.get("username") or "").strip().lower()
    ip = get_client_ip(request)
    return f"login:{ip}:{identifier}"


@method_decorator(never_cache, name="dispatch")
class AppLoginView(LoginView):
    """Login with either a username or an email address.

    Failed credential attempts are rate-limited: after
    ``LOGIN_MAX_ATTEMPTS`` wrong attempts the user must wait
    ``LOGIN_LOCKOUT_SECONDS`` before trying again.
    """

    template_name = "auth_app/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True

    lockout_message = (
        "Too many failed sign-in attempts. Please wait {seconds} seconds "
        "before trying again."
    )

    def _limit_config(self) -> tuple[int, int]:
        max_attempts = int(getattr(settings, "LOGIN_MAX_ATTEMPTS", 5))
        window = int(getattr(settings, "LOGIN_LOCKOUT_SECONDS", 60))
        return max_attempts, window

    def _is_locked(self, request) -> tuple[bool, int]:
        max_attempts, window = self._limit_config()
        if max_attempts <= 0:
            return False, 0
        status = peek(_login_rate_limit_key(request), limit=max_attempts, window=window)
        return status.limited, status.retry_after

    def dispatch(self, request, *args, **kwargs):
        if request.method == "POST":
            locked, retry_after = self._is_locked(request)
            if locked:
                form = self.get_form()
                form.add_error(None, self.lockout_message.format(seconds=retry_after))
                context = self.get_context_data(form=form, lockout_retry_after=retry_after)
                response = self.render_to_response(context, status=429)
                response["Retry-After"] = str(retry_after)
                return response
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        # Successful login: clear any recorded failed attempts for this key.
        max_attempts, _window = self._limit_config()
        if max_attempts > 0:
            reset(_login_rate_limit_key(self.request))
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Welcome back, {form.get_user().get_short_name()}!",
        )
        return response

    def form_invalid(self, form):
        max_attempts, window = self._limit_config()
        # Only count an attempt when credentials were actually submitted.
        # This avoids penalizing empty/invalid form submissions.
        identifier = (self.request.POST.get("username") or "").strip()
        password = self.request.POST.get("password") or ""
        if max_attempts > 0 and identifier and password:
            status = hit(_login_rate_limit_key(self.request), limit=max_attempts, window=window)
            if status.limited:
                retry_after = status.retry_after
                # Replace the default auth error with an explicit lockout message
                # so the user knows they must wait.
                form.errors.pop("__all__", None)
                form._errors.setdefault("__all__", [])
                form.add_error(None, self.lockout_message.format(seconds=retry_after))
                context = self.get_context_data(form=form, lockout_retry_after=retry_after)
                response = self.render_to_response(context, status=429)
                response["Retry-After"] = str(retry_after)
                return response

            remaining = status.remaining
            if remaining > 0:
                # Keep the original auth error (if any) and add the remaining count.
                form.add_error(
                    None,
                    f"{remaining} attempt(s) remaining before a temporary lockout.",
                )
        return super().form_invalid(form)


class AppLogoutView(LogoutView):
    """Log the user out (POST only) and return to the landing page."""

    next_page = "auth_app:home"

    def post(self, request, *args, **kwargs):
        messages.info(request, "You have been signed out.")
        return super().post(request, *args, **kwargs)


class SignupView(FormView):
    """Register a new account and sign the user in immediately."""

    template_name = "auth_app/signup.html"
    form_class = SignupForm
    success_url = reverse_lazy("auth_app:home")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("auth_app:home")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = form.save()
        login(
            self.request,
            user,
            backend="auth_app.backends.UsernameOrEmailBackend",
        )
        messages.success(self.request, "Your account has been created. Welcome!")
        return super().form_valid(form)

    def form_invalid(self, form):
        messages.error(self.request, "Please correct the errors below.")
        return super().form_invalid(form)


class ProfileView(LoginRequiredMixin, FormView):
    """Show and update the signed-in user's profile."""

    template_name = "auth_app/profile.html"
    form_class = ProfileForm
    success_url = reverse_lazy("auth_app:profile")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["instance"] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.save()
        messages.success(self.request, "Your profile has been updated.")
        return super().form_valid(form)
