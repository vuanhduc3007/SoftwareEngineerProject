# Entity Relationship Diagram

ERD for the SQLite schema created by `src/library_management/database.py`.

```mermaid
erDiagram
    BOOKS ||--|{ BOOK_AUTHORS : credits
    AUTHORS ||--|{ BOOK_AUTHORS : writes
    BOOKS ||--|{ BOOK_COPIES : owns
    BOOK_COPIES ||--o{ LOANS : has_history
    MEMBERS ||--o{ LOANS : borrows
    MEMBERS o|--o| ACCOUNTS : linked_login

    BOOKS {
        INTEGER id PK
        TEXT title
        TEXT isbn
        TEXT category
        TEXT created_at
        TEXT updated_at
    }

    AUTHORS {
        INTEGER id PK
        TEXT name UK
    }

    BOOK_AUTHORS {
        INTEGER book_id PK, FK
        INTEGER author_id PK, FK
        INTEGER position
    }

    BOOK_COPIES {
        INTEGER id PK
        INTEGER book_id FK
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
        INTEGER copy_id FK
        INTEGER member_id FK
        TEXT checkout_date
        TEXT due_date
        TEXT return_date
    }
```

## Relationship rules

- A book has one or many authors and an author has one or many books. `book_authors` holds one row for each pair, so its key is both IDs. `position` is the order on the cover and is unique within a book. The application requires an author for every book and removes an author without books; the schema cannot express those rules.
- A book has one or many copies. Each copy belongs to one book. The application keeps at least one copy; the schema cannot express that rule.
- A copy can have zero or many loan-history records. Each loan references one copy and reaches the book through it.
- A filled-in ISBN is unique, ignoring hyphens, spaces and letter case.
- A member can have zero or many loan-history records. Each loan references one member.
- A member can link to zero or one account. An account links to zero or one member: admin accounts have no member link; reader accounts must have one.
- `accounts.member_id` is nullable and unique. The role constraint requires it for readers and forbids it for admins.
- Loans use `ON DELETE RESTRICT`, so copies and members referenced by loan history cannot be deleted. A book cannot be deleted while it has copies, and the application removes both in one transaction. A member linked to an account also cannot be deleted.
- `return_date` is nullable. Loan status, the number of copies and availability are derived; none is stored as a separate column.
- Only one active loan per copy is enforced by the checkout transaction in application code. The schema does not add a unique index for this rule.

Every table is in third normal form. [Spec 009](specs/009-book-copies-3nf.md) lists the dependencies and [spec 010](specs/010-authors.md) covers authors.

The database schema and enforcement details are documented in [database-design.md](database-design.md).
