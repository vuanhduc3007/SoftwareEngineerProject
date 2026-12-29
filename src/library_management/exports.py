"""CSV export of loan history."""

import csv
from pathlib import Path

from .loans import LoanRepository

LOAN_HISTORY_HEADERS = (
    "Loan ID",
    "Book ID",
    "Copy ID",
    "Book title",
    "Member ID",
    "Member name",
    "Checkout date",
    "Due date",
    "Return date",
    "Status",
)


def export_loan_history(repository: LoanRepository, destination: str | Path) -> int:
    """Write every loan to a CSV file and return the number of loans written."""
    loans = sorted(repository.list_loans(), key=lambda loan: loan["id"])
    # The BOM lets Excel detect UTF-8, so Vietnamese names display correctly.
    with open(destination, "w", encoding="utf-8-sig", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(LOAN_HISTORY_HEADERS)
        for loan in loans:
            writer.writerow(
                (
                    loan["id"],
                    loan["book_id"],
                    loan["copy_id"],
                    loan["book_title"],
                    loan["member_id"],
                    loan["member_name"],
                    loan["checkout_date"],
                    loan["due_date"],
                    loan["return_date"] or "",
                    repository.loan_status(loan),
                )
            )
    return len(loans)
