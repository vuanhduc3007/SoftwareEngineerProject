"""Reusable Tkinter widgets: buttons, inputs, navigation, cards and tables."""

from __future__ import annotations

import math
import struct
import tkinter as tk
import zlib
from tkinter import font as tkfont
from tkinter import ttk

from .ime import configure_input
from .theme import (
    COLOR_BG, COLOR_BORDER, COLOR_DANGER, COLOR_DANGER_HOVER, COLOR_MUTED,
    COLOR_PRIMARY, COLOR_PRIMARY_HOVER, COLOR_PRIMARY_LIGHT, COLOR_ROW_ALT,
    COLOR_SIDEBAR, COLOR_SIDEBAR_HOVER, COLOR_SIDEBAR_TEXT, COLOR_TEXT,
    FONT, FONT_BOLD, FONT_SMALL, dp,
)


def _rgb(hex_color: str) -> tuple[int, int, int]:
    value = hex_color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def rounded_image(
    width: int, height: int, radius: float, fill: str, border: str, border_width: float = 1.0
) -> tk.PhotoImage:
    """Draw an antialiased rounded rectangle.

    Only one corner is computed. It is mirrored, and the straight edges are
    repeated, so wide inputs stay fast to redraw while a window is resized.
    """
    w, h = max(4, int(width)), max(4, int(height))
    fill_rgb, border_rgb = _rgb(fill), _rgb(border)
    half_w, half_h = (w - 1) / 2, (h - 1) / 2
    r = min(radius, half_w, half_h)
    edge = math.ceil(r + border_width) + 1

    def pixel(x: int, y: int) -> bytes:
        dx = abs(x + 0.5 - w / 2) - (half_w - r)
        dy = abs(y + 0.5 - h / 2) - (half_h - r)
        distance = math.hypot(max(dx, 0), max(dy, 0)) + min(max(dx, dy), 0) - r
        outer = max(0.0, min(1.0, 0.5 - distance))
        if outer <= 0:
            return bytes(4)
        inner = max(0.0, min(1.0, 0.5 - distance - border_width)) / outer
        color = (round(b * (1 - inner) + f * inner) for f, b in zip(fill_rgb, border_rgb))
        return bytes((*color, round(outer * 255)))

    def row(y: int) -> bytes:
        if w <= 2 * edge:
            return b"\0" + b"".join(pixel(x, y) for x in range(w))
        left = [pixel(x, y) for x in range(edge)]
        middle = pixel(w // 2, y) * (w - 2 * edge)
        return b"\0" + b"".join(left) + middle + b"".join(reversed(left))

    if h <= 2 * edge:
        data = b"".join(row(y) for y in range(h))
    else:
        top = [row(y) for y in range(edge)]
        data = b"".join(top) + row(h // 2) * (h - 2 * edge) + b"".join(reversed(top))

    def chunk(tag: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))

    return tk.PhotoImage(data=(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(data))
        + chunk(b"IEND", b"")
    ))


class RoundedButton(tk.Canvas):
    # variant: (background, text, border, hover background)
    VARIANTS = {
        "primary": (COLOR_PRIMARY, "#ffffff", COLOR_PRIMARY, COLOR_PRIMARY_HOVER),
        "secondary": (COLOR_BG, COLOR_PRIMARY, "#a9bfd4", COLOR_PRIMARY_LIGHT),
        "danger": (COLOR_BG, COLOR_DANGER, "#e3a9a9", COLOR_DANGER_HOVER),
    }

    def __init__(self, parent: tk.Misc, text: str, command, variant: str = "secondary",
                 width: int | None = None) -> None:
        background, self._fg, border, hover = self.VARIANTS[variant]
        self._text = text
        self._command = command
        self._font = FONT_BOLD if variant == "primary" else FONT
        font = tkfont.Font(font=self._font)
        self._width = dp(width) if width else font.measure(text) + dp(36)
        self._height = font.metrics("linespace") + dp(16)
        super().__init__(
            parent, width=self._width, height=self._height, bg=parent.cget("bg"),
            highlightthickness=0, bd=0, cursor="hand2", takefocus=1,
        )

        def image(fill: str, outline: str, line: float) -> tk.PhotoImage:
            return rounded_image(self._width, self._height, dp(6), fill, outline, line)

        focus_ring = COLOR_TEXT if variant == "primary" else COLOR_PRIMARY
        self._normal = image(background, border, dp(1))
        self._hover = image(hover, border, dp(1))
        self._focused = image(hover, focus_ring, dp(2))
        self._render(self._normal)

        self.bind("<Enter>", lambda _event: self._render(self._hover))
        self.bind("<Leave>", lambda _event: self._render(self._normal))
        self.bind("<FocusIn>", lambda _event: self._render(self._focused))
        self.bind("<FocusOut>", lambda _event: self._render(self._normal))
        self.bind("<ButtonRelease-1>", self._on_click)
        self.bind("<Return>", self._on_key)
        self.bind("<space>", self._on_key)

    def _render(self, image: tk.PhotoImage) -> None:
        self.delete("all")
        self.create_image(0, 0, image=image, anchor="nw")
        self.create_text(self._width / 2, self._height / 2, text=self._text, fill=self._fg, font=self._font)

    def _on_click(self, event: tk.Event) -> None:
        if 0 <= event.x <= self._width and 0 <= event.y <= self._height:
            self._command()

    def _on_key(self, _event: tk.Event) -> str:
        self._command()
        # Stop here so a dialog's own Return shortcut does not run as well.
        return "break"


