"""Application windows for the library: catalog, members, checkout and reports."""

from __future__ import annotations

import sqlite3
import tkinter as tk
from datetime import date, timedelta
from pathlib import Path
from tkinter import filedialog, messagebox

from .accounts import Accounts
from .books import Book, BookRepository
from .database import default_database_path
from .exports import export_loan_history
from .loans import LoanRepository
from .members import MemberRepository
from .reports import dashboard_counts, loan_report
from .signin import AccountForm
from .theme import (
    COLOR_BG, COLOR_BORDER, COLOR_DANGER, COLOR_MUTED, COLOR_PAGE, COLOR_PRIMARY,
    COLOR_SIDEBAR, COLOR_SIDEBAR_TEXT, COLOR_SURFACE, COLOR_TEXT, FONT, FONT_BOLD,
    FONT_SECTION, FONT_SMALL, FONT_TITLE, center_on_parent, configure_styles, dp,
    enable_high_dpi, fit_window,
)
from .widgets import DataTable, NavItem, RoundedButton, RoundedEntry, StatCards

LOAN_COLUMNS = (
    ("id", "Loan ID", 90),
    ("book", "Book", 230),
    ("member", "Member", 180),
    ("checkout", "Checkout", 110),
    ("due", "Due", 110),
    ("returned", "Returned", 110),
    ("status", "Status", 100),
)


def _page_title(parent: tk.Misc, title: str, subtitle: str) -> tk.Frame:
    """Add a title row and return it so the page can place buttons on the right."""
    row = tk.Frame(parent, bg=COLOR_PAGE)
    text = tk.Frame(row, bg=COLOR_PAGE)
    text.pack(side="left")
    tk.Label(text, text=title, bg=COLOR_PAGE, fg=COLOR_TEXT, font=FONT_TITLE).pack(anchor="w")
    tk.Label(text, text=subtitle, bg=COLOR_PAGE, fg=COLOR_MUTED, font=FONT).pack(anchor="w")
    return row


def _status_bar(parent: tk.Misc, variable: tk.StringVar) -> tk.Label:
    return tk.Label(parent, textvariable=variable, bg=COLOR_SURFACE, fg=COLOR_TEXT,
                    font=FONT_SMALL, anchor="w", padx=dp(24), pady=dp(7))


def _card(parent: tk.Misc) -> tk.Frame:
    return tk.Frame(parent, bg=COLOR_BG, highlightthickness=1,
                    highlightbackground=COLOR_BORDER, highlightcolor=COLOR_BORDER, padx=dp(16), pady=dp(14))


