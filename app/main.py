"""A3 – All Accounts App: Hintergrund-Dienst und lokale Oberfläche.

Start zum Testen: Doppelklick auf Start.bat (oder: python app\\main.py). Die Oberfläche läuft nur auf diesem PC
unter http://127.0.0.1:8790 . Alle Daten bleiben im Ordner „daten“. Passwörter sind mit dem Master-Passwort
verschlüsselt.
"""
import base64
import calendar
import datetime as dt
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
import urllib.parse
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feeds  # noqa: E402
import notify  # noqa: E402
import transfer  # noqa: E402
import vault as V  # noqa: E402
from store import Store  # noqa: E402

VERSION = "2"
VERSION_DATE = "07.12.2026"
HOST, PORT = "127.0.0.1", 8790

if getattr(sys, "frozen", False):
    BASE = os.path.dirname(sys.executable)
    WEB = os.path.join(getattr(sys, "_MEIPASS", BASE), "web")
else:
    BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
DATA_DIR = os.environ.get("A3_DATA") or os.path.join(BASE, "daten")   # A3_DATA/A3_PORT nur zum Testen
PORT = int(os.environ.get("A3_PORT") or PORT)
PROFILE_DIR = os.path.join(DATA_DIR, "profile")
EXPORT_DIR = os.path.join(os.path.dirname(DATA_DIR), "Export") if os.environ.get("A3_DATA") else os.path.join(BASE, "Export")
APP_JSON = os.path.join(DATA_DIR, "app.json")
LOG = os.path.join(DATA_DIR, "protokoll.txt")

TOKEN = secrets.token_urlsafe(24)   # schützt die Schnittstelle vor fremden Webseiten
SHOW_HOOK = None                     # Programmfenster: Fenster nach vorne holen
STOP = threading.Event()

STATE = {"pid": None, "store": None, "vault": None, "last_activity": time.time(), "kp": None}
STORES = {}
LOCK = threading.RLock()


def log(msg):
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M:%S}  {msg}\n")
        if os.path.getsize(LOG) > 500_000:
            with open(LOG, encoding="utf-8") as f:
                tail = f.readlines()[-2000:]
            with open(LOG, "w", encoding="utf-8") as f:
                f.writelines(tail)
    except OSError:
        pass


# ------------------------------------------------------------------ Profile

def load_app():
    try:
        with open(APP_JSON, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"active": None, "profiles": []}


def save_app(a):
    os.makedirs(DATA_DIR, exist_ok=True)
    tmp = APP_JSON + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(a, f, ensure_ascii=False, indent=1)
    os.replace(tmp, APP_JSON)


def profile_info(pid):
    return next((p for p in load_app()["profiles"] if p["id"] == pid), None)


def get_store(pid):
    with LOCK:
        if pid not in STORES:
            STORES[pid] = Store(os.path.join(PROFILE_DIR, pid))
        return STORES[pid]


def activate(pid):
    with LOCK:
        if STATE["vault"]:
            STATE["vault"].lock()
        STATE.update(pid=pid, store=get_store(pid) if pid else None,
                     vault=V.Vault(os.path.join(PROFILE_DIR, pid, "vault.json")) if pid else None, kp=None)
        a = load_app()
        a["active"] = pid
        save_app(a)


def create_profile(name, password, guest=False):
    a = load_app()
    pid = "p" + dt.datetime.now().strftime("%Y%m%d%H%M%S") + secrets.token_hex(2)
    os.makedirs(os.path.join(PROFILE_DIR, pid), exist_ok=True)
    a["profiles"].append({"id": pid, "name": name.strip() or "Profil", "guest": bool(guest)})
    save_app(a)
    activate(pid)
    STATE["vault"].create(password)
    STATE["last_activity"] = time.time()
    return pid


def delete_profile(pid):
    with LOCK:
        st = STORES.pop(pid, None)
        if st:
            st.close()
        a = load_app()
        a["profiles"] = [p for p in a["profiles"] if p["id"] != pid]
        if STATE["pid"] == pid:
            STATE.update(pid=None, store=None, vault=None, kp=None)
            a["active"] = a["profiles"][0]["id"] if a["profiles"] else None
        save_app(a)
        shutil.rmtree(os.path.join(PROFILE_DIR, pid), ignore_errors=True)
        if a["active"] and STATE["pid"] is None:
            activate(a["active"])


