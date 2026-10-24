from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from backend.app.auth.models import ProjectRecord, ProjectRole, SessionRecord, UserRecord
from backend.app.core.database import connection


class AuthRepository:
    def create_user(self, email: str, display_name: str, password_hash: str) -> UserRecord:
        raise NotImplementedError

    def get_user_by_email(self, email: str) -> UserRecord | None:
        raise NotImplementedError

    def get_user(self, user_id: str) -> UserRecord | None:
        raise NotImplementedError

    def create_session(self, session: SessionRecord) -> None:
        raise NotImplementedError

    def get_session(self, token_hash: str) -> tuple[SessionRecord, UserRecord] | None:
        raise NotImplementedError

    def revoke_session(self, token_hash: str) -> None:
        raise NotImplementedError

    def create_project(self, name: str, slug: str) -> ProjectRecord:
        raise NotImplementedError

    def get_project(self, project_id: str) -> ProjectRecord | None:
        raise NotImplementedError

    def add_member(self, project_id: str, user_id: str, role: ProjectRole) -> None:
        raise NotImplementedError

    def get_role(self, project_id: str, user_id: str) -> ProjectRole | None:
        raise NotImplementedError

    def list_projects(self, user_id: str) -> list[tuple[ProjectRecord, ProjectRole]]:
        raise NotImplementedError

    def find_user_by_email(self, email: str) -> UserRecord | None:
        return self.get_user_by_email(email)


class PostgresAuthRepository(AuthRepository):
    def create_user(self, email: str, display_name: str, password_hash: str) -> UserRecord:
        with connection() as conn:
            row = conn.execute(
                "INSERT INTO users (email,display_name,password_hash) VALUES (%s,%s,%s) "
                "ON CONFLICT (email) DO NOTHING RETURNING id::text",
                (email.lower().strip(), display_name.strip(), password_hash),
            ).fetchone()
            if row is None:
                raise ValueError("User email already exists")
            conn.commit()
        return UserRecord(row[0], email.lower().strip(), display_name.strip(), password_hash)

    def get_user_by_email(self, email: str) -> UserRecord | None:
        with connection() as conn:
            row = conn.execute(
                "SELECT id::text,email,display_name,password_hash,is_active "
                "FROM users WHERE email=%s",
                (email.lower().strip(),),
            ).fetchone()
        return _user(row) if row else None

    def get_user(self, user_id: str) -> UserRecord | None:
        with connection() as conn:
            row = conn.execute(
                "SELECT id::text,email,display_name,password_hash,is_active FROM users WHERE id=%s",
                (user_id,),
            ).fetchone()
        return _user(row) if row else None

    def create_session(self, session: SessionRecord) -> None:
        with connection() as conn:
            conn.execute(
                "INSERT INTO auth_sessions (id,user_id,token_hash,csrf_hash,expires_at) "
                "VALUES (%s,%s,%s,%s,%s)",
                (
                    session.id,
                    session.user_id,
                    session.token_hash,
                    session.csrf_hash,
                    session.expires_at,
                ),
            )
            conn.commit()

    def get_session(self, token_hash: str) -> tuple[SessionRecord, UserRecord] | None:
        with connection() as conn:
            row = conn.execute(
                """SELECT s.id::text,s.user_id::text,s.token_hash,s.csrf_hash,s.expires_at,
                          s.revoked_at,u.id::text,u.email,u.display_name,u.password_hash,u.is_active
                   FROM auth_sessions s JOIN users u ON u.id=s.user_id
                   WHERE s.token_hash=%s""",
                (token_hash,),
            ).fetchone()
        if not row:
            return None
        return (
            SessionRecord(row[0], row[1], row[2], row[3], row[4], row[5]),
            UserRecord(row[6], row[7], row[8], row[9], row[10]),
        )

    def revoke_session(self, token_hash: str) -> None:
        with connection() as conn:
            conn.execute(
                "UPDATE auth_sessions SET revoked_at=now() "
                "WHERE token_hash=%s AND revoked_at IS NULL",
                (token_hash,),
            )
            conn.commit()

    def create_project(self, name: str, slug: str) -> ProjectRecord:
        project_id = str(uuid4())
        with connection() as conn:
            row = conn.execute(
                "INSERT INTO projects (id,name,slug) VALUES (%s,%s,%s) "
                "ON CONFLICT (slug) DO NOTHING RETURNING id::text",
                (project_id, name.strip(), slug.lower().strip()),
            ).fetchone()
            if row is None:
                raise ValueError("Project slug already exists")
            conn.commit()
        return ProjectRecord(project_id, name.strip(), slug.lower().strip())

    def get_project(self, project_id: str) -> ProjectRecord | None:
        with connection() as conn:
            row = conn.execute(
                "SELECT id::text,name,slug FROM projects WHERE id=%s AND archived_at IS NULL",
                (project_id,),
            ).fetchone()
        return ProjectRecord(*row) if row else None

    def add_member(self, project_id: str, user_id: str, role: ProjectRole) -> None:
        with connection() as conn:
            conn.execute(
                """INSERT INTO project_members (project_id,user_id,role)
                   VALUES (%s,%s,%s)
                   ON CONFLICT (project_id,user_id) DO UPDATE SET role=EXCLUDED.role""",
                (project_id, user_id, role.value),
            )
            conn.commit()

    def get_role(self, project_id: str, user_id: str) -> ProjectRole | None:
        with connection() as conn:
            row = conn.execute(
                "SELECT role FROM project_members WHERE project_id=%s AND user_id=%s",
                (project_id, user_id),
            ).fetchone()
        return ProjectRole(row[0]) if row else None

    def list_projects(self, user_id: str) -> list[tuple[ProjectRecord, ProjectRole]]:
        with connection() as conn:
            rows = conn.execute(
                """SELECT p.id::text,p.name,p.slug,m.role FROM projects p
                   JOIN project_members m ON m.project_id=p.id
                   WHERE m.user_id=%s AND p.archived_at IS NULL ORDER BY p.name""",
                (user_id,),
            ).fetchall()
        return [(ProjectRecord(*row[:3]), ProjectRole(row[3])) for row in rows]


