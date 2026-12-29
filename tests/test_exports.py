import csv
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from library_management.books import BookRepository
from library_management.exports import LOAN_HISTORY_HEADERS, export_loan_history
from library_management.loans import LoanRepository
from library_management.members import MemberRepository


class LoanHistoryExportTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.folder = Path(self.temp_dir.name)
        database_path = self.folder / "library.db"
        self.books = BookRepository(database_path)
        self.members = MemberRepository(database_path)
        self.loans = LoanRepository(database_path)
        self.destination = self.folder / "loans.csv"

    def read_rows(self):
        with open(self.destination, encoding="utf-8-sig", newline="") as csv_file:
            return list(csv.reader(csv_file))

    def test_export_writes_expected_fields_for_each_status(self):
        today = date.today()
        member_id = self.members.add_member("Alex Smith")
        titles = ("Active book", "Overdue book", "Returned book")
        book_ids = [self.books.add_book(title, "Author", copies=2) for title in titles]
        copy_ids = [self.books.list_copies(book_id)[1]["id"] for book_id in book_ids]
        start = (today - timedelta(days=10)).isoformat()
        future = (today + timedelta(days=7)).isoformat()
        past = (today - timedelta(days=1)).isoformat()

        active = self.loans.checkout_copy(copy_ids[0], member_id, future, start)
        overdue = self.loans.checkout_copy(copy_ids[1], member_id, past, start)
        returned = self.loans.checkout_copy(copy_ids[2], member_id, future, start)
        self.loans.return_loan(returned, today)

        self.assertEqual(export_loan_history(self.loans, self.destination), 3)

        def row(loan_id, index, due, return_date, status):
            return [
                str(loan_id), str(book_ids[index]), str(copy_ids[index]), titles[index],
                str(member_id), "Alex Smith", start, due, return_date, status,
            ]

        self.assertEqual(
            self.read_rows(),
            [
                list(LOAN_HISTORY_HEADERS),
                row(active, 0, future, "", "Active"),
                row(overdue, 1, past, "", "Overdue"),
                row(returned, 2, future, today.isoformat(), "Returned"),
            ],
        )

    def test_export_preserves_vietnamese_text_commas_quotes_and_newlines(self):
        title = 'Lập trình "Python", tập 1\nTái bản'
        self.books.add_book(title, "Tác giả")
        member_id = self.members.add_member("Nguyễn Văn Ánh")
        self.loans.checkout_copy(1, member_id, date.today())

        export_loan_history(self.loans, self.destination)

        self.assertTrue(self.destination.read_bytes().startswith(b"\xef\xbb\xbf"))
        rows = self.read_rows()
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[1][3], rows[1][5]), (title, "Nguyễn Văn Ánh"))

    def test_export_replaces_an_existing_file(self):
        self.destination.write_text("old content\n" * 50, encoding="utf-8")

        self.assertEqual(export_loan_history(self.loans, self.destination), 0)
        self.assertEqual(self.read_rows(), [list(LOAN_HISTORY_HEADERS)])


if __name__ == "__main__":
    unittest.main()
