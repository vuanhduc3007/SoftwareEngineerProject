"""Colors, fonts, display scaling and ttk styles shared by every window."""

import sys
import tkinter as tk
from tkinter import ttk

COLOR_PRIMARY = "#2f6091"
COLOR_PRIMARY_HOVER = "#254d75"
COLOR_PRIMARY_LIGHT = "#eff6ff"
COLOR_SIDEBAR = "#1d3b5a"
COLOR_SIDEBAR_HOVER = "#284d73"
COLOR_SIDEBAR_TEXT = "#c9d8e8"
COLOR_BG = "#ffffff"
COLOR_PAGE = "#f3f6fa"
COLOR_SURFACE = "#e8eef5"
COLOR_BORDER = "#d3dce6"
COLOR_TEXT = "#1e293b"
COLOR_MUTED = "#526175"
COLOR_DANGER = "#b52a2a"
COLOR_DANGER_HOVER = "#fef2f2"
COLOR_ROW_ALT = "#f8fafc"
COLOR_ROW_SELECTED = "#d3e4f5"

FONT = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_SMALL = ("Segoe UI", 9)
FONT_SECTION = ("Segoe UI", 12, "bold")
FONT_TITLE = ("Segoe UI", 18, "bold")

_scale = 1.0


def enable_high_dpi() -> None:
    """Ask Windows for native resolution so text is sharp. Call before tk.Tk()."""
    if sys.platform != "win32":
        return
    import ctypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


def dp(value: float) -> int:
    """Convert a size designed for a 96 DPI display to pixels on this display."""
    return round(value * _scale)


def fit_window(window: tk.Tk | tk.Toplevel, width: int, height: int,
               min_width: int, min_height: int) -> None:
    """Size a window, keeping it and its minimum size within the screen."""
    max_width = window.winfo_screenwidth() - dp(40)
    max_height = window.winfo_screenheight() - dp(100)
    window.geometry(f"{min(dp(width), max_width)}x{min(dp(height), max_height)}")
    window.minsize(min(dp(min_width), max_width), min(dp(min_height), max_height))


def center_on_parent(window: tk.Toplevel, parent: tk.Misc) -> None:
    window.update_idletasks()
    x = parent.winfo_rootx() + (parent.winfo_width() - window.winfo_reqwidth()) // 2
    y = parent.winfo_rooty() + (parent.winfo_height() - window.winfo_reqheight()) // 2
    window.geometry(f"+{max(0, x)}+{max(0, y)}")


def configure_styles(root: tk.Tk) -> None:
    global _scale
    _scale = max(1.0, round(root.winfo_fpixels("1i") / 96, 2))

    style = ttk.Style(root)
    style.theme_use("clam")
    style.layout("Catalog.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])
    style.configure(
        "Catalog.Treeview", background=COLOR_BG, fieldbackground=COLOR_BG,
        foreground=COLOR_TEXT, borderwidth=0, rowheight=dp(36), font=FONT,
    )
    style.configure("Catalog.Treeview.Cell", padding=(dp(8), 0))
    style.configure(
        "Catalog.Treeview.Heading", background=COLOR_SURFACE, foreground=COLOR_MUTED,
        relief="flat", borderwidth=0, font=("Segoe UI", 9, "bold"),
        padding=(dp(12), dp(9)),
    )
    style.map("Catalog.Treeview.Heading", background=[("active", COLOR_SURFACE)])
    style.map(
        "Catalog.Treeview",
        background=[("selected", COLOR_ROW_SELECTED)],
        foreground=[("selected", COLOR_TEXT)],
    )
    style.layout("Catalog.Vertical.TScrollbar", [
        ("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
            ("Vertical.Scrollbar.thumb", {"expand": True, "sticky": "nswe"}),
        ]}),
    ])
    style.configure(
        "Catalog.Vertical.TScrollbar", background="#b8c5d3", troughcolor=COLOR_PAGE,
        bordercolor=COLOR_PAGE, lightcolor="#b8c5d3", darkcolor="#b8c5d3",
        gripcount=0, relief="flat", width=dp(10), arrowsize=dp(10),
    )
    style.map("Catalog.Vertical.TScrollbar", background=[("active", "#93a5b8")])
