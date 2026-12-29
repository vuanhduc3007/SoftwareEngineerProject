"""SQLite-backed checkout, return, and loan-history operations."""

import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .database import connection_scope, initialize_database


class LoanRepository:
    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        initialize_database(self.database_path)

    @staticmethod
    def _normalize_date(value: date | datetime | str | None, field: str) -> str:
        if isinstance(value, datetime):
            return value.date().isoformat()
        if isinstance(value, date):
            return value.isoformat()
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Hãy nhập {field}.")
        cleaned = value.strip()
        try:
            parsed = date.fromisoformat(cleaned)
        except ValueError as error:
            raise ValueError(f"Ngày không hợp lệ. Nhập {field} theo dạng YYYY-MM-DD, ví dụ 2026-01-31.") from error
        return parsed.isoformat()

    def checkout_book(
        self,
        book_id: int,
        member_id: int,
        due_date: date | datetime | str,
        checkout_date: date | datetime | str | None = None,
    ) -> int:
        checkout = self._normalize_date(checkout_date or date.today(), "ngày mượn")
        due = self._normalize_date(due_date, "hạn trả")
        if due < checkout:
            raise ValueError("Hạn trả không được trước ngày mượn.")

        with connection_scope(self.database_path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            book = connection.execute(
                "SELECT id FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if book is None:
                raise ValueError("Không tìm thấy sách có mã này.")

            member = connection.execute(
                "SELECT id FROM members WHERE id = ?", (member_id,)
            ).fetchone()
            if member is None:
                raise ValueError("Không tìm thấy thành viên có mã này.")

            active = connection.execute(
                """
                SELECT id
                FROM loans
                WHERE book_id = ? AND return_date IS NULL
                """,
                (book_id,),
            ).fetchone()
            if active is not None:
                raise ValueError("Sách này đang được mượn.")

            cursor = connection.execute(
                """
                INSERT INTO loans (
                    book_id, member_id, checkout_date, due_date, return_date
                )
                VALUES (?, ?, ?, ?, NULL)
                """,
                (book_id, member_id, checkout, due),
            )
        return cursor.lastrowid

    def checkout(
        self,
        book_id: int,
        member_id: int,
        due_date: date | datetime | str,
        checkout_date: date | datetime | str | None = None,
    ) -> int:
        return self.checkout_book(book_id, member_id, due_date, checkout_date)

    def get_loan(self, loan_id: int) -> sqlite3.Row | None:
        with connection_scope(self.database_path) as connection:
            return connection.execute(
                """
                SELECT id, book_id, member_id, checkout_date, due_date, return_date
                FROM loans
                WHERE id = ?
                """,
                (loan_id,),
            ).fetchone()

    def borrowed_book_ids(self) -> set[int]:
        with connection_scope(self.database_path) as connection:
            rows = connection.execute("SELECT book_id FROM loans WHERE return_date IS NULL")
            return {row["book_id"] for row in rows}

    def is_book_available(self, book_id: int) -> bool:
        with connection_scope(self.database_path) as connection:
            book = connection.execute(
                "SELECT id FROM books WHERE id = ?", (book_id,)
            ).fetchone()
            if book is None:
                return False
            active = connection.execute(
                """
                SELECT id
                FROM loans
                WHERE book_id = ? AND return_date IS NULL
                """,
                (book_id,),
            ).fetchone()
        return active is None

    def return_loan(self, loan_id: int, return_date: date | datetime | str | None = None) -> bool:
        returned = self._normalize_date(return_date or date.today(), "ngày trả")
        with connection_scope(self.database_path) as connection:
            loan = connection.execute(
                """
                SELECT checkout_date
                FROM loans
                WHERE id = ? AND return_date IS NULL
                """,
                (loan_id,),
            ).fetchone()
            if loan is None:
                return False
            if returned < loan["checkout_date"]:
                raise ValueError("Ngày trả không được trước ngày mượn.")
            cursor = connection.execute(
                """
                UPDATE loans
                SET return_date = ?
                WHERE id = ? AND return_date IS NULL
                """,
                (returned, loan_id),
            )
        return cursor.rowcount > 0

    def return_book(
        self, book_id: int, return_date: date | datetime | str | None = None
    ) -> bool:
        with connection_scope(self.database_path) as connection:
            loan = connection.execute(
                """
                SELECT id
                FROM loans
                WHERE book_id = ? AND return_date IS NULL
                ORDER BY id DESC
                LIMIT 1
                """,
                (book_id,),
            ).fetchone()
        if loan is None:
            return False
        return self.return_loan(loan["id"], return_date)

    def process_return(
        self, loan_id: int, return_date: date | datetime | str | None = None
    ) -> bool:
        return self.return_loan(loan_id, return_date)

    def list_loans(
        self,
        member_id: int | None = None,
        book_id: int | None = None,
    ) -> list[sqlite3.Row]:
        where = []
        parameters: list[Any] = []
        if member_id is not None:
            where.append("l.member_id = ?")
            parameters.append(member_id)
        if book_id is not None:
            where.append("l.book_id = ?")
            parameters.append(book_id)
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""

        with connection_scope(self.database_path) as connection:
            return connection.execute(
                f"""
                SELECT
                    l.id,
                    l.book_id,
                    b.title AS book_title,
                    l.member_id,
                    m.name AS member_name,
                    l.checkout_date,
                    l.due_date,
                    l.return_date
                FROM loans AS l
                JOIN books AS b ON b.id = l.book_id
                JOIN members AS m ON m.id = l.member_id
                {where_sql}
                ORDER BY l.checkout_date DESC, l.id DESC
                """,
                parameters,
            ).fetchall()

    def get_loan_history(
        self,
        member_id: int | None = None,
        book_id: int | None = None,
    ) -> list[sqlite3.Row]:
        return self.list_loans(member_id=member_id, book_id=book_id)

    def loan_status(self, loan: sqlite3.Row | int) -> str:
        if isinstance(loan, int):
            row = self.get_loan(loan)
            if row is None:
                return "Unknown"
            return self.loan_status(row)
        if loan["return_date"] is not None:
            return "Returned"
        if loan["due_date"] < date.today().isoformat():
            return "Overdue"
        return "Active"

    def get_overdue_loans(self) -> list[sqlite3.Row]:
        return [
            loan
            for loan in self.list_loans()
            if loan["return_date"] is None
            and loan["due_date"] < date.today().isoformat()
        ]
