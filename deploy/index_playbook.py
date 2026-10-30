from app.copilot.knowledge import build_index
from app.core.config import settings
from app.core.db import database

if __name__ == "__main__":
    _, factory = database(settings().database_url)
    print(build_index(factory))
