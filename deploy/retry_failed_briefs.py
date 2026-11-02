"""Requeue failed case briefs using their original evidence snapshots."""

import argparse

from app.cases.models import Audit, Case
from app.core.config import settings
from app.core.db import Outbox, database, emit
from app.core.events import Event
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
            original = session.scalar(
                select(Outbox)
                .where(Outbox.event["event_type"].as_string() == "brief.requested")
                .where(Outbox.event["transaction_id"].as_string() == case.id)
                .order_by(Outbox.created_at.desc())
                .limit(1)
            )
            if original is None:
                raise RuntimeError(f"Missing brief request for case {case.id}")
            request = Event.model_validate(original.event)
            retry_event = Event(
                event_type="brief.requested",
                transaction_id=case.id,
                correlation_id=request.correlation_id,
                causation_id=request.event_id,
                payload=request.payload,
            )
            case.data = {**case.data, "brief_status": "pending", "brief": None}
            case.version += 1
            session.add(Audit(case_id=case.id, actor="system", action="brief_retry",
                              reason="Retry failed Brief with current Copilot", version=case.version))
            emit(session, retry_event)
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
