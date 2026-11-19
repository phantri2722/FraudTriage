from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base, RecordFields


class Prediction(RecordFields, Base):
    __tablename__ = "monitoring_predictions"


class BriefSnapshot(RecordFields, Base):
    __tablename__ = "monitoring_briefs"
    transaction_id: Mapped[str] = mapped_column(String(128), index=True)


class Feedback(RecordFields, Base):
    __tablename__ = "feedback_submissions"
    transaction_id: Mapped[str] = mapped_column(String(128), index=True)


class LabelReview(RecordFields, Base):
    __tablename__ = "label_reviews"
    transaction_id: Mapped[str] = mapped_column(String(128), index=True)


class Assignment(RecordFields, Base):
    __tablename__ = "review_assignments"


class EvaluationRun(RecordFields, Base):
    __tablename__ = "evaluation_runs"
