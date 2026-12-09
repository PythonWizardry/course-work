from pydantic import BaseModel, ConfigDict, Field


class GroupIn(BaseModel):
    """Body of POST /groups and PUT /groups/{id} (PUT replaces all fields)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    # Limits match the DB columns, so bad input is a clear 422 instead of a DB error.
    name: str = Field(min_length=1, max_length=20, examples=["KN-21"])
    faculty: str = Field(min_length=1, max_length=150)
    specialty: str = Field(min_length=1, max_length=150)
    year_of_study: int = Field(ge=1, le=6)


class GroupRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    faculty: str
    specialty: str
    year_of_study: int
