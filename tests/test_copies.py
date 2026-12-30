"""Checks for docs/specs/009-book-copies-3nf.md."""

import sqlite3
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from library_management import database
from library_management.accounts import Accounts
from library_management.books import BookRepository
from library_management.database import connection_scope
from library_management.loans import LoanRepository
from library_management.members import MemberRepository

# The books and loans tables as the version before spec 009 created them.
OLD_TABLES = """
    CREATE TABLE books (
        id INTEGER PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL,
        isbn TEXT, category TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );
    CREATE INDEX idx_books_title ON books(title);
    CREATE INDEX idx_books_author ON books(author);
    CREATE INDEX idx_books_isbn ON books(isbn);
    CREATE TABLE loans (
        id INTEGER PRIMARY KEY,
        book_id INTEGER NOT NULL REFERENCES books(id) ON DELETE RESTRICT,
        member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE RESTRICT,
        checkout_date TEXT NOT NULL, due_date TEXT NOT NULL, return_date TEXT,
        CHECK (due_date >= checkout_date),
        CHECK (return_date IS NULL OR return_date >= checkout_date)
    );
    CREATE INDEX idx_loans_book_id ON loans(book_id);
    CREATE INDEX idx_loans_member_id ON loans(member_id);
    CREATE INDEX idx_loans_due_date ON loans(due_date);
"""


def query(path, sql):
    with connection_scope(path) as connection:
        return [tuple(row) for row in connection.execute(sql)]


