import csv
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from library_management.books import BookRepository
from library_management.loans import LoanRepository
from library_management.members import MemberRepository
from library_management.reports import dashboard_counts, export_loan_history, loan_report


class ReportTests(unittest.TestCase):
    def test_saved_workflows_match_dashboard_and_csv_after_reopen(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "library.db"
            books = BookRepository(database)
            members = MemberRepository(database)
            loans = LoanRepository(database)
            today = date.today()
            yesterday = today - timedelta(days=1)

            member_id = members.add_member("An")
            self.assertTrue(members.update_member(member_id, "Nguyễn An"))
            active_book = books.add_book("Original title", "Author")
            self.assertTrue(books.update_book(active_book, 'Sách, tập "1"', "Author"))
            self.assertEqual(books.list_books("Sách")[0].id, active_book)
            overdue_book = books.add_book("Overdue book", "Author")
            returned_book = books.add_book("Returned book", "Author")
            self.assertTrue(books.delete_book(books.add_book("Temporary", "Author")))

            loans.checkout_book(active_book, member_id, today)
            loans.checkout_book(overdue_book, member_id, yesterday, checkout_date=yesterday)
            returned_id = loans.checkout_book(returned_book, member_id, today)
            self.assertTrue(loans.return_loan(returned_id))

            reopened = LoanRepository(database)
            self.assertTrue(reopened.is_book_available(returned_book))
            self.assertFalse(reopened.is_book_available(active_book))
            rows = loan_report(reopened)
            self.assertEqual(
                dashboard_counts(database, rows),
                {"Books": 3, "Members": 1, "Loans": 3, "Active": 1,
                 "Overdue": 1, "Returned": 1},
            )
            self.assertEqual([row[-1] for row in rows], ["Returned", "Active", "Overdue"])

            destination = Path(directory) / "history.csv"
            export_loan_history(destination, rows)
            with destination.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.reader(stream)
                self.assertEqual(next(reader), [
                    "Loan ID", "Book", "Member", "Checkout Date", "Due Date",
                    "Return Date", "Status",
                ])
                self.assertEqual(list(reader), [[str(value) for value in row] for row in rows])

    def test_empty_history_exports_headers(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "library.db"
            rows = loan_report(LoanRepository(database))
            self.assertEqual(set(dashboard_counts(database, rows).values()), {0})
            destination = Path(directory) / "history.csv"
            export_loan_history(destination, rows)
            self.assertEqual(len(destination.read_text(encoding="utf-8-sig").splitlines()), 1)
