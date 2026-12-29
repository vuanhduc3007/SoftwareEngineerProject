# SQLite data model

Retrospective schema reference. [database.py](../src/library_management/database.py) defines the tables, indexes and connection settings. The Windows default is `%LOCALAPPDATA%\LibraryManagementSystem\library.db`. The fallback is `~/.library_management/library.db`.

See the standalone [ERD](erd.md) for entities, keys, cardinalities and relationship rules.

| Rule | Enforcement |
|---|---|
| Each book ID is one title | Title and author must contain text. ISBN and category are optional. Indexes cover title and author. A unique index on the normalized ISBN refuses a second book with the same number. |
| Each copy ID is one lendable item | Every copy references one book. The repository creates at least one copy with a book and refuses to delete the last one. |
| A member may exist without a login | Name is required. Contact email and phone are optional. Contact email is independent of the account key. |
| Each reader has exactly one member | A unique foreign key and role check require a link for readers and prohibit one for admins. Reader registration inserts both records in one transaction. |
| Loan history survives deletion attempts | Every connection enables foreign keys. Loans restrict deletion of referenced members and copies. Copies restrict deletion of their book. Accounts restrict deletion of linked members. |
| One open loan per copy | The checkout transaction uses BEGIN IMMEDIATE and checks for a null return date before inserting. No unique index enforces this rule for direct SQL writes. |
| Dates and status | Stored loan dates use YYYY-MM-DD. Due and return dates cannot precede checkout. A return date means Returned. Otherwise a due date before today means Overdue. All other loans are Active. |

Loans have indexes on copy ID, member ID and due date. History joins current book titles and member names, so edits appear in past transactions. Availability and status are derived. CSV exports omit account credentials and cannot restore the full database.

Every table is in third normal form, as shown in [spec 009](specs/009-book-copies-3nf.md).

Initialization creates missing tables and indexes. If loans still has a book_id column, the library comes from the version without copies. It is converted in one transaction after a full copy is saved as library-before-copies.db in the same folder. Other column changes are not migrated. For a file backup, close all running instances before copying the database. Keep backups and real member data outside Git.

