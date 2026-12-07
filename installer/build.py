"""Baut den Installer:  python installer\\build.py
Ergebnis: Versionen\\v<VERSION>\\A3_v<VERSION>_Setup.exe

Ablauf: Logo -> Icon, Programm mit PyInstaller packen (A3.exe), als payload.zip in den Installations-Assistenten
(setup.py) einbetten. Braucht: Python, PyInstaller, pywebview, pystray, Pillow, cryptography, pykeepass, openpyxl.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APP_DIR = os.path.join(ROOT, "app")
INST = os.path.join(ROOT, "installer")
VERSION = re.search(r'VERSION = "(\d+)"', open(os.path.join(APP_DIR, "main.py"), encoding="utf-8").read()).group(1)
WORK = os.path.join(tempfile.gettempdir(), f"a3_build_{os.getpid()}")
OUT = os.path.join(ROOT, "Versionen", f"v{VERSION}")
SEP = ";"
EDGE = next((p for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                         r"C:\Program Files\Microsoft\Edge\Application\msedge.exe") if os.path.exists(p)), None)


def step(t):
    print(f"\n=== {t} ===", flush=True)


def run(cmd, **kw):
    print(" ".join(cmd[:4]), "…", flush=True)
    subprocess.run(cmd, check=True, **kw)


def draw_icon():
    """Rückfall ohne Edge: Icon direkt zeichnen (Goldring, dunkle Mitte, A3)."""
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((4, 4, 508, 508), fill=(227, 178, 60))
    d.ellipse((46, 46, 466, 466), fill=(24, 16, 34))
    d.ellipse((84, 84, 428, 428), outline=(155, 77, 255), width=8)
    try:
        f = ImageFont.truetype("segoeuib.ttf", 170)
    except OSError:
        f = ImageFont.load_default()
    d.text((256, 262), "A3", font=f, fill=(245, 207, 106), anchor="mm")
    return im


def make_icons():
    step("Icon aus dem Logo")
    from PIL import Image
    png = os.path.join(WORK, "logo.png")
    im = None
    if EDGE:
        svg = os.path.join(APP_DIR, "web", "logo.svg")
        url = "file:///" + svg.replace("\\", "/").replace(" ", "%20")
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--window-size=512,512",
                        "--default-background-color=00000000", f"--user-data-dir={os.path.join(WORK, 'edge')}",
                        f"--screenshot={png}", url], capture_output=True, timeout=120)
        if os.path.exists(png):
            im = Image.open(png).convert("RGBA")
    if im is None:
        print("Edge nicht verfügbar – zeichne das Icon selbst.")
        im = draw_icon()
    im.save(os.path.join(WORK, "a3.ico"), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    im.resize((128, 128), Image.LANCZOS).save(os.path.join(WORK, "a3_128.png"))
    shutil.copy2(os.path.join(WORK, "a3.ico"), os.path.join(INST, "a3.ico"))


def build_app():
    step(f"Programm packen (A3 v{VERSION})")
    data = [(os.path.join(APP_DIR, "web"), "web"), (os.path.join(WORK, "a3.ico"), ".")]
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed", "--name", "A3",
           "--icon", os.path.join(WORK, "a3.ico"), "--distpath", os.path.join(WORK, "dist"),
           "--workpath", os.path.join(WORK, "build"), "--specpath", WORK, "--paths", APP_DIR,
           "--collect-all", "webview", "--collect-all", "pykeepass", "--hidden-import", "pystray._win32",
           "--exclude-module", "numpy", "--exclude-module", "pandas", "--exclude-module", "matplotlib"]
    for src, dst in data:
        cmd += ["--add-data", f"{src}{SEP}{dst}"]
    run(cmd + [os.path.join(APP_DIR, "desktop.py")])
    # Die EXE soll A3.exe heißen (PyInstaller benennt nach --name)


def make_payload():
    step("Programmdateien zusammenpacken")
    src = os.path.join(WORK, "dist", "A3")
    payload = os.path.join(WORK, "payload.zip")
    with zipfile.ZipFile(payload, "w", zipfile.ZIP_DEFLATED) as z:
        for folder, _, files in os.walk(src):
            for f in files:
                full = os.path.join(folder, f)
                z.write(full, os.path.relpath(full, src))
    print(f"payload.zip: {os.path.getsize(payload) / 1e6:.1f} MB")


def build_setup():
    step("Installations-Assistent bauen")
    setup_src = os.path.join(WORK, "setup.py")
    s = open(os.path.join(INST, "setup.py"), encoding="utf-8").read()
    s = re.sub(r'VERSION = "\d+"', f'VERSION = "{VERSION}"', s)
    open(setup_src, "w", encoding="utf-8").write(s)
    name = f"A3_v{VERSION}_Setup"
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile", "--windowed", "--name", name,
           "--icon", os.path.join(WORK, "a3.ico"), "--distpath", OUT,
           "--workpath", os.path.join(WORK, "build_setup"), "--specpath", WORK]
    for f in ("payload.zip", "a3.ico", "a3_128.png"):
        cmd += ["--add-data", f"{os.path.join(WORK, f)}{SEP}."]
    run(cmd + [setup_src])
    print("\nFERTIG:", os.path.join(OUT, name + ".exe"))


if __name__ == "__main__":
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    make_icons()
    build_app()
    make_payload()
    build_setup()
    shutil.rmtree(WORK, ignore_errors=True)
