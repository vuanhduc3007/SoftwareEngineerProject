# Library Management System

A Windows desktop application for a librarian to manage books and members, check books out and return them, review loan status and reports, and export loan history to CSV. The planned stack is Python, Tkinter, and a local SQLite database.

## Project setup

- Python 3.10 or later
- Tkinter and SQLite from the Python standard library
- No third-party runtime dependencies are currently required

Create and activate a virtual environment if desired:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Run from the project root in PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m library_management.app
```

The application saves data in `%LOCALAPPDATA%\LibraryManagementSystem\library.db` on Windows.

See the [user guide and demo script](docs/user-guide.md) and the [requirements and acceptance checks](docs/requirements-and-acceptance.md).

Run the regression suite from the project root with `python -m unittest discover -s tests -v` after setting `PYTHONPATH` as above.
