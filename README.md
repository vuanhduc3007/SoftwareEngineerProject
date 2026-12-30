# Library Management System

A Windows desktop application for a librarian to manage books and members, check books out and return them, review loan status and reports, and export loan history to CSV. The app uses Python, Tkinter, and a local SQLite database.

## Project setup

- Python 3.10 or later
- Tkinter and SQLite from the Python standard library
- No third-party runtime dependencies are currently required

Create and activate a virtual environment if desired:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

## Run from the project folder

```powershell
$env:PYTHONPATH = "src"
py -m library_management.app
```

The interface is in Vietnamese. The [glossary](docs/specs/008-user-interface.md#glossary) maps the English names used here and in the specifications to the labels on screen.

On first launch, the library owner should create the first administrator before giving anyone else access. Use **Add admin** while signed in as an administrator to create additional administrators. Sign out to switch accounts.

Readers choose **Create reader account** on the sign-in screen. Select an available book and click **Borrow book** to borrow it for 14 days. **My loans** shows only the signed-in reader's history. Staff record physical returns through **Checkout**.

Email is a local login identifier. No verification email is sent. Each reader registration creates a new member. Existing records are never automatically claimed by email. Editing contact details in Members does not change login credentials. Members linked to accounts and books or members with loan history cannot be deleted.

Each catalog row is one title. Separate several authors with commas. **Copies** lists the physical copies of the selected title, and Checkout uses the copy ID.

Accounts, books, authors, copies and loans share the SQLite database under `%LOCALAPPDATA%\LibraryManagementSystem\library.db` for the current Windows profile. Roles restrict actions inside the application. Anyone with direct write access to this file can change the database. This is a local desktop project, with no shared server.

Opening a library from an earlier version converts it once. Before each step, the application saves the library in the same folder as `library-before-copies.db` or `library-before-authors.db`. Close older versions of the application before that. They cannot open the converted library.

## Sample data

To fill an empty library with 20 books and 10 invented members for a demonstration:

```powershell
$env:PYTHONPATH = "src"
py -m library_management.sample_data
```

The tool keeps existing accounts and changes nothing if the library already has a book or member. Click **Clear** in an open application to show the new books.

## Tests

```powershell
$env:PYTHONPATH = "src"
py -m unittest discover -s tests
```

See [acceptance checks](docs/requirements-and-acceptance.md) and [regression results](docs/test-3.3.md).
The [ERD](docs/erd.md), [database design](docs/database-design.md), [WBS 3.5 documentation spec](docs/specs/sprint-3-wbs-3.5.md), [user guide](docs/user-guide.md), and [final demo flow](docs/demo-guide.md) document the schema, app workflows, and presentation setup.

## Engineering documentation

Start with the [traceability matrix](docs/traceability-matrix.md) to follow a requirement to its feature specification, implementation, tests and remaining checks.

- [Application architecture](docs/architecture.md) and [SQLite schema](docs/database-design.md)
- [Sprint 1 review](docs/sprint-1-review.md), [Sprint 2 review](docs/sprint-2-review.md) and [Sprint 3 review](docs/sprint-3-review.md)

For a behavior change, update the relevant scenario in docs/specs first, agree on the expected result, then link the code and test evidence in the matrix. Record skipped checks separately.
