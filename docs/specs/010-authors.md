# Books with several authors

Specification written before the code. It replaces the rule in [spec 009](009-book-copies-3nf.md) that the author is one line of text. Group review is pending.

## User stories

As a librarian, I need to record every author of a book, so that a book by two people is not stored as if one person had both names.

As a reader, I need to find a book by any of its authors.

## Why one author column is not enough

First normal form allows one value in each cell. "David Thomas, Andrew Hunt" is two people in one cell. A table must meet 1NF before it can be in 3NF, so [spec 009](009-book-copies-3nf.md) reaches 3NF only if the author is treated as a single line of text.

One book can have many authors and one author can write many books. A many-to-many relationship needs its own table.

## Target tables

| Table | Key | Other columns | Rules |
|---|---|---|---|
| books | id | title, isbn, category, created_at, updated_at | The author column is removed. |
| authors | id | name | Each name is stored once. |
| book_authors | book_id, author_id | position | One row for each author of a book. Position is the order on the cover and is unique within a book, so (book_id, position) is also a key. |

Copies, members, accounts and loans do not change. In every table, each non-key column depends only on a whole key.

## Acceptance criteria

| ID | Given / When | Expected result |
|---|---|---|
| AU-01 | Inspect the tables. | Books has no author column. Each author name is one row in authors, and book_authors links books to authors. |
| AU-02 | Enter several names in Author, separated by commas or semicolons. | Save each name as an author, in the order entered. The form explains the separator. |
| AU-03 | Enter a name with a suffix, such as "Frederick P. Brooks, Jr." | Save one author. The suffixes are Jr., Sr., II, III and IV, with or without the period. |
| AU-04 | Enter an author who is already stored, with different letter case or extra spaces. | Link the stored author. Do not create a second one or change the stored name. |
| AU-05 | Enter the same author twice for one book. | Link the author once. |
| AU-06 | Leave Author blank or enter only separators. | Refuse and keep the form open, as in AC-02. |
| AU-07 | Search part of any author's name. | Show the book with all its authors in cover order. |
| AU-08 | Edit the authors of a book. | Replace the links of this book only. Other books keep their authors. |
| AU-09 | Edit a book and change only the letter case of a listed author. | Correct the stored name, so every book by this author shows it. |
| AU-10 | Edit or delete a book so that an author has no books left. | Remove the author. If deletion is refused (AC-09), keep the book and its authors. |
| MA-01 | Open a library saved by the version with one author column. | Split each author line by the rules above. Books, copies, members, accounts and loans keep their IDs and details. |
| MA-02 | The conversion starts. | Save a full copy of the old library beside it first. If anything fails, the library stays as it was. Opening the library again converts nothing. |
| MA-03 | Open a library from before spec 009. | Convert copies first and then authors. Save one copy of the library before each step. |
| SD-04 | Load the sample data. | Books with several authors list every author by name. |

## Boundaries and verification

- Two people with exactly the same name share one author row. The application stores nothing that could tell them apart.
- A line such as "Erich Gamma et al." does not name the other authors. The conversion keeps it as one author, and a librarian completes it with Edit.
- An organization whose name contains a comma is split. Enter it without the comma.
- Changing a name to a different name affects only the edited book. A separate screen for authors is out of scope.
- The CSV has no author column and does not change.
- An earlier version of the application cannot open a converted library. It can open the saved copy.

Automated tests cover every criterion. Check the form and long author lists with a screenshot.

See the [test matrix](../traceability-matrix.md) for implementation and evidence.
