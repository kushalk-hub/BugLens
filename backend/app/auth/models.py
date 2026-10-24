from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class ProjectRole(StrEnum):
    ADMIN = "ADMIN"
    PROJECT_MANAGER = "PROJECT_MANAGER"
    DEVELOPER = "DEVELOPER"
    QA_ENGINEER = "QA_ENGINEER"
    VIEWER = "VIEWER"


LEGACY_PROJECT_ID = "00000000-0000-0000-0000-000000000001"


@dataclass(frozen=True, slots=True)
class UserRecord:
    id: str
    email: str
    display_name: str
    password_hash: str
    active: bool = True


@dataclass(frozen=True, slots=True)
class ProjectRecord:
    id: str
    name: str
    slug: str


@dataclass(frozen=True, slots=True)
class SessionRecord:
    id: str
    user_id: str
    token_hash: str
    csrf_hash: str
    expires_at: datetime
    revoked_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class Principal:
    user_id: str
    email: str
    display_name: str
    session_id: str
    session_token_hash: str
    csrf_hash: str

