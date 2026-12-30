# Books, copies and third normal form

Specification written before the code. It replaces the rule in [spec 001](001-book-management.md) that one book ID is one lendable item. Group review is pending.

## User stories

As a librarian, I need to enter a title once and record how many copies the library owns, so that I correct a mistake in one place.

As a librarian at the desk, I need each physical copy to have its own code, so that I never close the loan of another copy with the same title.

As a reader, I need to choose a title and receive any free copy.

## Why the old design is not in third normal form

A table is in 3NF when every non-key column depends on the key, the whole key and nothing but the key.

| Table | Dependencies | In 3NF? |
|---|---|---|
| books (old) | id → isbn, and isbn → title, author, category | **No.** One row was one physical copy, so two copies repeated title, author and category. Those columns depend on the key only through the ISBN. |
| members | id → name, email, phone | Yes |
| accounts | email → name, salt, digest, role, member_id | Yes |
| loans | id → item, member, dates | Yes |

## Target tables

| Table | Key | Other columns | Rules |
|---|---|---|---|
| books | id | title, author, isbn, category, created_at, updated_at | One row per title or edition. [Spec 010](010-authors.md) later moves the author to its own tables. A filled-in ISBN is unique, so it is also a key and isbn → title no longer breaks 3NF. |
| book_copies | id | book_id → books | One row per physical copy |
| loans | id | copy_id → book_copies, member_id → members, checkout_date, due_date, return_date | No book_id column. It would depend on copy_id, not on the loan. |

Members and accounts do not change. The number of copies, the number available and the loan status are calculated and never stored.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| NF-01 | Inspect the tables. | Title, ISBN and category exist only in books. Authors are stored as in spec 010. Loans refers to a copy and has no book column. |
| NF-02 | Save a book with an ISBN that another book has, ignoring hyphens, spaces and letter case. | Refuse, change nothing and point to adding a copy. Any number of books may have no ISBN. |
| NF-03 | Edit the title of a book with several copies. | One change appears for every copy and in every past loan. |
| CP-01 | Add a book and enter a number of copies from 1 to 100. The form starts at 1. | Save one book and that many copies, and show the new copy codes. Refuse any other value without saving. |
| CP-02 | Look at the catalog as an administrator, then as a reader. | One row per book. The administrator sees free and total copies, such as 2/3. The reader sees Available while at least one copy is free. |
| CP-03 | Open Copies for a selected book. | List each copy code with its status and, if it is on loan, the borrower and due date. |
| CP-04 | Add a copy to an existing book. | The new copy gets its own code and can be lent. Book details are not entered again. |
| CP-05 | Delete a copy. | Ask for confirmation, then remove it. Refuse if the copy has loan history or is the last copy of its book. |
| CP-06 | Delete a book. | Remove the book and its copies together. If any copy has loan history, refuse and keep everything (AC-09). |
| CP-07 | Lend by copy code while another copy of the same book is on loan. | Lend the free copy. Refuse a copy that is on loan and a code that does not exist. |
| CP-08 | A reader borrows a book. | Lend the free copy with the lowest code. Refuse when no copy is free, or when this reader already has a copy of the book on loan. |
| CP-09 | View loans in Checkout or Reports, or export CSV. | Show the copy code beside the title. The CSV has ten columns: Copy ID follows Book ID. |
| CP-10 | A reader opens a management action for copies. | Refuse, as for other administrator actions (RB-02). |
| MG-01 | Open a library saved by the earlier version. | Every old book row becomes a copy with the same code, so labels and loans stay valid. Members, accounts and all loan details are unchanged. |
| MG-02 | The old library has rows with the same title, author and ISBN. | Combine them into one book with several copies. The lowest ID and its category are kept. |
| MG-03 | The old library has one ISBN on rows with different titles or authors. | Keep them as separate books. The lowest ID keeps the ISBN and the others have it cleared, because the correct owner is unknown. |
| MG-04 | The conversion starts. | Save a full copy of the old library beside it first. If anything fails, the library stays as it was. Opening the library again converts nothing. |

## Boundaries and verification

- Category is one label. It determines no other column, so 3NF does not require a separate table. This version also treated the author as one line of text. [Spec 010](010-authors.md) replaces that.
- An account keeps its own name and email. They identify the login and may differ from the contact details in Members ([spec 006](006-authentication.md)).
- Books without an ISBN are not combined when they are added, because the same title can be a different edition.
- Books in the totals now counts titles, not physical copies. Available counts titles with a free copy.
- The desk may lend two copies of one book to the same member. Only self-service refuses that.
- Moving a copy to another book, condition notes and printed labels are out of scope.
- An earlier version of the application cannot open a converted library. It can open the saved copy.

Automated tests cover every criterion. Check clipped text in the new window with a screenshot.

## Glossary

| English name | Vietnamese label |
|---|---|
| Copy, Copies (window and button), Copy ID | Cuốn sách, Các cuốn, Mã cuốn |
| Number of copies, Free/total | Số cuốn, Còn/Tổng |
| Add copy, Delete copy | Thêm cuốn, Xóa cuốn |

See the [test matrix](../traceability-matrix.md) for implementation and evidence.
