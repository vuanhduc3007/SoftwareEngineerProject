"""SQLite-backed catalog: books, their physical copies, and search."""

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

from .authors import delete_unused_authors, link_authors, split_authors
from .database import connection_scope, initialize_database, search_key


@dataclass(frozen=True)
class Book:
    id: int
    title: str
    author: str
    isbn: str
    category: str
    copies: int
    available: int


SELECT_BOOKS = """
    SELECT id, title, isbn, category,
        (SELECT group_concat(name, ', ') FROM (
            SELECT a.name FROM book_authors AS ba JOIN authors AS a ON a.id = ba.author_id
            WHERE ba.book_id = books.id ORDER BY ba.position)) AS author,
        (SELECT COUNT(*) FROM book_copies WHERE book_id = books.id) AS copies,
        (SELECT COUNT(*) FROM book_copies AS c WHERE c.book_id = books.id AND NOT EXISTS (
            SELECT 1 FROM loans WHERE copy_id = c.id AND return_date IS NULL)) AS available
    FROM books
"""


class BookRepository:
    def __init__(self, database_path: str | Path):
        self.database_path = Path(database_path)
        initialize_database(self.database_path)

    @staticmethod
    def _clean_required(value: str, field: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError(f"Hãy nhập {field}.")
        return cleaned

    @staticmethod
    def _clean_authors(value: str) -> list[str]:
        names = split_authors(value)
        if not names:
            raise ValueError("Hãy nhập tác giả.")
        return names

    @classmethod
    def _clean_optional(cls, value: str | None) -> str:
        return (value or "").strip()

    @staticmethod
    def _book_from_row(row: sqlite3.Row) -> Book:
        return Book(
            id=row["id"],
            title=row["title"],
            author=row["author"],
            isbn=row["isbn"] or "",
            category=row["category"] or "",
            copies=row["copies"],
            available=row["available"],
        )

    def list_books(self, search: str = "") -> list[Book]:
        term = search.strip()
        with connection_scope(self.database_path) as connection:
            if term:
                key = search_key(term)
                rows = connection.execute(
                    f"""
                    {SELECT_BOOKS}
                    WHERE instr(search_key(title), ?)
                       OR instr(search_key(author), ?)
                       OR instr(search_key(isbn), ?)
                       OR instr(search_key(category), ?)
                    ORDER BY id
                    """,
                    (key, key, key, key),
                ).fetchall()
            else:
                rows = connection.execute(f"{SELECT_BOOKS} ORDER BY id").fetchall()
        return [self._book_from_row(row) for row in rows]

    def get_book(self, book_id: int) -> Book | None:
        with connection_scope(self.database_path) as connection:
            row = connection.execute(f"{SELECT_BOOKS} WHERE id = ?", (book_id,)).fetchone()
        return self._book_from_row(row) if row else None

    @contextmanager
    def _write(self) -> Iterator[sqlite3.Connection]:
        """Save a book. Its values are already checked, so only the ISBN can conflict."""
        try:
            with connection_scope(self.database_path) as connection:
                yield connection
        except sqlite3.IntegrityError as error:
            raise ValueError(
                "ISBN này đã có trong danh mục. Nếu thư viện có thêm cuốn, "
                "hãy chọn sách đó rồi mở Các cuốn."
            ) from error

    def add_book(
        self, title: str, author: str, isbn: str = "", category: str = "", copies: int = 1
    ) -> int:
        cleaned_title = self._clean_required(title, "tên sách")
        authors = self._clean_authors(author)
        if not 1 <= copies <= 100:
            raise ValueError("Số cuốn phải từ 1 đến 100.")
        with self._write() as connection:
            book_id = connection.execute(
                "INSERT INTO books (title, isbn, category) VALUES (?, ?, ?)",
                (
                    cleaned_title,
                    self._clean_optional(isbn),
                    self._clean_optional(category),
                ),
            ).lastrowid
            connection.executemany(
                "INSERT INTO book_copies (book_id) VALUES (?)", [(book_id,)] * copies
            )
            link_authors(connection, book_id, authors)
        return book_id

    def update_book(
        self,
        book_id: int,
        title: str,
        author: str,
        isbn: str = "",
        category: str = "",
    ) -> bool:
        cleaned_title = self._clean_required(title, "tên sách")
        authors = self._clean_authors(author)
        with self._write() as connection:
            cursor = connection.execute(
                """
                UPDATE books
                SET title = ?, isbn = ?, category = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (
                    cleaned_title,
                    self._clean_optional(isbn),
                    self._clean_optional(category),
                    book_id,
                ),
            )
            if cursor.rowcount:
                link_authors(connection, book_id, authors)
        return cursor.rowcount > 0

    def delete_book(self, book_id: int) -> bool:
        """Delete a book and its copies. Raises ValueError if any copy has loan history."""
        try:
            with connection_scope(self.database_path) as connection:
                connection.execute("DELETE FROM book_copies WHERE book_id = ?", (book_id,))
                connection.execute("DELETE FROM book_authors WHERE book_id = ?", (book_id,))
                cursor = connection.execute("DELETE FROM books WHERE id = ?", (book_id,))
                delete_unused_authors(connection)
        except sqlite3.IntegrityError as error:
            raise ValueError("Sách này có lịch sử mượn nên không thể xóa.") from error
        return cursor.rowcount > 0

    def list_copies(self, book_id: int) -> list[sqlite3.Row]:
        """Return each copy with its open loan. Borrower and dates are None when it is free."""
        with connection_scope(self.database_path) as connection:
            return connection.execute(
                """
                SELECT c.id, m.name AS member_name, l.due_date, l.return_date
                FROM book_copies AS c
                LEFT JOIN loans AS l ON l.copy_id = c.id AND l.return_date IS NULL
                LEFT JOIN members AS m ON m.id = l.member_id
                WHERE c.book_id = ?
                ORDER BY c.id
                """,
                (book_id,),
            ).fetchall()

    def add_copy(self, book_id: int) -> int:
        try:
            with connection_scope(self.database_path) as connection:
                return connection.execute(
                    "INSERT INTO book_copies (book_id) VALUES (?)", (book_id,)
                ).lastrowid
        except sqlite3.IntegrityError as error:
            raise ValueError("Sách đã chọn không còn tồn tại.") from error

    def delete_copy(self, copy_id: int) -> None:
        try:
            with connection_scope(self.database_path) as connection:
                connection.execute("BEGIN IMMEDIATE")
                copies = connection.execute(
                    """
                    SELECT COUNT(*) FROM book_copies
                    WHERE book_id = (SELECT book_id FROM book_copies WHERE id = ?)
                    """,
                    (copy_id,),
                ).fetchone()[0]
                if copies == 0:
                    raise ValueError("Cuốn sách đã chọn không còn tồn tại.")
                if copies == 1:
                    raise ValueError(
                        "Đây là cuốn cuối cùng. Nếu thư viện không còn sách này, hãy xóa cả sách."
                    )
                connection.execute("DELETE FROM book_copies WHERE id = ?", (copy_id,))
        except sqlite3.IntegrityError as error:
            raise ValueError("Cuốn sách này có lịch sử mượn nên không thể xóa.") from error
