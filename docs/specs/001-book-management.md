# Book catalog

Retrospective specification for WBS 1.5–1.6 and the 3.4 deletion fix.

## User story

As a librarian, I need to locate and maintain a book without losing its circulation history.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| AC-01, AC-02 | Save a book with Title and Author. Repeat with either field blank. | Trim both fields. Save only valid records. Keep the form open and identify a missing field. ISBN and Category are optional. |
| AC-03, AC-07 | Edit a book and reopen the application. | The same ID retains the edits. No duplicate appears. |
| AC-04, AC-08 | Confirm or cancel deletion of a book with no loan history. | Only confirmation removes the book from storage and the list. |
| AC-05, AC-06 | Search title, author, ISBN or category. Try an absent value, then Clear. | Return matching records, show “No books found.” for zero results and restore all books on Clear. |
| AC-09 | Confirm deletion after a checkout, including after return. | Show “Delete failed” and retain the book and every loan. |

## Boundaries and verification

One book ID represents one title. [spec 009](009-book-copies-3nf.md) defines its physical copies and the unique ISBN rule. [Spec 010](010-authors.md) allows several authors. The [catalog baseline](../requirements-and-acceptance.md) retains FR-01–FR-05. Search ignores case for Vietnamese letters. Accents remain significant.

See the [test matrix](../traceability-matrix.md) for implementation and evidence.

