import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from library_management.books import BookRepository
from library_management.loans import LoanRepository
from library_management.members import MemberRepository


class LoanRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "library.db"
        self.books = BookRepository(self.database_path)
        self.members = MemberRepository(self.database_path)
        self.loans = LoanRepository(self.database_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_checkout_creates_active_loan_and_book_is_unavailable(self):
        book_id = self.books.add_book("Clean Code", "Robert Martin")
        member_id = self.members.add_member("Alex Smith")
        due_date = date.today() + timedelta(days=7)

        loan_id = self.loans.checkout_book(book_id, member_id, due_date.isoformat())

        loan = self.loans.get_loan(loan_id)
        self.assertFalse(self.loans.is_book_available(book_id))
        self.assertEqual(loan["book_id"], book_id)
        self.assertEqual(loan["member_id"], member_id)
        self.assertEqual(loan["due_date"], due_date.isoformat())
        self.assertIsNone(loan["return_date"])

    def test_checkout_rejects_missing_member_book_and_duplicate_active_loan(self):
        book_id = self.books.add_book("Clean Code", "Robert Martin")
        member_id = self.members.add_member("Alex Smith")
        due_date = (date.today() + timedelta(days=7)).isoformat()

        with self.assertRaisesRegex(ValueError, "Member is not found"):
            self.loans.checkout_book(book_id, 999, due_date)
        with self.assertRaisesRegex(ValueError, "Book is not found"):
            self.loans.checkout_book(999, member_id, due_date)

        self.loans.checkout_book(book_id, member_id, due_date)
        with self.assertRaisesRegex(ValueError, "Book is currently unavailable"):
            self.loans.checkout_book(book_id, member_id, due_date)

    def test_checkout_rejects_missing_invalid_and_past_due_dates(self):
        book_id = self.books.add_book("Clean Code", "Robert Martin")
        member_id = self.members.add_member("Alex Smith")

        for due_date in ("", "not-a-date", (date.today() - timedelta(days=1)).isoformat()):
            with self.subTest(due_date=due_date):
                with self.assertRaisesRegex(ValueError, "Due date"):
                    self.loans.checkout_book(book_id, member_id, due_date)

    def test_return_updates_loan_and_makes_book_available_once(self):
        book_id = self.books.add_book("Clean Code", "Robert Martin")
        member_id = self.members.add_member("Alex Smith")
        loan_id = self.loans.checkout_book(
            book_id, member_id, (date.today() + timedelta(days=7)).isoformat()
        )

        self.assertTrue(self.loans.return_loan(loan_id))
        loan = self.loans.get_loan(loan_id)
        self.assertEqual(loan["return_date"], date.today().isoformat())
        self.assertTrue(self.loans.is_book_available(book_id))
        self.assertFalse(self.loans.return_loan(loan_id))

    def test_return_book_uses_active_loan(self):
        book_id = self.books.add_book("Clean Code", "Robert Martin")
        member_id = self.members.add_member("Alex Smith")
        self.loans.checkout_book(
            book_id, member_id, (date.today() + timedelta(days=7)).isoformat()
        )

        self.assertTrue(self.loans.return_book(book_id))
        self.assertFalse(self.loans.return_book(book_id))

    def test_history_includes_status_and_filters(self):
        first_book = self.books.add_book("Clean Code", "Robert Martin")
        second_book = self.books.add_book("The Pragmatic Programmer", "Hunt and Thomas")
        first_member = self.members.add_member("Alex Smith")
        second_member = self.members.add_member("Sam Jones")

        overdue_id = self.loans.checkout_book(
            first_book,
            first_member,
            (date.today() - timedelta(days=1)).isoformat(),
            checkout_date=(date.today() - timedelta(days=10)).isoformat(),
        )
        returned_id = self.loans.checkout_book(
            second_book,
            second_member,
            (date.today() + timedelta(days=7)).isoformat(),
        )
        self.loans.return_loan(returned_id)

        overdue = self.loans.get_loan(overdue_id)
        returned = self.loans.get_loan(returned_id)
        self.assertEqual(self.loans.loan_status(overdue), "Overdue")
        self.assertEqual(self.loans.loan_status(returned), "Returned")

        member_history = self.loans.list_loans(member_id=first_member)
        self.assertEqual([row["id"] for row in member_history], [overdue_id])

        book_history = self.loans.list_loans(book_id=second_book)
        self.assertEqual([row["id"] for row in book_history], [returned_id])

        all_history = self.loans.list_loans()
        self.assertTrue(all_history)
        self.assertIn("book_title", all_history[0].keys())
        self.assertIn("member_name", all_history[0].keys())


if __name__ == "__main__":
    unittest.main()
