"""SQLite-backed member creation."""

import sqlite3
from pathlib import Path

from .database import connection_scope, initialize_database


class MemberRepository:
    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        initialize_database(self.database_path)

    def add_member(
        self, name: str | None, email: str | None = "", phone: str | None = ""
    ) -> int:
        cleaned_name = (name or "").strip()
        if not cleaned_name:
            raise ValueError("Name is required.")

        with connection_scope(self.database_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO members (name, email, phone)
                VALUES (?, ?, ?)
                """,
                (cleaned_name, (email or "").strip(), (phone or "").strip()),
            )
        return cursor.lastrowid

    def get_member(self, member_id: int) -> sqlite3.Row | None:
        with connection_scope(self.database_path) as connection:
            return connection.execute(
                """
                SELECT id, name, email, phone, created_at
                FROM members
                WHERE id = ?
                """,
                (member_id,),
            ).fetchone()
