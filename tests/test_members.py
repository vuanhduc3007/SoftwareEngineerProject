import tempfile
import unicodedata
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

    def test_search_members_by_integer_or_string_id_returns_member_details(self):
        member_id = self.repository.add_member(
            "Alex Smith", "alex@example.com", "555-0100"
        )

        for query in (member_id, str(member_id)):
            with self.subTest(query=query):
                matches = self.repository.search_members(query)
                self.assertEqual(len(matches), 1)
                self.assertEqual(
                    (
                        matches[0]["id"],
                        matches[0]["name"],
                        matches[0]["email"],
                        matches[0]["phone"],
                    ),
                    (member_id, "Alex Smith", "alex@example.com", "555-0100"),
                )

    def test_search_members_by_partial_name_case_insensitively(self):
        first_id = self.repository.add_member("Alex Smith")
        second_id = self.repository.add_member("Alexander Jones")
        third_id = self.repository.add_member("Sam Alex")

        matches = self.repository.search_members("  alex  ")

        self.assertEqual(
            [member["id"] for member in matches],
            [first_id, second_id, third_id],
        )

    def test_search_members_ignores_case_of_vietnamese_letters(self):
        member_id = self.repository.add_member("Vũ Anh Đức")
        self.repository.add_member("Duc Tran")

        for query in ("đức", "ĐỨC", "vũ anh", unicodedata.normalize("NFD", "đức")):
            with self.subTest(query=query):
                matches = self.repository.search_members(query)
                self.assertEqual([member["id"] for member in matches], [member_id])

    def test_search_members_returns_empty_for_blank_or_unmatched_query(self):
        self.repository.add_member("Alex Smith")

        self.assertEqual(self.repository.search_members("  "), [])
        self.assertEqual(self.repository.search_members("Missing"), [])
        self.assertEqual(self.repository.search_members(999), [])

    def test_search_members_treats_like_wildcards_as_literal_text(self):
        matching_id = self.repository.add_member("100% Complete")
        self.repository.add_member("100 percent Complete")

        matches = self.repository.search_members("%")

        self.assertEqual([member["id"] for member in matches], [matching_id])

