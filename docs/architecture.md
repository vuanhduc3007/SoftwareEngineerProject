# Desktop architecture

The application runs as one process per launch and uses the current Windows profile.

```mermaid
flowchart TD
    Start[".pyw launcher or Python module"] --> UI["app.py · Tkinter"]
    UI --> Form["signin.py · account forms"]
    UI --> Look["theme.py, widgets.py and dialogs.py · shared look"]
    Look --> Input["ime.py · Vietnamese typing on Windows"]
    Form --> Look
    Sample["sample_data.py · demo records"] --> Catalog
    Form --> Auth["accounts.py · registration and session"]
    UI --> Auth
    UI --> Catalog["books.py and members.py"]
    UI --> Loans["loans.py · circulation"]
    UI --> Reports["reports.py · counts and rows"]
    UI --> Export["exports.py · CSV"]
    Reports --> Loans
    Export --> Loans
    Export --> File["Selected CSV file"]
    Auth --> DB["database.py · SQLite"]
    Catalog --> DB
    Catalog --> Names["authors.py · author names and links"]
    DB --> Names
    Loans --> DB
    Reports --> DB
```

## Control flow

1. The launcher loads the package from src. LibraryApplication initializes the repositories and selects first-admin setup or sign-in.
2. Successful login stores the account in memory. The main window selects controls by role. Management callbacks check the role again. Checkout, Members, Reports, My loans and Copies are pages inside the main window. Pages other than Copies stay in memory until sign-out and reload their data when shown. Sign-out clears the session and destroys every page and dialog.
3. Reader checkout takes the member ID from the session. LoanRepository.borrow_book then picks the free copy with the lowest ID. Admin checkout takes a copy ID, a member ID and the date from the form and calls checkout_copy. Both acquire a write transaction before checking availability.
4. A return updates only an open loan. Reports derive status from dates. Refresh queries the database again. Members and Checkout send a DataChanged event after a change, and the main window then recalculates its totals. Export reads the complete history independently of screen order.

## Failure boundaries

Invalid inputs leave the form available for correction. SQLite restricts deletion of referenced records. The repositories translate constraint errors into validation errors, and the UI reports them. CSV write errors do not change circulation records.

The database is local to a Windows profile. There is no API, server or cross-device synchronization. The application role controls do not protect a database file from direct access. See [schema and storage](database-design.md) and [verification](traceability-matrix.md).

