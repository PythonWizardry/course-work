from typing import Literal

from pydantic import BaseModel


class Token(BaseModel):
    """Response of POST /auth/login (the OAuth2 format Swagger UI expects)."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
