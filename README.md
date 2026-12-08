# Django Custom Auth

A small Django project demonstrating a **custom user model** where users can
sign in with **either their username or their email address**, using the same
login field.

The project uses a **flat layout** — there is no extra nested project folder:

```
django_custom_auth/
├── manage.py
├── config/                 # project package (settings, urls, wsgi/asgi)
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── auth_app/               # the authentication app
│   ├── admin.py
│   ├── apps.py
│   ├── backends.py         # username OR email backend
│   ├── forms.py            # login / signup / profile forms
│   ├── managers.py         # custom UserManager
│   ├── migrations/
│   ├── models.py           # custom User model
│   ├── tests.py
│   ├── urls.py
│   └── views.py
├── templates/
│   ├── base.html
│   └── auth_app/
│       ├── home.html
│       ├── login.html
│       ├── profile.html
│       └── signup.html
├── static/
│   └── auth_app/
│       └── styles.css
├── .env                    # local environment (git-ignored)
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Features

- Custom `User` model built on `AbstractBaseUser` + `PermissionsMixin`.
- Required, unique **username** and **email**.
- Login with **username or email** through one "Username or email" field.
- Case-insensitive login and case-insensitive uniqueness for both fields.
- Signup form that creates the account and signs the user in immediately.
- Profile page for editing name and email.
- Django admin integration for the custom user.
- `.env`-driven settings with a tiny zero-dependency loader.
- 12 tests covering the model, manager, backend, and views.

## Requirements

- Python 3.12+ (tested on Python 3.13)
- Django 6.0+

## Quick start

```bash
# 1. Create and activate a virtual environment (recommended)
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. Create an admin user (username + email are both required)
python manage.py createsuperuser

# 5. Run the development server
python manage.py runserver
```

Open <http://127.0.0.1:8000/>.

> `.env` already exists with development defaults. Copy `.env.example` to
> `.env` if you ever need to recreate it. Never commit `.env` to git.

## Routes

| URL        | Name                | Description                                   |
| ---------- | ------------------- | --------------------------------------------- |
| `/`        | `auth_app:home`     | Public landing page (shows session info)      |
| `/signup/` | `auth_app:signup`   | Create an account and sign in                 |
| `/login/`  | `auth_app:login`    | Sign in with username **or** email            |
| `/logout/` | `auth_app:logout`   | Sign out (POST only)                          |
| `/profile/`| `auth_app:profile`  | View/update name and email (login required)   |
| `/admin/`  | —                   | Django admin                                  |

## How username-or-email login works

`auth_app/backends.py` defines `UsernameOrEmailBackend`, a subclass of
Django's `ModelBackend` (so permissions still work). It receives the value of
the login form's `username` field and tries:

1. `username__iexact=<identifier>`
2. if nothing matches, `email__iexact=<identifier>`

then verifies the password. A username match always wins if a value could
match both, which keeps behaviour predictable.

The custom `UserManager` in `auth_app/managers.py` trims usernames and
lower-cases emails before saving. Case-insensitive `UniqueConstraint`s in
`auth_app/models.py` back that up at the database level.

## Environment variables

| Variable                     | Default                                             |
| ---------------------------- | --------------------------------------------------- |
| `DJANGO_SECRET_KEY`          | insecure development key                            |
| `DJANGO_DEBUG`               | `True`                                              |
| `DJANGO_ALLOWED_HOSTS`       | `localhost,127.0.0.1,[::1]`                         |
| `DJANGO_CSRF_TRUSTED_ORIGINS`| empty                                               |
| `DJANGO_EMAIL_BACKEND`       | `django.core.mail.backends.console.EmailBackend`    |

## Running the tests

```bash
python manage.py test
```

## Notes for production

- Set a strong `DJANGO_SECRET_KEY` and `DJANGO_DEBUG=False`.
- Configure `DJANGO_ALLOWED_HOSTS` and `DJANGO_CSRF_TRUSTED_ORIGINS`.
- Run `python manage.py collectstatic` and serve static files.
- Move from SQLite to PostgreSQL/MySQL (case-insensitive `Lower()` constraints
  are supported by both).
- Add rate limiting / account lockout to the login endpoint.
