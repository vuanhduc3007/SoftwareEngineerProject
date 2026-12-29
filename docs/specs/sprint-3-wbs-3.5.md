# Sprint 3 WBS 3.5 Documentation Specification

**Owner:** Vũ Anh Đức  
**Deliverables:** Short user guide and final demonstration flow  
**Source of assignment scope:** Sprint 3 plan supplied in the project conversation. It assigns WBS 3.5 to prepare a short user guide and demo materials for W15-D4–W15-D5.  
**Product behavior sources:** current application, README, and regression/test records in this repository.

## Purpose and scope

This specification defines what the WBS 3.5 documentation must let a first-time evaluator or operator do. It covers documenting the existing desktop application and preparing a repeatable final demonstration. It does not add application behavior or claim that documentation itself implements the listed workflows.

The user guide is written in Vietnamese and uses the application's Vietnamese control labels so a presenter can match the text to the UI. This specification keeps the English names. The [glossary](008-user-interface.md#glossary) maps them. The demonstration flow is a timed admin workflow using runtime IDs and disposable demo records.

## Requirements

### User guide

| ID | Requirement | Acceptance check |
|---|---|---|
| UG-01 | Explain supported Windows launch paths, Python prerequisites, and where the local SQLite database is stored. | The guide gives the `.pyw` launch path, the documented PowerShell fallback, Python 3.10+, and the `%LOCALAPPDATA%` database path. |
| UG-02 | Explain first-admin setup, later admin provisioning, reader registration, sign-out, and role-specific navigation. | The guide names the visible account actions and distinguishes admin tasks from reader tasks. |
| UG-03 | Explain catalog search/clear and admin add/edit/delete, including required and optional fields and protected deletion. | A reader can follow the listed controls; title and author are required, ISBN and category optional, and a book with loan history is identified as non-deletable. |
| UG-04 | Explain member search, create, edit, and delete constraints. | The guide identifies ID/name search, required name, optional contact fields, and the linked-account/loan-history deletion restriction. |
| UG-05 | Explain reader borrowing and loan-history viewing, plus admin checkout and physical return. | The guide describes the 14-day reader loan, checkout inputs, generated Loan ID, return action, and Active/Overdue/Returned statuses. |
| UG-06 | Explain report refresh and CSV export, including the exported fields. | The guide lists the six dashboard counts and all nine CSV columns. |
| UG-07 | Describe persistence and local-only storage accurately. | The guide says the database is per Windows profile and not shared/synchronized across machines. |

### Final demo flow

| ID | Requirement | Acceptance check |
|---|---|---|
| DM-01 | State the environment and data preconditions for a repeatable demo. | Preparation identifies Windows/Python/Tkinter, an admin, usable book/member records, a writable export folder, and runtime-generated IDs. |
| DM-02 | Give a time-boxed sequence that exercises catalog, member, checkout, reports, CSV export, and return. | Every step has an observable expected result and the flow fits the stated 6–8 minute range. |
| DM-03 | Include recovery steps for missing or unavailable demo data and a failed CSV save. | Each listed failure has a concrete next action. |
| DM-04 | Avoid relying on or exposing real member information. | The preparation instructs the presenter to use test data and not personal data. |
| DM-05 | Keep demo actions consistent with app roles and control labels. | Admin performs Members, Checkout, Reports, Export CSV, and Process return; the script uses labels present in the UI. |

## Traceability and verification

| Requirement group | Guide location | Implementation evidence | Existing behavioral evidence |
|---|---|---|---|
| UG-01, UG-02 | `docs/user-guide.md`, sections 1–2 | `README.md`; `Library Management System.pyw`; `src/library_management/app.py`; `src/library_management/accounts.py` | `tests/test_regression.py::test_admin_registration_and_invalid_credentials`; `tests/test_regression.py::test_reader_access_and_private_history` |
| UG-03 | `docs/user-guide.md`, section 3, “Quản lý sách” | `src/library_management/app.py`; `src/library_management/books.py` | `tests/test_regression.py::test_book_edit_search_and_delete`; `tests/test_regression.py::test_book_with_loan_history_shows_error_when_deleted` |
| UG-04 | `docs/user-guide.md`, section 3, “Quản lý thành viên” | `src/library_management/app.py`; `src/library_management/members.py`; `src/library_management/accounts.py` | `tests/test_members.py`; `tests/test_regression.py::test_member_with_loan_history_cannot_be_deleted` |
| UG-05 | `docs/user-guide.md`, section 3, “Mượn, trả…” and “Mượn và xem…” | `src/library_management/app.py`; `src/library_management/loans.py` | `tests/test_loans.py`; `tests/test_regression.py::test_full_workflow_persists_and_exports_after_restart` |
| UG-06 | `docs/user-guide.md`, section 3, “Dashboard…” | `src/library_management/app.py`; `src/library_management/reports.py`; `src/library_management/exports.py` | `tests/test_reports.py`; `tests/test_exports.py`; `tests/test_regression.py::test_reports_match_saved_records_and_export` |
| UG-07 | `docs/user-guide.md`, section 4 | `README.md`; `src/library_management/database.py` | `tests/test_regression.py::test_full_workflow_persists_and_exports_after_restart` |
| DM-01–DM-05 | `docs/demo-guide.md`, preparation, timed flow, and fallback sections | UI actions and role gates in `src/library_management/app.py`; launch path in `Library Management System.pyw` | The matching workflow evidence above supports app behavior; the demo script itself is checked against this specification by document review. |

## Verification record

Documentation acceptance was reviewed against each criterion above and the current UI/code labels. The existing unittest suite was run with the bundled Python: **32 tests discovered, 21 passed, 11 skipped**. The 11 `ApplicationRegressionTests` were skipped because this runner cannot locate a usable Tcl `init.tcl`, so they did not exercise the Tkinter GUI. Repository, loan, report, and CSV tests that did not require Tkinter passed. The suite is evidence for underlying behavior; it does not prove that a human followed the guide in a live GUI. Complete the skipped GUI checks on a normal Windows Python installation before claiming the interface regression suite passed.

### Windows follow-up

The [follow-up verification](../traceability-matrix.md) completed the previously skipped Tkinter coverage. All 35 tests passed, including the three additional catalog checks. This result covers automated behavior only. The timed demonstration still requires a rehearsal.
