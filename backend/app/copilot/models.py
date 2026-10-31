from app.core.db import Base, RecordFields


class BriefJob(RecordFields, Base):
    __tablename__ = "brief_jobs"
