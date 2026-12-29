# Member records

Retrospective specification for WBS 2.1 and 2.5.

## User story

As a librarian, I need to find the correct borrower even when names overlap.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| MC-01–MC-03 | Save a name with optional email and phone. | Trim values, reject blank names and return the saved ID. Blank contact fields become empty strings. |
| ME-01–ME-03 | Edit an existing or missing ID. | Update only the selected record. Reject blank names without modifying data. Return false for a missing ID. |
| MS-01–MS-04 | Search the repository by digits, text, blank input, % or _. | Match numeric IDs exactly and names by case-insensitive substring in ID order. Treat wildcards literally. Blank repository queries return no rows. |
| MD-01 | Confirm deletion of a member with loans or a linked account. | Explain the restriction and preserve the record. |
| MD-02 | Confirm deletion of an unlinked member with no loans. | Remove that member and refresh the list. |

## Boundaries and verification

The Members screen lists all records when cleared. Contact email changes do not change sign-in credentials. Name search ignores case for Vietnamese letters. Accents remain significant, so “duc” does not match “Đức”. See the [individual scenarios](../requirements-and-acceptance.md).

See the [test matrix](../traceability-matrix.md) for implementation and evidence.

