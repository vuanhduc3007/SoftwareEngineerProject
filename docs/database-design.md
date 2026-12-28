# SQLite data model

Retrospective schema reference. [database.py](../src/library_management/database.py) defines the tables, indexes and connection settings. The Windows default is `%LOCALAPPDATA%\LibraryManagementSystem\library.db`. The fallback is `~/.library_management/library.db`.

```mermaid
erDiagram
    BOOKS ||--o{ LOANS : identifies
    MEMBERS ||--o{ LOANS : borrows
    MEMBERS o|--o| ACCOUNTS : links
    BOOKS {
        INTEGER id PK
        TEXT title
        TEXT author
        TEXT isbn
        TEXT category
        TEXT created_at
        TEXT updated_at
    }
    MEMBERS {
        INTEGER id PK
        TEXT name
        TEXT email
        TEXT phone
        TEXT created_at
    }
    ACCOUNTS {
        TEXT email PK
        TEXT name
        BLOB salt
        BLOB digest
        TEXT role
        INTEGER member_id FK,UK
    }
    LOANS {
        INTEGER id PK
        INTEGER book_id FK
        INTEGER member_id FK
        TEXT checkout_date
        TEXT due_date
        TEXT return_date
    }
```

| Rule | Enforcement |
|---|---|
| Each book ID is one lendable item | Title and author must contain text. ISBN and category are optional. Indexes cover title, author and ISBN. |
| A member may exist without a login | Name is required. Contact email and phone are optional. Contact email is independent of the account key. |
| Each reader has exactly one member | A unique foreign key and role check require a link for readers and prohibit one for admins. Reader registration inserts both records in one transaction. |
| Loan history survives deletion attempts | Every connection enables foreign keys. Loans restrict deletion of referenced members and books. Accounts restrict deletion of linked members. |
| One open loan per book | The checkout transaction uses BEGIN IMMEDIATE and checks for a null return date before inserting. No unique index enforces this rule for direct SQL writes. |
| Dates and status | Stored loan dates use YYYY-MM-DD. Due and return dates cannot precede checkout. A return date means Returned. Otherwise a due date before today means Overdue. All other loans are Active. |

Loans have indexes on book ID, member ID and due date. History joins current book titles and member names, so edits appear in past transactions. Availability and status are derived. CSV exports omit account credentials and cannot restore the full database.

Initialization creates missing tables and indexes. It does not migrate existing columns. For a file backup, close all running instances before copying the database. Keep backups and real member data outside Git.

