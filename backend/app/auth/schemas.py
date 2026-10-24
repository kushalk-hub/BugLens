from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from backend.app.auth.models import ProjectRole


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email: EmailStr
    password: str = Field(min_length=1, max_length=1024)


class UserCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=120)
    initial_password: str = Field(min_length=12, max_length=1024)


class AuthUserResponse(BaseModel):
    id: str
    email: str
    display_name: str


class ProjectAccessResponse(BaseModel):
    id: str
    name: str
    slug: str
    role: ProjectRole


class AuthSessionResponse(BaseModel):
    user: AuthUserResponse
    csrf_token: str
    projects: list[ProjectAccessResponse]


class ProjectCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=120)
    slug: str = Field(min_length=2, max_length=64, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class ProjectMemberRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    email: EmailStr
    role: ProjectRole

