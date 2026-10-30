"""Generate local credentials without overwriting an existing Gemini key or printing secrets."""

import re
import secrets
from pathlib import Path


def main():
    path = Path(".env")
    content = path.read_text(encoding="utf-8") if path.exists() else ""
    defaults = {
        "POSTGRES_PASSWORD": secrets.token_hex(24),
        "SERVICE_DB_PASSWORD": secrets.token_hex(24),
        "RABBITMQ_PASSWORD": secrets.token_hex(24),
        "INGEST_API_KEY": secrets.token_hex(24),
        "ANALYST_API_KEY": secrets.token_hex(24),
        "LEAD_API_KEY": secrets.token_hex(24),
        "INTERNAL_API_KEY": secrets.token_hex(24),
        "LLM_MODEL": "gemini-3.5-flash-lite",
        "EMBEDDING_MODEL": "gemini-embedding-001",
        "PLAYBOOK_VERSION": "demo-v1",
    }
    for key, value in defaults.items():
        if not re.search(rf"^{key}=.+", content, re.MULTILINE):
            content += f"\n{key}={value}"
    path.write_text(content.rstrip() + "\n", encoding="utf-8")
    print("Local .env configured; existing Gemini credential preserved.")


if __name__ == "__main__":
    main()
