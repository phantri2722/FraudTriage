"""Idempotently import existing Cases snapshots and outcomes as unverified proposals.

Never changes the original cases, scores, or outcomes. Low transactions from before
monitoring are unavailable in the Cases schema and cannot be reconstructed here.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.auth.dependencies import Principal  # noqa: E402
from app.cases.models import Audit, Case  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.db import database  # noqa: E402
from app.monitoring.models import BriefSnapshot, LabelReview, Prediction  # noqa: E402
from app.monitoring.service import LabelInput, digest, lock, propose_label  # noqa: E402
from sqlalchemy import select  # noqa: E402


def main() -> None:
    engine, factory = database(settings().database_url)
    count = 0
    try:
        with factory.begin() as session:
            lock(session, "backfill")
            for case in session.scalars(select(Case).order_by(Case.id)):
                if not session.get(Prediction, case.id):
                    session.add(Prediction(id=case.id, data={"result": case.data["result"],
                        "backfilled": True, "observed_at": case.created_at.isoformat()},
                        created_at=case.created_at))
                brief = case.data.get("brief") or {}
                job_id = brief.get("job_id")
                if job_id and not session.get(BriefSnapshot, job_id):
                    session.add(BriefSnapshot(id=job_id, transaction_id=case.id, data={
                        "transaction_id": case.id, "brief": brief,
                        "status": case.data["brief_status"], "snapshot_hash": digest(brief),
                        "backfilled": True}, created_at=case.created_at))
                existing_label = session.scalar(select(LabelReview.id).where(
                    LabelReview.transaction_id == case.id).limit(1))
                if case.data.get("outcome") and not existing_label:
                    audit = session.scalar(select(Audit).where(Audit.case_id == case.id,
                        Audit.action == "close").order_by(Audit.created_at.desc()).limit(1))
                    propose_label(session, case.id, LabelInput(
                        request_id=f"backfill-{digest(case.id)}", outcome=case.data["outcome"],
                        evidence_source="investigation", evidence_reference="Legacy close: add evidence",
                        reason=audit.reason if audit else "Imported historical case outcome",
                    ), Principal(audit.actor if audit else "historical-import", "analyst"), automatic=True)
                count += 1
        print(f"Imported {count} case snapshots. Historical outcomes remain unverified.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
