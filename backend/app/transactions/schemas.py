from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

FiniteFloat = Annotated[float, Field(allow_inf_nan=False)]


class TransactionInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    transaction_id: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.-]+$")
    trans_date_trans_time: datetime
    amt: FiniteFloat = Field(gt=0)
    category: str = Field(min_length=1, max_length=80)
    lat: FiniteFloat = Field(ge=-90, le=90)
    long: FiniteFloat = Field(ge=-180, le=180)
    merch_lat: FiniteFloat = Field(ge=-90, le=90)
    merch_long: FiniteFloat = Field(ge=-180, le=180)

    @field_validator("trans_date_trans_time")
    @classmethod
    def dataset_clock(cls, value: datetime) -> datetime:
        if value.tzinfo is not None:
            raise ValueError("Demo uses Sparkov local time without timezone")
        return value
