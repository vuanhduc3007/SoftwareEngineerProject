import tempfile
import unittest
from pathlib import Path

from library_management.accounts import Accounts
from library_management.books import BookRepository
from library_management.loans import LoanRepository
from library_management.members import MemberRepository
from library_management.sample_data import BOOKS, MEMBERS, add_sample_data


class SampleDataTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "library.db"

    def test_fills_empty_library_and_keeps_accounts(self):
        """SD-01"""
        accounts = Accounts(self.path)
        accounts.register("Admin", "admin@example.org", "test-password", admin=True)

        self.assertEqual(add_sample_data(self.path), (20, 10))

        self.assertEqual(len(BookRepository(self.path).list_books()), 20)
        self.assertEqual(len(MemberRepository(self.path).list_members()), 10)
        self.assertEqual(LoanRepository(self.path).list_loans(), [])
        accounts.login("admin@example.org", "test-password")

    def test_changes_nothing_when_a_book_or_member_exists(self):
        """SD-02"""
        for name in ("book", "member"):
            with self.subTest(existing=name):
                path = Path(self.temp_dir.name) / f"{name}.db"
                books, members = BookRepository(path), MemberRepository(path)
                if name == "book":
                    books.add_book("Existing", "Author")
                else:
                    members.add_member("Existing")
                with self.assertRaisesRegex(ValueError, "Không thêm dữ liệu nào"):
                    add_sample_data(path)
                self.assertEqual(len(books.list_books()) + len(members.list_members()), 1)

    def test_sample_books_name_every_author(self):
        """SD-04"""
        add_sample_data(self.path)
        authors = {book.title: book.author for book in BookRepository(self.path).list_books()}
        self.assertEqual(authors["The Pragmatic Programmer"], "David Thomas, Andrew Hunt")
        self.assertEqual(authors["Design Patterns"].count(","), 3)
        self.assertFalse([name for name in authors.values() if "et al" in name])

    def test_sample_records_are_placeholders_with_valid_isbns(self):
        """SD-03"""
        for _name, email, phone in MEMBERS:
            self.assertTrue(email.endswith("@example.com"))
            self.assertTrue(phone.startswith("0900 000 0"))
        for title, _author, isbn, _category in BOOKS:
            with self.subTest(title=title):
                if isbn:
                    self.assertEqual(len(isbn), 13)
                    self.assertEqual(sum(int(d) * (3 if i % 2 else 1) for i, d in enumerate(isbn)) % 10, 0)


if __name__ == "__main__":
    unittest.main()
