"""Create the first BugLens administrator interactively after database migration."""

from __future__ import annotations

import getpass
import re
import sys

from backend.app.auth.models import LEGACY_PROJECT_ID, ProjectRole
from backend.app.auth.repository import PostgresAuthRepository
from backend.app.auth.security import hash_password


def main() -> int:
    email = input("Administrator email: ").strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        print("Enter a valid email address.", file=sys.stderr)
        return 2
    if PostgresAuthRepository().get_user_by_email(email):
        print("A user with this email already exists.", file=sys.stderr)
        return 2
    display_name = input("Display name: ").strip()
    password = getpass.getpass("Password (minimum 12 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if len(password) < 12 or password != confirmation:
        print("Passwords must match and contain at least 12 characters.", file=sys.stderr)
        return 2

    repository = PostgresAuthRepository()
    user = repository.create_user(email, display_name or email, hash_password(password))
    repository.add_member(LEGACY_PROJECT_ID, user.id, ProjectRole.ADMIN)
    print(f"Administrator {user.email} created and added to the legacy project.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
