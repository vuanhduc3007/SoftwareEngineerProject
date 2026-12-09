import tempfile
import unittest
from pathlib import Path

from library_management.members import MemberRepository


class MemberRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repository = MemberRepository(Path(self.temp_dir.name) / "library.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_member_trims_and_persists_values(self):
        member_id = self.repository.add_member(
            "  Alex Smith  ", " alex@example.com ", " 555-0100 "
        )

        reopened_repository = MemberRepository(self.repository.database_path)
        member = reopened_repository.get_member(member_id)

        self.assertEqual(
            (member["name"], member["email"], member["phone"]),
            ("Alex Smith", "alex@example.com", "555-0100"),
        )

    def test_add_member_allows_blank_optional_contact_values(self):
        member_id = self.repository.add_member("Alex Smith", "  ", "")

        member = self.repository.get_member(member_id)

        self.assertEqual((member["email"], member["phone"]), ("", ""))

    def test_add_member_rejects_missing_or_blank_name(self):
        for name in ("", "   "):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "Name is required"):
                    self.repository.add_member(name)

        with self.assertRaisesRegex(ValueError, "Name is required"):
            self.repository.add_member(None)
        self.assertIsNone(self.repository.get_member(1))

