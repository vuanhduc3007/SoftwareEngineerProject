"""Account forms shared by first launch, sign-in and admin provisioning."""

import tkinter as tk
from tkinter import ttk


class AccountForm(tk.Frame):
    def __init__(self, parent, app, mode):
        super().__init__(parent, bg="white", padx=32, pady=20)
        self.app = app
        self.mode = mode
        self.fields = {}
        titles = {"setup": "Set up the first admin", "admin": "Add administrator",
                  "reader": "Create reader account", "login": "Sign in"}
        tk.Label(self, text="LIBRARY MANAGEMENT SYSTEM", bg="white", fg="#2f6091",
                 font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(self, text=titles[mode], bg="white", fg="#1e293b",
                 font=("Segoe UI", 19, "bold")).pack(anchor="w", pady=(4, 10))
        labels = ["Email", "Password"]
        if mode != "login":
            labels = ["Full name", *labels, "Confirm password"]
        for label in labels:
            hint = "Password (8+ characters)" if label == "Password" and mode != "login" else label
            tk.Label(self, text=hint, bg="white", fg="#1e293b",
                     font=("Segoe UI", 10)).pack(anchor="w", pady=(5, 2))
            entry = ttk.Entry(self, width=35, font=("Segoe UI", 11),
                              show="*" if "password" in label.lower() else "")
            entry.pack(fill="x", ipady=3)
            entry.bind("<Return>", self.submit)
            self.fields[label] = entry
        self.error = tk.Label(self, bg="white", fg="#c53030", wraplength=340)
        self.error.pack(pady=5)
        tk.Button(self, text="Sign in" if mode == "login" else "Create account",
                  font=("Segoe UI", 11, "bold"), bg="#2f6091", fg="white",
                  relief="flat", cursor="hand2", command=self.submit).pack(fill="x", ipady=4)
        if mode in ("login", "reader"):
            target = "reader" if mode == "login" else "login"
            tk.Button(self, text=titles[target] if target == "reader" else "Back to sign in",
                      relief="flat", bg="white", fg="#2f6091", cursor="hand2",
                      command=lambda: app._show_form(target)).pack(pady=(8, 0))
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