class RoundedEntry(tk.Canvas):
    """A text input. exact_keys suits emails and passwords: it turns Vietnamese typing off."""

    def __init__(self, parent: tk.Misc, textvariable: tk.StringVar | None = None,
                 width: int = 240, show: str = "",
                 exact_keys: bool = False) -> None:
        height = dp(38)
        super().__init__(
            parent, width=dp(width), height=height, bg=parent.cget("bg"),
            highlightthickness=0, bd=0,
        )
        self.exact_keys = exact_keys
        self._image: tk.PhotoImage | None = None
        self._border = COLOR_BORDER
        self.entry = tk.Entry(
            self, bg=COLOR_BG, fg=COLOR_TEXT, insertbackground=COLOR_TEXT, relief="flat",
            bd=0, highlightthickness=0, font=FONT, show=show,
        )
        if textvariable is not None:
            self.entry.configure(textvariable=textvariable)
        self._window = self.create_window(dp(12), height / 2, window=self.entry, anchor="w")
        self.bind("<Configure>", lambda event: self._redraw(event.width, event.height))
        self.bind("<Button-1>", lambda _event: self.entry.focus_set())
        self.entry.bind("<FocusIn>", self._on_focus, add="+")
        self.entry.bind("<FocusOut>", lambda _event: self._set_border(COLOR_BORDER), add="+")

    def _on_focus(self, _event: tk.Event) -> None:
        self._set_border(COLOR_PRIMARY)
        configure_input(self.entry, exact_keys=self.exact_keys)

    def _set_border(self, color: str) -> None:
        self._border = color
        self._redraw(self.winfo_width(), self.winfo_height())

    def _redraw(self, width: int, height: int) -> None:
        if width < 4 or height < 4:
            return
        self.delete("background")
        self._image = rounded_image(width, height, dp(6), COLOR_BG, self._border, dp(1))
        self.create_image(0, 0, image=self._image, anchor="nw", tags="background")
        self.tag_lower("background")
        self.coords(self._window, dp(12), height / 2)
        self.itemconfigure(self._window, width=max(20, width - dp(24)))


class NavItem(tk.Label):
    """A sidebar entry. The current page has no command."""

    def __init__(self, parent: tk.Misc, text: str, command=None) -> None:
        current = command is None
        color = COLOR_PRIMARY if current else COLOR_SIDEBAR
        super().__init__(
            parent, text=text, anchor="w", padx=dp(14), pady=dp(9), bg=color,
            fg="#ffffff" if current else COLOR_SIDEBAR_TEXT,
            font=FONT_BOLD if current else FONT,
            cursor="arrow" if current else "hand2", takefocus=0 if current else 1,
            highlightthickness=dp(2), highlightbackground=color, highlightcolor="#ffffff",
        )
        if current:
            return

        def highlight(active: bool) -> None:
            background = COLOR_SIDEBAR_HOVER if active else COLOR_SIDEBAR
            self.configure(bg=background, highlightbackground=background,
                           fg="#ffffff" if active else COLOR_SIDEBAR_TEXT)

        for event in ("<Enter>", "<FocusIn>"):
            self.bind(event, lambda _event: highlight(True))
        for event in ("<Leave>", "<FocusOut>"):
            self.bind(event, lambda _event: highlight(False))
        for event in ("<ButtonRelease-1>", "<Return>", "<space>"):
            self.bind(event, lambda _event: command())


