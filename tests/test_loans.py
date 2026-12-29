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

    def add_copy(self, title, author):
        return self.books.list_copies(self.books.add_book(title, author))[0]["id"]

    def test_checkout_creates_active_loan_and_copy_is_unavailable(self):
        copy_id = self.add_copy("Clean Code", "Robert Martin")
        member_id = self.members.add_member("Alex Smith")
        due_date = date.today() + timedelta(days=7)

        loan_id = self.loans.checkout_copy(copy_id, member_id, due_date.isoformat())

        loan = self.loans.get_loan(loan_id)
        self.assertFalse(self.books.list_books()[0].available)
        self.assertEqual(loan["copy_id"], copy_id)
        self.assertEqual(loan["member_id"], member_id)
        self.assertEqual(loan["due_date"], due_date.isoformat())
        self.assertIsNone(loan["return_date"])

    def test_checkout_rejects_missing_member_copy_and_duplicate_active_loan(self):
        copy_id = self.add_copy("Clean Code", "Robert Martin")
        member_id = self.members.add_member("Alex Smith")
        due_date = (date.today() + timedelta(days=7)).isoformat()

        with self.assertRaisesRegex(ValueError, "Không tìm thấy thành viên"):
            self.loans.checkout_copy(copy_id, 999, due_date)
        with self.assertRaisesRegex(ValueError, "Không tìm thấy cuốn sách"):
            self.loans.checkout_copy(999, member_id, due_date)

        self.loans.checkout_copy(copy_id, member_id, due_date)
        with self.assertRaisesRegex(ValueError, "đang được mượn"):
            self.loans.checkout_copy(copy_id, member_id, due_date)

    def test_checkout_rejects_missing_invalid_and_past_due_dates(self):
        copy_id = self.add_copy("Clean Code", "Robert Martin")
        member_id = self.members.add_member("Alex Smith")

        for due_date in ("", "not-a-date", (date.today() - timedelta(days=1)).isoformat()):
            with self.subTest(due_date=due_date):
                with self.assertRaisesRegex(ValueError, "[Hh]ạn trả"):
                    self.loans.checkout_copy(copy_id, member_id, due_date)

    def test_return_updates_loan_and_makes_copy_available_once(self):
        copy_id = self.add_copy("Clean Code", "Robert Martin")
        member_id = self.members.add_member("Alex Smith")
        loan_id = self.loans.checkout_copy(
            copy_id, member_id, (date.today() + timedelta(days=7)).isoformat()
        )

        self.assertTrue(self.loans.return_loan(loan_id))
        loan = self.loans.get_loan(loan_id)
        self.assertEqual(loan["return_date"], date.today().isoformat())
        self.assertTrue(self.books.list_books()[0].available)
        self.assertFalse(self.loans.return_loan(loan_id))

    def test_return_copy_uses_active_loan(self):
        copy_id = self.add_copy("Clean Code", "Robert Martin")
        member_id = self.members.add_member("Alex Smith")
        self.loans.checkout_copy(
            copy_id, member_id, (date.today() + timedelta(days=7)).isoformat()
        )

        self.assertTrue(self.loans.return_copy(copy_id))
        self.assertFalse(self.loans.return_copy(copy_id))

    def test_history_includes_status_and_filters(self):
        first_copy = self.add_copy("Clean Code", "Robert Martin")
        second_copy = self.add_copy("The Pragmatic Programmer", "Hunt and Thomas")
        first_member = self.members.add_member("Alex Smith")
        second_member = self.members.add_member("Sam Jones")

        overdue_id = self.loans.checkout_copy(
            first_copy,
            first_member,
            (date.today() - timedelta(days=1)).isoformat(),
            checkout_date=(date.today() - timedelta(days=10)).isoformat(),
        )
        returned_id = self.loans.checkout_copy(
            second_copy,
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

        book_history = self.loans.list_loans(book_id=self.books.list_books()[1].id)
        self.assertEqual([row["id"] for row in book_history], [returned_id])

        all_history = self.loans.list_loans()
        self.assertTrue(all_history)
        self.assertIn("book_title", all_history[0].keys())
        self.assertIn("member_name", all_history[0].keys())


if __name__ == "__main__":
    unittest.main()
