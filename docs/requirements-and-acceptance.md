# Sprint 1: Requirements and acceptance checks

**Project:** Library Management System  
**Sprint:** 1 (Weeks 10–11)  
**Owner:** Vũ Anh Đức (WBS 1.1)  
**Task deliverable:** Feature list and simple acceptance checks  
**Status:** Agreed Sprint 1 baseline; reflected in the catalog implementation and sprint review.

## Product requirements

The application is a Windows desktop tool for a librarian. It uses Python/Tkinter and a local SQLite database. The complete project scope includes book and member management, checkout and return, loan status and reports, and CSV export of loan history.

### Sprint 1 book-catalog increment

- **FR-01 Create:** The librarian can create a book record.
- **FR-02 Maintain:** The librarian can view the catalog and select a record to edit or delete.
- **FR-03 Search:** The librarian can search the catalog and see matching books.
- **FR-04 Persist:** Book changes are stored locally in SQLite and remain available after the application is closed and reopened.
- **FR-05 Feedback:** The app provides clear feedback when an operation succeeds or cannot be completed because the input is invalid.

Member management is in the overall project scope. The member-create, edit, and
search increments below define the member repository behavior currently
implemented. Loan workflows, reports, and CSV export are scheduled for later
sprints in the supplied plan.

### Member-create increment

The initial member record contains a required name and optional email and phone
values. Values are trimmed before saving. Email format and uniqueness rules are
not defined in this increment.

| ID | Given / When | Then |
|---|---|---|
| MC-01 Create | The caller provides a non-blank name and optional contact details. | A member is saved to the local SQLite database and its new ID is returned. |
| MC-02 Required name | The caller provides a missing or whitespace-only name. | The operation raises a validation error and does not create a member. |
| MC-03 Normalize | The caller provides values with surrounding whitespace. | Saved values have surrounding whitespace removed; blank optional values are stored as empty strings. |

### Member-edit increment

Editing replaces the member's name, email, and phone values. The name remains
required, optional contact values may be cleared, and a missing member ID does
not create a new record.

| ID | Given / When | Then |
|---|---|---|
| ME-01 Edit | The caller provides an existing member ID and valid updated details. | The existing record is updated, the operation returns true, and no duplicate is created. |
| ME-02 Required name | The caller provides a missing or whitespace-only name. | The operation raises a validation error and leaves the existing record unchanged. |
| ME-03 Missing member | The caller provides an ID that does not exist. | The operation returns false and does not create a member. |

### Member-search increment

An integer or a string containing only digits is an exact member ID search.
Other non-blank strings search names by case-insensitive substring. Results
include the member's ID, name, email, phone, and creation time, ordered by ID.
Wildcard characters in names are treated as literal text.

| ID | Given / When | Then |
|---|---|---|
| MS-01 ID search | The caller searches by an existing member ID as an integer or digits. | The matching member's information is returned. |
| MS-02 Name search | The caller provides a non-numeric name fragment. | All matching members are returned case-insensitively, ordered by ID. |
| MS-03 Empty result | The caller provides a blank query or no member matches. | An empty list is returned. |
| MS-04 Literal search | The name fragment contains `%` or `_`. | Those characters match literally, not as wildcards. |

### Sprint 2 checkout increment

| ID | Given / When | Then |
|---|---|---|
| CO-01 Checkout | An existing member selects an available existing book and supplies an ISO `YYYY-MM-DD` due date at or after today. | A loan is created and the book is no longer available. |
| CO-02 Member required | A checkout refers to a member ID that does not exist. | The operation raises a validation error and creates no loan. |
| CO-03 Book required | A checkout refers to a book ID that does not exist. | The operation raises a validation error and creates no loan. |
| CO-04 Available book | A checkout is attempted while the book already has an active (not returned) loan. | The operation raises a validation error and creates no second active loan. |
| CO-05 Due date | The due date is missing, invalid, or before the checkout date. | The operation raises a validation error and creates no loan. |

### Sprint 2 return increment

| ID | Given / When | Then |
|---|---|---|
| RT-01 Return | The librarian returns a currently active loan. | The return date is set to today and the book becomes available. |
| RT-02 Missing return | The loan ID or book ID has no active loan. | The operation returns false or raises a clear missing-loan error and does not change history. |
| RT-03 One return | The same active loan is returned twice. | Only the first return is recorded; the second operation does not change the original return date. |

### Sprint 2 loan history increment

