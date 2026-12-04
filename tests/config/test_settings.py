"""config/settings.py: values read from the environment."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from django.conf import settings

BASE_DIR: Path = settings.BASE_DIR


def settings_value(expression: str, **env: str) -> subprocess.CompletedProcess[str]:
    """Import the settings in a fresh Python with `env` set, so neither pytest-django
    nor `.env` can supply the values the test cares about."""
    return subprocess.run(
        [sys.executable, "-c", f"import config.settings as s; print({expression})"],
        cwd=BASE_DIR,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.parametrize("secret_key", ["", "   "])
def test_settings_refuse_to_load_without_secret_key_when_not_debug(
    secret_key: str,
) -> None:
    result = settings_value(
        "s.SECRET_KEY", DJANGO_DEBUG="false", DJANGO_SECRET_KEY=secret_key
    )

    assert result.returncode != 0
    assert "ImproperlyConfigured" in result.stderr


def test_debug_works_without_a_secret_key() -> None:
    result = settings_value("s.DEBUG", DJANGO_DEBUG="true", DJANGO_SECRET_KEY="")

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "True"


def test_allowed_hosts_come_from_the_environment() -> None:
    result = settings_value(
        "s.ALLOWED_HOSTS",
        DJANGO_DEBUG="true",
        DJANGO_ALLOWED_HOSTS="127.0.0.1, localhost, 192.168.1.20",
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "['127.0.0.1', 'localhost', '192.168.1.20']"


def test_site_url_defaults_to_the_dev_server() -> None:
    result = settings_value("s.SITE_URL", DJANGO_DEBUG="true", DJANGO_SITE_URL="")

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "http://127.0.0.1:8000"


def test_site_url_loses_its_trailing_slash() -> None:
    result = settings_value(
        "s.SITE_URL", DJANGO_DEBUG="true", DJANGO_SITE_URL="http://192.168.1.20:8000/"
    )

    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "http://192.168.1.20:8000"
