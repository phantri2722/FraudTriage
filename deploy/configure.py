"""Generate local credentials without overwriting an existing OpenAI key."""

import re
import secrets
from io import StringIO
from pathlib import Path

from dotenv import dotenv_values


def main():
    path = Path(".env")
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    defaults = {
        "POSTGRES_PASSWORD": secrets.token_hex(24),
        "APP_DB_PASSWORD": secrets.token_hex(24),
        "INGESTION_DB_PASSWORD": secrets.token_hex(24),
        "SCORING_DB_PASSWORD": secrets.token_hex(24),
        "CASES_DB_PASSWORD": secrets.token_hex(24),
        "COPILOT_DB_PASSWORD": secrets.token_hex(24),
        "RABBITMQ_PASSWORD": secrets.token_hex(24),
        "INGEST_API_KEY": secrets.token_hex(24),
        "ANALYST_API_KEY": secrets.token_hex(24),
        "LEAD_API_KEY": secrets.token_hex(24),
        "ANALYST_PASSWORD": "Analyst@123",
        "LEAD_PASSWORD": "Lead@123",
        "INTERNAL_API_KEY": secrets.token_hex(24),
        "LLM_MODEL": "gpt-4o-mini",
        "EMBEDDING_MODEL": "text-embedding-3-small",
        "PLAYBOOK_VERSION": "demo-v1",
    }
    content = re.sub(r"(?m)^LLM_MODEL=gemini-3\.5-flash-lite$", "LLM_MODEL=gpt-4o-mini", content)
    content = re.sub(r"(?m)^EMBEDDING_MODEL=gemini-embedding-001$",
                     "EMBEDDING_MODEL=text-embedding-3-small", content)
    for key, value in defaults.items():
        if not re.search(rf"^{key}=.+", content, re.MULTILINE):
            content += f"\n{key}={value}"
    path.write_text(content.rstrip() + "\n", encoding="utf-8")
    secret_dir = Path("deploy/local-secrets")
    secret_dir.mkdir(exist_ok=True)
    token = dotenv_values(stream=StringIO(content))["INTERNAL_API_KEY"]
    (secret_dir / "prometheus-token").write_text(token, encoding="utf-8")
    print("Local .env configured; existing OpenAI credential preserved.")


if __name__ == "__main__":
    main()
