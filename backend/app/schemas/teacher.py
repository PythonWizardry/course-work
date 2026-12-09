from pydantic import AliasPath, BaseModel, ConfigDict, Field

from app.schemas.common import Email


class TeacherBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: Email
    full_name: str = Field(min_length=1, max_length=150)
    position: str = Field(min_length=1, max_length=100)
    department: str = Field(min_length=1, max_length=150)


class TeacherCreate(TeacherBase):
    """Body of POST /teachers: the profile plus the password of the new login account."""

    password: str = Field(min_length=8, max_length=128)


class TeacherUpdate(TeacherBase):
    """Body of PUT /teachers/{id}.

    The profile fields are replaced. The two optional fields are changed only when sent:
    omit them (or send null) to keep the current value.
    """

    is_active: bool | None = None  # false = the teacher can no longer log in
    password: str | None = Field(default=None, min_length=8, max_length=128)  # admin reset


class TeacherRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    # email and is_active live on the linked User; AliasPath reads teacher.user.<field>.
    email: str = Field(validation_alias=AliasPath("user", "email"))
    is_active: bool = Field(validation_alias=AliasPath("user", "is_active"))
    full_name: str
    position: str
    department: str
