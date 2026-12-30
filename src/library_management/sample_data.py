"""Fill an empty library with sample books and members for demonstrations.

Run from the project folder with PYTHONPATH set to src:
    py -m library_management.sample_data
"""

import sys
from pathlib import Path

from .books import BookRepository
from .database import default_database_path
from .members import MemberRepository

# Title, authors, ISBN, category
BOOKS = (
    ("Dế Mèn phiêu lưu ký", "Tô Hoài", "", "Thiếu nhi"),
    ("Cho tôi xin một vé đi tuổi thơ", "Nguyễn Nhật Ánh", "", "Thiếu nhi"),
    ("Mắt biếc", "Nguyễn Nhật Ánh", "", "Văn học"),
    ("Số đỏ", "Vũ Trọng Phụng", "", "Văn học"),
    ("Tắt đèn", "Ngô Tất Tố", "", "Văn học"),
    ("Truyện Kiều", "Nguyễn Du", "", "Văn học"),
    ("Chí Phèo", "Nam Cao", "", "Văn học"),
    ("Việt Nam sử lược", "Trần Trọng Kim", "", "Lịch sử"),
    ("Đắc nhân tâm", "Dale Carnegie", "", "Kỹ năng"),
    ("Nhà giả kim", "Paulo Coelho", "", "Văn học"),
    ("Clean Code", "Robert C. Martin", "9780132350884", "Software"),
    ("Refactoring", "Martin Fowler", "9780134757599", "Software"),
    ("Design Patterns", "Erich Gamma, Richard Helm, Ralph Johnson, John Vlissides", "9780201633610", "Software"),
    ("The Pragmatic Programmer", "David Thomas, Andrew Hunt", "9780135957059", "Software"),
    ("Code Complete", "Steve McConnell", "9780735619678", "Software"),
    ("The Mythical Man-Month", "Frederick P. Brooks Jr.", "9780201835953", "Software"),
    ("Software Engineering", "Ian Sommerville", "9780133943030", "Software"),
    ("Introduction to Algorithms", "Thomas H. Cormen, Charles E. Leiserson, Ronald L. Rivest, Clifford Stein", "9780262033848", "Computer science"),
    ("Sapiens", "Yuval Noah Harari", "", "History"),
    ("A Brief History of Time", "Stephen Hawking", "", "Science"),
)

# Invented people. example.com is reserved for documentation.
MEMBERS = tuple(
    (name, f"{account}@example.com", f"0900 000 0{number:02}")
    for number, (name, account) in enumerate((
        ("Nguyễn Minh Anh", "minhanh"),
        ("Trần Quốc Bảo", "quocbao"),
        ("Lê Thu Hà", "thuha"),
        ("Phạm Đức Huy", "duchuy"),
        ("Hoàng Khánh Linh", "khanhlinh"),
        ("Vũ Hải Long", "hailong"),
        ("Đặng Ngọc Mai", "ngocmai"),
        ("Bùi Gia Phong", "giaphong"),
        ("Đỗ Phương Thảo", "phuongthao"),
        ("Ngô Thanh Tùng", "thanhtung"),
    ), start=1)
)


def add_sample_data(database_path: str | Path) -> tuple[int, int]:
    """Add the samples and return the book and member counts."""
    books = BookRepository(database_path)
    members = MemberRepository(database_path)
    if books.list_books() or members.list_members():
        raise ValueError("Thư viện đã có sách hoặc thành viên. Không thêm dữ liệu nào.")
    for book in BOOKS:
        books.add_book(*book)
    for member in MEMBERS:
        members.add_member(*member)
    return len(BOOKS), len(MEMBERS)


def main() -> None:
    # A Windows console may not use UTF-8, which Vietnamese text needs.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    path = default_database_path()
    try:
        book_count, member_count = add_sample_data(path)
    except ValueError as error:
        raise SystemExit(str(error)) from error
    print(f"Đã thêm {book_count} sách và {member_count} thành viên vào {path}")


if __name__ == "__main__":
    main()