| ID | Given / When | Then |
|---|---|---|
| LH-01 History | Loan history is requested. | It includes loan ID, book, member, checkout date, due date, return date, and derived status. |
| LH-02 Active and overdue | A loan is active and its due date is before today. | Its status is `Overdue`; otherwise an active on-time loan is `Active`. |
| LH-03 Returned | A loan has a return date. | Its status is `Returned`, regardless of whether it was returned after the due date. |
| LH-04 Filtering | History is requested for one member or book. | Only matching loans are returned, ordered by checkout date and ID descending. |

## Acceptance checks

These are observable, implementation-independent checks for the Sprint 1 book catalog.

| ID | Given / When | Then |
|---|---|---|
| AC-01 Create | The app is open and the librarian enters valid book details and saves. | A new book appears in the catalog with the entered details. |
| AC-02 Required input | The librarian attempts to save a book with a required value missing or whitespace-only. | The app explains the input problem and does not create an incomplete record. |
| AC-03 Edit | A saved book is selected, changed, and saved. | The catalog shows the updated values; no duplicate record is created by the edit. |
| AC-04 Delete | A saved book is selected and the librarian confirms deletion. | The book no longer appears in the catalog or search results. |
| AC-05 Search match | The librarian searches for text present in a book's searchable details. | Matching book records are shown. |
| AC-06 Search no match | The librarian searches for text not present in any book. | No unrelated book is shown and the empty result is clear. |
| AC-07 Persistence | A book is created or edited, then the app is closed and reopened. | The saved state is still present. |
| AC-08 Safe delete | The librarian initiates deletion and cancels the confirmation. | The book remains in the catalog. |

## Agreed catalog rules

The catalog uses Title and Author as required fields; ISBN and Category are optional. Search covers all four fields without case sensitivity. These rules match the Sprint 1 UI sketch and implemented catalog. The Sprint 1 scope does not define ISBN uniqueness.

## Sprint 1 traceability

This matrix links each book-catalog requirement to its observable acceptance checks, implementation, and evidence. “Not covered by an automated check” identifies a gap; implementation code alone is not counted as a passed acceptance check.

| Requirement | Acceptance checks | Implementation | Test evidence and coverage |
|---|---|---|---|
| FR-01 Create | AC-01, AC-02 | `src/library_management/app.py` (`BookForm._save`, `LibraryApplication._save_book`); `src/library_management/books.py` (`BookRepository.add_book`) | `tests/test_regression.py::test_full_workflow_persists_and_exports_after_restart` creates a book through the application save path, but this Tkinter regression test was skipped in the available runner. No dedicated automated check for blank book title/author was found. |
| FR-02 Maintain | AC-03, AC-04, AC-08 | `src/library_management/app.py` (`_edit_book`, `_delete_book`, `ConfirmDeleteDialog`); `src/library_management/books.py` (`update_book`, `delete_book`) | `tests/test_regression.py::test_book_edit_search_and_delete` covers edit and confirmed delete; the Tkinter test was skipped in the available runner. AC-08 cancellation has no automated check in the repository. |
| FR-03 Search | AC-05, AC-06 | `src/library_management/app.py` (`_search`, `_load_books`, `_clear_search`); `src/library_management/books.py` (`list_books`) | `tests/test_regression.py::test_book_edit_search_and_delete` covers a matching search; the Tkinter test was skipped in the available runner. No explicit automated no-match check for books was found. |
| FR-04 Persist | AC-07 | `src/library_management/database.py` (`initialize_database`, `connection_scope`); `src/library_management/books.py` | `tests/test_regression.py::test_full_workflow_persists_and_exports_after_restart` closes and reopens the app and checks saved book data; the Tkinter test was skipped in the available runner. |
| FR-05 Feedback | AC-01, AC-02, AC-04, AC-06, AC-08 | `src/library_management/app.py` (`BookForm._save`, `_load_books`, `_set_status`, `_delete_book`) | Relevant GUI outcomes overlap with `test_book_edit_search_and_delete`, which was skipped. Invalid-input, no-match, and cancel feedback have no dedicated automated checks. |

### Verification status

The latest existing suite run discovered 32 tests: 21 passed and 11 Tkinter regression tests were skipped because the bundled Python could not locate a usable Tcl `init.tcl`. The skipped checks include book edit/search/delete and app-restart persistence. The passing tests therefore do not establish that all eight UI acceptance checks passed.

Automated coverage gaps identified by this trace are AC-02 (invalid required book fields), AC-06 (no matching books), and AC-08 (cancel delete). Run the skipped GUI regression tests in a normal Windows Python/Tkinter environment and record manual results for acceptance checks without matching automated coverage before reporting full UI acceptance.
