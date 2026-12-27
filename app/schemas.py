"""Pydantic models for structured model output."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class RequestClassification(BaseModel):
    """What the member is asking for."""

    model_config = ConfigDict(extra="forbid")

    intent: Literal["billing", "freeze", "cancel", "refund", "other"] = Field(
        description=(
            "billing: balance or payments. freeze: pause the membership. "
            "cancel: end the membership. refund: money back. "
            "other: anything else or unclear."
        )
    )