"""Application windows for the library: catalog, members, checkout and reports."""

from __future__ import annotations

import tkinter as tk
from datetime import date, timedelta
from pathlib import Path
from tkinter import filedialog

from . import dialogs
from .accounts import Accounts
from .books import Book, BookRepository
from .database import default_database_path
from .dialogs import MessageDialog
from .exports import export_loan_history
from .loans import LoanRepository
from .members import MemberRepository
from .reports import dashboard_counts, loan_report
from .signin import AccountForm
from .theme import (
    COLOR_BG, COLOR_BORDER, COLOR_MUTED, COLOR_PAGE,
    COLOR_SIDEBAR, COLOR_SIDEBAR_TEXT, COLOR_SURFACE, COLOR_TEXT, FONT, FONT_BOLD,
    FONT_SECTION, FONT_SMALL, FONT_TITLE, center_on_parent, configure_styles, dp,
    enable_high_dpi, fit_window,
)
from .widgets import DataTable, NavItem, RoundedButton, RoundedEntry, StatCards

LOAN_COLUMNS = (
    ("id", "Mã mượn", 95),
    ("copy", "Mã cuốn", 95),
    ("book", "Sách", 170),
    ("member", "Thành viên", 155),
    ("checkout", "Ngày mượn", 112),
    ("due", "Hạn trả", 112),
    ("returned", "Ngày trả", 112),
    ("status", "Trạng thái", 114),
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


class Page(tk.Frame):
    """A screen shown beside the sidebar. Its parent is the main window."""

    def __init__(self, parent: tk.Misc) -> None:
        super().__init__(parent, bg=COLOR_PAGE)

    def refresh(self) -> None:
        """Reload data that may have changed while another page was open."""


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
        self.title("Sửa sách" if book else "Thêm sách")
        self.configure(bg=COLOR_BG)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.title_var = tk.StringVar(value=book.title if book else "")
        self.author_var = tk.StringVar(value=book.author if book else "")
        self.isbn_var = tk.StringVar(value=book.isbn if book else "")
        self.category_var = tk.StringVar(value=book.category if book else "")
        self.copies_var = tk.StringVar(value="1")

        content = tk.Frame(self, bg=COLOR_BG, padx=dp(28), pady=dp(22))
        content.pack(fill="both", expand=True)
        tk.Label(content, text=self.title(), bg=COLOR_BG, fg=COLOR_TEXT,
                 font=FONT_SECTION).pack(anchor="w", pady=(0, dp(6)))
        fields = [
            ("Tên sách *", self.title_var),
            ("Tác giả *", self.author_var),
            ("ISBN", self.isbn_var),
            ("Thể loại", self.category_var),
        ]
        if not book:
            fields.append(("Số cuốn *", self.copies_var))
        for index, (label, variable) in enumerate(fields):
            tk.Label(content, text=label, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT).pack(
                anchor="w", pady=(dp(8), dp(3)))
            field = RoundedEntry(content, textvariable=variable, width=400,
                                 exact_keys=variable is self.copies_var)
            field.pack(fill="x")
            if variable is self.author_var:
                tk.Label(content, text="Nhiều tác giả thì ngăn cách bằng dấu phẩy.", bg=COLOR_BG,
                         fg=COLOR_MUTED, font=FONT_SMALL).pack(anchor="w", pady=(dp(3), 0))
            if index == 0:
                self._first_entry = field.entry

        tk.Label(content, text="* Bắt buộc. Sách thiếu thông tin này sẽ không được lưu.", bg=COLOR_BG,
                 fg=COLOR_MUTED, font=FONT_SMALL).pack(anchor="w", pady=(dp(12), dp(16)))

        buttons = tk.Frame(content, bg=COLOR_BG)
        buttons.pack(anchor="e")
        RoundedButton(buttons, "Lưu", self._save, "primary").pack(side="left", padx=(0, dp(8)))
        RoundedButton(buttons, "Hủy", self.destroy).pack(side="left")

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
                self.copies_var.get(),
            )
            self._on_save(self._book.id if self._book else None, *values)
        except ValueError as error:
            dialogs.showerror("Thông tin sách chưa hợp lệ", str(error), parent=self)
            return
        self.destroy()


