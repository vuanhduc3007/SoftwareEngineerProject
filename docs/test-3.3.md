Lê Việt Đức
# Sprint 3: Integration and regression tests (WBS 3.3)

**Status:** Automated checks completed with the dashboard and loan reports (3.1) and CSV export (3.2) combined. One issue is open for task 3.4.

Run all tests from the project folder (PowerShell):

```powershell
$env:PYTHONPATH = "src"
py -m unittest discover -s tests
```

## 1. Workflows checked

| Workflow | Result |
| :--- | :--- |
| Add a book and member, check out, return, check out again, reopen the app, export to CSV | Pass |
| Edit, search, and delete a book | Pass |
| Edited book and member names appear in loan history | Pass |
| A book on loan cannot be checked out again | Pass |
| A member with loan history cannot be deleted | Pass |
| Dashboard counts and loan reports match saved records, update on Refresh, and export to CSV | Pass |
| CSV export: empty history, cancelled save, and a file that cannot be saved | Pass |
| A book with loan history shows an error when deleted | **Fail** (see below) |

## 2. Issue for task 3.4

**Deleting a book that has loan history shows no message.**

- Steps: check out a book, go to Books, select it, click Delete, and confirm.
- Expected: a "Delete failed" message, as when deleting a member with loan history.
- Actual: nothing appears to happen. The book and its loans are kept, but `BookRepository.delete_book` raises an unhandled `sqlite3.IntegrityError`.
- After fixing: remove `@unittest.expectedFailure` from `test_book_with_loan_history_shows_error_when_deleted` in `tests/test_regression.py`.

## 3. Remaining

- Run all tests again after the 3.4 fix is merged.
- Open an exported CSV in Excel on Windows and check the columns and Vietnamese names.
