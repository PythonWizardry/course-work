from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import JsonDecimal


class SubjectIn(BaseModel):
    """Body of POST /subjects and PUT /subjects/{id} (PUT replaces all fields)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=150, examples=["Databases"])
    # NUMERIC(3,1) in the DB: at most 3 digits, 1 after the point (0.1 .. 99.9).
    ects_credits: Decimal = Field(gt=0, max_digits=3, decimal_places=1, examples=[5.0])


class SubjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    ects_credits: JsonDecimal
