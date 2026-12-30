"""Checks for docs/specs/010-authors.md."""

import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from library_management import database
from library_management.accounts import Accounts
from library_management.authors import split_authors
from library_management.books import BookRepository
from library_management.database import connection_scope
from library_management.loans import LoanRepository
from library_management.members import MemberRepository


def query(path, sql):
    with connection_scope(path) as connection:
        return [tuple(row) for row in connection.execute(sql)]


class AuthorTests(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.path = Path(temp_dir.name) / "library.db"
        self.books = BookRepository(self.path)

    def authors(self):
        return [name for name, in query(self.path, "SELECT name FROM authors ORDER BY name")]

    def test_authors_have_their_own_tables(self):
        """AU-01"""
        columns = {table: {row[1] for row in query(self.path, f"PRAGMA table_info({table})")}
                   for table in ("books", "authors", "book_authors")}
        self.assertNotIn("author", columns["books"])
        self.assertEqual(columns["authors"], {"id", "name"})
        self.assertEqual(columns["book_authors"], {"book_id", "author_id", "position"})
        self.books.add_book("Mắt biếc", "Nguyễn Nhật Ánh")
        for statement in ("INSERT INTO authors (name) VALUES ('Nguyễn Nhật Ánh')",
                          "INSERT INTO book_authors VALUES (1, 1, 2)",
                          "INSERT INTO book_authors VALUES (1, 99, 2)"):
            with self.subTest(statement=statement), self.assertRaises(sqlite3.IntegrityError):
                query(self.path, statement)

    def test_names_are_split_at_separators_but_not_suffixes(self):
        """AU-02, AU-03, AU-06"""
        for text, names in (
            ("Tô Hoài", ["Tô Hoài"]),
            ("David Thomas, Andrew Hunt", ["David Thomas", "Andrew Hunt"]),
            (" B  C ;A,, ", ["B C", "A"]),
            ("Frederick P. Brooks, Jr.", ["Frederick P. Brooks, Jr."]),
            ("A B, III; C D, sr, E F", ["A B, III", "C D, sr", "E F"]),
            (" ,; ", []),
        ):
            with self.subTest(text=text):
                self.assertEqual(split_authors(text), names)
        for text in ("", " ", ",;"):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, "tác giả"):
                self.books.add_book("Book", text)
        self.assertEqual(self.books.list_books(), [])

    def test_order_is_kept_and_repeats_are_ignored(self):
        """AU-02, AU-05"""
        book = self.books.add_book("Book", "Zoe, An, zoe, Bình, AN")
        self.assertEqual(self.books.get_book(book).author, "Zoe, An, Bình")
        self.assertEqual(query(self.path, "SELECT position FROM book_authors ORDER BY 1"),
                         [(1,), (2,), (3,)])

    def test_stored_author_is_reused(self):
        """AU-04"""
        self.books.add_book("Mắt biếc", "Nguyễn Nhật Ánh")
        second = self.books.add_book("Khác", "Tô Hoài, NGUYỄN  nhật ánh")
        self.assertEqual(self.authors(), ["Nguyễn Nhật Ánh", "Tô Hoài"])
        self.assertEqual(self.books.get_book(second).author, "Tô Hoài, Nguyễn Nhật Ánh")

    def test_search_finds_any_author(self):
        """AU-07"""
        book = self.books.add_book("The Pragmatic Programmer", "David Thomas, Andrew Hunt")
        self.books.add_book("Mắt biếc", "Nguyễn Nhật Ánh")
        for term in ("david", "HUNT", "andrew h"):
            with self.subTest(term=term):
                found = self.books.list_books(term)
                self.assertEqual([(b.id, b.author) for b in found],
                                 [(book, "David Thomas, Andrew Hunt")])

    def test_edit_replaces_authors_of_one_book(self):
        """AU-08, AU-10"""
        first = self.books.add_book("One", "An, Bình")
        second = self.books.add_book("Two", "An")
        self.assertTrue(self.books.update_book(first, "One", "Chi, Bình"))
        self.assertEqual([b.author for b in self.books.list_books()], ["Chi, Bình", "An"])
        self.books.update_book(second, "Two", "Bình")
        self.assertEqual(self.authors(), ["Bình", "Chi"])
        self.assertFalse(self.books.update_book(99, "Missing", "Dung"))
        self.assertEqual(self.authors(), ["Bình", "Chi"])

    def test_correcting_letter_case_reaches_every_book(self):
        """AU-09"""
        first = self.books.add_book("One", "nguyễn nhật ánh")
        self.books.add_book("Two", "nguyễn nhật ánh, Tô Hoài")
        self.books.update_book(first, "One", "Nguyễn Nhật Ánh")
        self.assertEqual([b.author for b in self.books.list_books()],
                         ["Nguyễn Nhật Ánh", "Nguyễn Nhật Ánh, Tô Hoài"])
        # Adding a stored author to another book is not a correction.
        self.books.update_book(first, "One", "Nguyễn Nhật Ánh, tô hoài")
        self.assertEqual(self.authors(), ["Nguyễn Nhật Ánh", "Tô Hoài"])

    def test_deleting_a_book_removes_only_unused_authors(self):
        """AU-10"""
        first = self.books.add_book("One", "An, Bình")
        lent = self.books.add_book("Two", "Bình, Chi")
        loans = LoanRepository(self.path)
        loans.borrow_book(lent, MemberRepository(self.path).add_member("Reader"), date.today())
        self.assertTrue(self.books.delete_book(first))
        self.assertEqual(self.authors(), ["Bình", "Chi"])
        with self.assertRaisesRegex(ValueError, "lịch sử mượn"):
            self.books.delete_book(lent)
        self.assertEqual(self.books.get_book(lent).author, "Bình, Chi")

    def test_refused_isbn_adds_no_author(self):
        """AU-10, NF-02"""
        self.books.add_book("One", "An", "111")
        with self.assertRaisesRegex(ValueError, "ISBN"):
            self.books.add_book("Two", "Bình", "111")
        self.assertEqual(self.authors(), ["An"])