class StatCards(tk.Frame):
    """A row of totals. Pass (key, label) pairs and read a total through .values[key]."""

    def __init__(self, parent: tk.Misc, cards: tuple[tuple[str, str], ...]) -> None:
        super().__init__(parent, bg=parent.cget("bg"))
        self.values = {key: tk.StringVar(self, value="0") for key, _label in cards}
        for column, (key, label) in enumerate(cards):
            self.columnconfigure(column, weight=1, uniform="cards")
            card = tk.Frame(self, bg=COLOR_BG, highlightthickness=1,
                            highlightbackground=COLOR_BORDER, highlightcolor=COLOR_BORDER, padx=dp(16), pady=dp(10))
            card.grid(row=0, column=column, sticky="ew",
                      padx=(0, 0 if column == len(cards) - 1 else dp(12)))
            tk.Label(card, text=label, bg=COLOR_BG, fg=COLOR_MUTED, font=FONT_SMALL).pack(anchor="w")
            tk.Label(card, textvariable=self.values[key], bg=COLOR_BG,
                     fg=COLOR_DANGER if key == "Overdue" else COLOR_TEXT,
                     font=("Segoe UI", 17, "bold")).pack(anchor="w")

    def update_values(self, totals: dict[str, int]) -> None:
        for key, total in totals.items():
            self.values[key].set(str(total))


class DataTable(tk.Frame):
    """A bordered table with striped rows and an empty message.

    With has_status, the last value of each row is a status code. It sets the
    color and is shown in Vietnamese.
    """

    STATUS_LABELS = {"Active": "Đang mượn", "Overdue": "Quá hạn", "Returned": "Đã trả",
                     "Available": "Có sẵn", "On loan": "Đang mượn"}
    STATUS_COLORS = {"Overdue": COLOR_DANGER, "Returned": COLOR_MUTED, "On loan": COLOR_MUTED}

    def __init__(self, parent: tk.Misc, columns: tuple[tuple[str, str, int], ...],
                 *, has_status: bool = False) -> None:
        super().__init__(parent, bg=COLOR_BG, highlightthickness=1,
                         highlightbackground=COLOR_BORDER, highlightcolor=COLOR_BORDER)
        self._has_status = has_status
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.tree = ttk.Treeview(
            self, columns=[key for key, _heading, _width in columns], show="headings",
            selectmode="browse", style="Catalog.Treeview", height=2,
        )
        for key, heading, width in columns:
            self.tree.heading(key, text=heading, anchor="w")
            self.tree.column(key, width=dp(width), minwidth=dp(30), anchor="w")
        self._widths = {key: width for key, _heading, width in columns}
        self.tree.bind("<Configure>", lambda event: self._fit_columns(event.width))
        self.tree.grid(row=0, column=0, sticky="nsew")
        self._scrollbar = ttk.Scrollbar(
            self, orient="vertical", command=self.tree.yview, style="Catalog.Vertical.TScrollbar"
        )
        self.tree.configure(yscrollcommand=self._on_scroll)
        self.tree.tag_configure("alternate", background=COLOR_ROW_ALT)
        for status, color in self.STATUS_COLORS.items():
            self.tree.tag_configure(status, foreground=color)
        self.empty_label = tk.Label(self, text="", bg=COLOR_BG, fg=COLOR_MUTED, font=FONT)

    def _fit_columns(self, available: int) -> None:
        """Share the width in proportion, so a small window never hides a column."""
        total = sum(self._widths.values())
        for key, width in self._widths.items():
            self.tree.column(key, width=available * width // total)

    def _on_scroll(self, first: str, last: str) -> None:
        if float(first) <= 0 and float(last) >= 1:
            self._scrollbar.grid_remove()
        else:
            self._scrollbar.grid(row=0, column=1, sticky="ns")
        self._scrollbar.set(first, last)

    def set_rows(self, rows: list[tuple], empty_text: str, *, id_column: int | None = None) -> None:
        self.tree.delete(*self.tree.get_children())
        for index, row in enumerate(rows):
            tags = []
            if self._has_status:
                tags.append(row[-1])
                row = (*row[:-1], self.STATUS_LABELS[row[-1]])
            if index % 2:
                tags.append("alternate")
            options = {} if id_column is None else {"iid": str(row[id_column])}
            self.tree.insert("", "end", values=row, tags=tags, **options)
        self.empty_label.configure(text="" if rows else empty_text)
        if rows:
            self.empty_label.place_forget()
        else:
            self.empty_label.place(relx=0.5, rely=0.5, anchor="center")
