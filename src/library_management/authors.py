"""Author names: reading them from one line of text and linking them to books."""

import re
import sqlite3
from typing import Iterable

NAME_SUFFIXES = {"jr", "sr", "ii", "iii", "iv"}


def split_authors(text: str) -> list[str]:
    """Split names at commas and semicolons, keeping "Brooks, Jr." as one name."""
    names: list[str] = []
    for part in re.split("[,;]", text):
        name = " ".join(part.split())
        if names and name.rstrip(".").lower() in NAME_SUFFIXES:
            names[-1] += f", {name}"
        elif name:
            names.append(name)
    return names


def link_authors(connection: sqlite3.Connection, book_id: int, names: Iterable[str]) -> None:
    """Replace the authors of a book, reusing stored authors.

    A stored name keeps its spelling unless the author was already on this book.
    Then a different letter case is a correction, and every book shows it.
    """
    previous = {row["author_id"] for row in connection.execute(
        "SELECT author_id FROM book_authors WHERE book_id = ?", (book_id,))}
    connection.execute("DELETE FROM book_authors WHERE book_id = ?", (book_id,))
    linked: list[int] = []
    for name in names:
        stored = connection.execute(
            "SELECT id, name FROM authors WHERE search_key(name) = search_key(?)", (name,)
        ).fetchone()
        if stored is None:
            author_id = connection.execute(
                "INSERT INTO authors (name) VALUES (?)", (name,)).lastrowid
        else:
            author_id = stored["id"]
            if author_id in linked:
                continue
            if author_id in previous and stored["name"] != name:
                connection.execute("UPDATE authors SET name = ? WHERE id = ?", (name, author_id))
        linked.append(author_id)
        connection.execute("INSERT INTO book_authors (book_id, author_id, position) VALUES (?, ?, ?)",
                           (book_id, author_id, len(linked)))
    delete_unused_authors(connection)


def delete_unused_authors(connection: sqlite3.Connection) -> None:
    connection.execute("DELETE FROM authors WHERE id NOT IN (SELECT author_id FROM book_authors)")