class ConfirmDeleteDialog(MessageDialog):
    def __init__(self, parent: tk.Misc, item_type: str = "sách") -> None:
        super().__init__(parent, "Xác nhận xóa", f"Xóa {item_type} này? Không thể hoàn tác.",
                         "Xóa", "Hủy", danger=True)


class CopyPage(Page):
    """Lists the physical copies of one book."""

    def __init__(self, parent: tk.Misc, repository: BookRepository, book: Book,
                 on_back) -> None:
        super().__init__(parent)
        self.repository = repository
        self.book = book
        self.status = tk.StringVar()
        _status_bar(self, self.status).pack(side="bottom", fill="x")
        content = tk.Frame(self, bg=COLOR_PAGE, padx=dp(24), pady=dp(20))
        content.pack(fill="both", expand=True)
        buttons = tk.Frame(content, bg=COLOR_PAGE)
        RoundedButton(buttons, "Thêm cuốn", self._add, "primary").pack(side="left")
        RoundedButton(buttons, "Xóa cuốn", self._delete, "danger").pack(
            side="left", padx=dp(8))
        RoundedButton(buttons, "Quay lại", on_back).pack(side="left")
        tk.Label(content, text=book.title, bg=COLOR_PAGE, fg=COLOR_TEXT, font=FONT_TITLE,
                 justify="left", wraplength=dp(590)).pack(anchor="w")
        tk.Label(content, text="Mỗi cuốn sách thật có một mã riêng để cho mượn",
                 bg=COLOR_PAGE, fg=COLOR_MUTED, font=FONT).pack(anchor="w")
        buttons.pack(anchor="w", pady=dp(16))
        self.copies = DataTable(content, (
            ("id", "Mã cuốn", 90), ("member", "Người mượn", 260), ("due", "Hạn trả", 120),
            ("status", "Tình trạng", 120),
        ), has_status=True)
        self.copies.pack(fill="both", expand=True)
        self._refresh()

    def _refresh(self) -> None:
        copies = self.repository.list_copies(self.book.id)
        today = date.today().isoformat()
        rows = []
        for copy in copies:
            status = "Available"
            if copy["due_date"]:
                status = "Overdue" if copy["due_date"] < today else "On loan"
            rows.append((copy["id"], copy["member_name"] or "", copy["due_date"] or "", status))
        self.copies.set_rows(rows, "Sách này không còn cuốn nào.", id_column=0)
        free = sum(row[-1] == "Available" for row in rows)
        self.status.set(f"Còn {free} trên tổng số {len(rows)} cuốn.")

    def _changed(self, message: str) -> None:
        self._refresh()
        self.master.event_generate("<<DataChanged>>")
        self.status.set(message)

    def _add(self) -> None:
        try:
            copy_id = self.repository.add_copy(self.book.id)
        except ValueError as error:
            dialogs.showerror("Không thể thêm", str(error), parent=self)
            return
        self._changed(f"Đã thêm cuốn số {copy_id}.")

    def _delete(self) -> None:
        selected = self.copies.tree.selection()
        if not selected:
            self.status.set("Hãy chọn cuốn cần xóa.")
            return
        dialog = ConfirmDeleteDialog(self, item_type="cuốn sách")
        self.wait_window(dialog)
        if not dialog.confirmed:
            return
        try:
            self.repository.delete_copy(int(selected[0]))
        except ValueError as error:
            dialogs.showerror("Không thể xóa", str(error), parent=self)
            return
        self._changed(f"Đã xóa cuốn số {selected[0]}.")


