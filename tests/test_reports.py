import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from library_management.books import BookRepository
from library_management.loans import LoanRepository
from library_management.members import MemberRepository
from library_management.reports import dashboard_counts, loan_report


class ReportTests(unittest.TestCase):
    def test_dashboard_and_report_match_saved_records(self):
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

            loans.borrow_book(active_book, member_id, today)
            overdue_copy = books.list_copies(overdue_book)[0]["id"]
            loans.checkout_copy(overdue_copy, member_id, yesterday, checkout_date=yesterday)
            returned_id = loans.borrow_book(returned_book, member_id, today)
            self.assertTrue(loans.return_loan(returned_id))

            reopened = LoanRepository(database)
            self.assertEqual(books.get_book(returned_book).available, 1)
            self.assertEqual(books.get_book(active_book).available, 0)
            rows = loan_report(reopened)
            self.assertEqual(
                dashboard_counts(database, rows),
                {"Books": 3, "Members": 1, "Loans": 3, "Active": 1,
                 "Overdue": 1, "Returned": 1},
            )
            self.assertEqual([row[-1] for row in rows], ["Returned", "Active", "Overdue"])

    def test_empty_dashboard_and_report(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "library.db"
            rows = loan_report(LoanRepository(database))
            self.assertEqual(set(dashboard_counts(database, rows).values()), {0})