class CopyTests(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.path = Path(temp_dir.name) / "library.db"
        self.books = BookRepository(self.path)
        self.members = MemberRepository(self.path)
        self.loans = LoanRepository(self.path)

    def copy_ids(self, book_id):
        return [copy["id"] for copy in self.books.list_copies(book_id)]

    def test_book_details_are_stored_once(self):
        """NF-01"""
        columns = {
            table: {row[1] for row in query(self.path, f"PRAGMA table_info({table})")}
            for table in ("books", "book_copies", "loans", "members", "accounts")
        }
        self.assertEqual(columns["book_copies"], {"id", "book_id"})
        self.assertEqual(
            columns["loans"],
            {"id", "copy_id", "member_id", "checkout_date", "due_date", "return_date"},
        )
        for column in ("title", "isbn", "category"):
            self.assertEqual([t for t, names in columns.items() if column in names], ["books"])

    def test_isbn_identifies_one_book(self):
        """NF-02"""
        self.books.add_book("Clean Code", "Robert Martin", "978-0-13-235088-X")
        other = self.books.add_book("Refactoring", "Martin Fowler", "111")
        for isbn in ("978013235088x", " 978 0132 35088 X "):
            with self.subTest(isbn=isbn):
                with self.assertRaisesRegex(ValueError, "Các cuốn"):
                    self.books.add_book("Copy", "Someone", isbn)
                with self.assertRaisesRegex(ValueError, "ISBN"):
                    self.books.update_book(other, "Refactoring", "Martin Fowler", isbn)
        self.assertEqual([book.isbn for book in self.books.list_books()],
                         ["978-0-13-235088-X", "111"])
        self.assertEqual(query(self.path, "SELECT COUNT(*) FROM book_copies"), [(2,)])
        self.assertTrue(self.books.update_book(other, "Refactoring 2", "Martin Fowler", "111"))
        for isbn in ("", " ", "-", ""):
            self.books.add_book("No ISBN", "Author", isbn)
        self.assertEqual(len(self.books.list_books()), 6)

    def test_one_edit_reaches_every_copy_and_loan(self):
        """NF-03"""
        book = self.books.add_book("Wrong", "Author", copies=2)
        member = self.members.add_member("An")
        for copy in self.copy_ids(book):
            self.loans.checkout_copy(copy, member, date.today())
        self.books.update_book(book, "Right", "Author")
        self.assertEqual([loan["book_title"] for loan in self.loans.list_loans()], ["Right"] * 2)

    def test_number_of_copies(self):
        """CP-01"""
        for count in (0, -1, 101):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, "1 đến 100"):
                self.books.add_book("Book", "Author", copies=count)
        self.assertEqual(self.books.list_books(), [])
        book = self.books.add_book("Book", "Author", copies=100)
        self.assertEqual(self.books.get_book(book).copies, 100)

    def test_add_and_delete_copies(self):
        """CP-04, CP-05"""
        book = self.books.add_book("Book", "Author")
        first = self.copy_ids(book)[0]
        with self.assertRaisesRegex(ValueError, "cuốn cuối cùng"):
            self.books.delete_copy(first)
        second = self.books.add_copy(book)
        self.loans.return_loan(
            self.loans.checkout_copy(second, self.members.add_member("An"), date.today()))
        with self.assertRaisesRegex(ValueError, "lịch sử mượn"):
            self.books.delete_copy(second)
        self.books.delete_copy(first)
        self.assertEqual(self.copy_ids(book), [second])
        for action in (self.books.add_copy, self.books.delete_copy):
            with self.assertRaisesRegex(ValueError, "không còn tồn tại"):
                action(999)

    def test_delete_book_with_copies(self):
        """CP-06"""
        book = self.books.add_book("Book", "Author", copies=2)
        kept = self.books.add_book("Lent", "Author", copies=2)
        self.loans.return_loan(self.loans.checkout_copy(
            self.copy_ids(kept)[1], self.members.add_member("An"), date.today()))
        self.assertTrue(self.books.delete_book(book))
        with self.assertRaisesRegex(ValueError, "lịch sử mượn"):
            self.books.delete_book(kept)
        self.assertEqual([(b.id, b.copies) for b in self.books.list_books()], [(kept, 2)])
        self.assertEqual(query(self.path, "SELECT COUNT(*) FROM book_copies"), [(2,)])

    def test_desk_lends_the_copy_with_the_given_code(self):
        """CP-07"""
        first, second = self.copy_ids(self.books.add_book("Book", "Author", copies=2))
        member = self.members.add_member("An")
        self.loans.checkout_copy(first, member, date.today())
        self.loans.checkout_copy(second, member, date.today())
        with self.assertRaisesRegex(ValueError, "đang được mượn"):
            self.loans.checkout_copy(second, member, date.today())
        with self.assertRaisesRegex(ValueError, "Không tìm thấy cuốn sách"):
            self.loans.checkout_copy(999, member, date.today())
        # Returning one copy leaves the other copy's loan open.
        self.assertTrue(self.loans.return_copy(first))
        self.assertEqual([loan["return_date"] is None for loan in self.loans.list_loans()],
                         [True, False])

    def test_reader_gets_the_lowest_free_copy(self):
        """CP-08"""
        book = self.books.add_book("Book", "Author", copies=3)
        copies = self.copy_ids(book)
        an, binh, chi, dung = (self.members.add_member(n) for n in ("An", "Bình", "Chi", "Dung"))
        self.loans.checkout_copy(copies[0], an, date.today())
        loan = self.loans.borrow_book(book, binh, date.today())
        self.assertEqual(self.loans.get_loan(loan)["copy_id"], copies[1])
        with self.assertRaisesRegex(ValueError, "đang mượn sách này"):
            self.loans.borrow_book(book, binh, date.today())
        self.loans.borrow_book(book, chi, date.today())
        for missing in (book, 999):
            with self.assertRaisesRegex(ValueError, "không còn cuốn nào"):
                self.loans.borrow_book(missing, dung, date.today())
        self.assertEqual(len(self.loans.list_loans()), 3)
        self.loans.return_loan(loan)
        self.loans.borrow_book(book, binh, date.today())