class MemberPage(Page):
    SEARCH_PLACEHOLDER = "Nhập họ tên hoặc mã thành viên"

    def __init__(self, parent: tk.Misc, repository: MemberRepository) -> None:
        super().__init__(parent)
        self.repository = repository
        self.query = tk.StringVar(self)
        self.status = tk.StringVar(self)
        self.fields = [tk.StringVar(self) for _ in range(3)]
        self.editing_id: int | None = None
        self.form_title = tk.StringVar(self, value="Thêm thành viên")

        _status_bar(self, self.status).pack(side="bottom", fill="x")
        content = tk.Frame(self, bg=COLOR_PAGE, padx=dp(24), pady=dp(20))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(2, weight=1)

        title = _page_title(content, "Thành viên", "Tìm, thêm và cập nhật người mượn sách")
        title.grid(row=0, column=0, sticky="ew", pady=(0, dp(16)))
        RoundedButton(title, "Xóa", self._delete, "danger").pack(side="right")
        RoundedButton(title, "Sửa", self._edit).pack(side="right", padx=dp(8))
        RoundedButton(title, "Thêm", self._reset_form, "primary").pack(side="right")

        search = tk.Frame(content, bg=COLOR_PAGE)
        search.grid(row=1, column=0, sticky="ew", pady=(0, dp(12)))
        RoundedButton(search, "Bỏ lọc", self._clear_search).pack(side="right")
        RoundedButton(search, "Tìm kiếm", self._refresh, "primary").pack(
            side="right", padx=dp(8))
        search_box = RoundedEntry(search, textvariable=self.query)
        search_box.pack(side="left", fill="x", expand=True)
        self.search_entry = search_box.entry
        self._has_placeholder = False
        self.search_entry.bind("<FocusIn>", self._on_search_focus_in, add="+")
        self.search_entry.bind("<FocusOut>", self._on_search_focus_out, add="+")
        self.search_entry.bind("<Return>", lambda _event: self._refresh())

        self.members = DataTable(content, (
            ("id", "Mã", 60), ("name", "Họ tên", 230), ("email", "Email", 260),
            ("phone", "Số điện thoại", 150),
        ))
        self.members.grid(row=2, column=0, sticky="nsew")
        self.table = self.members.tree

        form = _card(content)
        form.grid(row=3, column=0, sticky="ew", pady=(dp(16), 0))
        tk.Label(form, textvariable=self.form_title, bg=COLOR_BG, fg=COLOR_TEXT,
                 font=FONT_BOLD).grid(row=0, column=0, columnspan=3, sticky="w")
        for column, (label, variable) in enumerate(zip(("Họ tên *", "Email", "Số điện thoại"), self.fields)):
            form.columnconfigure(column, weight=1, uniform="member_fields")
            tk.Label(form, text=label, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT_SMALL).grid(
                row=1, column=column, sticky="w", pady=(dp(8), dp(2)))
            field = RoundedEntry(form, textvariable=variable, width=100, exact_keys=column > 0)
            field.grid(row=2, column=column, sticky="ew", padx=(0, dp(10)))
            field.entry.bind("<Return>", lambda _event: self._save())
            if column == 0:
                self.name_entry = field.entry
        RoundedButton(form, "Lưu", self._save, "primary").grid(row=2, column=3)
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

    def refresh(self) -> None:
        self._refresh()

    def _refresh(self) -> None:
        query = self.query.get().strip()
        if self._has_placeholder and query == self.SEARCH_PLACEHOLDER:
            query = ""
        members = self.repository.search_members(query) if query else self.repository.list_members()
        self.members.set_rows(
            [tuple(member[key] or "" for key in ("id", "name", "email", "phone"))
             for member in members],
            "Không tìm thấy thành viên.", id_column=0,
        )
        self.status.set(f"Tìm thấy {len(members)} thành viên.")

    def _clear_search(self) -> None:
        self._set_search_placeholder()
        self._refresh()

    def _reset_form(self) -> None:
        self.editing_id = None
        self.form_title.set("Thêm thành viên")
        for field in self.fields:
            field.set("")
        self.name_entry.focus_set()

    def _edit(self) -> None:
        selected = self.table.selection()
        if not selected:
            self.status.set("Hãy chọn thành viên cần sửa.")
            return
        member = self.repository.get_member(int(selected[0]))
        if member is None:
            self._refresh()
            self.status.set("Thành viên đã chọn không còn tồn tại.")
            return
        self.editing_id = member["id"]
        self.form_title.set(f"Sửa thành viên số {self.editing_id}")
        for field, key in zip(self.fields, ("name", "email", "phone")):
            field.set(member[key] or "")
        self.name_entry.focus_set()

    def _delete(self) -> None:
        selected = self.table.selection()
        if not selected:
            self.status.set("Hãy chọn thành viên cần xóa.")
            return
        member_id = int(selected[0])
        dialog = ConfirmDeleteDialog(self, item_type="thành viên")
        self.wait_window(dialog)
        if not dialog.confirmed:
            return
        try:
            if not self.repository.delete_member(member_id):
                raise ValueError("Thành viên đã chọn không còn tồn tại.")
        except ValueError as error:
            dialogs.showerror("Không thể xóa", str(error), parent=self)
            return
        if self.editing_id == member_id:
            self._reset_form()
        self._refresh()
        self.master.event_generate("<<DataChanged>>")
        self.status.set(f"Đã xóa thành viên số {member_id}.")

    def _save(self) -> None:
        name, email, phone = (field.get() for field in self.fields)
        try:
            if self.editing_id is None:
                member_id = self.repository.add_member(name, email, phone)
            else:
                member_id = self.editing_id
                if not self.repository.update_member(member_id, name, email, phone):
                    raise ValueError("Thành viên đã chọn không còn tồn tại.")
        except ValueError as error:
            dialogs.showerror("Thông tin thành viên chưa hợp lệ", str(error), parent=self)
            return
        self._reset_form()
        self._clear_search()
        self.master.event_generate("<<DataChanged>>")
        rows = str(member_id)
        self.table.selection_set(rows)
        self.table.see(rows)
        self.status.set(f"Đã lưu thành viên số {member_id}.")


