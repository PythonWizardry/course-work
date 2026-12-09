from pydantic import AliasPath, BaseModel, ConfigDict, Field

from app.schemas.common import Email


class TeacherUpdate(BaseModel):
    """Body of PUT /teachers/{id} (replaces all fields)."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: Email
    full_name: str = Field(min_length=1, max_length=150)
    position: str = Field(min_length=1, max_length=100)
    department: str = Field(min_length=1, max_length=150)


class TeacherCreate(TeacherUpdate):
    """Body of POST /teachers: the profile plus the password of the new login account."""

    password: str = Field(min_length=8, max_length=128)


class TeacherRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    # email and is_active live on the linked User; AliasPath reads teacher.user.<field>.
    email: str = Field(validation_alias=AliasPath("user", "email"))
    is_active: bool = Field(validation_alias=AliasPath("user", "is_active"))
    full_name: str
    position: str
    department: str
