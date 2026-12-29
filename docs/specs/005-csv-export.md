# Loan history CSV

Retrospective specification for WBS 3.2 – 3.3.

## User story

As an administrator, I need to open the full history in a spreadsheet without corrupting Vietnamese names.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| CSV-01 | Export populated history from Checkout or Reports. | Write one row per loan in ascending loan ID order. Leave the return date empty for open loans. |
| CSV-02 | Export Vietnamese names and titles containing quotes, commas or newlines. | A UTF-8 CSV reader recovers the original values. Include a UTF-8 BOM for Excel. |
| CSV-03 | Try an empty history, cancel the file chooser or select an unwritable destination. | Do not report success. Skip writing on empty history or cancellation. Show Export failed for a write error. |
| CSV-04 | Save to an existing writable file. | Replace the old content with the current history and one header. |

## Boundaries and verification

Column order is Loan ID, Book ID, Copy ID, Book title, Member ID, Member name, Checkout date, Due date, Return date, Status. Check the file with a CSV parser so embedded newlines remain inside fields. Use fictional data for demos.

See the [test matrix](../traceability-matrix.md) for implementation and evidence.

