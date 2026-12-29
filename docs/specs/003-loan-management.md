# Checkout, return and history

Retrospective specification for WBS 2.2 – 2.5.

## User story

As a librarian, I need to record each checkout and return once and retain a reliable loan history.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| CO-01–CO-05 | Submit an existing member, an available copy and a due date on or after checkout. | Create one active loan. Reject missing IDs, unavailable copies and invalid or past due dates without creating a loan. |
| RT-01–RT-03 | Process an active Loan ID, then repeat. | Record today's return and free the copy. A missing or closed loan leaves history unchanged. |
| LH-01–LH-04 | Query history, optionally by member or book. | Include IDs, current book and member names, dates and status. Sort repository results by checkout date then loan ID descending. |
| LH-02, LH-03 | Compare an open loan due today, one due yesterday and a returned loan. | Show Active, Overdue and Returned respectively. Return takes precedence over the due date. |

## Boundaries and verification

Each loan is for one copy, as defined in [spec 009](009-book-copies-3nf.md). Checkout displays ascending loan IDs. The repository supports filters described in the [baseline](../requirements-and-acceptance.md). The UI requests YYYY-MM-DD. Python 3.15 also accepts compact dates such as 20300102. Strict input handling needs a decision.

See the [test matrix](../traceability-matrix.md) for implementation and evidence.

