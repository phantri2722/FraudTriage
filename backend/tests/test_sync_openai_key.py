import base64
import io
import json
from urllib.error import HTTPError

from deploy import sync_openai_key


def test_sync_key_writes_private_provider_file_without_logging_value(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    secret = "sk-proj-test_value"

    def fake_open(request, timeout):
        if request.full_url == sync_openai_key.TOKEN_URL:
            return io.BytesIO(b'{"access_token":"vm-token"}')
        assert request.get_header("Authorization") == "Bearer vm-token"
        payload = {"payload": {"data": base64.b64encode(secret.encode()).decode()}}
        return io.BytesIO(json.dumps(payload).encode())

    monkeypatch.setattr(sync_openai_key, "urlopen", fake_open)
    assert sync_openai_key.sync() is True
    assert (tmp_path / ".provider.env").read_text() == f"OPENAI_API_KEY={secret}\n"
    assert secret not in capsys.readouterr().out


def test_missing_secret_disables_copilot_without_failing_release(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def fake_open(request, timeout):
        if request.full_url == sync_openai_key.TOKEN_URL:
            return io.BytesIO(b'{"access_token":"vm-token"}')
        raise HTTPError(request.full_url, 404, "Not Found", {}, None)

    monkeypatch.setattr(sync_openai_key, "urlopen", fake_open)
    assert sync_openai_key.sync() is False
    assert (tmp_path / ".provider.env").read_text() == "OPENAI_API_KEY=\n"
