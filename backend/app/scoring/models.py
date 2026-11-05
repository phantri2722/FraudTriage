from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, RecordFields


class ScoringResult(RecordFields, Base):
    __tablename__ = "scoring_results"


class FeatureHistory(Base):
    __tablename__ = "feature_history"

    account_token: Mapped[str] = mapped_column(String(128), primary_key=True)
    state: Mapped[dict[str, Any]] = mapped_column(JSON)
    # Number of committed updates, independent of model/feature artifact versions.
    version: Mapped[int] = mapped_column(Integer, default=1)
    last_transaction_time: Mapped[datetime] = mapped_column(DateTime(timezone=False))
