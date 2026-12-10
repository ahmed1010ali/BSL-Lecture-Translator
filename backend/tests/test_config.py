import os
import subprocess
import sys
from pathlib import Path

from django.conf import settings

BACKEND = Path(__file__).resolve().parents[1]


def test_runtime_requires_a_secret_key():
    env = os.environ.copy()
    env.pop("DJANGO_SECRET_KEY", None)
    result = subprocess.run(
        [sys.executable, "-c", "import config.settings"],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "Set DJANGO_SECRET_KEY" in result.stderr


def test_default_api_permissions_and_serialization_are_restricted():
    assert settings.REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"] == [
        "rest_framework.permissions.IsAuthenticated",
    ]
    assert settings.CELERY_ACCEPT_CONTENT == ["json"]
    assert settings.SESSION_COOKIE_HTTPONLY


def test_runtime_debug_defaults_off_and_cookies_are_secure():
    env = os.environ.copy()
    env.pop("DJANGO_DEBUG", None)
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from config import settings as s; "
                "assert not s.DEBUG; assert s.SESSION_COOKIE_SECURE; assert s.CSRF_COOKIE_SECURE"
            ),
        ],
        cwd=BACKEND,
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
