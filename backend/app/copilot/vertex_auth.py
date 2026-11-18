"""Vertex credentials: VM workload identity in production, explicit gcloud account locally."""

import shutil
import subprocess
from datetime import UTC, datetime, timedelta
from functools import lru_cache

import google.auth
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

from app.copilot.openai_provider import ProviderError
from app.core.config import settings


@lru_cache(maxsize=4)
def _credentials(mode, account):
    if mode == "gcloud":
        executable = shutil.which("gcloud")
        if not executable or not account:
            raise ProviderError("Local Vertex auth requires gcloud and an explicit account")
        result = subprocess.run(
            [executable, "auth", "print-access-token", f"--account={account}"],
            capture_output=True, text=True, timeout=45,
        )
        if result.returncode or not result.stdout.strip():
            raise ProviderError("gcloud authentication failed; run gcloud auth login")
        return Credentials(token=result.stdout.strip(),
                           expiry=(datetime.now(UTC) + timedelta(minutes=45)).replace(tzinfo=None))
    try:
        credentials, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/cloud-platform"])
        return credentials
    except Exception:
        raise ProviderError("Vertex ADC unavailable; configure workload identity or local auth") from None


def credentials():
    config = settings()
    value = _credentials(config.vertex_auth_mode, config.vertex_gcloud_account)
    if not value.valid:
        if config.vertex_auth_mode == "gcloud":
            _credentials.cache_clear()
            value = _credentials(config.vertex_auth_mode, config.vertex_gcloud_account)
        else:
            try:
                value.refresh(Request())
            except Exception:
                raise ProviderError("Vertex credential refresh failed") from None
    return value
