"""Account forms shared by first launch, sign-in and admin provisioning."""

import tkinter as tk

from .theme import (
    COLOR_BG, COLOR_BORDER, COLOR_DANGER, COLOR_PRIMARY, COLOR_TEXT, FONT, FONT_BOLD,
    FONT_SMALL, FONT_TITLE, dp,
)
from .widgets import RoundedButton, RoundedEntry


class AccountForm(tk.Frame):
    WIDTH = 340
    TITLES = {"setup": "Tạo quản trị viên đầu tiên", "admin": "Thêm quản trị viên",
              "reader": "Tạo tài khoản độc giả", "login": "Đăng nhập"}

    def __init__(self, parent, app, mode):
        super().__init__(parent, bg=COLOR_BG, padx=dp(36), pady=dp(24),
                         highlightthickness=1, highlightbackground=COLOR_BORDER, highlightcolor=COLOR_BORDER)
        self.app = app
        self.mode = mode
        self.fields = {}
        tk.Label(self, text="Hệ thống quản lý thư viện", bg=COLOR_BG, fg=COLOR_PRIMARY,
                 font=FONT_BOLD).pack(anchor="w")
        tk.Label(self, text=self.TITLES[mode], bg=COLOR_BG, fg=COLOR_TEXT,
                 font=FONT_TITLE).pack(anchor="w", pady=(dp(2), dp(8)))
        fields = [("email", "Email"), ("password", "Mật khẩu")]
        if mode != "login":
            fields = [("name", "Họ tên"), ("email", "Email"),
                      ("password", "Mật khẩu (ít nhất 8 ký tự)"), ("confirm", "Nhập lại mật khẩu")]
        for key, label in fields:
            tk.Label(self, text=label, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT).pack(
                anchor="w", pady=(dp(8), dp(3)))
            field = RoundedEntry(self, width=self.WIDTH, exact_keys=key != "name",
                                 show="\u2022" if key in ("password", "confirm") else "")
            field.pack(fill="x")
            field.entry.bind("<Return>", self.submit)
            self.fields[key] = field.entry
        self.error = tk.Label(self, bg=COLOR_BG, fg=COLOR_DANGER, font=FONT_SMALL,
                              wraplength=dp(self.WIDTH), justify="left")
        self.error.pack(anchor="w", pady=dp(6))
        RoundedButton(self, "Đăng nhập" if mode == "login" else "Tạo tài khoản", self.submit,
                      "primary", width=self.WIDTH).pack()
        if mode in ("login", "reader"):
            target = "reader" if mode == "login" else "login"
            RoundedButton(self, self.TITLES["reader"] if target == "reader" else "Quay lại đăng nhập",
                          lambda: app._show_form(target), width=self.WIDTH).pack(pady=(dp(8), 0))
        self.fields[fields[0][0]].focus_set()

    def submit(self, event=None):
        values = {key: entry.get() for key, entry in self.fields.items()}
        password = values["password"]
        email = values["email"]
        try:
            if self.mode != "login":
                if password != values["confirm"]:
                    raise ValueError("Hai mật khẩu không khớp.")
                self.app.accounts.register(values["name"], email, password,
                                           admin=self.mode in ("setup", "admin"))
                if self.mode == "admin":
                    self.master.destroy()
                    self.app._set_status("Đã tạo tài khoản quản trị viên.")
                    return
            self.app._login(email, password)
        except (ValueError, PermissionError) as exc:
            self.error.config(text=str(exc))
