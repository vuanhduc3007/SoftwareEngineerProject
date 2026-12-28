"""SQLite-backed member creation and updates."""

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
        cleaned_name, cleaned_email, cleaned_phone = self._clean_details(
            name, email, phone
        )
        with connection_scope(self.database_path) as connection:
            cursor = connection.execute(
                """
                INSERT INTO members (name, email, phone)
                VALUES (?, ?, ?)
                """,
                (cleaned_name, cleaned_email, cleaned_phone),
            )
        return cursor.lastrowid

    def update_member(
        self,
        member_id: int,
        name: str | None,
        email: str | None = "",
        phone: str | None = "",
    ) -> bool:
        cleaned_name, cleaned_email, cleaned_phone = self._clean_details(
            name, email, phone
        )
        with connection_scope(self.database_path) as connection:
            cursor = connection.execute(
                """
                UPDATE members
                SET name = ?, email = ?, phone = ?
                WHERE id = ?
                """,
                (cleaned_name, cleaned_email, cleaned_phone, member_id),
            )
        return cursor.rowcount > 0

    def delete_member(self, member_id: int) -> bool:
        try:
            with connection_scope(self.database_path) as connection:
                cursor = connection.execute("DELETE FROM members WHERE id = ?", (member_id,))
        except sqlite3.IntegrityError as error:
            raise ValueError("This member has loan history or a linked account and cannot be deleted.") from error
        return cursor.rowcount > 0

    def list_members(self) -> list[sqlite3.Row]:
        with connection_scope(self.database_path) as connection:
            return connection.execute(
                """
                SELECT id, name, email, phone, created_at
                FROM members
                ORDER BY id
                """
            ).fetchall()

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

    def search_members(self, query: str | int) -> list[sqlite3.Row]:
        if isinstance(query, int):
            member = self.get_member(query)
            return [member] if member is not None else []

        term = query.strip()
        if not term:
            return []
        if term.isdecimal():
            member = self.get_member(int(term))
            return [member] if member is not None else []

        escaped_term = term.replace("\\", "\\\\").replace("%", "\\%").replace(
            "_", "\\_"
        )
        pattern = f"%{escaped_term}%"
        with connection_scope(self.database_path) as connection:
            rows = connection.execute(
                """
                SELECT id, name, email, phone, created_at
                FROM members
                WHERE name LIKE ? ESCAPE '\\' COLLATE NOCASE
                ORDER BY id
                """,
                (pattern,),
            ).fetchall()
        return rows

    @staticmethod
    def _clean_details(
        name: str | None, email: str | None, phone: str | None
    ) -> tuple[str, str, str]:
        cleaned_name = (name or "").strip()
        if not cleaned_name:
            raise ValueError("Name is required.")
        return cleaned_name, (email or "").strip(), (phone or "").strip()
