from types import SimpleNamespace

import pytest
from app.copilot import vertex_auth
from app.copilot.openai_provider import ProviderError
from app.core.config import Settings


@pytest.fixture(autouse=True)
def clear_credentials_cache():
    vertex_auth._credentials.cache_clear()
    yield
    vertex_auth._credentials.cache_clear()


def test_gcloud_uses_explicit_account_and_caches_token(monkeypatch):
    config = Settings(_env_file=None, vertex_auth_mode="gcloud",
                      vertex_gcloud_account="owner@example.com")
    monkeypatch.setattr(vertex_auth, "settings", lambda: config)
    monkeypatch.setattr(vertex_auth.shutil, "which", lambda _: "gcloud.cmd")
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        assert kwargs["capture_output"]
        return SimpleNamespace(returncode=0, stdout="private-token\n")

    monkeypatch.setattr(vertex_auth.subprocess, "run", run)
    assert vertex_auth.credentials().token == "private-token"
    assert vertex_auth.credentials().token == "private-token"
    assert calls == [["gcloud.cmd", "auth", "print-access-token", "--account=owner@example.com"]]


def test_gcloud_failure_never_exposes_cli_output(monkeypatch):
    monkeypatch.setattr(vertex_auth.shutil, "which", lambda _: "gcloud.cmd")
    monkeypatch.setattr(vertex_auth.subprocess, "run", lambda *args, **kwargs:
                        SimpleNamespace(returncode=1, stdout="secret", stderr="private"))
    with pytest.raises(ProviderError, match="authentication failed") as exc:
        vertex_auth._credentials("gcloud", "owner@example.com")
    assert "secret" not in str(exc.value) and "private" not in str(exc.value)


def test_adc_refreshes_workload_identity(monkeypatch):
    value = SimpleNamespace(valid=False, token=None)

    def refresh(request):
        value.token = "workload-token"
        value.valid = True

    value.refresh = refresh
    monkeypatch.setattr(vertex_auth.google.auth, "default", lambda **kwargs: (value, "fraudtriage"))
    monkeypatch.setattr(vertex_auth, "settings", lambda: Settings(_env_file=None))
    assert vertex_auth.credentials().token == "workload-token"
