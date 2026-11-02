"""Create private runtime credentials once on the VM; never print or overwrite them."""

import secrets
from pathlib import Path


def main() -> None:
    provider = Path(".provider.env")
    if not provider.exists():
        provider.write_text("OPENAI_API_KEY=\n", encoding="utf-8")
        provider.chmod(0o600)
    path = Path(".env")
    if path.exists():
        print("Existing .env preserved")
        return
    names = ["POSTGRES_PASSWORD", "APP_DB_PASSWORD", "INGESTION_DB_PASSWORD",
             "SCORING_DB_PASSWORD", "CASES_DB_PASSWORD", "COPILOT_DB_PASSWORD",
             "RABBITMQ_PASSWORD", "INGEST_API_KEY", "ANALYST_API_KEY",
             "LEAD_API_KEY", "INTERNAL_API_KEY", "ANALYST_PASSWORD", "LEAD_PASSWORD"]
    values = {name: secrets.token_urlsafe(36) for name in names}
    values.update(SESSION_COOKIE_SECURE="true",
                  PLAYBOOK_VERSION="demo-v1", DASHBOARD_PORT="8088")
    with path.open("x", encoding="utf-8") as output:
        for name, value in values.items():
            output.write(f"{name}={value}\n")
    path.chmod(0o600)
    secret_dir = Path("deploy/local-secrets")
    secret_dir.mkdir(parents=True, exist_ok=True)
    token = secret_dir / "prometheus-token"
    token.write_text(values["INTERNAL_API_KEY"], encoding="utf-8")
    token.chmod(0o600)
    print("Private runtime credentials created in .env")


if __name__ == "__main__":
    main()
