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

    def checkout_copy(
        self,
        copy_id: int,
        member_id: int,
        due_date: date | datetime | str,
        checkout_date: date | datetime | str | None = None,
    ) -> int:
        """Lend one physical copy, chosen by its code."""
        checkout, due = self._loan_dates(due_date, checkout_date)
        with connection_scope(self.database_path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            copy = connection.execute(
                "SELECT id FROM book_copies WHERE id = ?", (copy_id,)
            ).fetchone()
            if copy is None:
                raise ValueError("Không tìm thấy cuốn sách có mã này.")

            active = connection.execute(
                "SELECT id FROM loans WHERE copy_id = ? AND return_date IS NULL", (copy_id,)
            ).fetchone()
            if active is not None:
                raise ValueError("Cuốn sách này đang được mượn.")
            return self._insert_loan(connection, copy_id, member_id, checkout, due)

    def borrow_book(self, book_id: int, member_id: int, due_date: date | datetime | str) -> int:
        """Lend a reader the free copy of a book with the lowest code."""
        checkout, due = self._loan_dates(due_date)
        with connection_scope(self.database_path) as connection:
            connection.execute("BEGIN IMMEDIATE")
            copies = connection.execute(
                """
                SELECT c.id, l.member_id AS borrower
                FROM book_copies AS c
                LEFT JOIN loans AS l ON l.copy_id = c.id AND l.return_date IS NULL
                WHERE c.book_id = ?
                ORDER BY c.id
                """,
                (book_id,),
            ).fetchall()
            if any(copy["borrower"] == member_id for copy in copies):
                raise ValueError("Bạn đang mượn sách này rồi.")
            free = next((copy["id"] for copy in copies if copy["borrower"] is None), None)
            if free is None:
                raise ValueError("Sách này không còn cuốn nào có sẵn.")
            return self._insert_loan(connection, free, member_id, checkout, due)

    def _loan_dates(
        self,
        due_date: date | datetime | str,
        checkout_date: date | datetime | str | None = None,
    ) -> tuple[str, str]:
        checkout = self._normalize_date(checkout_date or date.today(), "ngày mượn")
        due = self._normalize_date(due_date, "hạn trả")
        if due < checkout:
            raise ValueError("Hạn trả không được trước ngày mượn.")
        return checkout, due

    @staticmethod
    def _insert_loan(
        connection: sqlite3.Connection, copy_id: int, member_id: int, checkout: str, due: str
    ) -> int:
        member = connection.execute(
            "SELECT id FROM members WHERE id = ?", (member_id,)
        ).fetchone()
        if member is None:
            raise ValueError("Không tìm thấy thành viên có mã này.")
        return connection.execute(
            "INSERT INTO loans (copy_id, member_id, checkout_date, due_date) VALUES (?, ?, ?, ?)",
            (copy_id, member_id, checkout, due),
        ).lastrowid

    def get_loan(self, loan_id: int) -> sqlite3.Row | None:
        with connection_scope(self.database_path) as connection:
            return connection.execute(
                """
                SELECT id, copy_id, member_id, checkout_date, due_date, return_date
                FROM loans
                WHERE id = ?
                """,
                (loan_id,),
            ).fetchone()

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

    def return_copy(
        self, copy_id: int, return_date: date | datetime | str | None = None
    ) -> bool:
        with connection_scope(self.database_path) as connection:
            loan = connection.execute(
                """
                SELECT id
                FROM loans
                WHERE copy_id = ? AND return_date IS NULL
                ORDER BY id DESC
                LIMIT 1
                """,
                (copy_id,),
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
            where.append("c.book_id = ?")
            parameters.append(book_id)
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""

        with connection_scope(self.database_path) as connection:
            return connection.execute(
                f"""
                SELECT
                    l.id,
                    c.book_id,
                    l.copy_id,
                    b.title AS book_title,
                    l.member_id,
                    m.name AS member_name,
                    l.checkout_date,
                    l.due_date,
                    l.return_date
                FROM loans AS l
                JOIN book_copies AS c ON c.id = l.copy_id
                JOIN books AS b ON b.id = c.book_id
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
