"""Inputs and outputs for transaction scoring."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, NaiveDatetime


class TransactionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    trans_num: str = Field(min_length=1, max_length=128)
    trans_date_trans_time: NaiveDatetime
    amt: float = Field(gt=0, allow_inf_nan=False, strict=True)
    category: str = Field(min_length=1, max_length=64)


class TransactionResponse(BaseModel):
    trans_num: str
    status: Literal["scored"] = "scored"
    fraud_score: float = Field(ge=0, le=1, allow_inf_nan=False)
    threshold: float = Field(ge=0, le=1, allow_inf_nan=False)
    predicted_fraud: bool
