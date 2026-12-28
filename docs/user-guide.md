# Library Management System user guide

Start the application using the commands in the [README](../README.md).

| Screen | What to do |
| --- | --- |
| Books | Select **Add** to create a book. Enter a title and author. Select a row to edit or delete it. Search by title, author, ISBN or category. |
| Members | Add a member with a name and optional contact details. Search by ID or name. Select a row to edit or delete it. |
| Checkout | Enter the book ID, member ID and due date in `YYYY-MM-DD` format. To return a book, enter its loan ID under **Loan history** and select **Process return**. |
| Reports | Review totals for books, members and loans, with loan counts by status. **Active** counts open loans due today or later. **Overdue** counts open loans past their due date. Select **Refresh** after changes in other windows. |
| Export CSV | In **Reports**, select **Export CSV** and choose a destination. The file contains all loan records, newest first, with the loan ID, book, member, checkout date, due date, return date and status. An open loan has a blank return date. |

Books and members referenced by loan history are protected from deletion.

## Demo script

1. Add a sample book and a member. Use search to find both records and note their IDs.
2. Check out the book to the member with a future due date. Attempt another checkout of the same book and verify that the application rejects it.
3. Open **Reports**. Verify that the new loan appears as Active and the totals include the sample records.
4. Return the loan in **Checkout**. Refresh **Reports** and verify that its status changes to Returned and the return date appears.
5. Export the history and open the CSV. Compare the sample loan's fields with the report.
6. Close and reopen the application. Find the sample book, member and returned loan again to verify persistence.
