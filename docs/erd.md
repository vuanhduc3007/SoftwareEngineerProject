# Entity Relationship Diagram

ERD for the SQLite schema created by `src/library_management/database.py`.

```mermaid
erDiagram
    BOOKS ||--o{ LOANS : has_history
    MEMBERS ||--o{ LOANS : borrows
    MEMBERS o|--o| ACCOUNTS : linked_login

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
        INTEGER member_id FK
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

## Relationship rules

- A book can have zero or many loan-history records. Each loan references one book.
- A member can have zero or many loan-history records. Each loan references one member.
- A member can link to zero or one account. An account links to zero or one member: admin accounts have no member link; reader accounts must have one.
- `accounts.member_id` is nullable and unique. The role constraint requires it for readers and forbids it for admins.
- Loans use `ON DELETE RESTRICT`, so books and members referenced by loan history cannot be deleted. A member linked to an account also cannot be deleted.
- `return_date` is nullable. Loan status and book availability are derived from loan dates and return state; neither is stored as a separate column.
- Only one active loan per book is enforced by the checkout transaction in application code. The schema does not add a unique index for this rule.

The database schema and enforcement details are documented in [database-design.md](database-design.md).
