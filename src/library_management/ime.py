"""Windows input method (IME) settings for text fields.

Tk places the unfinished word of a Vietnamese keyboard but never sets its font,
so Windows draws it in a small system font. Tk also leaves the input method on
in password fields. Both are corrected when a field receives focus.
"""

import sys
import tkinter as tk
from tkinter import font as tkfont

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    _IACE_DEFAULT = 0x0010

    class _LogFont(ctypes.Structure):
        _fields_ = [
            *((name, wintypes.LONG)
              for name in ("height", "width", "escapement", "orientation", "weight")),
            *((name, wintypes.BYTE)
              for name in ("italic", "underline", "strike_out", "char_set", "out_precision",
                           "clip_precision", "quality", "pitch_and_family")),
            ("face_name", wintypes.WCHAR * 32),
        ]

    _user32 = ctypes.WinDLL("user32")
    _user32.GetFocus.restype = wintypes.HWND
    _imm32 = ctypes.WinDLL("imm32")
    _imm32.ImmGetContext.argtypes = [wintypes.HWND]
    _imm32.ImmGetContext.restype = wintypes.HANDLE
    _imm32.ImmReleaseContext.argtypes = [wintypes.HWND, wintypes.HANDLE]
    _imm32.ImmAssociateContext.argtypes = [wintypes.HWND, wintypes.HANDLE]
    _imm32.ImmAssociateContext.restype = wintypes.HANDLE
    _imm32.ImmAssociateContextEx.argtypes = [wintypes.HWND, wintypes.HANDLE, wintypes.DWORD]
    _imm32.ImmSetCompositionFontW.argtypes = [wintypes.HANDLE, ctypes.POINTER(_LogFont)]

    def configure_input(entry: tk.Entry, *, exact_keys: bool) -> None:
        """Set up typing for the focused entry. exact_keys turns the input method off."""
        # The input method belongs to the native window that receives keys, which all
        # entries in a Tk window share. That is the toplevel or its frame.
        toplevel = entry.winfo_toplevel()
        windows = {toplevel.winfo_id(), int(toplevel.wm_frame(), 16), _user32.GetFocus()}
        for window in windows - {0, None}:
            if exact_keys:
                _imm32.ImmAssociateContext(window, None)
                continue
            _imm32.ImmAssociateContextEx(window, None, _IACE_DEFAULT)
            context = _imm32.ImmGetContext(window)
            if context:
                font = tkfont.Font(font=entry.cget("font")).actual()
                height = round(entry.winfo_fpixels(f"{abs(font['size'])}p"))
                log_font = _LogFont(height=-height, char_set=1, face_name=font["family"][:31])
                _imm32.ImmSetCompositionFontW(context, ctypes.byref(log_font))
                _imm32.ImmReleaseContext(window, context)
else:
    def configure_input(entry: tk.Entry, *, exact_keys: bool) -> None:
        """Other systems draw unfinished words themselves."""
