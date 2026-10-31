"""Provision, migrate and seed accounts before app startup."""

import os

from app.auth.service import seed_users
from app.core.config import settings
from app.core.db import database
from migrate import main as migrate
from prepare_databases import grant_runtime_access
from prepare_databases import main as prepare


def main() -> None:
    prepare()
    migrate()
    grant_runtime_access()
    from sqlalchemy.engine import make_url

    url = make_url(settings().database_url).set(
        username="ft_cases", password=os.environ["CASES_DB_PASSWORD"]
    )
    engine, factory = database(url.render_as_string(hide_password=False))
    try:
        seed_users(
            factory,
            [
                ("analyst", os.environ["ANALYST_PASSWORD"], "analyst"),
                ("lead", os.environ["LEAD_PASSWORD"], "lead"),
            ],
        )
    finally:
        engine.dispose()
    print("Application setup completed.")


if __name__ == "__main__":
    main()
