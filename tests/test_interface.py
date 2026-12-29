"""Checks for docs/specs/008-user-interface.md."""

import tempfile
import tkinter as tk
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from library_management.app import (
    BookForm, ConfirmDeleteDialog, LibraryApplication, LoanWindow, MemberWindow,
)
from library_management.theme import COLOR_BG, COLOR_ROW_ALT, COLOR_ROW_SELECTED, COLOR_TEXT
from library_management.widgets import DataTable, NavItem, RoundedButton


def walk(widget):
    yield widget
    for child in widget.winfo_children():
        yield from walk(child)


def contrast(first, second):
    def luminance(color):
        channels = [int(color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


class InterfaceTests(unittest.TestCase):
    PASSWORD = "test-password"

    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        for name in ("messagebox", "filedialog"):
            patcher = patch(f"library_management.app.{name}")
            patcher.start()
            self.addCleanup(patcher.stop)
        self.path = Path(temp_dir.name) / "library.db"
        try:
            self.app = LibraryApplication(self.path)
        except tk.TclError as error:
            self.skipTest(f"No display available: {error}")
        self.addCleanup(self.app.destroy)
        self.app.accounts.register("Admin", "admin@example.org", self.PASSWORD, admin=True)
        self.app.accounts.register("Reader", "reader@example.org", self.PASSWORD)
        self.sign_in("admin")

    def sign_in(self, role):
        self.app._show_form("login")
        self.app._login(f"{role}@example.org", self.PASSWORD)

    def nav(self):
        return [w.cget("text") for w in walk(self.app) if isinstance(w, NavItem)]

    def totals(self):
        return {label: int(value.get()) for label, value in self.app.totals.values.items()}

    def add_loans(self):
        """Reader (member 1) has one active and one overdue loan. Member 2 has one of each."""
        self.app.member_repository.add_member("Other")
        for number in range(6):
            self.app.repository.add_book(f"Book {number}", "Author")
        today = date.today()
        checkout = self.app.loan_repository.checkout_book
        for book, member in ((1, 1), (2, 2)):
            checkout(book, member, today)
        for book, member in ((3, 1), (4, 2)):
            checkout(book, member, today - timedelta(days=1), today - timedelta(days=9))
        self.app.loan_repository.return_loan(
            checkout(5, 1, today - timedelta(days=1), today - timedelta(days=9)))

    def test_sidebar_matches_role(self):
        """UI-01"""
        self.assertEqual(
            self.nav(), ["Books", "Checkout", "Members", "Reports", "Add admin", "Sign out"])
        self.sign_in("reader")
        self.assertEqual(self.nav(), ["Books", "My loans", "Sign out"])
        texts = [w.cget("text") for w in walk(self.app) if w.winfo_class() == "Label"]
        self.assertEqual(texts.count("Reader"), 2)  # name and role

    def test_totals_match_role(self):
        """UI-02"""
        self.add_loans()
        self.app._load_books()
        self.assertEqual(self.totals(), {"Books": 6, "Members": 2, "On loan": 4, "Overdue": 2})
        self.sign_in("reader")
        self.assertEqual(self.totals(), {"Books": 6, "Available": 2, "My loans": 2, "Overdue": 1})

    def test_totals_follow_changes_in_other_windows(self):
        """UI-03"""
        self.app._save_book(None, "Book", "Author", "", "")
        members = MemberWindow(self.app, self.app.member_repository)
        members.fields[0].set("New member")
        members._save()
        self.assertEqual(self.totals(), {"Books": 1, "Members": 2, "On loan": 0, "Overdue": 0})

        loans = LoanWindow(self.app, self.path)
        loans.book_id_var.set("1")
        loans.member_id_var.set("1")
        loans._checkout()
        self.assertEqual(self.totals()["On loan"], 1)
        loans._return()
        self.assertEqual(self.totals()["On loan"], 0)

        with patch("library_management.app.ConfirmDeleteDialog") as dialog:
            dialog.return_value.confirmed = True
            members.wait_window = self.app.wait_window = lambda _window=None: None
            members.table.selection_set("2")
            members._delete()
            self.assertEqual(self.totals()["Members"], 1)
            self.app._save_book(None, "Second", "Author", "", "")
            self.app.book_table.selection_set(self.app.book_table.get_children()[1])
            self.app._delete_book()
            self.assertEqual(self.totals()["Books"], 1)

    def test_reports_totals_are_separate_and_match_rows(self):
        """UI-04"""
        self.add_loans()
        reports = LoanWindow(self.app, self.path, reports=True)
        values = {label: int(value.get()) for label, value in reports.totals.values.items()}
        statuses = [reports.loan_table.set(row, "status") for row in reports.loan_table.get_children()]
        self.assertEqual(
            values,
            {"Books": 6, "Members": 2, "Loans": len(statuses),
             **{name: statuses.count(name) for name in ("Active", "Overdue", "Returned")}},
        )

    def test_status_is_text_with_supporting_color(self):
        """UI-05"""
        self.add_loans()
        tree = LoanWindow(self.app, self.path).loan_table
        seen = {tree.set(row, "status"): tree.item(row, "tags")[0] for row in tree.get_children()}
        self.assertEqual(seen, {name: name for name in ("Active", "Overdue", "Returned")})
        colors = {name: str(tree.tag_configure(name, "foreground")) for name in seen}
        self.assertEqual(colors["Active"], "")
        self.assertEqual(colors["Overdue"], DataTable.STATUS_COLORS["Overdue"])
        self.assertNotEqual(colors["Overdue"], colors["Returned"])
        self.sign_in("reader")
        tree = self.app.book_table
        self.assertEqual({tree.set(row, "availability") for row in tree.get_children()},
                         {"Available", "On loan"})

    def test_empty_message_appears_only_without_rows(self):
        """UI-06"""
        tables = [
            (self.app.books, "No books found."),
            (LoanWindow(self.app, self.path).loans, "No loan history found."),
            (LoanWindow(self.app, self.path, reports=True).loans, "No loan history found."),
        ]
        members = MemberWindow(self.app, self.app.member_repository)
        members._on_search_focus_in()
        members.query.set("absent")
        members._refresh()
        tables.append((members.members, "No members found."))
        for table, message in tables:
            with self.subTest(message=message):
                self.assertEqual(table.empty_label.cget("text"), message)
                self.assertEqual(table.empty_label.winfo_manager(), "place")
        self.app._save_book(None, "Book", "Author", "", "")
        self.assertEqual(self.app.books.empty_label.winfo_manager(), "")

        self.sign_in("reader")
        self.app._my_loans()
        window = next(w for w in self.app.winfo_children() if isinstance(w, tk.Toplevel))
        self.assertEqual(window.loans.empty_label.cget("text"), "No loans yet.")

    def test_buttons_work_from_the_keyboard(self):
        """UI-07"""
        calls = []
        controls = (RoundedButton(self.app, "Button", lambda: calls.append(1)),
                    NavItem(self.app, "Item", lambda: calls.append(1)))
        for control in controls:
            control.place(x=0, y=0)
            self.app.update()
            control.focus_force()
            self.app.update()
            for key in ("<Return>", "<space>"):
                with self.subTest(control=type(control).__name__, key=key):
                    calls.clear()
                    control.event_generate(key)
                    self.assertEqual(calls, [1])
        for widget in walk(self.app):
            if isinstance(widget, RoundedButton) or (
                isinstance(widget, NavItem) and widget.cget("text") != "Books"
            ):
                self.assertEqual(int(widget.cget("takefocus")), 1)

    def test_return_on_cancel_does_not_delete(self):
        """UI-07"""
        dialog = ConfirmDeleteDialog(self.app)
        self.app.update()
        buttons = [w for w in walk(dialog) if isinstance(w, RoundedButton)]
        cancel = next(button for button in buttons if button._text == "Cancel")
        cancel.focus_force()
        self.app.update()
        cancel.event_generate("<Return>")
        self.assertFalse(dialog.winfo_exists())
        self.assertFalse(dialog.confirmed)

    def test_windows_fit_screen_and_show_every_column(self):
        """UI-09"""
        members = MemberWindow(self.app, self.app.member_repository)
        loans = LoanWindow(self.app, self.path)
        reports = LoanWindow(self.app, self.path, reports=True)
        for window, table in ((self.app, self.app.books), (members, members.members),
                              (loans, loans.loans), (reports, reports.loans)):
            with self.subTest(window=window.title()):
                window.update()
                self.assertLessEqual(window.winfo_width(), window.winfo_screenwidth())
                self.assertLessEqual(window.winfo_height(), window.winfo_screenheight())
                window.geometry("{}x{}".format(*window.minsize()))
                window.update()
                widths = [table.tree.column(key, "width") for key in table.tree["columns"]]
                self.assertLessEqual(sum(widths), table.tree.winfo_width())

    def test_text_contrast(self):
        """UI-08"""
        self.add_loans()
        LoanWindow(self.app, self.path)
        LoanWindow(self.app, self.path, reports=True)
        MemberWindow(self.app, self.app.member_repository)
        BookForm(self.app, self.app._save_book)
        ConfirmDeleteDialog(self.app)
        self.app._new_admin()

        def check_labels():
            for widget in walk(self.app):
                if widget.winfo_class() in ("Label", "Entry"):
                    yield str(widget), widget.cget("fg"), widget.cget("bg")

        pairs = set((fg, bg) for _name, fg, bg in check_labels())
        self.sign_in("reader")
        pairs |= set((fg, bg) for _name, fg, bg in check_labels())
        self.app._show_form("reader")
        pairs |= set((fg, bg) for _name, fg, bg in check_labels())
        for background, text, _border, hover in RoundedButton.VARIANTS.values():
            pairs |= {(text, background), (text, hover)}
        for color in (COLOR_TEXT, *DataTable.STATUS_COLORS.values()):
            pairs |= {(color, row) for row in (COLOR_BG, COLOR_ROW_ALT, COLOR_ROW_SELECTED)}
        for foreground, background in sorted(pairs):
            with self.subTest(foreground=foreground, background=background):
                self.assertGreaterEqual(contrast(foreground, background), 4.5)


if __name__ == "__main__":
    unittest.main()
