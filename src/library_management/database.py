"""SQLite schema, upgrade of older libraries, per-user paths, and connection helpers."""

import os
import sqlite3
import unicodedata
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


def default_database_path() -> Path:
    """Return a per-user location for the persistent library database."""
    app_data = os.environ.get("LOCALAPPDATA")
    if app_data:
        return Path(app_data) / "LibraryManagementSystem" / "library.db"
    return Path.home() / ".library_management" / "library.db"


def search_key(value: str | None) -> str | None:
    """Fold text for case-insensitive search, including Vietnamese letters.

    SQLite's LIKE and NOCASE only fold ASCII. Normalizing also matches composed
    and decomposed forms of the same accented letter. Accents stay significant.
    """
    if value is None:
        return None
    folded = unicodedata.normalize("NFC", value).casefold()
    return unicodedata.normalize("NFC", folded)


def connect(database_path: str | Path) -> sqlite3.Connection:
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.create_function("search_key", 1, search_key, deterministic=True)
    return connection


@contextmanager
def connection_scope(database_path: str | Path) -> Iterator[sqlite3.Connection]:
    connection = connect(database_path)
    try:
        with connection:
            yield connection
    finally:
        connection.close()


# An ISBN identifies one book however it is punctuated. Blank ISBNs may repeat.
ISBN_KEY = "upper(replace(replace(trim(isbn), '-', ''), ' ', ''))"
UNIQUE_ISBN = f"""
    CREATE UNIQUE INDEX IF NOT EXISTS idx_books_unique_isbn ON books({ISBN_KEY})
    WHERE {ISBN_KEY} <> ''
"""


def _lends_books_directly(path: Path) -> bool:
    """Tell whether this library predates book_copies, when each book row was one copy."""
    with connection_scope(path) as connection:
        return any(row["name"] == "book_id"
                   for row in connection.execute("PRAGMA table_info(loans)"))


def _separate_copies(path: Path) -> None:
    """Turn each old book row into a copy with the same ID, then combine repeated books."""
    with connection_scope(path) as connection:
        connection.execute("BEGIN IMMEDIATE")
        if not _lends_books_directly(path):
            return  # Another window converted it while this one waited.

        backup_path = path.with_name(f"{path.stem}-before-copies{path.suffix}")
        source, backup = connect(path), connect(backup_path)
        try:
            source.backup(backup)
        finally:
            backup.close()
            source.close()

        connection.execute("""
            CREATE TABLE book_copies (
                id INTEGER PRIMARY KEY,
                book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE RESTRICT
            )
        """)
        connection.execute("""
            CREATE TABLE new_loans (
                id INTEGER PRIMARY KEY,
                copy_id INTEGER NOT NULL REFERENCES book_copies(id) ON DELETE RESTRICT,
                member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE RESTRICT,
                checkout_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                return_date TEXT,
                CHECK (due_date >= checkout_date),
                CHECK (return_date IS NULL OR return_date >= checkout_date)
            )
        """)

        books: dict[tuple, int] = {}
        isbns: set[str] = set()
        repeated = []
        rows = connection.execute(
            f"SELECT id, title, author, {ISBN_KEY} AS isbn FROM books ORDER BY id"
        ).fetchall()
        for row in rows:
            isbn = row["isbn"] or ""
            key = (search_key(row["title"].strip()), search_key(row["author"].strip()), isbn)
            if key in books:
                repeated.append((row["id"],))
            else:
                books[key] = row["id"]
                if isbn and isbn in isbns:
                    connection.execute("UPDATE books SET isbn = '' WHERE id = ?", (row["id"],))
                isbns.add(isbn)
            connection.execute("INSERT INTO book_copies VALUES (?, ?)", (row["id"], books[key]))

        connection.execute("""
            INSERT INTO new_loans
            SELECT id, book_id, member_id, checkout_date, due_date, return_date FROM loans
        """)
        connection.execute("DROP TABLE loans")
        connection.execute("ALTER TABLE new_loans RENAME TO loans")
        connection.executemany("DELETE FROM books WHERE id = ?", repeated)
        connection.execute("DROP INDEX IF EXISTS idx_books_isbn")
        connection.execute(UNIQUE_ISBN)


def initialize_database(database_path: str | Path) -> None:
    path = Path(database_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if _lends_books_directly(path):
        _separate_copies(path)
    with connection_scope(path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS books (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL CHECK (length(trim(title)) > 0),
                author TEXT NOT NULL CHECK (length(trim(author)) > 0),
                isbn TEXT,
                category TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_books_title ON books(title);
            CREATE INDEX IF NOT EXISTS idx_books_author ON books(author);

            CREATE TABLE IF NOT EXISTS book_copies (
                id INTEGER PRIMARY KEY,
                book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE RESTRICT
            );

            CREATE INDEX IF NOT EXISTS idx_book_copies_book_id ON book_copies(book_id);

            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL CHECK (length(trim(name)) > 0),
                email TEXT,
                phone TEXT,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS accounts (
                email TEXT PRIMARY KEY NOT NULL,
                name TEXT NOT NULL,
                salt BLOB NOT NULL,
                digest BLOB NOT NULL,
                role TEXT NOT NULL CHECK (role IN ('admin', 'reader')),
                member_id INTEGER UNIQUE REFERENCES members(id) ON DELETE RESTRICT,
                CHECK ((role = 'reader') = (member_id IS NOT NULL))
            );

            CREATE TABLE IF NOT EXISTS loans (
                id INTEGER PRIMARY KEY,
                copy_id INTEGER NOT NULL REFERENCES book_copies(id) ON DELETE RESTRICT,
                member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE RESTRICT,
                checkout_date TEXT NOT NULL,
                due_date TEXT NOT NULL,
                return_date TEXT,
                CHECK (due_date >= checkout_date),
                CHECK (return_date IS NULL OR return_date >= checkout_date)
            );

            CREATE INDEX IF NOT EXISTS idx_loans_copy_id ON loans(copy_id);
            CREATE INDEX IF NOT EXISTS idx_loans_member_id ON loans(member_id);
            CREATE INDEX IF NOT EXISTS idx_loans_due_date ON loans(due_date);
            """
        )
        connection.execute(UNIQUE_ISBN)
