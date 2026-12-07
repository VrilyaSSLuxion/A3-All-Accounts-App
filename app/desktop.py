"""A3 als Windows-Programm: eigenes Fenster mit goldener Titelleiste (wie ARGOS / ABEM Vault) und Symbol unten rechts
neben der Uhr.

Start:  A3.exe               -> Fenster öffnet sich
        A3.exe --hintergrund -> nur das Symbol unten rechts (für den Autostart, damit Erinnerungen kommen)
Schließen (X) blendet das Fenster nur aus – Erinnerungen laufen weiter. Ganz beenden: Symbol unten rechts → Beenden.
"""
import os
import sys
import threading
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winhelp  # noqa: E402

winhelp.set_dpi_aware()
import main  # noqa: E402
import notify  # noqa: E402
import webview  # noqa: E402

URL = f"http://{main.HOST}:{main.PORT}/?desktop=1"
TITLE = "A3 · All Accounts"
window = None
tray = None


class Api:
    """Wird aus der Titelleiste (JavaScript) aufgerufen."""

    def __init__(self):
        self._max = False

    def minimize(self):
        window.minimize()

    def toggle_max(self):
        if self._max:
            window.restore()
        else:
            window.maximize()
        self._max = not self._max
        return self._max

    def drag(self, what="move"):
        h = winhelp.find_window(TITLE)
        if not h:
            return
        if self._max:
            if what != "move":
                return
            window.restore()
            self._max = False
            time.sleep(0.15)
        threading.Thread(target=winhelp.native_drag, args=(h, what), daemon=True).start()

    def close(self):
        window.hide()
        try:
            tray.notify("A3 läuft im Hintergrund weiter, damit deine Erinnerungen kommen. Öffnen oder Beenden: "
                        "Symbol hier unten rechts.", "A3 läuft weiter")
        except Exception:  # noqa: BLE001
            pass

    def pick_file(self, label="Datei (*.*)"):
        res = window.create_file_dialog(webview.OPEN_DIALOG, allow_multiple=False, file_types=(label, "Alle Dateien (*.*)"))
        return res[0] if res else ""


def show_window():
    if window:
        window.show()
        window.restore()


def quit_app(*_):
    main.STOP.set()
    try:
        if tray:
            tray.stop()
    except Exception:  # noqa: BLE001
        pass
    os._exit(0)


def lock_now(*_):
    try:
        if main.STATE["vault"]:
            main.STATE["vault"].lock()
            main.STATE["kp"] = None
        if window:
            window.evaluate_js("window.showLock && showLock()")
    except Exception:  # noqa: BLE001
        pass


def icon_image():
    from PIL import Image
    here = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    for p in (os.path.join(here, "a3.ico"), os.path.join(here, "web", "a3.ico"),
              os.path.join(os.path.dirname(here), "installer", "a3.ico")):
        if os.path.exists(p):
            return Image.open(p)
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    from PIL import ImageDraw
    d = ImageDraw.Draw(img)
    d.ellipse((2, 2, 62, 62), fill=(227, 178, 60))
    d.ellipse((8, 8, 56, 56), fill=(22, 16, 30))
    d.text((19, 22), "A3", fill=(245, 207, 106))
    return img


def windows_message(title, text):
    if tray:
        tray.notify(text[:250], title[:60])


def run_tray():
    global tray
    import pystray
    tray = pystray.Icon("A3", icon_image(), "A3 – All Accounts (Erinnerungen aktiv)", menu=pystray.Menu(
        pystray.MenuItem("Öffnen", lambda *_: show_window(), default=True),
        pystray.MenuItem("Sperren", lock_now),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("Beenden", quit_app),
    ))
    tray.run()


def start_size():
    try:
        wa = winhelp.work_area()
        return min(1380, wa.right - wa.left - 80), max(720, min(980, wa.bottom - wa.top - 60))
    except Exception:  # noqa: BLE001
        return 1300, 900


def run():
    global window
    main.SHOW_HOOK = show_window
    notify.WINDOWS_HOOK = windows_message
    if not main.start_backend():
        try:   # A3 läuft schon: dort nur das Fenster zeigen
            urllib.request.urlopen(urllib.request.Request(f"http://{main.HOST}:{main.PORT}/api/show-window",
                                                          data=b"{}", method="POST"), timeout=3)
        except Exception:  # noqa: BLE001
            pass
        os._exit(0)
    threading.Thread(target=run_tray, daemon=True).start()
    w, h = start_size()
    window = webview.create_window(TITLE, URL, js_api=Api(), frameless=True, easy_drag=False, resizable=True,
                                   width=w, height=h, min_size=(900, 600), hidden="--hintergrund" in sys.argv,
                                   background_color="#09090c")
    window.events.closing += lambda: False if window.hide() is None else False
    webview.start(private_mode=False, storage_path=os.path.join(main.DATA_DIR, "fenster"))


if __name__ == "__main__":
    run()
