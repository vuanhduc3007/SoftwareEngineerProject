"""Message dialogs with Vietnamese buttons. tkinter.messagebox follows the Windows language."""

import tkinter as tk

from .theme import (
    COLOR_BG, COLOR_TEXT, FONT, FONT_SECTION, center_on_parent, dp,
)
from .widgets import RoundedButton


class MessageDialog(tk.Toplevel):
    """Shows a message with one button, or two when cancel is given."""

    def __init__(self, parent: tk.Misc, title: str, message: str, confirm: str,
                 cancel: str | None = None, *, danger: bool = False) -> None:
        super().__init__(parent)
        self.confirmed = False
        self.title(title)
        self.configure(bg=COLOR_BG)
        self.resizable(False, False)
        self.transient(parent)

        body = tk.Frame(self, bg=COLOR_BG, padx=dp(28), pady=dp(22))
        body.pack(fill="both", expand=True)
        tk.Label(body, text=title, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT_SECTION).pack(anchor="w")
        tk.Label(body, text=message, bg=COLOR_BG, fg=COLOR_TEXT, font=FONT, justify="left",
                 wraplength=dp(420)).pack(anchor="w", pady=(dp(8), dp(24)))
        buttons = tk.Frame(body, bg=COLOR_BG)
        buttons.pack(anchor="e", padx=(dp(100), 0))
        RoundedButton(buttons, confirm, self._confirm, "danger" if danger else "primary").pack(
            side="left")
        if cancel:
            RoundedButton(buttons, cancel, self.destroy).pack(side="left", padx=(dp(8), 0))

        self.bind("<Return>", lambda _event: self._confirm())
        self.bind("<Escape>", lambda _event: self.destroy())
        center_on_parent(self, parent)
        self.grab_set()
        self.focus_set()

    def _confirm(self) -> None:
        self.confirmed = True
        self.destroy()


def _show(parent: tk.Misc, *args, **options) -> bool:
    previous_grab = parent.grab_current()
    dialog = MessageDialog(parent, *args, **options)
    parent.wait_window(dialog)
    # A form that opened this message must stay modal afterwards.
    if previous_grab is not None and previous_grab.winfo_exists():
        previous_grab.grab_set()
    return dialog.confirmed


def showinfo(title: str, message: str, *, parent: tk.Misc) -> None:
    _show(parent, title, message, "Đóng")


showerror = showinfo


def askyesno(title: str, message: str, *, parent: tk.Misc) -> bool:
    return _show(parent, title, message, "Đồng ý", "Hủy")
