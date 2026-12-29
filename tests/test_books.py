import tempfile
import unittest
from pathlib import Path

from library_management.books import BookRepository


class BookSearchTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.repository = BookRepository(Path(self.temp_dir.name) / "library.db")

    def tearDown(self):
        self.temp_dir.cleanup()

    def search_ids(self, query):
        return [book.id for book in self.repository.list_books(query)]

    def test_search_ignores_case_in_all_fields_including_vietnamese(self):
        book_id = self.repository.add_book(
            "Đắc nhân tâm", "Nguyễn Ánh", "ISBN-01x", "Kỹ năng"
        )
        self.repository.add_book("Clean Code", "Robert Martin")

        for query in ("đắc", "ĐẮC NHÂN", "ánh", "isbn-01X", "KỸ NĂNG"):
            with self.subTest(query=query):
                self.assertEqual(self.search_ids(query), [book_id])

    def test_search_treats_like_wildcards_as_literal_text(self):
        book_id = self.repository.add_book("100%_done\\now", "Author")
        self.repository.add_book("Other", "Author")

        for query in ("%", "_", "\\"):
            with self.subTest(query=query):
                self.assertEqual(self.search_ids(query), [book_id])


if __name__ == "__main__":
    unittest.main()
