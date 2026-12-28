# Dashboard and reports

Retrospective specification for WBS 3.1 and 3.3.

## User story

As an administrator, I need totals I can reconcile with the saved loans.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| RP-01 | Open Reports with an empty database. | Show zero for Books, Members, Loans, Active, Overdue and Returned, with no loan rows. |
| RP-02 | Open Reports with mixed loan states. | Count all books and members, including those without loans. Loans equals Active + Overdue + Returned. Show one row per loan with ID, book, member, dates and status. |
| RP-03 | Return a book in Checkout while Reports is open, then click Refresh. | The same loan changes status. Returned increases by one, the prior status decreases by one and Loans stays constant. |

## Boundaries and verification

A loan due today remains Active until tomorrow unless returned. A useful fixture is four books, one member and three loans, one of each status. Refresh reads current records. No background synchronization is assumed.

See the [test matrix](../traceability-matrix.md) for implementation and evidence.