def init_profiles():
    a = load_app()
    pid = a.get("active") or (a["profiles"][0]["id"] if a["profiles"] else None)
    if pid and profile_info(pid):
        activate(pid)


# ------------------------------------------------------------------ Termine berechnen

def parse_date(s):
    try:
        return dt.date.fromisoformat((s or "")[:10])
    except ValueError:
        return None


def _add_months(d, months, day):
    y, m = divmod(d.month - 1 + months, 12)
    y, m = d.year + y, m + 1
    return dt.date(y, m, min(day, calendar.monthrange(y, m)[1]))


def next_billing(e, today=None):
    """Nächster Abbuchungstag eines Bezahl-Eintrags (oder None)."""
    if not e.get("paid"):
        return None
    today = today or dt.date.today()
    start = parse_date(e.get("start_date"))
    end = parse_date(e.get("end_date"))
    step = {"monatlich": 1, "vierteljährlich": 3, "halbjährlich": 6, "jährlich": 12}.get(e.get("interval"))
    day = int(e.get("billing_day") or 0) or (start.day if start else 0)
    if not step or not day:
        return None
    anchor = start or dt.date(today.year, today.month, 1)
    d = _add_months(anchor, 0, day)
    if d < anchor:
        d = _add_months(anchor, step, day)
    guard = 0
    while d < today and guard < 1000:
        guard += 1
        d = _add_months(d, step, day)
    if end and d > end:
        return None
    return d


def monthly_cost(e):
    if not e.get("paid"):
        return 0.0
    a = float(e.get("amount") or 0)
    return {"monatlich": a, "vierteljährlich": a / 3, "halbjährlich": a / 6, "jährlich": a / 12,
            "wöchentlich": a * 52 / 12}.get(e.get("interval"), 0.0)


def human_days(n):
    if n == 0:
        return "heute"
    if n == 1:
        return "morgen"
    if n % 7 == 0:
        w = n // 7
        return f"in {w} Woche" + ("n" if w > 1 else "")
    return f"in {n} Tagen"


def de_date(d):
    return d.strftime("%d.%m.%Y")


def upcoming(store, days=60):
    """Alle Termine der nächsten Tage für die Übersicht."""
    today = dt.date.today()
    out = []
    for e in store.q("SELECT * FROM entries"):
        for field, label in (("cancel_by", "Kündigen bis"), ("end_date", "Läuft ab")):
            d = parse_date(e.get(field))
            if d and 0 <= (d - today).days <= days:
                out.append({"date": d.isoformat(), "days": (d - today).days, "kind": field, "label": label,
                            "title": e["name"], "entry_id": e["id"], "remind": bool(e["remind"])})
        nb = next_billing(e, today)
        if nb and (nb - today).days <= min(days, 31):
            out.append({"date": nb.isoformat(), "days": (nb - today).days, "kind": "billing", "label": "Abbuchung",
                        "title": e["name"], "entry_id": e["id"], "amount": e["amount"]})
    for s in store.q("SELECT * FROM series WHERE next_air!='' AND status!='fertig'"):
        try:
            air = dt.datetime.fromisoformat(s["next_air"].replace("Z", "+00:00")).astimezone()
        except ValueError:
            continue
        dd = (air.date() - today).days
        if 0 <= dd <= days:
            out.append({"date": air.date().isoformat(), "time": air.strftime("%H:%M"), "days": dd, "kind": "series",
                        "label": s["next_label"] or "Neue Folge", "title": s["title"], "series_id": s["id"]})
    out.sort(key=lambda x: (x["date"], x.get("time", "")))
    return out


# ------------------------------------------------------------------ Erinnerungen (läuft im Hintergrund)

def send(store, title, text, kind=""):
    store.add_notification(title, text, kind)
    errs = notify.dispatch(store.settings(), title, text)
    for e in errs:
        log(f"Benachrichtigung fehlgeschlagen: {e}")
    log(f"Erinnerung: {title} – {text}")