class BookForm(tk.Toplevel):
    def __init__(
        self,
        parent: tk.Misc,
        on_save,
        book: Book | None = None,
    ) -> None:
        super().__init__(parent)
        self._on_save = on_save
        self._book = book
        self.title("Edit Book" if book else "Add Book")
        self.configure(bg=COLOR_BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.title_var = tk.StringVar(value=book.title if book else "")
        self.author_var = tk.StringVar(value=book.author if book else "")
        self.isbn_var = tk.StringVar(value=book.isbn if book else "")
        self.category_var = tk.StringVar(value=book.category if book else "")

        content = tk.Frame(self, bg=COLOR_BG, padx=dp(28), pady=dp(22))
        content.pack(fill="both", expand=True)
        tk.Label(content, text=self.title(), bg=COLOR_BG, fg=COLOR_TEXT,
                 font=FONT_SECTION).pack(anchor="w", pady=(0, dp(6)))
        fields = (
            ("Title *", self.title_var),
            ("Author *", self.author_var),
            ("ISBN", self.isbn_var),
            ("Category", self.category_var),
        )
        for index, (label, variable) in enumerate(fields):
            tk.Label(content, text=label, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT).pack(
                anchor="w", pady=(dp(8), dp(3)))
            field = RoundedEntry(content, textvariable=variable, width=400)
            field.pack(fill="x")
            if index == 0:
                self._first_entry = field.entry

        tk.Label(content, text="* required. Missing values are not saved.", bg=COLOR_BG,
                 fg=COLOR_MUTED, font=FONT_SMALL).pack(anchor="w", pady=(dp(12), dp(16)))

        buttons = tk.Frame(content, bg=COLOR_BG)
        buttons.pack(anchor="e")
        RoundedButton(buttons, "Save", self._save, "primary").pack(side="left", padx=(0, dp(8)))
        RoundedButton(buttons, "Cancel", self.destroy).pack(side="left")

        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Return>", lambda _event: self._save())
        self.bind("<Escape>", lambda _event: self.destroy())
        center_on_parent(self, parent)
        self._first_entry.focus_set()

    def _save(self) -> None:
        try:
            values = (
                self.title_var.get(),
                self.author_var.get(),
                self.isbn_var.get(),
                self.category_var.get(),
            )
            self._on_save(self._book.id if self._book else None, *values)
        except ValueError as error:
            messagebox.showerror("Invalid book", str(error), parent=self)
            return
        self.destroy()


class ConfirmDeleteDialog(tk.Toplevel):
    def __init__(self, parent: tk.Misc, item_type: str = "book") -> None:
        super().__init__(parent)
        self.confirmed = False

        self.title("Confirm delete")
        self.configure(bg=COLOR_BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        body = tk.Frame(self, bg=COLOR_BG, padx=dp(28), pady=dp(22))
        body.pack(fill="both", expand=True)
        tk.Label(body, text="Confirm delete", bg=COLOR_BG, fg=COLOR_TEXT,
                 font=FONT_SECTION).pack(anchor="w")
        tk.Label(body, text=f"Delete this {item_type}? This cannot be undone.", bg=COLOR_BG,
                 fg=COLOR_TEXT, font=FONT).pack(anchor="w", pady=(dp(8), dp(24)))
        buttons = tk.Frame(body, bg=COLOR_BG)
        buttons.pack(anchor="e")
        RoundedButton(buttons, "Delete", self._confirm, "danger").pack(
            side="left", padx=(dp(100), dp(8)))
        RoundedButton(buttons, "Cancel", self._cancel).pack(side="left")

        self.protocol("WM_DELETE_WINDOW", self._cancel)
        self.bind("<Escape>", lambda _event: self._cancel())
        self.bind("<Return>", lambda _event: self._confirm())

        center_on_parent(self, parent)
        self.focus_set()

    def _confirm(self) -> None:
        self.confirmed = True
        self.destroy()

    def _cancel(self) -> None:
        self.confirmed = False
        self.destroy()


class MemberWindow(tk.Toplevel):
    SEARCH_PLACEHOLDER = "name, ID"

    def __init__(self, parent: tk.Misc, repository: MemberRepository) -> None:
        super().__init__(parent)
        self.title("Members")
        fit_window(self, 900, 640, 760, 540)
        self.configure(bg=COLOR_PAGE)
        self.transient(parent)
        self.repository = repository
        self.query = tk.StringVar(self)
        self.status = tk.StringVar(self)
        self.fields = [tk.StringVar(self) for _ in range(3)]
        self.editing_id: int | None = None
        self.form_title = tk.StringVar(self, value="Add member")

        _status_bar(self, self.status).pack(side="bottom", fill="x")
        content = tk.Frame(self, bg=COLOR_PAGE, padx=dp(24), pady=dp(20))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(2, weight=1)

        title = _page_title(content, "Members", "Find, add and update the people who borrow books")
        title.grid(row=0, column=0, sticky="ew", pady=(0, dp(16)))
        RoundedButton(title, "Delete", self._delete, "danger").pack(side="right")
        RoundedButton(title, "Edit", self._edit).pack(side="right", padx=dp(8))
        RoundedButton(title, "Add", self._reset_form, "primary").pack(side="right")

        search = tk.Frame(content, bg=COLOR_PAGE)
        search.grid(row=1, column=0, sticky="ew", pady=(0, dp(12)))
        RoundedButton(search, "Clear", self._clear_search).pack(side="right")
        RoundedButton(search, "Search", self._refresh, "primary").pack(
            side="right", padx=dp(8))
        search_box = RoundedEntry(search, textvariable=self.query)
        search_box.pack(side="left", fill="x", expand=True)
        self.search_entry = search_box.entry
        self._has_placeholder = False
        self.search_entry.bind("<FocusIn>", self._on_search_focus_in, add="+")
        self.search_entry.bind("<FocusOut>", self._on_search_focus_out, add="+")
        self.search_entry.bind("<Return>", lambda _event: self._refresh())

        self.members = DataTable(content, (
            ("id", "ID", 60), ("name", "Name", 230), ("email", "Email", 260), ("phone", "Phone", 150),
        ))
        self.members.grid(row=2, column=0, sticky="nsew")
        self.table = self.members.tree

        form = _card(content)
        form.grid(row=3, column=0, sticky="ew", pady=(dp(16), 0))
        tk.Label(form, textvariable=self.form_title, bg=COLOR_BG, fg=COLOR_TEXT,
                 font=FONT_BOLD).grid(row=0, column=0, columnspan=3, sticky="w")
        for column, (label, variable) in enumerate(zip(("Name *", "Email", "Phone"), self.fields)):
            form.columnconfigure(column, weight=1, uniform="member_fields")
            tk.Label(form, text=label, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT_SMALL).grid(
                row=1, column=column, sticky="w", pady=(dp(8), dp(2)))
            field = RoundedEntry(form, textvariable=variable, width=100)
            field.grid(row=2, column=column, sticky="ew", padx=(0, dp(10)))
            field.entry.bind("<Return>", lambda _event: self._save())
            if column == 0:
                self.name_entry = field.entry
        RoundedButton(form, "Save", self._save, "primary").grid(row=2, column=3)
        self._set_search_placeholder()
        self._refresh()

    def _set_search_placeholder(self) -> None:
        self._has_placeholder = True
        self.search_entry.configure(fg=COLOR_MUTED)
        self.query.set(self.SEARCH_PLACEHOLDER)

    def _on_search_focus_in(self, _event=None) -> None:
        if self._has_placeholder:
            self._has_placeholder = False
            self.search_entry.configure(fg=COLOR_TEXT)
            self.query.set("")

    def _on_search_focus_out(self, _event=None) -> None:
        if not self.query.get().strip():
            self._set_search_placeholder()

    def _refresh(self) -> None:
        query = self.query.get().strip()
        if self._has_placeholder and query == self.SEARCH_PLACEHOLDER:
            query = ""
        members = self.repository.search_members(query) if query else self.repository.list_members()
        self.members.set_rows(
            [tuple(member[key] or "" for key in ("id", "name", "email", "phone"))
             for member in members],
            "No members found.", id_column=0,
        )
        self.status.set(f"Members found: {len(members)}")

    def _clear_search(self) -> None:
        self._set_search_placeholder()
        self._refresh()

    def _reset_form(self) -> None:
        self.editing_id = None
        self.form_title.set("Add member")
        for field in self.fields:
            field.set("")
        self.name_entry.focus_set()

    def _edit(self) -> None:
        selected = self.table.selection()
        if not selected:
            self.status.set("Select a member to edit.")
            return
        member = self.repository.get_member(int(selected[0]))
        if member is None:
            self._refresh()
            self.status.set("The selected member no longer exists.")
            return
        self.editing_id = member["id"]
        self.form_title.set(f"Edit member #{self.editing_id}")
        for field, key in zip(self.fields, ("name", "email", "phone")):
            field.set(member[key] or "")
        self.name_entry.focus_set()

    def _delete(self) -> None:
        selected = self.table.selection()
        if not selected:
            self.status.set("Select a member to delete.")
            return
        member_id = int(selected[0])
        dialog = ConfirmDeleteDialog(self, item_type="member")
        self.wait_window(dialog)
        if not dialog.confirmed:
            return
        try:
            if not self.repository.delete_member(member_id):
                raise ValueError("The selected member no longer exists.")
        except ValueError as error:
            messagebox.showerror("Delete failed", str(error), parent=self)
            return
        if self.editing_id == member_id:
            self._reset_form()
        self._refresh()
        self.master.event_generate("<<DataChanged>>")
        self.status.set(f"Member #{member_id} deleted.")

    def _save(self) -> None:
        name, email, phone = (field.get() for field in self.fields)
        try:
            if self.editing_id is None:
                member_id = self.repository.add_member(name, email, phone)
            else:
                member_id = self.editing_id
                if not self.repository.update_member(member_id, name, email, phone):
                    raise ValueError("The selected member no longer exists.")
        except ValueError as error:
            messagebox.showerror("Invalid member", str(error), parent=self)
            return
        self._reset_form()
        self._clear_search()
        self.master.event_generate("<<DataChanged>>")
        rows = str(member_id)
        self.table.selection_set(rows)
        self.table.see(rows)
        self.status.set(f"Member #{member_id} saved.")


class LoanWindow(tk.Toplevel):
    def __init__(
        self,
        parent: tk.Misc,
        database_path: str | Path,
        *,
        reports: bool = False,
    ) -> None:
        super().__init__(parent)
        self.title("Reports" if reports else "Checkout")
        self.database_path = database_path
        self.reports = reports
        fit_window(self, 1000, 640, 920, 520)
        self.configure(bg=COLOR_PAGE)
        self.transient(parent)

        self.book_repository = BookRepository(database_path)
        self.member_repository = MemberRepository(database_path)
        self.loan_repository = LoanRepository(database_path)

        self.book_id_var = tk.StringVar()
        self.member_id_var = tk.StringVar()
        self.due_date_var = tk.StringVar(
            value=(date.today() + timedelta(days=14)).isoformat()
        )
        self.loan_id_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Status: Ready.")

        _status_bar(self, self.status_var).pack(side="bottom", fill="x")
        content = tk.Frame(self, bg=COLOR_PAGE, padx=dp(24), pady=dp(20))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(3, weight=1)

        if reports:
            title = _page_title(content, "Reports", "Library totals and every loan on record")
            RoundedButton(title, "Export CSV", self._export_csv).pack(side="right")
            RoundedButton(title, "Refresh", self._refresh_history).pack(side="right", padx=dp(8))
            self.totals = StatCards(
                content, ("Books", "Members", "Loans", "Active", "Overdue", "Returned"),
                {"Overdue": COLOR_DANGER},
            )
            self.totals.grid(row=1, column=0, sticky="ew", pady=(0, dp(16)))
        else:
            title = _page_title(content, "Checkout", "Lend a book or record a return")
            RoundedButton(title, "Export CSV", self._export_csv).pack(side="right")
            desk = tk.Frame(content, bg=COLOR_PAGE)
            desk.grid(row=1, column=0, sticky="ew", pady=(0, dp(16)))
            desk.columnconfigure(0, weight=1)
            self._build_checkout_card(desk).grid(row=0, column=0, sticky="nsew", padx=(0, dp(12)))
            self._build_return_card(desk).grid(row=0, column=1, sticky="nsew")
        title.grid(row=0, column=0, sticky="ew", pady=(0, dp(16)))

        tk.Label(content, text="Loan history", bg=COLOR_PAGE, fg=COLOR_TEXT,
                 font=FONT_SECTION).grid(row=2, column=0, sticky="w", pady=(0, dp(8)))
        self.loans = DataTable(content, LOAN_COLUMNS, has_status=True)
        self.loans.grid(row=3, column=0, sticky="nsew")
        self.loan_table = self.loans.tree

        self._refresh_history()

    def _build_checkout_card(self, parent: tk.Misc) -> tk.Frame:
        card = _card(parent)
        fields = (
            ("Book ID", self.book_id_var),
            ("Member ID", self.member_id_var),
            ("Due date (YYYY-MM-DD)", self.due_date_var),
        )
        for column, (label, variable) in enumerate(fields):
            card.columnconfigure(column, weight=1, uniform="checkout")
            self._add_field(card, column, label, variable, 100)
        RoundedButton(card, "Checkout", self._checkout, "primary").grid(row=1, column=3)
        return card

    def _build_return_card(self, parent: tk.Misc) -> tk.Frame:
        card = _card(parent)
        self._add_field(card, 0, "Loan ID", self.loan_id_var, 90)
        RoundedButton(card, "Process return", self._return).grid(row=1, column=1)
        return card

    @staticmethod
    def _add_field(card: tk.Frame, column: int, label: str, variable: tk.StringVar,
                   width: int) -> None:
        tk.Label(card, text=label, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT_SMALL).grid(
            row=0, column=column, sticky="w", pady=(0, dp(4)))
        RoundedEntry(card, textvariable=variable, width=width).grid(
            row=1, column=column, sticky="ew", padx=(0, dp(10)))

    def _set_status(self, message: str) -> None:
        self.status_var.set(f"Status: {message}")

    def _checkout(self) -> None:
        try:
            book_id = int(self.book_id_var.get().strip())
            member_id = int(self.member_id_var.get().strip())
        except ValueError:
            messagebox.showerror(
                "Invalid checkout",
                "Book ID and Member ID must be numbers.",
                parent=self,
            )
            return

        try:
            loan_id = self.loan_repository.checkout_book(
                book_id,
                member_id,
                self.due_date_var.get(),
            )
        except ValueError as error:
            messagebox.showerror("Invalid checkout", str(error), parent=self)
            return

        self.loan_id_var.set(str(loan_id))
        self._refresh_history()
        self.master.event_generate("<<DataChanged>>")
        self._set_status("Book checked out successfully.")

    def _return(self) -> None:
        try:
            loan_id = int(self.loan_id_var.get().strip())
        except ValueError:
            messagebox.showerror(
                "Invalid return",
                "Loan ID must be a number.",
                parent=self,
            )
            return

        if not self.loan_repository.return_loan(loan_id):
            messagebox.showerror(
                "Return failed",
                "This loan is missing or has already been returned.",
                parent=self,
            )
            return

        self._refresh_history()
        self.master.event_generate("<<DataChanged>>")
        self._set_status("Book returned successfully.")

    def _export_csv(self) -> None:
        if not self.loan_repository.list_loans():
            messagebox.showinfo(
                "Nothing to export", "There is no loan history to export.", parent=self
            )
            return

        destination = filedialog.asksaveasfilename(
            parent=self,
            title="Export loan history",
            initialfile=f"loan-history-{date.today().isoformat()}.csv",
            defaultextension=".csv",
            filetypes=(("CSV files", "*.csv"), ("All files", "*.*")),
        )
        if not destination:
            return

        try:
            count = export_loan_history(self.loan_repository, destination)
        except OSError as error:
            messagebox.showerror(
                "Export failed",
                "The file could not be saved. If it is open in another program, "
                f"close it and try again.\n\n{error}",
                parent=self,
            )
            return

        self._refresh_history()
        self._set_status(f"Exported {count} loan(s) to {Path(destination).name}.")

    def _refresh_history(self) -> None:
        rows = loan_report(self.loan_repository)
        if not self.reports:
            rows.sort(key=lambda row: row[0])
        self.loans.set_rows(rows, "No loan history found.")
        if self.reports:
            self.totals.update_values(dashboard_counts(self.database_path, rows))

        overdue_count = sum(row[-1] == "Overdue" for row in rows)
        if rows:
            self._set_status(f"{len(rows)} loan(s) shown. {overdue_count} overdue.")
        else:
            self._set_status("No loan history found.")


class LibraryApplication(tk.Tk):
    SEARCH_PLACEHOLDER = "title, author, ISBN or category"

    def __init__(self, database_path: str | Path | None = None) -> None:
        super().__init__()
        self.title("Library Management System")
        configure_styles(self)
        fit_window(self, 1120, 700, 940, 560)
        self.configure(bg=COLOR_PAGE)

        self.database_path = database_path or default_database_path()
        self.repository = BookRepository(self.database_path)
        self.member_repository = MemberRepository(self.database_path)
        self.loan_repository = LoanRepository(self.database_path)
        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Status: Ready.")
        self._book_ids: list[int] = []
        self._has_placeholder = False

        self.bind("<<DataChanged>>", lambda _event: self._refresh_totals())
        self.accounts = Accounts(self.database_path)
        self._show_form("login" if self.accounts.has_admin() else "setup")

    def _clear_screen(self):
        for widget in self.winfo_children():
            widget.destroy()

    def _show_form(self, mode):
        self.accounts.logout()
        self._clear_screen()
        self.form = AccountForm(self, self, mode)
        self.form.place(relx=0.5, rely=0.5, anchor="center")

    def _new_admin(self):
        self.accounts.require("admin")
        dialog = tk.Toplevel(self)
        dialog.title("Add administrator")
        dialog.configure(bg=COLOR_PAGE)
        dialog.resizable(False, False)
        dialog.transient(self)
        AccountForm(dialog, self, "admin").pack(padx=dp(20), pady=dp(20))
        center_on_parent(dialog, self)
        dialog.grab_set()

    def _login(self, email, password):
        self.accounts.login(email, password)
        self._clear_screen()
        self._build_widgets()
        self._set_placeholder()
        self._load_books()

    def _build_widgets(self) -> None:
        admin = self.accounts.current.role == "admin"
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self._build_sidebar(admin).grid(row=0, column=0, rowspan=2, sticky="ns")
        _status_bar(self, self.status_var).grid(row=1, column=1, sticky="ew")

        content = tk.Frame(self, bg=COLOR_PAGE, padx=dp(24), pady=dp(20))
        content.grid(row=0, column=1, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(3, weight=1)

        if admin:
            title = _page_title(content, "Books", "Search and maintain the catalog")
            RoundedButton(title, "Delete", self._delete_book, "danger").pack(side="right")
            RoundedButton(title, "Edit", self._edit_book).pack(side="right", padx=dp(8))
            RoundedButton(title, "Add", self._add_book, "primary").pack(side="right")
            labels = ("Books", "Members", "On loan", "Overdue")
        else:
            title = _page_title(content, "Books", "14-day loan. Return books at the library desk.")
            RoundedButton(title, "Borrow book", self._borrow, "primary").pack(side="right")
            labels = ("Books", "Available", "My loans", "Overdue")
        title.grid(row=0, column=0, sticky="ew", pady=(0, dp(16)))
        self.totals = StatCards(content, labels, {"Overdue": COLOR_DANGER})
        self.totals.grid(row=1, column=0, sticky="ew", pady=(0, dp(16)))

        search = tk.Frame(content, bg=COLOR_PAGE)
        search.grid(row=2, column=0, sticky="ew", pady=(0, dp(12)))
        RoundedButton(search, "Clear", self._clear_search).pack(side="right")
        RoundedButton(search, "Search", self._search, "primary").pack(side="right", padx=dp(8))
        search_box = RoundedEntry(search, textvariable=self.search_var)
        search_box.pack(side="left", fill="x", expand=True)
        self.search_entry = search_box.entry
        self.search_entry.bind("<FocusIn>", self._on_search_focus_in, add="+")
        self.search_entry.bind("<FocusOut>", self._on_search_focus_out, add="+")
        self.search_entry.bind("<Return>", lambda _event: self._search())

        columns = (
            ("id", "ID", 60), ("title", "Title", 270), ("author", "Author", 200),
            ("isbn", "ISBN", 140), ("category", "Category", 130),
        )
        if not admin:
            columns = columns[:3] + (columns[4], ("availability", "Availability", 120))
        self.books = DataTable(content, columns, has_status=not admin)
        self.books.grid(row=3, column=0, sticky="nsew")
        self.book_table = self.books.tree
        if admin:
            self.book_table.bind("<Double-1>", self._on_table_double_click)

    def _build_sidebar(self, admin: bool) -> tk.Frame:
        account = self.accounts.current
        sidebar = tk.Frame(self, bg=COLOR_SIDEBAR, width=dp(210), padx=dp(12), pady=dp(20))
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="Library", bg=COLOR_SIDEBAR, fg="#ffffff", font=FONT_TITLE,
                 padx=dp(12)).pack(anchor="w")
        tk.Label(sidebar, text="Management System", bg=COLOR_SIDEBAR, fg=COLOR_SIDEBAR_TEXT,
                 font=FONT, padx=dp(12)).pack(anchor="w", pady=(0, dp(20)))

        pages = [("Books", None), ("My loans", self._my_loans)]
        if admin:
            pages = [("Books", None), ("Checkout", self._open_loans), ("Members", self._open_members),
                     ("Reports", self._open_reports), ("Add admin", self._new_admin)]
        for text, command in pages:
            NavItem(sidebar, text, command).pack(fill="x", pady=(0, dp(4)))

        NavItem(sidebar, "Sign out", lambda: self._show_form("login")).pack(side="bottom", fill="x")
        tk.Label(sidebar, text=account.role.title(), bg=COLOR_SIDEBAR, fg=COLOR_SIDEBAR_TEXT,
                 font=FONT_SMALL, padx=dp(14)).pack(side="bottom", anchor="w", pady=(0, dp(8)))
        tk.Label(sidebar, text=account.name[:22], bg=COLOR_SIDEBAR, fg="#ffffff",
                 font=FONT_BOLD, padx=dp(14)).pack(side="bottom", anchor="w")
        return sidebar

    def _refresh_totals(self) -> None:
        account = self.accounts.current
        if account is None:
            return
        totals = dashboard_counts(self.database_path, loan_report(self.loan_repository))
        on_loan = totals["Active"] + totals["Overdue"]
        if account.role == "admin":
            self.totals.update_values({
                "Books": totals["Books"], "Members": totals["Members"],
                "On loan": on_loan, "Overdue": totals["Overdue"],
            })
            return
        statuses = [self.loan_repository.loan_status(loan)
                    for loan in self.loan_repository.list_loans(member_id=account.member_id)]
        overdue = statuses.count("Overdue")
        self.totals.update_values({
            "Books": totals["Books"], "Available": totals["Books"] - on_loan,
            "My loans": statuses.count("Active") + overdue, "Overdue": overdue,
        })

    def _borrow(self):
        reader = self.accounts.require("reader")
        book = self._selected_book()
        if not book:
            return
        due = date.today() + timedelta(days=14)
        if not messagebox.askyesno("Borrow book", f"Borrow {book.title}?\nDue {due}", parent=self):
            return
        try:
            self.loan_repository.checkout_book(book.id, reader.member_id, due)
        except ValueError as error:
            self._search()
            messagebox.showerror("Borrow failed", str(error), parent=self)
            return
        self._search()
        self._set_status(f"Borrowed {book.title}. Due {due}.")

    def _my_loans(self):
        reader = self.accounts.require("reader")
        window = tk.Toplevel(self)
        window.title("My loans")
        fit_window(window, 860, 460, 720, 360)
        window.configure(bg=COLOR_PAGE)
        content = tk.Frame(window, bg=COLOR_PAGE, padx=dp(24), pady=dp(20))
        content.pack(fill="both", expand=True)
        _page_title(content, "My loans", "Return books at the library desk").pack(
            fill="x", pady=(0, dp(16)))
        window.loans = DataTable(content, (
            ("book", "Book", 270), ("borrowed", "Borrowed", 120), ("due", "Due", 120),
            ("returned", "Returned", 120), ("status", "Status", 110),
        ), has_status=True)
        window.loans.pack(fill="both", expand=True)
        window.loans.set_rows([
            (loan["book_title"], loan["checkout_date"], loan["due_date"],
             loan["return_date"] or "-", self.loan_repository.loan_status(loan))
            for loan in self.loan_repository.list_loans(member_id=reader.member_id)
        ], "No loans yet.")
        window.transient(self)
        window.grab_set()

    def _open_members(self) -> None:
        self.accounts.require("admin")
        MemberWindow(self, self.member_repository)

    def _open_reports(self) -> None:
        self.accounts.require("admin")
        LoanWindow(self, self.database_path, reports=True)

    def _open_loans(self) -> None:
        self.accounts.require("admin")
        LoanWindow(self, self.database_path)

    def _set_placeholder(self) -> None:
        self._has_placeholder = True
        self.search_entry.configure(fg=COLOR_MUTED)
        self.search_var.set(self.SEARCH_PLACEHOLDER)

    def _on_search_focus_in(self, _event=None) -> None:
        if self._has_placeholder:
            self._has_placeholder = False
            self.search_var.set("")
            self.search_entry.configure(fg=COLOR_TEXT)

    def _on_search_focus_out(self, _event=None) -> None:
        if not self.search_var.get().strip():
            self._set_placeholder()

    def _get_search_query(self) -> str:
        raw = self.search_var.get()
        if self._has_placeholder and raw == self.SEARCH_PLACEHOLDER:
            return ""
        return raw

    def _set_status(self, message: str) -> None:
        self.status_var.set(f"Status: {message}")

    def _load_books(self, search: str = "") -> None:
        account = self.accounts.current
        if account is None:
            raise PermissionError("Sign in first.")
        reader = account.role == "reader"
        unavailable = self.loan_repository.borrowed_book_ids() if reader else set()
        books = self.repository.list_books(search)
        self._book_ids = [book.id for book in books]
        rows = [(book.id, book.title, book.author, book.isbn, book.category) for book in books]
        if reader:
            rows = [
                (book.id, book.title, book.author, book.category,
                 "On loan" if book.id in unavailable else "Available")
                for book in books
            ]
        self.books.set_rows(rows, "No books found.")
        self._refresh_totals()
        if books:
            self._set_status(f"{len(books)} book(s) shown.")
        else:
            self._set_status("No books found.")

    def _search(self) -> None:
        self._load_books(self._get_search_query())

    def _clear_search(self) -> None:
        if self.focus_get() == self.search_entry:
            self._has_placeholder = False
            self.search_var.set("")
            self.search_entry.configure(fg=COLOR_TEXT)
        else:
            self._set_placeholder()
        self._load_books()

    def _selected_book(self) -> Book | None:
        selection = self.book_table.selection()
        if not selection:
            messagebox.showinfo("Select a book", "Select a book first.", parent=self)
            return None
        item_index = self.book_table.index(selection[0])
        return self.repository.get_book(self._book_ids[item_index])

    def _add_book(self) -> None:
        self.accounts.require("admin")
        BookForm(self, self._save_book)

    def _on_table_double_click(self, event: tk.Event) -> None:
        region = self.book_table.identify_region(event.x, event.y)
        row_id = self.book_table.identify_row(event.y)
        if region == "cell" and row_id:
            self._edit_book()

    def _edit_book(self) -> None:
        self.accounts.require("admin")
        book = self._selected_book()
        if book:
            BookForm(self, self._save_book, book)

    def _save_book(
        self,
        book_id: int | None,
        title: str,
        author: str,
        isbn: str,
        category: str,
    ) -> None:
        self.accounts.require("admin")
        if book_id is None:
            self.repository.add_book(title, author, isbn, category)
            self._load_books(self._get_search_query())
            self._set_status("Book saved successfully.")
        elif self.repository.update_book(book_id, title, author, isbn, category):
            self._load_books(self._get_search_query())
            self._set_status("Book updated successfully.")
        else:
            raise ValueError("The selected book no longer exists.")

    def _delete_book(self) -> None:
        self.accounts.require("admin")
        book = self._selected_book()
        if not book:
            return
        dialog = ConfirmDeleteDialog(self)
        self.wait_window(dialog)
        if not dialog.confirmed:
            return
        try:
            deleted = self.repository.delete_book(book.id)
        except sqlite3.IntegrityError:
            messagebox.showerror("Delete failed", "This book has loan history and cannot be deleted.", parent=self)
            return
        if deleted:
            self._load_books(self._get_search_query())
            self._set_status("Book deleted successfully.")
        else:
            messagebox.showerror("Delete failed", "The book could not be deleted.", parent=self)


def main() -> None:
    """Start the desktop application."""
    enable_high_dpi()
    app = LibraryApplication()
    app.mainloop()


if __name__ == "__main__":
    main()