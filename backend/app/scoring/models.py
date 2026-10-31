from app.core.db import Base, RecordFields


class ScoringResult(RecordFields, Base):
    __tablename__ = "scoring_results"
