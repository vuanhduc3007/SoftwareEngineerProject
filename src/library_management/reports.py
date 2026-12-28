"""Dashboard totals and CSV export for saved library records."""

import csv
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile

from .database import connection_scope
from .loans import LoanRepository

LOAN_COLUMNS = (
    "Loan ID", "Book", "Member", "Checkout Date", "Due Date", "Return Date", "Status"
)


def loan_report(repository: LoanRepository) -> list[tuple]:
    return [
        (
            loan["id"], loan["book_title"], loan["member_name"],
            loan["checkout_date"], loan["due_date"], loan["return_date"] or "",
            repository.loan_status(loan),
        )
        for loan in repository.list_loans()
    ]


def dashboard_counts(database_path: str | Path, rows: list[tuple]) -> dict[str, int]:
    with connection_scope(database_path) as connection:
        totals = connection.execute(
            "SELECT (SELECT COUNT(*) FROM books), (SELECT COUNT(*) FROM members)"
        ).fetchone()
    statuses = Counter(row[-1] for row in rows)
    return {
        "Books": totals[0],
        "Members": totals[1],
        "Loans": len(rows),
        "Active": statuses["Active"],
        "Overdue": statuses["Overdue"],
        "Returned": statuses["Returned"],
    }


def export_loan_history(path: str | Path, rows: list[tuple]) -> None:
    destination = Path(path)
    with NamedTemporaryFile(dir=destination.parent, delete=False) as temporary:
        temporary_path = Path(temporary.name)
    try:
        with temporary_path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(LOAN_COLUMNS)
            writer.writerows(rows)
        temporary_path.replace(destination)
    finally:
        temporary_path.unlink(missing_ok=True)
