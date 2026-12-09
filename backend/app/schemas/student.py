from pydantic import AliasPath, BaseModel, ConfigDict, Field

from app.schemas.common import Email, JsonDecimal


class StudentBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: Email
    full_name: str = Field(min_length=1, max_length=150)
    record_book_no: str = Field(min_length=1, max_length=20, examples=["RB-0001"])
    group_id: int


class StudentCreate(StudentBase):
    """Body of POST /students: the profile plus the password of the new login account."""

    password: str = Field(min_length=8, max_length=128)


class StudentUpdate(StudentBase):
    """Body of PUT /students/{id}.

    The profile fields (and the group) are replaced. The two optional fields are changed
    only when sent: omit them (or send null) to keep the current value.
    """

    is_active: bool | None = None  # false = the student can no longer log in
    password: str | None = Field(default=None, min_length=8, max_length=128)  # admin reset


class StudentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    # email and is_active live on the linked User; the group fields come from the Group.
    email: str = Field(validation_alias=AliasPath("user", "email"))
    is_active: bool = Field(validation_alias=AliasPath("user", "is_active"))
    full_name: str
    record_book_no: str
    # Read through the relationship (not student.group_id), because after moving a student
    # the group_id attribute is only updated when the session flushes at commit.
    group_id: int = Field(validation_alias=AliasPath("group", "id"))
    group_name: str = Field(validation_alias=AliasPath("group", "name"))
    # Read-only: kept up to date by the grade observers, never edited through the API.
    average_grade: JsonDecimal | None
    debts_count: int