class LoanPage(Page):
    def __init__(
        self,
        parent: tk.Misc,
        database_path: str | Path,
        *,
        reports: bool = False,
    ) -> None:
        super().__init__(parent)
        self.database_path = database_path
        self.reports = reports

        self.book_repository = BookRepository(database_path)
        self.member_repository = MemberRepository(database_path)
        self.loan_repository = LoanRepository(database_path)

        self.copy_id_var = tk.StringVar()
        self.member_id_var = tk.StringVar()
        self.due_date_var = tk.StringVar(
            value=(date.today() + timedelta(days=14)).isoformat()
        )
        self.loan_id_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Trạng thái: Sẵn sàng.")

        _status_bar(self, self.status_var).pack(side="bottom", fill="x")
        content = tk.Frame(self, bg=COLOR_PAGE, padx=dp(24), pady=dp(20))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(3, weight=1)

        if reports:
            title = _page_title(content, "Báo cáo", "Số liệu thư viện và toàn bộ lượt mượn")
            RoundedButton(title, "Xuất CSV", self._export_csv).pack(side="right")
            RoundedButton(title, "Làm mới", self._refresh_history).pack(side="right", padx=dp(8))
            self.totals = StatCards(content, (
                ("Books", "Sách"), ("Members", "Thành viên"), ("Loans", "Lượt mượn"),
                ("Active", "Đang mượn"), ("Overdue", "Quá hạn"), ("Returned", "Đã trả"),
            ))
            self.totals.grid(row=1, column=0, sticky="ew", pady=(0, dp(16)))
        else:
            title = _page_title(content, "Mượn trả", "Cho mượn sách hoặc ghi nhận trả sách")
            RoundedButton(title, "Xuất CSV", self._export_csv).pack(side="right")
            desk = tk.Frame(content, bg=COLOR_PAGE)
            desk.grid(row=1, column=0, sticky="ew", pady=(0, dp(16)))
            desk.columnconfigure(0, weight=1)
            self._build_checkout_card(desk).grid(row=0, column=0, sticky="nsew", padx=(0, dp(12)))
            self._build_return_card(desk).grid(row=0, column=1, sticky="nsew")
        title.grid(row=0, column=0, sticky="ew", pady=(0, dp(16)))

        tk.Label(content, text="Lịch sử mượn", bg=COLOR_PAGE, fg=COLOR_TEXT,
                 font=FONT_SECTION).grid(row=2, column=0, sticky="w", pady=(0, dp(8)))
        self.loans = DataTable(content, LOAN_COLUMNS, has_status=True)
        self.loans.grid(row=3, column=0, sticky="nsew")
        self.loan_table = self.loans.tree

        self._refresh_history()

    def _build_checkout_card(self, parent: tk.Misc) -> tk.Frame:
        card = _card(parent)
        fields = (
            ("Mã cuốn", self.copy_id_var),
            ("Mã thành viên", self.member_id_var),
            ("Hạn trả (YYYY-MM-DD)", self.due_date_var),
        )
        for column, (label, variable) in enumerate(fields):
            card.columnconfigure(column, weight=1, uniform="checkout")
            self._add_field(card, column, label, variable, 100)
        RoundedButton(card, "Cho mượn", self._checkout, "primary").grid(row=1, column=3)
        return card

    def _build_return_card(self, parent: tk.Misc) -> tk.Frame:
        card = _card(parent)
        self._add_field(card, 0, "Mã mượn", self.loan_id_var, 90)
        RoundedButton(card, "Nhận trả", self._return).grid(row=1, column=1)
        return card

    @staticmethod
    def _add_field(card: tk.Frame, column: int, label: str, variable: tk.StringVar,
                   width: int) -> None:
        tk.Label(card, text=label, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT_SMALL).grid(
            row=0, column=column, sticky="w", pady=(0, dp(4)))
        RoundedEntry(card, textvariable=variable, width=width, exact_keys=True).grid(
            row=1, column=column, sticky="ew", padx=(0, dp(10)))

    def _set_status(self, message: str) -> None:
        self.status_var.set(f"Trạng thái: {message}")

    def _checkout(self) -> None:
        try:
            copy_id = int(self.copy_id_var.get().strip())
            member_id = int(self.member_id_var.get().strip())
        except ValueError:
            dialogs.showerror(
                "Không thể cho mượn",
                "Mã cuốn và mã thành viên phải là số.",
                parent=self,
            )
            return

        try:
            loan_id = self.loan_repository.checkout_copy(
                copy_id,
                member_id,
                self.due_date_var.get(),
            )
        except ValueError as error:
            dialogs.showerror("Không thể cho mượn", str(error), parent=self)
            return

        self.loan_id_var.set(str(loan_id))
        self._refresh_history()
        self.master.event_generate("<<DataChanged>>")
        self._set_status("Đã cho mượn sách.")

    def _return(self) -> None:
        try:
            loan_id = int(self.loan_id_var.get().strip())
        except ValueError:
            dialogs.showerror(
                "Không thể nhận trả",
                "Mã mượn phải là số.",
                parent=self,
            )
            return

        if not self.loan_repository.return_loan(loan_id):
            dialogs.showerror(
                "Không thể nhận trả",
                "Không tìm thấy lượt mượn này, hoặc sách đã được trả.",
                parent=self,
            )
            return

        self._refresh_history()
        self.master.event_generate("<<DataChanged>>")
        self._set_status("Đã nhận trả sách.")

    def _export_csv(self) -> None:
        if not self.loan_repository.list_loans():
            dialogs.showinfo(
                "Chưa có dữ liệu", "Chưa có lịch sử mượn để xuất.", parent=self
            )
            return

        destination = filedialog.asksaveasfilename(
            parent=self,
            title="Xuất lịch sử mượn",
            initialfile=f"loan-history-{date.today().isoformat()}.csv",
            defaultextension=".csv",
            filetypes=(("Tệp CSV", "*.csv"), ("Tất cả tệp", "*.*")),
        )
        if not destination:
            return

        try:
            count = export_loan_history(self.loan_repository, destination)
        except OSError:
            dialogs.showerror(
                "Không thể xuất",
                "Không lưu được tệp. Nếu tệp đang mở trong chương trình khác, "
                f"hãy đóng lại rồi thử lần nữa.\n\n{destination}",
                parent=self,
            )
            return

        self._refresh_history()
        self._set_status(f"Đã xuất {count} lượt mượn vào {Path(destination).name}.")

    def refresh(self) -> None:
        self._refresh_history()

    def _refresh_history(self) -> None:
        rows = loan_report(self.loan_repository)
        if not self.reports:
            rows.sort(key=lambda row: row[0])
        self.loans.set_rows(rows, "Chưa có lượt mượn nào.")
        if self.reports:
            self.totals.update_values(dashboard_counts(self.database_path, rows))

        overdue_count = sum(row[-1] == "Overdue" for row in rows)
        if rows:
            self._set_status(f"{len(rows)} lượt mượn, {overdue_count} quá hạn.")
        else:
            self._set_status("Chưa có lượt mượn nào.")


