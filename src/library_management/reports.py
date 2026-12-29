"""Dashboard totals and loan reports for saved library records."""

from collections import Counter
from pathlib import Path

from .database import connection_scope
from .loans import LoanRepository

def loan_report(repository: LoanRepository) -> list[tuple]:
    return [
        (
            loan["id"], loan["copy_id"], loan["book_title"], loan["member_name"],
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
