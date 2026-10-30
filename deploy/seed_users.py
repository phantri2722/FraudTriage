import os

from app.auth.service import seed_users
from app.core.config import settings
from app.core.db import database

if __name__ == "__main__":
    _, factory = database(settings().database_url)
    seed_users(factory, [
        ("analyst", os.environ["ANALYST_PASSWORD"], "analyst"),
        ("lead", os.environ["LEAD_PASSWORD"], "lead"),
    ])
    print("Analyst and lead accounts are ready; passwords are stored as salted hashes.")
