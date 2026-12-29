# Role permissions and borrowing

Retrospective specification for the reader extension in 3.4.

## User story

As a reader, I need to borrow for myself and view only my history.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| RB-01 | An administrator signs in. | Allow catalog maintenance, Members, Checkout, Process return, Reports, CSV export and Add admin. |
| RB-02 | A reader signs in or attempts an admin action. | Show search, availability, Borrow book and My loans. Hide management actions and reject admin callbacks. |
| RB-03 | Confirm borrowing a book with a free copy. | Use the signed-in member and set the due date to today plus 14 days. Cancellation or an unavailable book creates no new loan. [spec 009](009-book-copies-3nf.md) says which copy is lent. |
| RB-04 | Two members have loans and a reader opens My loans. | Show only the linked member’s records, including returned items. Staff handle physical returns. |
| RB-05 | Sign out and attempt to borrow. | Require a new authenticated reader session. |

## Boundaries and verification

The role checks apply inside the desktop application. Direct filesystem access to the database is outside this boundary. Reader permissions never depend on an editable contact email.

See the [test matrix](../traceability-matrix.md) for implementation and evidence.