class MyLoansPage(Page):
    """Lists the loans of the signed-in reader."""

    def __init__(self, parent: tk.Misc, repository: LoanRepository, member_id: int) -> None:
        super().__init__(parent)
        self.repository = repository
        self.member_id = member_id
        content = tk.Frame(self, bg=COLOR_PAGE, padx=dp(24), pady=dp(20))
        content.pack(fill="both", expand=True)
        _page_title(content, "Lịch sử mượn", "Trả sách tại quầy thư viện").pack(
            fill="x", pady=(0, dp(16)))
        self.loans = DataTable(content, (
            ("book", "Sách", 270), ("borrowed", "Ngày mượn", 120), ("due", "Hạn trả", 120),
            ("returned", "Ngày trả", 120), ("status", "Trạng thái", 110),
        ), has_status=True)
        self.loans.pack(fill="both", expand=True)

    def refresh(self) -> None:
        self.loans.set_rows([
            (loan["book_title"], loan["checkout_date"], loan["due_date"],
             loan["return_date"] or "-", self.repository.loan_status(loan))
            for loan in self.repository.list_loans(member_id=self.member_id)
        ], "Bạn chưa mượn sách nào.")


class LibraryApplication(tk.Tk):
    SEARCH_PLACEHOLDER = "Nhập tên sách, tác giả, ISBN hoặc thể loại"

    def __init__(self, database_path: str | Path | None = None) -> None:
        super().__init__()
        self.title("Hệ thống quản lý thư viện")
        configure_styles(self)
        fit_window(self, 1210, 700, 1130, 560)
        self.configure(bg=COLOR_PAGE)

        self.database_path = database_path or default_database_path()
        self.repository = BookRepository(self.database_path)
        self.member_repository = MemberRepository(self.database_path)
        self.loan_repository = LoanRepository(self.database_path)
        self.search_var = tk.StringVar()
        self.status_var = tk.StringVar(value="Trạng thái: Sẵn sàng.")
        self._book_ids: list[int] = []
        self._has_placeholder = False

        self.bind("<<DataChanged>>", lambda _event: self._refresh_catalog())
        self.accounts = Accounts(self.database_path)
        self._show_form("login" if self.accounts.has_admin() else "setup")

    def _clear_screen(self):
        for widget in self.winfo_children():
            widget.destroy()
        self.page: Page | None = None
        self._pages: dict[str, Page] = {}
        self._nav_items: dict[str, NavItem] = {}

    def _show_form(self, mode):
        self.accounts.logout()
        self._clear_screen()
        self.form = AccountForm(self, self, mode)
        self.form.place(relx=0.5, rely=0.5, anchor="center")

    def _new_admin(self):
        self.accounts.require("admin")
        dialog = tk.Toplevel(self)
        dialog.title("Thêm quản trị viên")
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
        self._build_sidebar(admin).grid(row=0, column=0, sticky="ns")

        catalog = self._pages["Sách"] = Page(self)
        _status_bar(catalog, self.status_var).pack(side="bottom", fill="x")
        content = tk.Frame(catalog, bg=COLOR_PAGE, padx=dp(24), pady=dp(20))
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        content.rowconfigure(3, weight=1)

        if admin:
            title = _page_title(content, "Sách", "Tìm kiếm và quản lý danh mục sách")
            RoundedButton(title, "Xóa", self._delete_book, "danger").pack(side="right")
            RoundedButton(title, "Sửa", self._edit_book).pack(side="right", padx=dp(8))
            RoundedButton(title, "Các cuốn", self._open_copies).pack(side="right")
            RoundedButton(title, "Thêm", self._add_book, "primary").pack(side="right", padx=dp(8))
            cards = (("Books", "Sách"), ("Members", "Thành viên"), ("On loan", "Đang mượn"),
                     ("Overdue", "Quá hạn"))
        else:
            title = _page_title(content, "Sách", "Mượn trong 14 ngày. Trả sách tại quầy thư viện.")
            RoundedButton(title, "Mượn sách", self._borrow, "primary").pack(side="right")
            cards = (("Books", "Sách"), ("Available", "Có sẵn"), ("My loans", "Tôi đang mượn"),
                     ("Overdue", "Quá hạn"))
        title.grid(row=0, column=0, sticky="ew", pady=(0, dp(16)))
        self.totals = StatCards(content, cards)
        self.totals.grid(row=1, column=0, sticky="ew", pady=(0, dp(16)))

        search = tk.Frame(content, bg=COLOR_PAGE)
        search.grid(row=2, column=0, sticky="ew", pady=(0, dp(12)))
        RoundedButton(search, "Bỏ lọc", self._clear_search).pack(side="right")
        RoundedButton(search, "Tìm kiếm", self._search, "primary").pack(side="right", padx=dp(8))
        search_box = RoundedEntry(search, textvariable=self.search_var)
        search_box.pack(side="left", fill="x", expand=True)
        self.search_entry = search_box.entry
        self.search_entry.bind("<FocusIn>", self._on_search_focus_in, add="+")
        self.search_entry.bind("<FocusOut>", self._on_search_focus_out, add="+")
        self.search_entry.bind("<Return>", lambda _event: self._search())

        columns = (
            ("id", "Mã", 60), ("title", "Tên sách", 285), ("author", "Tác giả", 200),
            ("isbn", "ISBN", 140), ("category", "Thể loại", 130), ("copies", "Còn/Tổng", 110),
        )
        if not admin:
            columns = columns[:3] + (columns[4], ("availability", "Tình trạng", 120))
        self.books = DataTable(content, columns, has_status=not admin)
        self.books.grid(row=3, column=0, sticky="nsew")
        self.book_table = self.books.tree
        if admin:
            self.book_table.bind("<Double-1>", self._on_table_double_click)
        self._open_catalog()

    def _build_sidebar(self, admin: bool) -> tk.Frame:
        account = self.accounts.current
        sidebar = tk.Frame(self, bg=COLOR_SIDEBAR, width=dp(210), padx=dp(12), pady=dp(20))
        sidebar.pack_propagate(False)
        tk.Label(sidebar, text="Thư viện", bg=COLOR_SIDEBAR, fg="#ffffff", font=FONT_TITLE,
                 padx=dp(12)).pack(anchor="w")
        tk.Label(sidebar, text="Hệ thống quản lý", bg=COLOR_SIDEBAR, fg=COLOR_SIDEBAR_TEXT,
                 font=FONT, padx=dp(12)).pack(anchor="w", pady=(0, dp(20)))

        pages = [("Sách", self._open_catalog), ("Lịch sử mượn", self._my_loans)]
        if admin:
            pages = [("Sách", self._open_catalog), ("Mượn trả", self._open_loans),
                     ("Thành viên", self._open_members),
                     ("Báo cáo", self._open_reports), ("Thêm quản trị viên", self._new_admin)]
        for text, command in pages:
            item = self._nav_items[text] = NavItem(sidebar, text, command)
            item.pack(fill="x", pady=(0, dp(4)))

        NavItem(sidebar, "Đăng xuất", lambda: self._show_form("login")).pack(side="bottom", fill="x")
        tk.Label(sidebar, text="Quản trị viên" if admin else "Độc giả", bg=COLOR_SIDEBAR, fg=COLOR_SIDEBAR_TEXT,
                 font=FONT_SMALL, padx=dp(14)).pack(side="bottom", anchor="w", pady=(0, dp(8)))
        tk.Label(sidebar, text=account.name[:22], bg=COLOR_SIDEBAR, fg="#ffffff",
                 font=FONT_BOLD, padx=dp(14)).pack(side="bottom", anchor="w")
        return sidebar

    def _refresh_catalog(self) -> None:
        """Reload books and totals after another page changed them, keeping the selection."""
        if self.accounts.current is None:
            return
        selected = [self._book_ids[self.book_table.index(row)]
                    for row in self.book_table.selection()]
        self._load_books(self._get_search_query())
        for row, book_id in zip(self.book_table.get_children(), self._book_ids):
            if book_id in selected:
                self.book_table.selection_set(row)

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
            "Books": totals["Books"], "Available": sum(book.available > 0 for book in self.repository.list_books()),
            "My loans": statuses.count("Active") + overdue, "Overdue": overdue,
        })

    def _borrow(self):
        reader = self.accounts.require("reader")
        book = self._selected_book()
        if not book:
            return
        due = date.today() + timedelta(days=14)
        if not dialogs.askyesno("Mượn sách", f"Mượn “{book.title}”?\nHạn trả: {due}", parent=self):
            return
        try:
            self.loan_repository.borrow_book(book.id, reader.member_id, due)
        except ValueError as error:
            self._search()
            dialogs.showerror("Không thể mượn", str(error), parent=self)
            return
        self._search()
        self._set_status(f"Đã mượn “{book.title}”. Hạn trả: {due}.")

    def _show_page(self, name: str, page: Page) -> None:
        """Show a page in the main window and mark its sidebar entry."""
        previous = self.page
        if previous is page:
            return
        if previous in self._pages.values():
            previous.grid_remove()
        elif previous is not None:
            previous.destroy()
        self.page = page
        page.grid(row=0, column=1, sticky="nsew")
        for text, item in self._nav_items.items():
            item.set_current(text == name)
        # Keep typed keys out of an input on the hidden page.
        page.focus_set()

    def _open_page(self, name: str, build) -> None:
        """Open a page, keeping what was typed there earlier in this session."""
        if name not in self._pages:
            self._pages[name] = build()
        self._pages[name].refresh()
        self._show_page(name, self._pages[name])

    def _open_catalog(self) -> None:
        self._show_page("Sách", self._pages["Sách"])

    def _my_loans(self) -> None:
        reader = self.accounts.require("reader")
        self._open_page("Lịch sử mượn",
                        lambda: MyLoansPage(self, self.loan_repository, reader.member_id))

    def _open_members(self) -> None:
        self.accounts.require("admin")
        self._open_page("Thành viên", lambda: MemberPage(self, self.member_repository))

    def _open_reports(self) -> None:
        self.accounts.require("admin")
        self._open_page("Báo cáo", lambda: LoanPage(self, self.database_path, reports=True))

    def _open_loans(self) -> None:
        self.accounts.require("admin")
        self._open_page("Mượn trả", lambda: LoanPage(self, self.database_path))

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
        self.status_var.set(f"Trạng thái: {message}")

    def _load_books(self, search: str = "") -> None:
        account = self.accounts.current
        if account is None:
            raise PermissionError("Hãy đăng nhập trước.")
        reader = account.role == "reader"
        books = self.repository.list_books(search)
        self._book_ids = [book.id for book in books]
        rows = [(book.id, book.title, book.author, book.isbn, book.category,
                 f"{book.available}/{book.copies}") for book in books]
        if reader:
            rows = [
                (book.id, book.title, book.author, book.category,
                 "Available" if book.available else "On loan")
                for book in books
            ]
        self.books.set_rows(rows, "Không tìm thấy sách.")
        self._refresh_totals()
        if books:
            self._set_status(f"Hiển thị {len(books)} sách.")
        else:
            self._set_status("Không tìm thấy sách.")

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
            dialogs.showinfo("Chưa chọn sách", "Hãy chọn một cuốn sách trước.", parent=self)
            return None
        item_index = self.book_table.index(selection[0])
        return self.repository.get_book(self._book_ids[item_index])

    def _open_copies(self) -> None:
        self.accounts.require("admin")
        book = self._selected_book()
        if book:
            self._show_page("Sách", CopyPage(self, self.repository, book, self._open_catalog))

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
        copies: str = "1",
    ) -> None:
        self.accounts.require("admin")
        if book_id is None:
            if not copies.strip().isdecimal():
                raise ValueError("Số cuốn phải là số từ 1 đến 100.")
            book_id = self.repository.add_book(title, author, isbn, category, int(copies))
            self._load_books(self._get_search_query())
            codes = ", ".join(str(copy["id"]) for copy in self.repository.list_copies(book_id))
            self._set_status(f"Đã lưu sách. Mã cuốn: {codes}.")
        elif self.repository.update_book(book_id, title, author, isbn, category):
            self._load_books(self._get_search_query())
            self._set_status("Đã cập nhật sách.")
        else:
            raise ValueError("Sách đã chọn không còn tồn tại.")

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
        except ValueError as error:
            dialogs.showerror("Không thể xóa", str(error), parent=self)
            return
        if deleted:
            self._load_books(self._get_search_query())
            self._set_status("Đã xóa sách.")
        else:
            dialogs.showerror("Không thể xóa", "Không xóa được sách này.", parent=self)


def main() -> None:
    """Start the desktop application."""
    enable_high_dpi()
    app = LibraryApplication()
    app.mainloop()


if __name__ == "__main__":
    main()