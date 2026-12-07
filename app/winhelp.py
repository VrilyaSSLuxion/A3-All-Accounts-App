"""Windows-Hilfen für das rahmenlose Fenster (aus dem ARGOS-Tracker übernommen): Fenster finden, verschieben,
Größe ändern, Arbeitsbereich ermitteln."""
import ctypes
import os
import time
from ctypes import wintypes

user32 = ctypes.windll.user32
user32.SetWindowPos.argtypes = [wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                wintypes.UINT]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
SWP_NOACTIVATE, SWP_NOZORDER = 0x10, 0x04
SPI_GETWORKAREA = 0x30


def set_dpi_aware():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:  # noqa: BLE001
        try:
            user32.SetProcessDPIAware()
        except Exception:  # noqa: BLE001
            pass


def find_window(title):
    """Fenster mit diesem Titel – nur in diesem Programm."""
    pid = os.getpid()
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, _):
        q = wintypes.DWORD()
        user32.GetWindowThreadProcessId(h, ctypes.byref(q))
        if q.value == pid:
            b = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(h, b, 256)
            if b.value == title:
                found.append(h)
                return False
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else None


def _cursor():
    p = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


def native_drag(hwnd, what="move", min_w=900, min_h=600):
    """Solange die linke Maustaste gedrückt ist, folgt das Fenster der Maus (verschieben oder Größe ändern)."""
    r = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    x0, y0 = _cursor()
    L, T, R, B = r.left, r.top, r.right, r.bottom
    while user32.GetAsyncKeyState(0x01) & 0x8000:
        x, y = _cursor()
        dx, dy = x - x0, y - y0
        nl, nt, nr, nb = L, T, R, B
        if what == "move":
            nl, nt, nr, nb = L + dx, T + dy, R + dx, B + dy
        else:
            if "left" in what:
                nl = min(L + dx, R - min_w)
            if "right" in what:
                nr = max(R + dx, L + min_w)
            if "top" in what:
                nt = min(T + dy, B - min_h)
            if "bottom" in what:
                nb = max(B + dy, T + min_h)
        user32.SetWindowPos(hwnd, None, nl, nt, nr - nl, nb - nt, SWP_NOZORDER | SWP_NOACTIVATE)
        time.sleep(0.012)


def work_area():
    wa = wintypes.RECT()
    user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(wa), 0)
    return wa
