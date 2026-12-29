"""Account forms shared by first launch, sign-in and admin provisioning."""

import tkinter as tk

from .theme import (
    COLOR_BG, COLOR_BORDER, COLOR_DANGER, COLOR_PRIMARY, COLOR_TEXT, FONT, FONT_BOLD,
    FONT_SMALL, FONT_TITLE, dp,
)
from .widgets import RoundedButton, RoundedEntry


class AccountForm(tk.Frame):
    WIDTH = 340
    TITLES = {"setup": "Set up the first admin", "admin": "Add administrator",
              "reader": "Create reader account", "login": "Sign in"}

    def __init__(self, parent, app, mode):
        super().__init__(parent, bg=COLOR_BG, padx=dp(36), pady=dp(24),
                         highlightthickness=1, highlightbackground=COLOR_BORDER, highlightcolor=COLOR_BORDER)
        self.app = app
        self.mode = mode
        self.fields = {}
        tk.Label(self, text="Library Management System", bg=COLOR_BG, fg=COLOR_PRIMARY,
                 font=FONT_BOLD).pack(anchor="w")
        tk.Label(self, text=self.TITLES[mode], bg=COLOR_BG, fg=COLOR_TEXT,
                 font=FONT_TITLE).pack(anchor="w", pady=(dp(2), dp(8)))
        labels = ["Email", "Password"]
        if mode != "login":
            labels = ["Full name", *labels, "Confirm password"]
        for label in labels:
            hint = "Password (8+ characters)" if label == "Password" and mode != "login" else label
            tk.Label(self, text=hint, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT).pack(
                anchor="w", pady=(dp(8), dp(3)))
            field = RoundedEntry(self, width=self.WIDTH,
                                 show="\u2022" if "password" in label.lower() else "")
            field.pack(fill="x")
            field.entry.bind("<Return>", self.submit)
            self.fields[label] = field.entry
        self.error = tk.Label(self, bg=COLOR_BG, fg=COLOR_DANGER, font=FONT_SMALL,
                              wraplength=dp(self.WIDTH), justify="left")
        self.error.pack(anchor="w", pady=dp(6))
        RoundedButton(self, "Sign in" if mode == "login" else "Create account", self.submit,
                      "primary", width=self.WIDTH).pack()
        if mode in ("login", "reader"):
            target = "reader" if mode == "login" else "login"
            RoundedButton(self, self.TITLES["reader"] if target == "reader" else "Back to sign in",
                          lambda: app._show_form(target), width=self.WIDTH).pack(pady=(dp(8), 0))
        self.fields[labels[0]].focus_set()

    def submit(self, event=None):
        values = {key: entry.get() for key, entry in self.fields.items()}
        password = values["Password"]
        email = values["Email"]
        try:
            if self.mode != "login":
                if password != values["Confirm password"]:
                    raise ValueError("Passwords do not match.")
                self.app.accounts.register(values["Full name"], email, password,
                                           admin=self.mode in ("setup", "admin"))
                if self.mode == "admin":
                    self.master.destroy()
                    self.app._set_status("Administrator account created.")
                    return
            self.app._login(email, password)
        except (ValueError, PermissionError) as exc:
            self.error.config(text=str(exc))
