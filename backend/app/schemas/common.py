from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, EmailStr, PlainSerializer

# A valid email, always lowercase: "Ann@X.edu" and "ann@x.edu" must be the same account.
Email = Annotated[EmailStr, AfterValidator(str.lower)]

# A Decimal that is sent as a JSON number (5.0), not as a string ("5.0").
# Decimal keeps the math exact in Python; the UI gets a plain number.
JsonDecimal = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


class Page[T](BaseModel):
    """One page of a list endpoint; `total` is the count over all pages."""

    items: list[T]
    total: int
    limit: int
    offset: int
