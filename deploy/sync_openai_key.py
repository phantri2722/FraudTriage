"""Load the OpenAI key from Secret Manager on the VM without printing it."""

import base64
import json
import os
import re
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

TOKEN_URL = ("http://metadata.google.internal/computeMetadata/v1/"
             "instance/service-accounts/default/token")
SECRET_URL = ("https://secretmanager.googleapis.com/v1/projects/fraudtriage/secrets/"
              "fraudtriage-openai-api-key/versions/latest:access")


def sync() -> bool:
    token_request = Request(TOKEN_URL, headers={"Metadata-Flavor": "Google"})
    with urlopen(token_request, timeout=10) as response:
        token = json.load(response)["access_token"]
    secret_request = Request(SECRET_URL, headers={"Authorization": f"Bearer {token}"})
    try:
        with urlopen(secret_request, timeout=15) as response:
            payload = json.load(response)
        key = base64.b64decode(payload["payload"]["data"], validate=True).decode("utf-8")
    except HTTPError as exc:
        if exc.code != 404:
            raise RuntimeError(f"Secret Manager HTTP {exc.code}") from None
        key = ""
    if key and not re.fullmatch(r"[A-Za-z0-9_-]+", key):
        raise ValueError("OpenAI key contains unsupported dotenv characters")
    target = Path(".provider.env")
    temporary = target.with_suffix(".env.next")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        output.write(f"OPENAI_API_KEY={key}\n")
    os.replace(temporary, target)
    target.chmod(0o600)
    print("OpenAI secret ready" if key else "OpenAI secret not configured; Copilot disabled")
    return bool(key)


if __name__ == "__main__":
    sync()
