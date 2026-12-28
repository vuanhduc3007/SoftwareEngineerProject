Lê Việt Đức
# Sprint 3: Integration and regression tests (WBS 3.3)

**Status:** Automated checks completed with the dashboard and loan reports (3.1) and CSV export (3.2) combined. The deletion defect found in 3.3 has been fixed and retested.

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
| A book with loan history shows an error when deleted | Pass (after fix) |

## 2. Follow-up verification

The original delete action raised an unhandled SQLite foreign-key error. The interface now shows "Delete failed" and keeps both the book and its history. Regression tests cover active and returned loans. The original expected-failure marker has been removed.

A sample CSV opened in Windows Excel with all nine columns. The title, Vietnamese member name and loan status displayed correctly.
