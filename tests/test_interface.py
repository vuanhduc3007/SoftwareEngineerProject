"""Checks for docs/specs/008-user-interface.md."""

import ast
import sys
import tempfile
import tkinter as tk
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from library_management import dialogs
from library_management.app import (
    BookForm, ConfirmDeleteDialog, CopyPage, LibraryApplication, LoanPage, MemberPage, Page,
)
from library_management.theme import COLOR_BG, COLOR_ROW_ALT, COLOR_ROW_SELECTED, COLOR_TEXT
from library_management.widgets import DataTable, NavItem, RoundedButton, RoundedEntry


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
        for name in ("dialogs", "filedialog"):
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
        checkout = self.app.loan_repository.checkout_copy
        for book, member in ((1, 1), (2, 2)):
            checkout(book, member, today)
        for book, member in ((3, 1), (4, 2)):
            checkout(book, member, today - timedelta(days=1), today - timedelta(days=9))
        self.app.loan_repository.return_loan(
            checkout(5, 1, today - timedelta(days=1), today - timedelta(days=9)))

    def test_sidebar_matches_role(self):
        """UI-01"""
        self.assertEqual(
            self.nav(), ["Sách", "Mượn trả", "Thành viên", "Báo cáo", "Thêm quản trị viên", "Đăng xuất"])
        self.sign_in("reader")
        self.assertEqual(self.nav(), ["Sách", "Lịch sử mượn", "Đăng xuất"])
        texts = [w.cget("text") for w in walk(self.app) if w.winfo_class() == "Label"]
        self.assertIn("Reader", texts)
        self.assertIn("Độc giả", texts)

    def test_totals_match_role(self):
        """UI-02"""
        self.add_loans()
        self.app._load_books()
        self.assertEqual(self.totals(), {"Books": 6, "Members": 2, "On loan": 4, "Overdue": 2})
        self.sign_in("reader")
        self.assertEqual(self.totals(), {"Books": 6, "Available": 2, "My loans": 2, "Overdue": 1})

    def test_totals_follow_changes_on_other_pages(self):
        """UI-03"""
        self.app._save_book(None, "Book", "Author", "", "")
        members = MemberPage(self.app, self.app.member_repository)
        members.fields[0].set("New member")
        members._save()
        self.assertEqual(self.totals(), {"Books": 1, "Members": 2, "On loan": 0, "Overdue": 0})

        loans = LoanPage(self.app, self.path)
        loans.copy_id_var.set("1")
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

    def open_copies(self, **details):
        self.app._save_book(None, "Mắt biếc", "Nguyễn Nhật Ánh", "", "", **details)
        self.app.book_table.selection_set(self.app.book_table.get_children()[-1])
        self.app._open_copies()
        window = self.app.page
        self.assertIsInstance(window, CopyPage)
        window.wait_window = lambda _window=None: None
        return window

    @staticmethod
    def rows(table):
        return [tuple(map(str, table.item(row, "values"))) for row in table.get_children()]

    def test_book_form_asks_for_number_of_copies(self):
        """CP-01"""
        form = BookForm(self.app, self.app._save_book)
        self.assertEqual(form.copies_var.get(), "1")
        form.title_var.set("Số đỏ")
        form.author_var.set("Vũ Trọng Phụng")
        for wrong in ("", "0", "101", "-1", "hai", "1.5", "²"):
            with self.subTest(copies=wrong):
                form.copies_var.set(wrong)
                form._save()
                self.assertTrue(form.winfo_exists())
                self.assertEqual(self.app.repository.list_books(), [])
        form.copies_var.set("3")
        form._save()
        self.assertFalse(form.winfo_exists())
        self.assertEqual(self.app.repository.list_books()[0].copies, 3)
        self.assertIn("Mã cuốn: 1, 2, 3.", self.app.status_var.get())

    def test_book_form_takes_several_authors(self):
        """AU-02, AU-06"""
        form = BookForm(self.app, self.app._save_book)
        labels = [w.cget("text") for w in walk(form) if w.winfo_class() == "Label"]
        self.assertTrue(any("dấu phẩy" in text for text in labels))
        form.title_var.set("The Pragmatic Programmer")
        form.author_var.set(" , ;")
        form._save()
        self.assertTrue(form.winfo_exists())
        self.assertEqual(self.app.repository.list_books(), [])
        form.author_var.set("David Thomas; Andrew Hunt")
        form._save()
        self.assertFalse(form.winfo_exists())
        self.assertEqual(self.rows(self.app.book_table)[0][2], "David Thomas, Andrew Hunt")
        # Saving the edit form without changes keeps both authors.
        edit = BookForm(self.app, self.app._save_book, self.app.repository.list_books()[0])
        edit._save()
        self.assertEqual(self.app.repository.list_books()[0].author, "David Thomas, Andrew Hunt")

    def test_copies_page(self):
        """CP-02, CP-03, CP-04, CP-05, CP-09"""
        window = self.open_copies(copies="2")
        yesterday = date.today() - timedelta(days=1)
        self.app.loan_repository.checkout_copy(1, 1, yesterday, yesterday)
        window._add()
        self.assertEqual(self.rows(window.copies.tree), [
            ("1", "Reader", yesterday.isoformat(), "Quá hạn"),
            ("2", "", "", "Có sẵn"), ("3", "", "", "Có sẵn"),
        ])
        # The catalog follows the change and keeps the selected book.
        self.assertEqual(self.rows(self.app.book_table)[0][-1], "2/3")
        self.assertEqual(len(self.app.book_table.selection()), 1)
        loans = LoanPage(self.app, self.path)
        self.assertEqual(self.rows(loans.loan_table)[0][:3], ("1", "1", "Mắt biếc"))

        with patch("library_management.app.ConfirmDeleteDialog") as dialog, \
                patch("library_management.app.dialogs.showerror") as error:
            window.copies.tree.selection_set("3")
            dialog.return_value.confirmed = False
            window._delete()
            self.assertEqual(len(window.copies.tree.get_children()), 3)
            dialog.return_value.confirmed = True
            window._delete()
            self.assertEqual(self.rows(self.app.book_table)[0][-1], "1/2")
            error.assert_not_called()
            window.copies.tree.selection_set("1")
            window._delete()
            self.assertIn("lịch sử mượn", error.call_args.args[1])

    def test_reader_sees_a_book_while_a_copy_is_free(self):
        """CP-02, CP-08"""
        self.app._save_book(None, "Mắt biếc", "Nguyễn Nhật Ánh", "", "", "2")
        self.app.member_repository.add_member("Other")
        self.app.loan_repository.checkout_copy(1, 2, date.today())
        self.sign_in("reader")
        self.assertEqual(self.rows(self.app.book_table)[0][-1], "Có sẵn")
        self.assertEqual(self.totals()["Available"], 1)
        self.app.book_table.selection_set(self.app.book_table.get_children()[0])
        with patch("library_management.app.dialogs.askyesno", return_value=True):
            self.app._borrow()
        self.assertEqual(self.app.loan_repository.list_loans(member_id=1)[0]["copy_id"], 2)
        self.assertEqual(self.rows(self.app.book_table)[0][-1], "Đang mượn")
        self.assertEqual(self.totals()["Available"], 0)

    def test_reports_totals_are_separate_and_match_rows(self):
        """UI-04"""
        self.add_loans()
        reports = LoanPage(self.app, self.path, reports=True)
        values = {label: int(value.get()) for label, value in reports.totals.values.items()}
        statuses = [reports.loan_table.set(row, "status") for row in reports.loan_table.get_children()]
        self.assertEqual(
            values,
            {"Books": 6, "Members": 2, "Loans": len(statuses),
             **{name: statuses.count(DataTable.STATUS_LABELS[name]) for name in ("Active", "Overdue", "Returned")}},
        )

    def test_status_is_text_with_supporting_color(self):
        """UI-05"""
        self.add_loans()
        tree = LoanPage(self.app, self.path).loan_table
        seen = {tree.set(row, "status"): tree.item(row, "tags")[0] for row in tree.get_children()}
        self.assertEqual(seen, {"Đang mượn": "Active", "Quá hạn": "Overdue", "Đã trả": "Returned"})
        colors = {tag: str(tree.tag_configure(tag, "foreground")) for tag in seen.values()}
        self.assertEqual(colors["Active"], "")
        self.assertEqual(colors["Overdue"], DataTable.STATUS_COLORS["Overdue"])
        self.assertNotEqual(colors["Overdue"], colors["Returned"])
        self.sign_in("reader")
        tree = self.app.book_table
        self.assertEqual({tree.set(row, "availability") for row in tree.get_children()},
                         {"Có sẵn", "Đang mượn"})

    def test_empty_message_appears_only_without_rows(self):
        """UI-06"""
        tables = [
            (self.app.books, "Không tìm thấy sách."),
            (LoanPage(self.app, self.path).loans, "Chưa có lượt mượn nào."),
            (LoanPage(self.app, self.path, reports=True).loans, "Chưa có lượt mượn nào."),
        ]
        members = MemberPage(self.app, self.app.member_repository)
        members._on_search_focus_in()
        members.query.set("absent")
        members._refresh()
        tables.append((members.members, "Không tìm thấy thành viên."))
        for table, message in tables:
            with self.subTest(message=message):
                self.assertEqual(table.empty_label.cget("text"), message)
                self.assertEqual(table.empty_label.winfo_manager(), "place")
        self.app._save_book(None, "Book", "Author", "", "")
        self.assertEqual(self.app.books.empty_label.winfo_manager(), "")

        self.sign_in("reader")
        self.app._my_loans()
        self.assertEqual(self.app.page.loans.empty_label.cget("text"), "Bạn chưa mượn sách nào.")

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
            if isinstance(widget, (RoundedButton, NavItem)):
                self.assertEqual(int(widget.cget("takefocus")), 1)

    def test_return_on_cancel_does_not_delete(self):
        """UI-07"""
        dialog = ConfirmDeleteDialog(self.app)
        self.app.update()
        buttons = [w for w in walk(dialog) if isinstance(w, RoundedButton)]
        cancel = next(button for button in buttons if button._text == "Hủy")
        cancel.focus_force()
        self.app.update()
        cancel.event_generate("<Return>")
        self.assertFalse(dialog.winfo_exists())
        self.assertFalse(dialog.confirmed)

    def toplevels(self):
        return [w for w in walk(self.app) if isinstance(w, tk.Toplevel)]

    def current_nav(self):
        return [w.cget("text") for w in walk(self.app) if isinstance(w, NavItem) and w.current]

    def test_pages_open_in_the_main_window(self):
        """UI-13"""
        self.app._save_book(None, "Book", "Author", "", "")
        for role, names in (("admin", ("Mượn trả", "Thành viên", "Báo cáo", "Sách")),
                            ("reader", ("Lịch sử mượn", "Sách"))):
            self.sign_in(role)
            self.app.update()
            self.assertEqual(self.current_nav(), ["Sách"])
            for name in names:
                with self.subTest(role=role, page=name):
                    item = next(w for w in walk(self.app)
                                if isinstance(w, NavItem) and w.cget("text") == name)
                    item.event_generate("<ButtonRelease-1>")
                    self.app.update()
                    self.assertEqual(self.toplevels(), [])
                    self.assertEqual(self.current_nav(), [name])
                    shown = [w for w in self.app.winfo_children()
                             if isinstance(w, Page) and w.winfo_ismapped()]
                    self.assertEqual(shown, [self.app.page])

    def test_copies_page_returns_to_the_catalog(self):
        """UI-13"""
        catalog = self.app.page
        copies = self.open_copies()
        self.assertEqual(self.toplevels(), [])
        self.assertEqual(self.current_nav(), ["Sách"])
        next(w for w in walk(copies)
             if isinstance(w, RoundedButton) and w._text == "Quay lại")._command()
        self.assertIs(self.app.page, catalog)
        self.assertFalse(copies.winfo_exists())
        self.assertEqual(len(self.app.book_table.selection()), 1)

    def test_pages_keep_input_and_show_current_data(self):
        """UI-14"""
        self.app._save_book(None, "Book", "Author", "", "")
        self.app._open_loans()
        desk = self.app.page
        desk.copy_id_var.set("1")
        self.app._open_reports()
        reports = self.app.page
        self.app._open_catalog()
        self.app._open_loans()
        self.assertIs(self.app.page, desk)
        self.assertEqual(desk.copy_id_var.get(), "1")
        desk.member_id_var.set("1")
        desk._checkout()
        self.app._open_reports()
        self.assertIs(self.app.page, reports)
        self.assertEqual(reports.totals.values["Active"].get(), "1")
        # Another account never sees what was typed before.
        self.sign_in("admin")
        self.app._open_loans()
        self.assertEqual(self.app.page.copy_id_var.get(), "")

    def test_hidden_page_gets_no_keys(self):
        """UI-14"""
        self.app.update()
        self.app.search_entry.focus_force()
        self.app.update()
        self.app._open_members()
        self.app.update()
        self.assertEqual(self.app.focus_get(), self.app.page)

    def test_pages_fit_screen_and_show_every_column(self):
        """UI-09"""
        def pages():
            yield "catalog", self.app.books
            self.app._open_members()
            yield "members", self.app.page.members
            self.app._open_loans()
            yield "checkout", self.app.page.loans
            self.app._open_reports()
            yield "reports", self.app.page.loans
            self.open_copies()
            yield "copies", self.app.page.copies
            self.sign_in("reader")
            yield "reader catalog", self.app.books
            self.app._my_loans()
            yield "my loans", self.app.page.loans

        self.app.update()
        self.assertLessEqual(self.app.winfo_width(), self.app.winfo_screenwidth())
        self.assertLessEqual(self.app.winfo_height(), self.app.winfo_screenheight())
        self.app.geometry("{}x{}".format(*self.app.minsize()))
        for name, table in pages():
            with self.subTest(page=name):
                self.app.update()
                widths = [table.tree.column(key, "width") for key in table.tree["columns"]]
                self.assertLessEqual(sum(widths), table.tree.winfo_width())
                right = self.app.winfo_rootx() + self.app.winfo_width()
                bottom = self.app.winfo_rooty() + self.app.winfo_height()
                for widget in walk(self.app.page):
                    if isinstance(widget, (RoundedButton, RoundedEntry)):
                        self.assertTrue(widget.winfo_ismapped())
                        self.assertGreaterEqual(widget.winfo_width(), widget.winfo_reqwidth())
                        self.assertGreaterEqual(widget.winfo_height(), widget.winfo_reqheight())
                        self.assertLessEqual(widget.winfo_rootx() + widget.winfo_width(), right)
                        self.assertLessEqual(widget.winfo_rooty() + widget.winfo_height(), bottom)

    def test_text_contrast(self):
        """UI-08"""
        self.open_copies()
        self.add_loans()
        LoanPage(self.app, self.path)
        LoanPage(self.app, self.path, reports=True)
        MemberPage(self.app, self.app.member_repository)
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

    def visible_texts(self):
        for widget in walk(self.app):
            kind = widget.winfo_class()
            if kind in ("Tk", "Toplevel"):
                yield widget.title()
            elif isinstance(widget, RoundedButton):
                yield widget._text
            elif kind == "Label":
                yield widget.cget("text")
            elif kind == "Treeview":
                yield from (widget.heading(key, "text") for key in widget["columns"])

    def test_windows_are_in_vietnamese(self):
        """UI-10"""
        # The sample names are data. Email and ISBN are the same in Vietnamese.
        allowed = {"", "Email", "ISBN", "Admin", "Reader"}

        def check(window):
            for text in set(self.visible_texts()) - allowed:
                if any(character.isalpha() for character in text):
                    with self.subTest(window=window, text=text):
                        self.assertFalse(text.isascii())

        LoanPage(self.app, self.path)
        LoanPage(self.app, self.path, reports=True)
        MemberPage(self.app, self.app.member_repository)
        self.open_copies()
        BookForm(self.app, self.app._save_book)
        ConfirmDeleteDialog(self.app)
        self.app._new_admin()
        check("admin")
        self.sign_in("reader")
        self.app._my_loans()
        check("reader")
        for mode in ("login", "reader", "setup"):
            self.app._show_form(mode)
            check(mode)

    def test_messages_are_in_vietnamese(self):
        """UI-10: covers messages that are hard to trigger, by reading the source."""
        source = Path(sys.modules["library_management.app"].__file__).parent
        found = 0
        for path in source.glob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                call = node.exc if isinstance(node, ast.Raise) else node
                if not isinstance(call, ast.Call):
                    continue
                name = ast.unparse(call.func)
                if not (isinstance(node, ast.Raise) or name.startswith("dialogs.")
                        or name.endswith(("_set_status", "status.set"))):
                    continue
                for argument in call.args:
                    if not isinstance(argument, (ast.Constant, ast.JoinedStr)):
                        continue
                    parts = getattr(argument, "values", [argument])
                    text = "".join(part.value for part in parts if isinstance(part, ast.Constant))
                    found += 1
                    with self.subTest(file=path.name, line=node.lineno, text=text):
                        self.assertFalse(text.isascii())
        self.assertGreater(found, 40)

    def test_message_dialogs(self):
        """UI-10: Vietnamese buttons, the right answer, and forms stay modal."""
        form = BookForm(self.app, self.app._save_book)
        self.app.update()
        for button, expected in (("Đồng ý", True), ("Hủy", False)):
            def press():
                dialog = next(w for w in form.winfo_children() if isinstance(w, tk.Toplevel))
                next(w for w in walk(dialog)
                     if isinstance(w, RoundedButton) and w._text == button)._command()

            self.app.after(50, press)
            self.assertIs(dialogs.askyesno("Hỏi", "Tiếp tục?", parent=form), expected)
            self.assertEqual(self.app.grab_current(), form)

    def test_only_fields_without_vietnamese_words_take_exact_keys(self):
        """UI-11, UI-12"""
        def exact(form):
            return {key: entry.master.exact_keys for key, entry in form.fields.items()}

        self.app._show_form("login")
        self.assertEqual(exact(self.app.form), {"email": True, "password": True})
        self.app._show_form("reader")
        self.assertEqual(exact(self.app.form),
                         {"name": False, "email": True, "password": True, "confirm": True})
        for key in ("password", "confirm"):
            self.assertEqual(self.app.form.fields[key].cget("show"), "\u2022")
        self.sign_in("admin")
        members = MemberPage(self.app, self.app.member_repository)
        book = BookForm(self.app, self.app._save_book)
        self.assertFalse(self.app.search_entry.master.exact_keys)
        self.assertFalse(members.search_entry.master.exact_keys)
        self.assertFalse(members.name_entry.master.exact_keys)
        entries = [w for w in walk(book) if isinstance(w, RoundedEntry)]
        self.assertEqual([w.exact_keys for w in entries], [False] * 4 + [True])

    def test_focus_configures_the_input_method(self):
        """UI-11, UI-12"""
        self.app._show_form("reader")
        with patch("library_management.widgets.configure_input") as configure:
            for key, exact_keys in (("name", False), ("password", True)):
                entry = self.app.form.fields[key]
                self.app.update()
                entry.focus_force()
                self.app.update()
                configure.assert_called_with(entry, exact_keys=exact_keys)


if __name__ == "__main__":
    unittest.main()