class AuthorUpgradeTests(unittest.TestCase):
    BOOKS = (
        (1, "Mắt biếc", "Nguyễn Nhật Ánh", ""),
        (3, "The Pragmatic Programmer", "David Thomas, Andrew Hunt", "9780135957059"),
        (4, "Khác", "NGUYỄN NHẬT ÁNH; Andrew Hunt", None),
        (6, "Design Patterns", "Erich Gamma et al.", "9780201633610"),
        (7, "The Mythical Man-Month", "Frederick P. Brooks, Jr.", ""),
        (9, "Odd", ",", ""),
    )

    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.path = Path(temp_dir.name) / "library.db"
        self.backup = self.path.with_name("library-before-authors.db")
        accounts = Accounts(self.path)
        accounts.register("Admin", "admin@example.org", "test-password", admin=True)
        accounts.register("Reader", "reader@example.org", "test-password")
        with connection_scope(self.path) as connection:
            # The books table as the version with copies created it.
            connection.executescript("""
                DROP TABLE book_authors;
                DROP TABLE authors;
                DROP TABLE books;
                CREATE TABLE books (
                    id INTEGER PRIMARY KEY,
                    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
                    author TEXT NOT NULL CHECK (length(trim(author)) > 0),
                    isbn TEXT,
                    category TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE INDEX idx_books_title ON books(title);
                CREATE INDEX idx_books_author ON books(author);
            """)
            connection.execute(database.UNIQUE_ISBN)
            connection.executemany(
                "INSERT INTO books (id, title, author, isbn) VALUES (?, ?, ?, ?)", self.BOOKS)
            connection.executemany("INSERT INTO book_copies VALUES (?, ?)",
                                   [(10 + book[0], book[0]) for book in self.BOOKS])
            connection.execute("INSERT INTO loans VALUES (5, 13, 1, '2026-12-01', '2026-12-15', NULL)")
        self.kept = self.read_kept()

    def read_kept(self):
        return [query(self.path, sql) for sql in (
            "SELECT id, title, isbn, category, created_at, updated_at FROM books ORDER BY id",
            "SELECT * FROM book_copies ORDER BY id", "SELECT * FROM loans",
            "SELECT * FROM members", "SELECT * FROM accounts")]

    def test_upgrade_splits_authors_and_keeps_everything_else(self):
        """MA-01"""
        books = BookRepository(self.path)
        self.assertEqual({b.id: b.author for b in books.list_books()}, {
            1: "Nguyễn Nhật Ánh", 3: "David Thomas, Andrew Hunt",
            4: "Nguyễn Nhật Ánh, Andrew Hunt", 6: "Erich Gamma et al.",
            7: "Frederick P. Brooks, Jr.", 9: ",",
        })
        self.assertEqual(query(self.path, "SELECT COUNT(*) FROM authors"), [(6,)])
        self.assertEqual(self.read_kept(), self.kept)
        self.assertEqual(query(self.path, "PRAGMA foreign_key_check"), [])
        self.assertEqual(query(self.path, "PRAGMA integrity_check"), [("ok",)])
        books.update_book(6, "Design Patterns", "Erich Gamma, Richard Helm", "9780201633610")
        self.assertEqual(books.get_book(6).author, "Erich Gamma, Richard Helm")
        with self.assertRaisesRegex(ValueError, "ISBN"):
            books.add_book("New", "An", "978-0201633610")

    def test_upgrade_saves_the_old_library_once(self):
        """MA-02"""
        BookRepository(self.path)
        self.assertEqual(query(self.backup, "SELECT id, title, author, isbn FROM books ORDER BY id"),
                         list(self.BOOKS))
        self.backup.unlink()
        BookRepository(self.path)
        self.assertFalse(self.backup.exists())

    def test_failed_upgrade_leaves_the_library_unchanged(self):
        """MA-02"""
        with patch.object(database, "link_authors", side_effect=RuntimeError):
            with self.assertRaises(RuntimeError):
                BookRepository(self.path)
        self.assertEqual(query(self.path, "SELECT id, title, author, isbn FROM books ORDER BY id"),
                         list(self.BOOKS))
        self.assertEqual(query(self.path, "PRAGMA table_info(authors)"), [])
        self.assertEqual(self.read_kept(), self.kept)
        self.assertEqual(len(BookRepository(self.path).list_books()), 6)


if __name__ == "__main__":
    unittest.main()
