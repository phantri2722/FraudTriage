from app.core.db import Base, RecordFields


class Transaction(RecordFields, Base):
    __tablename__ = "transactions"
