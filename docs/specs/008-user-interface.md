# User interface and sample data

Specification for the interface redesign. It changes presentation only. The rules in specs 001–007 still apply. Group review is pending.

## User stories

As a librarian, I need to see the state of the library and reach each task from one screen.

As a presenter, I need a library that already holds books and members without entering them by hand.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| UI-01 | Sign in as an administrator, then as a reader. | A sidebar lists Books, Checkout, Members, Reports and Add admin for the administrator, and only Books and My loans for the reader. Both see their name, role and Sign out. Control labels match the [user guide](../user-guide.md). |
| UI-02 | Open the main window with mixed loan states. | An administrator sees totals for Books, Members, On loan and Overdue. A reader sees Books, Available, My loans and Overdue, where the last two count only their own open loans. On loan and My loans include overdue loans. |
| UI-03 | Add or delete a book or member, check out or return while the main window is open. | The main window totals change without a manual refresh. |
| UI-04 | Open Reports. | Books, Members, Loans, Active, Overdue and Returned appear as separate totals that agree with the table (RP-02). |
| UI-05 | View loans or reader availability. | Each status is written as text. Color only supports it: Overdue is red, Returned and On loan are gray. |
| UI-06 | Open a table with no rows, or search without a match. | A message inside the table explains that it is empty. It disappears when rows return. |
| UI-07 | Use only the keyboard. | Tab reaches every button and sidebar item and shows which one has focus. Enter or Space runs it once. Enter on Cancel in a delete dialog does not delete. |
| UI-08 | Compare text with its background color. | Every text and background pair has a contrast ratio of at least 4.5:1 (WCAG AA). |
| UI-09 | Open each window on a 1366×768 display, then at its minimum size. | The window fits the screen, no label, button or input is cut off, and every table column stays visible. On Windows, text is sharp at 125% and 150% scaling. |
| SD-01 | Run the sample data tool on a library with no books and no members. | It adds 20 books and 10 members and reports both counts. Accounts are unchanged and no loan is created. |
| SD-02 | Run the tool when any book or member exists. | It changes nothing and explains why. |
| SD-03 | Inspect the sample members. | Names are invented, email addresses use example.com, and phone numbers are placeholders. |

## Boundaries and verification

Checkout, Members, Reports and My loans remain separate windows. Database tables, roles, validation and the CSV format do not change. A dark theme and a Vietnamese interface are out of scope.

UI-01–UI-08 and SD-01–SD-03 are checked by automated tests. For UI-09, a test covers window size and table columns. Clipped text and sharpness need a screenshot or a manual check.

See the [test matrix](../traceability-matrix.md) for implementation and evidence.