class InMemoryAuthRepository(AuthRepository):
    def __init__(self) -> None:
        self.users: dict[str, UserRecord] = {}
        self.sessions: dict[str, SessionRecord] = {}
        self.projects: dict[str, ProjectRecord] = {}
        self.memberships: dict[tuple[str, str], ProjectRole] = {}

    def create_user(self, email: str, display_name: str, password_hash: str) -> UserRecord:
        if self.get_user_by_email(email):
            raise ValueError("User email already exists")
        record = UserRecord(
            str(uuid4()), email.lower().strip(), display_name.strip(), password_hash
        )
        self.users[record.id] = record
        return record

    def get_user_by_email(self, email: str) -> UserRecord | None:
        normalized = email.lower().strip()
        return next((user for user in self.users.values() if user.email == normalized), None)

    def get_user(self, user_id: str) -> UserRecord | None:
        return self.users.get(user_id)

    def create_session(self, session: SessionRecord) -> None:
        self.sessions[session.token_hash] = session

    def get_session(self, token_hash: str) -> tuple[SessionRecord, UserRecord] | None:
        session = self.sessions.get(token_hash)
        user = self.get_user(session.user_id) if session else None
        return (session, user) if session and user else None

    def revoke_session(self, token_hash: str) -> None:
        session = self.sessions.get(token_hash)
        if session:
            self.sessions[token_hash] = SessionRecord(
                session.id, session.user_id, session.token_hash, session.csrf_hash,
                session.expires_at, datetime.now(UTC),
            )

    def create_project(self, name: str, slug: str) -> ProjectRecord:
        if any(project.slug == slug.lower().strip() for project in self.projects.values()):
            raise ValueError("Project slug already exists")
        project = ProjectRecord(str(uuid4()), name.strip(), slug.lower().strip())
        self.projects[project.id] = project
        return project

    def get_project(self, project_id: str) -> ProjectRecord | None:
        return self.projects.get(project_id)

    def add_member(self, project_id: str, user_id: str, role: ProjectRole) -> None:
        self.memberships[(project_id, user_id)] = role

    def get_role(self, project_id: str, user_id: str) -> ProjectRole | None:
        return self.memberships.get((project_id, user_id))

    def list_projects(self, user_id: str) -> list[tuple[ProjectRecord, ProjectRole]]:
        return sorted(
            [
                (self.projects[project_id], role)
                for (project_id, member_id), role in self.memberships.items()
                if member_id == user_id and project_id in self.projects
            ],
            key=lambda item: item[0].name,
        )


def _user(row: tuple) -> UserRecord:
    return UserRecord(row[0], row[1], row[2], row[3], row[4])