def notify_time_reached(s, now):
    try:
        h, m = (int(x) for x in str(s.get("notify_time") or "10:00").split(":")[:2])
    except ValueError:
        h, m = 10, 0
    return (now.hour, now.minute) >= (h, m)


def check_entries(store, s, now):
    today = now.date()
    morning = notify_time_reached(s, now)
    for e in store.q("SELECT * FROM entries"):
        if morning and e["remind"]:
            for field, label in (("cancel_by", "Kündigungsfrist endet"), ("end_date", "läuft ab")):
                d = parse_date(e[field])
                if not d:
                    continue
                left = (d - today).days
                R = max(0, int(e["remind_days"] or 28))
                E = max(1, int(e["remind_every"] or 7))
                if left < 0 or left > R:
                    continue
                steps = {R - k * E for k in range(R // E + 1) if R - k * E > 0} | {1, 0}
                due = min(st for st in steps if st >= left)
                key = f"e{e['id']}:{field}:{d}:{due}"
                if store.was_notified(key):
                    continue
                store.mark_notified(key)
                extra = ""
                if e["paid"] and e["amount"]:
                    extra = f"\nKosten: {float(e['amount']):.2f} € ({e['interval']})".replace(".", ",")
                send(store, f"Achtung: {e['name']}",
                     f"{e['name']} – {label} {human_days(left)} (am {de_date(d)}).{extra}", "erinnerung")
        if morning and s.get("billing_notice"):
            nb = next_billing(e, today)
            if nb and (nb - today).days == 1:
                key = f"b{e['id']}:{nb}"
                if not store.was_notified(key):
                    store.mark_notified(key)
                    betrag = f"{float(e['amount'] or 0):.2f}".replace(".", ",")
                    send(store, f"Abbuchung morgen: {e['name']}",
                         f"Morgen ({de_date(nb)}) werden {betrag} € abgebucht: {e['name']}.", "abbuchung")


def check_series(store, s, now):
    morning = notify_time_reached(s, now)
    for x in store.q("SELECT * FROM series WHERE remind=1 AND next_air!='' AND status!='fertig'"):
        try:
            air = dt.datetime.fromisoformat(x["next_air"].replace("Z", "+00:00")).astimezone()
        except ValueError:
            continue
        local_now = now.astimezone()
        dub = "\nHinweis: Das ist der japanische Termin – die deutsche Synchro kommt meist später." \
            if x["kind"] == "anime" and x["wait_dub"] else ""
        if s.get("series_morning") and morning and air.date() == local_now.date() and local_now < air:
            key = f"s{x['id']}:{x['next_air']}:m"
            if not store.was_notified(key):
                store.mark_notified(key)
                send(store, f"Heute neue Folge: {x['title']}",
                     f"{x['title']} – {x['next_label'] or 'neue Folge'} kommt heute um {air:%H:%M} Uhr.{dub}", "serie")
        if s.get("series_release") and air <= local_now < air + dt.timedelta(hours=12):
            key = f"s{x['id']}:{x['next_air']}:r"
            if not store.was_notified(key):
                store.mark_notified(key)
                send(store, f"Jetzt erschienen: {x['title']}",
                     f"{x['title']} – {x['next_label'] or 'neue Folge'} ist seit {air:%H:%M} Uhr draußen.{dub}", "serie")


def refresh_series(store, sid=None, force=False):
    rows = store.q("SELECT * FROM series WHERE id=?", (sid,)) if sid else store.q(
        "SELECT * FROM series WHERE ext_id!='' AND kind IN ('tv','anime') AND status!='fertig'")
    now = dt.datetime.now(dt.timezone.utc)
    errors = []
    for x in rows:
        if not x["ext_id"] or x["kind"] not in ("tv", "anime"):
            continue
        last = None
        try:
            last = dt.datetime.fromisoformat(x["last_check"]) if x["last_check"] else None
        except ValueError:
            pass
        passed = False
        if x["next_air"]:
            try:
                passed = dt.datetime.fromisoformat(x["next_air"].replace("Z", "+00:00")) < now
            except ValueError:
                passed = True
        if not force and last and now - last < dt.timedelta(hours=6) and not (
                passed and now - last > dt.timedelta(minutes=30)):
            continue
        try:
            info = feeds.refresh(x["kind"], x["ext_id"])
            info["last_check"] = now.isoformat(timespec="seconds")
            sets = ", ".join(f"{k}=?" for k in info)
            store.x(f"UPDATE series SET {sets} WHERE id=?", (*info.values(), x["id"]))
        except Exception as e:  # noqa: BLE001
            errors.append(f"{x['title']}: {e}")
            log(f"Serie {x['title']} konnte nicht aktualisiert werden: {e}")
        time.sleep(0.6)
    return errors


def scheduler():
    last_series = 0
    while not STOP.is_set():
        try:
            # automatisch sperren
            v, st = STATE["vault"], STATE["store"]
            if v and v.unlocked and st:
                mins = int(st.settings().get("autolock_minutes") or 0)
                if mins > 0 and time.time() - STATE["last_activity"] > mins * 60:
                    v.lock()
                    STATE["kp"] = None
            now = dt.datetime.now()
            for p in load_app()["profiles"]:
                if p.get("guest"):
                    continue
                store = get_store(p["id"])
                s = store.settings()
                if not s.get("setup_done"):
                    continue
                if time.time() - last_series > 900:
                    refresh_series(store)
                check_entries(store, s, now)
                check_series(store, s, now)
            if time.time() - last_series > 900:
                last_series = time.time()
        except Exception:  # noqa: BLE001
            log("Fehler im Hintergrund:\n" + traceback.format_exc())
        STOP.wait(60)


# ------------------------------------------------------------------ Schnittstelle für die Oberfläche

class ApiError(Exception):
    def __init__(self, msg, status=400, **extra):
        super().__init__(msg)
        self.status, self.extra = status, extra


def need_unlocked():
    v = STATE["vault"]
    if not v or not v.unlocked:
        raise ApiError("Gesperrt", 423, locked=True)
    return STATE["store"], v


def public_settings(s):
    s = dict(s)
    s["smtp_password"] = "••••••••" if s.get("smtp_password") else ""
    return s


def state():
    a = load_app()
    pid = STATE["pid"]
    st = STATE["store"]
    s = st.settings() if st else {}
    return {"version": VERSION, "version_date": VERSION_DATE, "has_profiles": bool(a["profiles"]),
            "profile": profile_info(pid), "profiles": a["profiles"],
            "unlocked": bool(STATE["vault"] and STATE["vault"].unlocked),
            "theme": s.get("theme", "gold_violett"), "setup_done": bool(s.get("setup_done")),
            "unread": len([n for n in st.notifications() if not n["read"]]) if st else 0,
            "base": BASE, "export_dir": EXPORT_DIR}


def all_data():
    st, _ = need_unlocked()
    entries = st.entries()
    today = dt.date.today()
    for e in entries:
        nb = next_billing(e, today)
        e["next_billing"] = nb.isoformat() if nb else ""
        e["monthly"] = round(monthly_cost(e), 2)
    return {"categories": st.categories(), "entries": entries, "series": st.series(),
            "settings": public_settings(st.settings()), "upcoming": upcoming(st),
            "notifications": st.notifications(), "state": state()}


def kp_settings(body):
    st, _ = need_unlocked()
    s = st.settings()
    path = (body.get("path") or s.get("keepass_path") or "").strip().strip('"')
    pw = body.get("password")
    keyfile = (body.get("keyfile") or "").strip().strip('"')
    if pw is None and STATE["kp"] and STATE["kp"]["path"] == path:
        pw, keyfile = STATE["kp"]["password"], STATE["kp"]["keyfile"]
    if pw is None:
        raise ApiError("KeePass-Passwort nötig", 400, need_keepass=True)
    return path, pw, keyfile


def reveal(path):
    if os.environ.get("A3_DATA"):   # Testlauf: keine Explorer-Fenster öffnen
        return
    try:
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
    except OSError:
        pass


def handle(path, body):
    """Gibt (Antwort-Objekt) zurück oder wirft ApiError."""
    st, v = STATE["store"], STATE["vault"]

    # ------------------------------------------------ ohne Entsperren
    if path == "/api/state":
        return state()
    if path == "/api/setup":
        if load_app()["profiles"]:
            raise ApiError("Es gibt schon ein Profil.")
        pw = body.get("password") or ""
        if len(pw) < 8:
            raise ApiError("Das Master-Passwort muss mindestens 8 Zeichen haben.")
        create_profile(body.get("name") or "Mein Profil", pw)
        return state()
    if path == "/api/unlock":
        if not v:
            raise ApiError("Kein Profil vorhanden.")
        if not v.unlock(body.get("password") or ""):
            time.sleep(1.0)
            raise ApiError("Falsches Master-Passwort.")
        STATE["last_activity"] = time.time()
        return state()
    if path == "/api/lock":
        if v:
            v.lock()
        STATE["kp"] = None
        return state()
    if path == "/api/profile/switch":
        if not profile_info(body.get("id")):
            raise ApiError("Profil nicht gefunden.")
        activate(body["id"])
        return state()

    # ------------------------------------------------ ab hier entsperrt
    st, v = need_unlocked()
    if path == "/api/data":
        return all_data()

    # Kategorien
    if path == "/api/category/save":
        return {"id": st.save_category(body)}
    if path == "/api/category/delete":
        st.delete_category(body["id"], body.get("move_to") or "")
        return {"ok": True}
    if path == "/api/category/move":
        st.move_category(body["id"], int(body.get("dir") or 1))
        return {"ok": True}

    # Einträge
    if path == "/api/entry/save":
        pw = None
        if body.get("password_changed"):
            pw = v.enc(body.get("password") or "")
        return {"id": st.save_entry(body, pw)}
    if path == "/api/entry/bulk":
        ids = []
        for d in body.get("entries") or []:
            pw = v.enc(d["password"]) if d.get("password") else ""
            ids.append(st.save_entry(d, pw))
        return {"ids": ids}
    if path == "/api/entry/delete":
        st.delete_entry(int(body["id"]))
        return {"ok": True}
    if path == "/api/entry/password":
        e = st.entry(int(body["id"]))
        if not e:
            raise ApiError("Eintrag nicht gefunden.")
        if e["password"]:
            return {"password": v.dec(e["password"]), "source": "A3"}
        if e["keepass_uuid"]:
            p, pw, kf = kp_settings(body)
            pws = transfer.keepass_passwords(p, pw, kf)
            STATE["kp"] = {"path": p, "password": pw, "keyfile": kf}
            if e["keepass_uuid"] not in pws:
                raise ApiError("Dieser Eintrag wurde in KeePass nicht mehr gefunden.")
            return {"password": pws[e["keepass_uuid"]], "source": "KeePass"}
        return {"password": "", "source": ""}
    if path == "/api/entry/open":
        e = st.entry(int(body["id"]))
        if not e or not e["url"]:
            raise ApiError("Für diesen Eintrag ist keine Webseite eingetragen.")
        open_url(e["url"])
        st.touch_entry(e["id"])
        return {"ok": True}
    if path == "/api/open-url":
        open_url(body.get("url") or "")
        return {"ok": True}

    # Anhänge
    if path == "/api/attachment/add":
        data = base64.b64decode(body["data"])
        if len(data) > 40_000_000:
            raise ApiError("Die Datei ist zu groß (höchstens 40 MB).")
        return {"id": st.add_attachment(int(body["entry_id"]), body.get("name") or "Datei", data)}
    if path == "/api/attachment/open":
        a = st.attachment(int(body["id"]))
        if not a:
            raise ApiError("Anhang nicht gefunden.")
        os.startfile(a["path"])  # noqa: S606 – Datei des Nutzers mit dem Standardprogramm öffnen
        return {"ok": True}
    if path == "/api/attachment/delete":
        st.delete_attachment(int(body["id"]))
        return {"ok": True}

    # Serien
    if path == "/api/series/search":
        try:
            return {"results": feeds.search(body.get("q"), body.get("kind") or "tv")}
        except Exception as e:  # noqa: BLE001
            raise ApiError(f"Suche fehlgeschlagen (Internet?): {e}")
    if path == "/api/series/save":
        sid = st.save_series(body)
        if body.get("ext_id") and not body.get("id"):
            refresh_series(st, sid, force=True)
        return {"id": sid}
    if path == "/api/series/delete":
        st.delete_series(int(body["id"]))
        return {"ok": True}
    if path == "/api/series/step":
        x = st.q("SELECT * FROM series WHERE id=?", (int(body["id"]),))
        if x:
            st.x("UPDATE series SET episode=MAX(0, episode+?) WHERE id=?", (int(body.get("delta") or 1), x[0]["id"]))
        return {"ok": True}
    if path == "/api/series/refresh":
        errs = refresh_series(st, int(body["id"]) if body.get("id") else None, force=True)
        return {"errors": errs}

    # Einstellungen
    if path == "/api/settings":
        vals = dict(body)
        if vals.get("smtp_password") == "••••••••":
            vals.pop("smtp_password")
        st.set_settings(vals)
        return {"settings": public_settings(st.settings())}
    if path == "/api/test-notify":
        s = st.settings()
        ch = body.get("channel")
        title, text = "Test von A3", "Wenn du das liest, funktionieren die Benachrichtigungen. 👍"
        try:
            if ch == "telegram":
                notify.send_telegram(s, title, text)
            elif ch == "email":
                notify.send_email(s, title, text)
            else:
                if not notify.send_windows(title, text):
                    raise RuntimeError("Windows-Meldungen gehen nur im A3-Programmfenster (nicht im Browser).")
        except Exception as e:  # noqa: BLE001
            raise ApiError(str(e))
        return {"ok": True}
    if path == "/api/telegram/chatid":
        try:
            return {"chat_id": notify.telegram_find_chat_id(body.get("token") or "")}
        except Exception as e:  # noqa: BLE001
            raise ApiError(str(e))
    if path == "/api/notifications/read":
        st.mark_read()
        return {"ok": True}
    if path == "/api/notifications/clear":
        st.clear_notifications()
        return {"ok": True}
    if path == "/api/password/change":
        if not v.unlock(body.get("old") or ""):
            raise ApiError("Das bisherige Master-Passwort stimmt nicht.")
        new = body.get("new") or ""
        if len(new) < 8:
            raise ApiError("Das neue Master-Passwort muss mindestens 8 Zeichen haben.")
        rows = st.q("SELECT id, password FROM entries WHERE password!=''")
        plain = {r["id"]: v.dec(r["password"]) for r in rows}
        backup = v.path + ".alt"
        shutil.copy2(v.path, backup)
        v.create(new)
        for eid, p in plain.items():
            st.x("UPDATE entries SET password=? WHERE id=?", (v.enc(p), eid))
        os.remove(backup)
        return {"ok": True}

    # Profile
    if path == "/api/profile/create":
        pw = body.get("password") or ""
        if len(pw) < 8:
            raise ApiError("Das Master-Passwort muss mindestens 8 Zeichen haben.")
        create_profile(body.get("name") or "Profil", pw, body.get("guest"))
        return state()
    if path == "/api/profile/rename":
        a = load_app()
        for p in a["profiles"]:
            if p["id"] == body.get("id"):
                p["name"] = (body.get("name") or p["name"]).strip()
        save_app(a)
        return state()
    if path == "/api/profile/delete":
        pid = body.get("id")
        info = profile_info(pid)
        if not info:
            raise ApiError("Profil nicht gefunden.")
        test = V.Vault(os.path.join(PROFILE_DIR, pid, "vault.json"))
        if not test.unlock(body.get("password") or ""):
            raise ApiError("Falsches Master-Passwort für dieses Profil.")
        delete_profile(pid)
        return state()

    # Sicherung / Gast-Datei
    if path == "/api/backup/create":
        pw = body.get("password") or ""
        if len(pw) < 6:
            raise ApiError("Bitte ein Passwort mit mindestens 6 Zeichen für die Sicherungsdatei wählen.")
        bundle = transfer.export_bundle(st, v, with_settings=not body.get("guest_file"))
        os.makedirs(EXPORT_DIR, exist_ok=True)
        name = (profile_info(STATE["pid"]) or {}).get("name", "A3")
        safe = "".join(ch for ch in name if ch.isalnum() or ch in "-_ ").strip().replace(" ", "_") or "A3"
        fn = os.path.join(EXPORT_DIR, f"A3-Sicherung_{safe}_{dt.datetime.now():%Y-%m-%d_%H-%M}.a3")
        with open(fn, "w", encoding="utf-8") as f:
            f.write(V.seal(bundle, pw))
        reveal(fn)
        return {"file": fn, "summary": transfer.bundle_summary(bundle)}
    if path in ("/api/backup/inspect", "/api/backup/restore", "/api/backup/new-profile"):
        try:
            bundle = V.unseal(body.get("data") or "", body.get("password") or "")
        except ValueError as e:
            raise ApiError(str(e))
        if path == "/api/backup/inspect":
            return {"summary": transfer.bundle_summary(bundle)}
        if path == "/api/backup/restore":
            res = transfer.import_bundle(st, v, bundle, body.get("mode") or "merge",
                                         with_settings=bool(body.get("with_settings")))
            return {"result": res}
        master = body.get("master") or body.get("password") or ""
        if len(master) < 8:
            raise ApiError("Das Master-Passwort für das neue Profil muss mindestens 8 Zeichen haben.")
        create_profile(body.get("name") or "Gast", master, guest=bool(body.get("guest", True)))
        nst, nv = STATE["store"], STATE["vault"]
        res = transfer.import_bundle(nst, nv, bundle, "replace", with_settings=False)
        nst.set_settings({"setup_done": True})
        return {"result": res, "state": state()}

    # Excel
    if path == "/api/xlsx/export":
        os.makedirs(EXPORT_DIR, exist_ok=True)
        fn = os.path.join(EXPORT_DIR, f"A3-Export_{dt.datetime.now():%Y-%m-%d_%H-%M}.xlsx")
        transfer.export_xlsx(st, fn)
        reveal(fn)
        return {"file": fn}
    if path == "/api/xlsx/import":
        try:
            return {"result": transfer.import_xlsx(st, base64.b64decode(body["data"]))}
        except Exception as e:  # noqa: BLE001
            raise ApiError(f"Die Excel-Datei konnte nicht gelesen werden: {e}")
    if path == "/api/open-folder":
        target = {"export": EXPORT_DIR, "daten": DATA_DIR}.get(body.get("which"), EXPORT_DIR)
        os.makedirs(target, exist_ok=True)
        os.startfile(target)  # noqa: S606
        return {"ok": True}

    # KeePass
    if path == "/api/keepass/list":
        p, pw, kf = kp_settings(body)
        try:
            items = transfer.keepass_list(p, pw, kf)
        except ValueError as e:
            raise ApiError(str(e))
        STATE["kp"] = {"path": p, "password": pw, "keyfile": kf}
        st.set_settings({"keepass_path": p})
        linked = {r["keepass_uuid"] for r in st.q("SELECT keepass_uuid FROM entries WHERE keepass_uuid!=''")}
        for it in items:
            it["linked"] = it["uuid"] in linked
        return {"items": items}
    if path == "/api/keepass/import":
        p, pw, kf = kp_settings(body)
        pws = transfer.keepass_passwords(p, pw, kf) if body.get("copy_passwords") else {}
        n = 0
        for it in body.get("items") or []:
            d = {"category": it["category"], "name": it.get("title") or it.get("url") or "Ohne Titel",
                 "url": it.get("url") or "", "login": it.get("username") or "", "account": True,
                 "keepass_uuid": it["uuid"], "notes": it.get("notes") or ""}
            if "@" in d["login"]:
                d["email"] = d["login"]
            old = st.q("SELECT id FROM entries WHERE keepass_uuid=?", (it["uuid"],))
            if old:
                d["id"] = old[0]["id"]
            pw_enc = v.enc(pws[it["uuid"]]) if pws.get(it["uuid"]) else (None if old else "")
            st.save_entry(d, pw_enc)
            n += 1
        return {"count": n}
    if path == "/api/keepass/find":
        found = []
        for root in (os.path.join(os.path.expanduser("~"), d) for d in ("Downloads", "Documents", "Dokumente", "Desktop")):
            for folder, dirs, files in os.walk(root):
                if folder.count(os.sep) - root.count(os.sep) > 2:
                    dirs[:] = []
                    continue
                found += [os.path.join(folder, f) for f in files if f.lower().endswith(".kdbx")]
                if len(found) > 20:
                    break
        return {"files": found[:20]}

    raise ApiError("Unbekannte Anfrage", 404)


def open_url(url):
    url = (url or "").strip()
    if "://" not in url:
        url = "https://" + url
    if urllib.parse.urlparse(url).scheme not in ("http", "https"):
        raise ApiError("Nur Webseiten (http/https) können geöffnet werden.")
    webbrowser.open(url)


class Handler(BaseHTTPRequestHandler):
    server_version = "A3"

    def log_message(self, *a):
        pass

    def _host_ok(self):
        return self.headers.get("Host", "") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}")

    def _send(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, val in (extra or {}).items():
            self.send_header(k, val)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, {"error": "Nicht erlaubt"})
        p = urllib.parse.urlparse(self.path)
        if p.path in ("/", "/index.html"):
            with open(os.path.join(WEB, "index.html"), encoding="utf-8") as f:
                page = f.read().replace("__A3_TOKEN__", TOKEN)
            return self._send(200, page.encode("utf-8"), "text/html; charset=utf-8",
                              {"Content-Security-Policy": "default-src 'self'; img-src 'self' data: https:; "
                                                          "style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; "
                                                          "frame-ancestors 'none'"})
        if p.path == "/logo.svg":
            with open(os.path.join(WEB, "logo.svg"), "rb") as f:
                return self._send(200, f.read(), "image/svg+xml")
        if p.path == "/api/ping":
            return self._send(200, {"app": "A3"})
        return self._send(404, {"error": "Nicht gefunden"})

    def do_POST(self):
        if not self._host_ok():
            return self._send(403, {"error": "Nicht erlaubt"})
        path = urllib.parse.urlparse(self.path).path
        if path == "/api/show-window":
            if SHOW_HOOK:
                SHOW_HOOK()
            return self._send(200, {"ok": True})
        if not secrets.compare_digest(self.headers.get("X-A3-Token", ""), TOKEN):
            return self._send(403, {"error": "Nicht erlaubt"})
        try:
            n = int(self.headers.get("Content-Length") or 0)
            body = json.loads(self.rfile.read(n) or b"{}") if n else {}
        except ValueError:
            return self._send(400, {"error": "Ungültige Anfrage"})
        if not self.headers.get("X-A3-Poll"):
            STATE["last_activity"] = time.time()
        try:
            return self._send(200, handle(path, body))
        except ApiError as e:
            return self._send(e.status, {"error": str(e), **e.extra})
        except Exception as e:  # noqa: BLE001
            log("Fehler bei " + path + ":\n" + traceback.format_exc())
            return self._send(500, {"error": f"Interner Fehler: {e}"})


def port_in_use():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex((HOST, PORT)) == 0


def start_backend():
    """Startet Server + Hintergrund-Prüfung. False, wenn A3 schon läuft."""
    if port_in_use():
        return False
    os.makedirs(PROFILE_DIR, exist_ok=True)
    init_profiles()
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    threading.Thread(target=scheduler, daemon=True).start()
    log(f"A3 v{VERSION} gestartet")
    return True


if __name__ == "__main__":
    if not start_backend():
        try:
            urllib.request.urlopen(urllib.request.Request(f"http://{HOST}:{PORT}/api/show-window", data=b"{}",
                                                          method="POST"), timeout=3)
        except Exception:  # noqa: BLE001
            pass
        webbrowser.open(f"http://{HOST}:{PORT}/")
        sys.exit(0)
    if "--no-browser" not in sys.argv:
        webbrowser.open(f"http://{HOST}:{PORT}/")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        STOP.set()
