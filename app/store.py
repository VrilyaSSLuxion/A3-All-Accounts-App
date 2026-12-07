"""Datenbank eines Profils (SQLite). Passwörter stehen nur verschlüsselt drin (siehe vault.py)."""
import datetime as dt
import json
import os
import sqlite3
import threading

DEFAULT_CATEGORIES = [
    ("social", "Social Media", "💬"),
    ("email", "E-Mail", "✉️"),
    ("newsletter", "Newsletter", "📰"),
    ("abos", "Abos & Verträge", "💳"),
    ("web", "Webseiten", "🌐"),
    ("trading", "Trading", "📈"),
    ("anime", "Anime", "🎌"),
    ("kino", "Kino & Serien", "🎬"),
    ("games", "Games", "🎮"),
    ("downloads", "Downloads / Warez", "💾"),
    ("hobby", "Hobby", "⭐"),
]

ENTRY_FIELDS = ["category", "name", "url", "login", "email", "keepass_uuid", "account", "favorite", "paid", "amount",
                "interval", "billing_day", "start_date", "end_date", "cancel_by", "remind", "remind_days",
                "remind_every", "notes", "tags"]
SERIES_FIELDS = ["title", "kind", "ext_id", "url", "watch_url", "season", "episode", "status", "note", "wait_dub",
                 "remind", "image", "next_air", "next_label", "latest_label", "latest_air", "show_status",
                 "last_check"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories(id TEXT PRIMARY KEY, name TEXT NOT NULL, icon TEXT DEFAULT '', sort INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS entries(
  id INTEGER PRIMARY KEY AUTOINCREMENT, category TEXT, name TEXT NOT NULL, url TEXT DEFAULT '', login TEXT DEFAULT '',
  email TEXT DEFAULT '', password TEXT DEFAULT '', keepass_uuid TEXT DEFAULT '', account INTEGER DEFAULT 1,
  favorite INTEGER DEFAULT 0, paid INTEGER DEFAULT 0, amount REAL DEFAULT 0, interval TEXT DEFAULT 'monatlich',
  billing_day INTEGER DEFAULT 0, start_date TEXT DEFAULT '', end_date TEXT DEFAULT '', cancel_by TEXT DEFAULT '',
  remind INTEGER DEFAULT 0, remind_days INTEGER DEFAULT 28, remind_every INTEGER DEFAULT 7, notes TEXT DEFAULT '',
  tags TEXT DEFAULT '', visits INTEGER DEFAULT 0, last_opened TEXT DEFAULT '', created TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS attachments(id INTEGER PRIMARY KEY AUTOINCREMENT, entry_id INTEGER, name TEXT, file TEXT,
  size INTEGER, added TEXT);
CREATE TABLE IF NOT EXISTS series(
  id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, kind TEXT DEFAULT 'tv', ext_id TEXT DEFAULT '',
  url TEXT DEFAULT '', watch_url TEXT DEFAULT '', season INTEGER DEFAULT 1, episode INTEGER DEFAULT 0,
  status TEXT DEFAULT 'schaue', note TEXT DEFAULT '', wait_dub INTEGER DEFAULT 0, remind INTEGER DEFAULT 1,
  image TEXT DEFAULT '', next_air TEXT DEFAULT '', next_label TEXT DEFAULT '', latest_label TEXT DEFAULT '',
  latest_air TEXT DEFAULT '', show_status TEXT DEFAULT '', last_check TEXT DEFAULT '', created TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS notified(key TEXT PRIMARY KEY, at TEXT);
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT, at TEXT, title TEXT, text TEXT,
  kind TEXT DEFAULT '', read INTEGER DEFAULT 0);
"""

DEFAULT_SETTINGS = {
    "theme": "gold_violett",
    "notify_time": "10:00",
    "notify_windows": True,
    "notify_telegram": False,
    "notify_email": False,
    "telegram_token": "",
    "telegram_chat_id": "",
    "smtp_host": "", "smtp_port": 587, "smtp_user": "", "smtp_password": "", "email_to": "",
    "billing_notice": False,
    "series_morning": True,
    "series_release": True,
    "autolock_minutes": 15,
    "keepass_path": "",
    "setup_done": False,
}


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


class Store:
    def __init__(self, folder):
        self.folder = folder
        self.files = os.path.join(folder, "anhaenge")
        os.makedirs(self.files, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(os.path.join(folder, "a3.db"), check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        if not self.db.execute("SELECT 1 FROM categories LIMIT 1").fetchone():
            for i, (cid, name, icon) in enumerate(DEFAULT_CATEGORIES):
                self.db.execute("INSERT INTO categories VALUES(?,?,?,?)", (cid, name, icon, i))
        self.db.commit()

    def q(self, sql, args=()):
        with self.lock:
            return [dict(r) for r in self.db.execute(sql, args).fetchall()]

    def x(self, sql, args=()):
        with self.lock:
            cur = self.db.execute(sql, args)
            self.db.commit()
            return cur.lastrowid

    def close(self):
        with self.lock:
            self.db.close()

    # ---------------------------------------------------------- Einstellungen
    def settings(self):
        s = dict(DEFAULT_SETTINGS)
        for r in self.q("SELECT key, value FROM settings"):
            try:
                s[r["key"]] = json.loads(r["value"])
            except ValueError:
                pass
        return s

    def set_settings(self, values):
        for k, v in values.items():
            if k in DEFAULT_SETTINGS:
                self.x("INSERT OR REPLACE INTO settings VALUES(?,?)", (k, json.dumps(v)))

    # ---------------------------------------------------------- Kategorien
    def categories(self):
        cats = self.q("SELECT * FROM categories ORDER BY sort, name")
        counts = {r["category"]: r["n"] for r in self.q("SELECT category, COUNT(*) n FROM entries GROUP BY category")}
        for c in cats:
            c["count"] = counts.get(c["id"], 0)
        return cats

    def save_category(self, d):
        name = (d.get("name") or "").strip()
        if not name:
            raise ValueError("Bitte einen Namen für die Kategorie eingeben.")
        icon = (d.get("icon") or "📁").strip()[:4]
        if d.get("id"):
            self.x("UPDATE categories SET name=?, icon=? WHERE id=?", (name, icon, d["id"]))
            return d["id"]
        cid = "k" + dt.datetime.now().strftime("%y%m%d%H%M%S%f")
        sort = (self.q("SELECT MAX(sort) m FROM categories")[0]["m"] or 0) + 1
        self.x("INSERT INTO categories VALUES(?,?,?,?)", (cid, name, icon, sort))
        return cid

    def ensure_category(self, name, icon="📁"):
        """Kategorie zu einem Namen finden (Excel-Blattnamen dürfen kein „/“ enthalten – deshalb nur Buchstaben/Ziffern
        vergleichen) oder neu anlegen."""
        norm = lambda s: "".join(ch for ch in s.lower() if ch.isalnum())  # noqa: E731
        for c in self.q("SELECT id, name FROM categories"):
            if norm(c["name"]) == norm(name) or c["id"] == name:
                return c["id"]
        return self.save_category({"name": name, "icon": icon})

    def delete_category(self, cid, move_to=""):
        if move_to:
            self.x("UPDATE entries SET category=? WHERE category=?", (move_to, cid))
        else:
            for e in self.q("SELECT id FROM entries WHERE category=?", (cid,)):
                self.delete_entry(e["id"])
        self.x("DELETE FROM categories WHERE id=?", (cid,))

    def move_category(self, cid, direction):
        cats = [c["id"] for c in self.q("SELECT id FROM categories ORDER BY sort, name")]
        i = cats.index(cid)
        j = i + (1 if direction > 0 else -1)
        if 0 <= j < len(cats):
            cats[i], cats[j] = cats[j], cats[i]
        for n, c in enumerate(cats):
            self.x("UPDATE categories SET sort=? WHERE id=?", (n, c))

    # ---------------------------------------------------------- Einträge
    def entries(self):
        rows = self.q("SELECT * FROM entries ORDER BY favorite DESC, LOWER(name)")
        att = {}
        for a in self.q("SELECT id, entry_id, name, size, added FROM attachments ORDER BY id"):
            att.setdefault(a["entry_id"], []).append(a)
        for r in rows:
            r["has_password"] = bool(r.pop("password"))
            r["attachments"] = att.get(r["id"], [])
        return rows

    def entry(self, eid):
        r = self.q("SELECT * FROM entries WHERE id=?", (eid,))
        return r[0] if r else None

    def save_entry(self, d, enc_password=None):
        """d: Felder aus der Oberfläche. enc_password: schon verschlüsselt (None = unverändert lassen)."""
        if not (d.get("name") or "").strip():
            raise ValueError("Bitte einen Namen eingeben.")
        vals = {}
        for f in ENTRY_FIELDS:
            if f in d:
                v = d[f]
                if f in ("account", "favorite", "paid", "remind"):
                    v = 1 if v in (True, 1, "1", "true", "ja") else 0
                elif f in ("billing_day", "remind_days", "remind_every"):
                    try:
                        v = int(v or 0)
                    except (TypeError, ValueError):
                        v = 0
                elif f == "amount":
                    try:
                        v = float(str(v or 0).replace(",", "."))
                    except ValueError:
                        v = 0.0
                else:
                    v = (str(v) if v is not None else "").strip()
                vals[f] = v
        if vals.get("url") and "://" not in vals["url"]:
            vals["url"] = "https://" + vals["url"]
        if enc_password is not None:
            vals["password"] = enc_password
        vals["updated"] = now()
        if d.get("id"):
            sets = ", ".join(f"{k}=?" for k in vals)
            self.x(f"UPDATE entries SET {sets} WHERE id=?", (*vals.values(), int(d["id"])))
            return int(d["id"])
        vals["created"] = vals["updated"]
        cols = ", ".join(vals)
        return self.x(f"INSERT INTO entries({cols}) VALUES({', '.join('?' * len(vals))})", tuple(vals.values()))

    def delete_entry(self, eid):
        for a in self.q("SELECT id FROM attachments WHERE entry_id=?", (eid,)):
            self.delete_attachment(a["id"])
        self.x("DELETE FROM entries WHERE id=?", (eid,))

    def touch_entry(self, eid):
        self.x("UPDATE entries SET visits=visits+1, last_opened=? WHERE id=?", (now(), eid))

    def find_entry(self, name, url, category):
        r = self.q("SELECT id FROM entries WHERE LOWER(name)=LOWER(?) AND category=? AND (url=? OR ?='' OR url='')",
                   (name, category, url or "", url or ""))
        return r[0]["id"] if r else None

    # ---------------------------------------------------------- Anhänge (Rechnungen)
    def add_attachment(self, eid, name, data):
        safe = "".join(ch for ch in name if ch.isalnum() or ch in "._- ()").strip() or "datei"
        fname = dt.datetime.now().strftime("%Y%m%d%H%M%S%f") + "_" + safe
        with open(os.path.join(self.files, fname), "wb") as f:
            f.write(data)
        return self.x("INSERT INTO attachments(entry_id, name, file, size, added) VALUES(?,?,?,?,?)",
                      (eid, name, fname, len(data), now()))

    def attachment(self, aid):
        r = self.q("SELECT * FROM attachments WHERE id=?", (aid,))
        if not r:
            return None
        r[0]["path"] = os.path.join(self.files, r[0]["file"])
        return r[0]

    def delete_attachment(self, aid):
        a = self.attachment(aid)
        if a:
            try:
                os.remove(a["path"])
            except OSError:
                pass
            self.x("DELETE FROM attachments WHERE id=?", (aid,))

    # ---------------------------------------------------------- Serien
    def series(self):
        return self.q("SELECT * FROM series ORDER BY CASE status WHEN 'fertig' THEN 1 ELSE 0 END, "
                      "CASE WHEN next_air='' THEN 1 ELSE 0 END, next_air, LOWER(title)")

    def save_series(self, d):
        if not (d.get("title") or "").strip():
            raise ValueError("Bitte einen Titel eingeben.")
        vals = {}
        for f in SERIES_FIELDS:
            if f in d:
                v = d[f]
                if f in ("season", "episode"):
                    try:
                        v = max(0, int(v or 0))
                    except (TypeError, ValueError):
                        v = 0
                elif f in ("wait_dub", "remind"):
                    v = 1 if v in (True, 1, "1", "true") else 0
                else:
                    v = (str(v) if v is not None else "").strip()
                vals[f] = v
        vals["updated"] = now()
        if d.get("id"):
            sets = ", ".join(f"{k}=?" for k in vals)
            self.x(f"UPDATE series SET {sets} WHERE id=?", (*vals.values(), int(d["id"])))
            return int(d["id"])
        vals["created"] = vals["updated"]
        cols = ", ".join(vals)
        return self.x(f"INSERT INTO series({cols}) VALUES({', '.join('?' * len(vals))})", tuple(vals.values()))

    def delete_series(self, sid):
        self.x("DELETE FROM series WHERE id=?", (sid,))

    # ---------------------------------------------------------- Mitteilungen
    def was_notified(self, key):
        return bool(self.q("SELECT 1 FROM notified WHERE key=?", (key,)))

    def mark_notified(self, key):
        self.x("INSERT OR IGNORE INTO notified VALUES(?,?)", (key, now()))

    def add_notification(self, title, text, kind=""):
        self.x("INSERT INTO notifications(at, title, text, kind) VALUES(?,?,?,?)", (now(), title, text, kind))
        self.x("DELETE FROM notifications WHERE id NOT IN (SELECT id FROM notifications ORDER BY id DESC LIMIT 300)")

    def notifications(self):
        return self.q("SELECT * FROM notifications ORDER BY id DESC LIMIT 200")

    def mark_read(self):
        self.x("UPDATE notifications SET read=1")

    def clear_notifications(self):
        self.x("DELETE FROM notifications")
