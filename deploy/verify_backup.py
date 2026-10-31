"""Restore the application dump into a unique temporary database and validate it, then remove the test copy."""

import argparse
import subprocess
from pathlib import Path
from uuid import uuid4


def command(*args, **kwargs):
    return subprocess.run(["docker", "compose", *args], check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dump", type=Path)
    args = parser.parse_args()
    if not args.dump.is_file():
        parser.error("Provide an existing pg_dump custom-format backup")
    temporary_db = f"restore_check_{uuid4().hex}"
    temporary_file = f"/tmp/{temporary_db}.dump"
    command("cp", str(args.dump.resolve()), f"postgres:{temporary_file}", stdout=subprocess.DEVNULL)
    created = False
    try:
        command("exec", "-T", "postgres", "createdb", "-U", "admin", temporary_db)
        created = True
        command("exec", "-T", "postgres", "pg_restore", "-U", "admin", "--no-owner",
                "--no-acl", "--exit-on-error", "-d", temporary_db, temporary_file)
        result = command("exec", "-T", "postgres", "psql", "-U", "admin", "-d", temporary_db,
                         "-At", "-c", "SELECT count(*) FROM ingestion.transactions", capture_output=True, text=True)
        print(f"Restore check passed; readable records: {int(result.stdout.strip())}")
    finally:
        if created:
            command("exec", "-T", "postgres", "dropdb", "-U", "admin", temporary_db)
        command("exec", "-T", "postgres", "rm", "--", temporary_file)


if __name__ == "__main__":
    main()
