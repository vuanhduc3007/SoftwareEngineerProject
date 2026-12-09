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

    def test_update_member_trims_and_persists_values_without_duplicate(self):
        member_id = self.repository.add_member(
            "Alex Smith", "alex@example.com", "555-0100"
        )

        updated = self.repository.update_member(
            member_id, "  Alex Johnson  ", " alex.johnson@example.com ", " 555-0199 "
        )

        self.assertTrue(updated)
        member = MemberRepository(self.repository.database_path).get_member(
            member_id
        )
        self.assertEqual(
            (member["id"], member["name"], member["email"], member["phone"]),
            (member_id, "Alex Johnson", "alex.johnson@example.com", "555-0199"),
        )

    def test_update_member_rejects_blank_name_without_changing_record(self):
        member_id = self.repository.add_member(
            "Alex Smith", "alex@example.com", "555-0100"
        )

        for name in (None, "", "   "):
            with self.subTest(name=name):
                with self.assertRaisesRegex(ValueError, "Name is required"):
                    self.repository.update_member(member_id, name)

        member = self.repository.get_member(member_id)
        self.assertEqual(
            (member["name"], member["email"], member["phone"]),
            ("Alex Smith", "alex@example.com", "555-0100"),
        )

    def test_update_member_returns_false_for_missing_id_without_creating_record(self):
        member_id = self.repository.add_member("Alex Smith")

        self.assertFalse(self.repository.update_member(999, "Different Member"))
        self.assertIsNone(self.repository.get_member(999))
        self.assertIsNotNone(self.repository.get_member(member_id))

