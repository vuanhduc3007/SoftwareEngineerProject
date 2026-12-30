"""Regression tests that drive the main workflows through the application windows."""

import csv
import tempfile
import tkinter as tk
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from library_management.app import BookForm, LibraryApplication, LoanWindow, MemberWindow
from library_management.database import connection_scope
from library_management.widgets import DataTable


class ApplicationRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.folder = Path(self.temp_dir.name)
        self.database_path = self.folder / "library.db"

        # Replace blocking dialogs; tests check how they were called.
        for name in ("dialogs", "filedialog", "ConfirmDeleteDialog"):
            patcher = patch(f"library_management.app.{name}")
            setattr(self, name, patcher.start())
            self.addCleanup(patcher.stop)
        self.ConfirmDeleteDialog.return_value.confirmed = True

        self.app = None
        self.open_app()
        self.addCleanup(self.close_app)

    def open_app(self):
        try:
            self.app = LibraryApplication(self.database_path)
        except tk.TclError as error:
            self.skipTest(f"No display available: {error}")
        self.app.withdraw()
        if not self.app.accounts.has_admin():
            self.app.accounts.register("Admin", "admin@example.org", "test-password", admin=True)
        self.app._login("admin@example.org", "test-password")
        self.app.wait_window = lambda _window=None: None

    def close_app(self):
        if self.app is not None:
            self.app.destroy()
            self.app = None

    def open_members(self):
        window = MemberWindow(self.app, self.app.member_repository)
        window.wait_window = lambda _window=None: None
        return window

    def open_loans(self):
        return LoanWindow(self.app, self.database_path)

    @staticmethod
    def rows(table):
        return [
            tuple(str(value) for value in table.item(item, "values"))
            for item in table.get_children()
        ]

    @staticmethod
    def totals(window):
        return {label: int(value.get()) for label, value in window.totals.values.items()}

    def add_book(self, title="Clean Code", author="Robert Martin"):
        self.app._save_book(None, title, author, "", "")
        return self.app.repository.list_books()[-1].id

    def add_member(self, name="Nguyễn Văn Ánh"):
        window = self.open_members()
        window.fields[0].set(name)
        window._save()
        member_id = int(window.table.selection()[0])
        window.destroy()
        return member_id

    def checkout(self, window, book_id, member_id):
        window.copy_id_var.set(str(self.app.repository.list_copies(book_id)[0]["id"]))
        window.member_id_var.set(str(member_id))
        window._checkout()

    def select_book(self, book_id):
        index = self.app._book_ids.index(book_id)
        self.app.book_table.selection_set(self.app.book_table.get_children()[index])

    def test_reader_access_and_private_history(self):
        book = self.add_book()
        other = self.add_book("Other title")
        self.checkout(self.open_loans(), other, self.add_member())
        self.app._show_form("reader")
        form = self.app.form
        for entry, value in zip(form.fields.values(), ("Reader", "reader@example.org",
                                                        "password1", "password1")):
            entry.insert(0, value)
        form.submit()
        reader = self.app.accounts.require("reader")
        for action in (self.app._open_loans, self.app._open_members, self.app._open_reports,
                       self.app._new_admin, self.app._add_book, self.app._edit_book,
                       self.app._delete_book, self.app._open_copies):
            with self.assertRaises(PermissionError):
                action()
        with self.assertRaises(PermissionError):
            self.app.accounts.register("Admin", "second@example.org", "password1", admin=True)
        self.select_book(book)
        self.dialogs.askyesno.return_value = True
        self.app._borrow()
        self.assertEqual(self.app.repository.get_book(book).available, 0)
        self.assertEqual(self.app.loan_repository.list_loans(reader.member_id)[0]["book_id"], book)
        self.app._my_loans()
        window = next(w for w in self.app.winfo_children() if isinstance(w, tk.Toplevel))
        self.assertEqual([row[0] for row in self.rows(window.loans.tree)], ["Clean Code"])
        self.app._show_form("login")
        self.assertFalse(window.winfo_exists())
        with self.assertRaises(PermissionError):
            self.app._borrow()
        self.close_app()
        self.open_app()
        self.app._show_form("login")
        self.app._login(" READER@example.org ", "password1")
        self.assertEqual(self.app.accounts.current, reader)
        self.assertEqual(len(self.app.loan_repository.list_loans(reader.member_id)), 1)

    def test_registered_reader_has_blank_phone(self):
        """MC-03: a missing phone is stored as "" and never shown as "None"."""
        self.app.accounts.register("Reader", "reader@example.org", "password1")
        member = self.app.member_repository.list_members()[0]
        self.assertEqual(member["phone"], "")

        # Readers registered by earlier versions still have NULL in the database.
        with connection_scope(self.database_path) as connection:
            connection.execute("UPDATE members SET phone = NULL")
        table = self.open_members().table
        self.assertEqual(
            self.rows(table), [(str(member["id"]), "Reader", "reader@example.org", "")]
        )

    def test_reader_loan_is_due_in_14_days(self):
        book = self.add_book()
        self.app.accounts.register("Reader", "reader@example.org", "test-password")
        self.app._login("reader@example.org", "test-password")
        self.select_book(book)
        self.dialogs.askyesno.return_value = False
        self.app._borrow()
        self.assertEqual(self.app.loan_repository.list_loans(), [])

        self.dialogs.askyesno.return_value = True
        self.app._borrow()
        loan, = self.app.loan_repository.list_loans()
        lent, due = (date.fromisoformat(loan[key]) for key in ("checkout_date", "due_date"))
        self.assertEqual(due - lent, timedelta(days=14))

    def test_admin_registration_and_invalid_credentials(self):
        accounts = self.app.accounts
        accounts.register("Second", "second@example.org", "password2", admin=True)
        self.app._show_form("login")
        with self.assertRaises(ValueError):
            accounts.login("second@example.org", "invalid")
        self.assertIsNone(accounts.current)
        self.app._login("second@example.org", "password2")
        self.assertEqual(accounts.require("admin").name, "Second")
        with self.assertRaises(ValueError):
            accounts.register("Duplicate", "SECOND@example.org", "password2")
        with self.assertRaises(ValueError):
            accounts.register("Reader", "bad-address", "password2")
        self.assertEqual(self.app.member_repository.list_members(), [])

    def test_returned_book_history_survives_delete(self):
        book = self.add_book()
        member = self.add_member()
        loans = self.open_loans()
        self.checkout(loans, book, member)
        loans._return()
        self.select_book(book)
        self.app._delete_book()
        self.assertEqual(self.dialogs.showerror.call_args.args[0], "Không thể xóa")
        self.assertIsNotNone(self.app.loan_repository.list_loans(member)[0]["return_date"])

    def test_full_workflow_persists_and_exports_after_restart(self):
        book_id = self.add_book("Lập trình Python")
        member_id = self.add_member()
        loans = self.open_loans()
        self.checkout(loans, book_id, member_id)
        self.assertEqual(self.rows(loans.loan_table)[0][-1], "Đang mượn")

        loans._return()
        self.assertEqual(self.rows(loans.loan_table)[0][-1], "Đã trả")
        self.checkout(loans, book_id, member_id)
        self.dialogs.showerror.assert_not_called()

        self.close_app()
        self.open_app()

        self.assertEqual(self.rows(self.app.book_table)[0][1], "Lập trình Python")
        loans = self.open_loans()
        destination = self.folder / "history.csv"
        self.filedialog.asksaveasfilename.return_value = str(destination)
        loans._export_csv()

        with open(destination, encoding="utf-8-sig", newline="") as csv_file:
            exported = list(csv.DictReader(csv_file))
        today = date.today().isoformat()
        due = (date.today() + timedelta(days=14)).isoformat()
        self.assertEqual(
            [
                (
                    row["Loan ID"], row["Copy ID"], row["Book title"], row["Member name"],
                    row["Checkout date"], row["Due date"], row["Return date"],
                    DataTable.STATUS_LABELS[row["Status"]],
                )
                for row in exported
            ],
            self.rows(loans.loan_table),
        )
        self.assertEqual(
            [(row["Due date"], row["Return date"], row["Status"]) for row in exported],
            [(due, today, "Returned"), (due, "", "Active")],
        )
        self.assertIn("Đã xuất 2 lượt mượn", loans.status_var.get())

    def test_book_required_fields(self):
        """AC-02: the form must stay open and show the invalid field."""
        form = BookForm(self.app, self.app._save_book)
        for title, author, field in (("  ", "An", "tên sách"), ("Book", "", "tác giả")):
            with self.subTest(field=field):
                self.dialogs.reset_mock()
                form.title_var.set(title)
                form.author_var.set(author)
                form._save()
                self.dialogs.showerror.assert_called_once()
                self.assertIn(field, self.dialogs.showerror.call_args.args[1])
                self.assertTrue(form.winfo_exists())
                self.assertEqual(self.app.repository.list_books(), [])

    def test_book_search_without_matches(self):
        """AC-06: no stale rows after a failed search."""
        book_id = self.add_book()
        self.app._has_placeholder = False
        self.app.search_var.set("absent-title")
        self.app._search()
        self.assertEqual(self.rows(self.app.book_table), [])
        self.assertEqual(self.app.books.empty_label.cget("text"), "Không tìm thấy sách.")
        self.app._clear_search()
        self.assertEqual(self.app._book_ids, [book_id])

    def test_cancel_book_deletion(self):
        """AC-08: declining confirmation leaves the catalog unchanged."""
        book_id = self.add_book()
        self.select_book(book_id)
        self.ConfirmDeleteDialog.return_value.confirmed = False
        self.app._delete_book()
        self.ConfirmDeleteDialog.assert_called_once()
        self.assertEqual(self.app._book_ids, [book_id])
        self.assertIsNotNone(self.app.repository.get_book(book_id))

    def test_book_edit_search_and_delete(self):
        first_id = self.add_book("Clean Code")
        second_id = self.add_book("Refactoring", "Martin Fowler")
        self.app._save_book(first_id, "Clean Code 2", "Robert Martin", "", "Software")

        self.app._has_placeholder = False
        self.app.search_var.set("software")
        self.app._search()
        self.assertEqual([row[1] for row in self.rows(self.app.book_table)], ["Clean Code 2"])

        self.app._clear_search()
        self.select_book(second_id)
        self.app._delete_book()
        self.assertEqual(self.app._book_ids, [first_id])

    def test_edited_names_appear_in_loan_history(self):
        book_id, member_id = self.add_book(), self.add_member()
        self.checkout(self.open_loans(), book_id, member_id)

        self.app._save_book(book_id, "New title", "Robert Martin", "", "")
        members = self.open_members()
        members.table.selection_set(str(member_id))
        members._edit()
        members.fields[0].set("New name")
        members._save()

        self.assertEqual(
            self.rows(self.open_loans().loan_table)[0][2:4], ("New title", "New name")
        )

    def test_unavailable_book_cannot_be_checked_out_again(self):
        book_id, member_id = self.add_book(), self.add_member()
        loans = self.open_loans()
        self.checkout(loans, book_id, member_id)
        self.checkout(loans, book_id, member_id)

        self.dialogs.showerror.assert_called_once_with(
            "Không thể cho mượn", "Cuốn sách này đang được mượn.", parent=loans
        )
        self.assertEqual(len(self.rows(loans.loan_table)), 1)

    def test_member_with_loan_history_cannot_be_deleted(self):
        book_id, member_id = self.add_book(), self.add_member()
        self.checkout(self.open_loans(), book_id, member_id)
        members = self.open_members()
        members.table.selection_set(str(member_id))
        members._delete()

        self.dialogs.showerror.assert_called_once()
        self.assertIsNotNone(self.app.member_repository.get_member(member_id))

    def test_book_with_loan_history_shows_error_when_deleted(self):
        book_id, member_id = self.add_book(), self.add_member()
        self.checkout(self.open_loans(), book_id, member_id)
        self.select_book(book_id)
        self.app._delete_book()

        self.dialogs.showerror.assert_called_once()
        self.assertIsNotNone(self.app.repository.get_book(book_id))

    def test_reports_match_saved_records_and_export(self):
        member_id = self.add_member()
        book_ids = [self.add_book(title) for title in ("One", "Two", "Three", "Four")]
        loans = self.open_loans()
        self.checkout(loans, book_ids[0], member_id)
        yesterday = date.today() - timedelta(days=1)
        self.app.loan_repository.checkout_copy(
            self.app.repository.list_copies(book_ids[1])[0]["id"], member_id, yesterday, yesterday)

        self.app._open_reports()
        reports = self.app.winfo_children()[-1]
        self.assertEqual(
            self.totals(reports),
            {"Books": 4, "Members": 1, "Loans": 2, "Active": 1, "Overdue": 1, "Returned": 0},
        )

        self.checkout(loans, book_ids[2], member_id)
        loans._return()
        reports._refresh_history()
        self.assertEqual(
            self.totals(reports),
            {"Books": 4, "Members": 1, "Loans": 3, "Active": 1, "Overdue": 1, "Returned": 1},
        )

        destination = self.folder / "report.csv"
        self.filedialog.asksaveasfilename.return_value = str(destination)
        reports._export_csv()
        with open(destination, encoding="utf-8-sig", newline="") as csv_file:
            exported = {
                (row["Loan ID"], row["Book title"], row["Status"])
                for row in csv.DictReader(csv_file)
            }
        self.assertEqual(
            {(loan, title, DataTable.STATUS_LABELS[status]) for loan, title, status in exported},
            {(row[0], row[2], row[-1]) for row in self.rows(reports.loan_table)}
        )
        self.assertEqual({status for _, _, status in exported}, {"Active", "Overdue", "Returned"})

    def test_export_handles_empty_history_cancel_and_unwritable_file(self):
        loans = self.open_loans()
        loans._export_csv()
        self.dialogs.showinfo.assert_called_once()
        self.filedialog.asksaveasfilename.assert_not_called()

        self.checkout(loans, self.add_book(), self.add_member())
        self.filedialog.asksaveasfilename.return_value = ""
        loans._export_csv()
        self.assertEqual(list(self.folder.glob("*.csv")), [])
        self.dialogs.showerror.assert_not_called()

        self.filedialog.asksaveasfilename.return_value = str(
            self.folder / "missing-folder" / "history.csv"
        )
        loans._export_csv()
        self.dialogs.showerror.assert_called_once()
        self.assertEqual(self.dialogs.showerror.call_args.args[0], "Không thể xuất")


if __name__ == "__main__":
    unittest.main()
