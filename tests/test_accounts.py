"""Tests for the account rules that need no window."""

import tempfile
import unittest
from pathlib import Path

from library_management.accounts import Accounts
from library_management.database import connection_scope


class AccountRuleTests(unittest.TestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.path = Path(temp_dir.name) / "library.db"
        self.accounts = Accounts(self.path)
        self.accounts.register("Admin", "admin@example.org", "test-password", admin=True)

    def saved(self):
        """Return the number of accounts and members in the library."""
        with connection_scope(self.path) as db:
            return tuple(db.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
                         for table in ("accounts", "members"))

    def test_password_needs_eight_characters(self):
        for password in ("", "1234567", " " * 8):
            with self.subTest(password=password), self.assertRaises(ValueError):
                self.accounts.register("Reader", "reader@example.org", password)
        self.assertEqual(self.saved(), (1, 0))

        self.accounts.register("Reader", "reader@example.org", "12345678")
        self.assertEqual(self.saved(), (2, 1))

    def test_name_is_required_and_has_at_most_100_characters(self):
        for name in ("", "   ", "Đ" * 101):
            with self.subTest(length=len(name)), self.assertRaises(ValueError):
                self.accounts.register(name, "reader@example.org", "test-password")
        self.assertEqual(self.saved(), (1, 0))

        self.accounts.register("Đ" * 100, "reader@example.org", "test-password")
        self.assertEqual(self.saved(), (2, 1))


if __name__ == "__main__":
    unittest.main()
