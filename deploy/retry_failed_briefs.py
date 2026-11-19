"""Requeue failed case briefs using their original evidence snapshots."""

import argparse

from app.cases.models import Case
from app.cases.service import requeue_brief
from app.core.config import settings
from app.core.db import database
from sqlalchemy import select


def retry(factory, limit: int, *, dry_run: bool = False) -> int:
    with factory.begin() as session:
        cases = session.scalars(
            select(Case)
            .where(Case.data["brief_status"].as_string() == "failed")
            .order_by(Case.created_at, Case.id)
            .limit(limit)
            .with_for_update()
        ).all()
        if dry_run:
            return len(cases)
        for case in cases:
            requeue_brief(session, case)
        return len(cases)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.limit <= 100:
        parser.error("limit must be between 1 and 100")
    engine, factory = database(settings().database_url)
    try:
        count = retry(factory, args.limit, dry_run=args.dry_run)
    finally:
        engine.dispose()
    print(f"{'Eligible' if args.dry_run else 'Requeued'} failed Briefs: {count}")


if __name__ == "__main__":
    main()