class UpgradeTests(unittest.TestCase):
    BOOKS = (
        (1, "Mắt biếc", "Nguyễn Nhật Ánh", "", "Văn học"),
        (2, "Clean Code", "Robert Martin", "978-0132350884", "Software"),
        (4, "MẮT BIẾC", "Nguyễn Nhật Ánh ", None, "Khác"),
        (5, "clean code", "Robert Martin", "9780132350884", ""),
        (7, "Wrong ISBN", "Somebody", "9780132350884", "Khác"),
    )
    LOANS = (
        (3, 4, 1, "2026-12-01", "2026-12-15", "2026-12-10"),
        (5, 4, 1, "2026-12-20", "2027-01-03", None),
        (8, 7, 2, "2026-11-01", "2026-11-15", None),
    )

    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.path = Path(temp_dir.name) / "library.db"
        self.backup = Path(temp_dir.name) / "library-before-copies.db"
        accounts = Accounts(self.path)
        accounts.register("Admin", "admin@example.org", "test-password", admin=True)
        accounts.register("Reader", "reader@example.org", "test-password")
        MemberRepository(self.path).add_member("Bình", phone="0900 000 001")
        with connection_scope(self.path) as connection:
            connection.executescript(
                "DROP TABLE loans; DROP TABLE book_copies; DROP TABLE book_authors;"
                "DROP TABLE authors; DROP TABLE books;" + OLD_TABLES)
            connection.executemany(
                "INSERT INTO books (id, title, author, isbn, category) VALUES (?, ?, ?, ?, ?)",
                self.BOOKS)
            connection.executemany("INSERT INTO loans VALUES (?, ?, ?, ?, ?, ?)", self.LOANS)
        self.people = self.read_people()

    def read_people(self):
        return [query(self.path, f"SELECT * FROM {table}") for table in ("members", "accounts")]

    def test_upgrade_keeps_codes_loans_and_accounts(self):
        """MG-01, MG-02, MG-03"""
        books = BookRepository(self.path)
        self.assertEqual(
            [(b.id, b.title, b.isbn, b.category, b.copies, b.available) for b in books.list_books()],
            [(1, "Mắt biếc", "", "Văn học", 2, 1),
             (2, "Clean Code", "978-0132350884", "Software", 2, 2),
             (7, "Wrong ISBN", "", "Khác", 1, 0)],
        )
        self.assertEqual(query(self.path, "SELECT id, book_id FROM book_copies ORDER BY id"),
                         [(1, 1), (2, 2), (4, 1), (5, 2), (7, 7)])
        self.assertEqual(query(self.path, "SELECT * FROM loans ORDER BY id"), list(self.LOANS))
        self.assertEqual(self.read_people(), self.people)
        self.assertEqual(query(self.path, "PRAGMA foreign_key_check"), [])
        Accounts(self.path).login("reader@example.org", "test-password")
        with self.assertRaisesRegex(ValueError, "ISBN"):
            books.add_book("New", "Author", "978-0132350884")
        with self.assertRaisesRegex(ValueError, "lịch sử mượn"):
            books.delete_book(7)

    def test_upgraded_library_has_the_same_tables_as_a_new_one(self):
        """MG-01"""
        new = self.path.with_name("new.db")
        BookRepository(new)
        BookRepository(self.path)
        for table in ("books", "book_copies", "loans", "authors", "book_authors"):
            for pragma in ("table_info", "foreign_key_list"):
                sql = f"PRAGMA {pragma}({table})"
                self.assertEqual(query(self.path, sql), query(new, sql))
        indexes = "SELECT name FROM sqlite_master WHERE type = 'index' ORDER BY name"
        self.assertEqual(query(self.path, indexes), query(new, indexes))

    def test_upgrade_saves_the_old_library_once(self):
        """MG-04, MA-03"""
        BookRepository(self.path)
        # The second step saves the library after copies were separated, before authors.
        between = self.path.with_name("library-before-authors.db")
        self.assertEqual(query(between, "SELECT id, author FROM books ORDER BY id"),
                         [(1, "Nguyễn Nhật Ánh"), (2, "Robert Martin"), (7, "Somebody")])
        self.assertEqual(len(query(between, "SELECT id FROM book_copies")), 5)
        old = query(self.backup, "SELECT id, title, author, isbn, category FROM books ORDER BY id")
        self.assertEqual(old, list(self.BOOKS))
        self.assertEqual(query(self.backup, "SELECT * FROM loans ORDER BY id"), list(self.LOANS))
        self.backup.unlink()
        LoanRepository(self.path)
        self.assertFalse(self.backup.exists())

    def test_failed_upgrade_leaves_the_library_unchanged(self):
        """MG-04"""
        with patch.object(database, "UNIQUE_ISBN", "not SQL"):
            with self.assertRaises(sqlite3.OperationalError):
                BookRepository(self.path)
        self.assertEqual(query(self.path, "SELECT * FROM loans ORDER BY id"), list(self.LOANS))
        self.assertEqual(len(query(self.path, "SELECT id FROM books")), 5)
        self.assertEqual(query(self.path, "PRAGMA table_info(book_copies)"), [])
        BookRepository(self.path)
        self.assertEqual(len(query(self.path, "SELECT id FROM books")), 3)


if __name__ == "__main__":
    unittest.main()
