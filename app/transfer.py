"""Sicherung (.a3-Datei), Excel-Export/-Import und KeePass-Anbindung."""
import base64
import datetime as dt
import io
import os

import vault as V

APP_FORMAT = 1
XLSX_COLS = [("name", "Name"), ("url", "Webseite"), ("login", "Benutzername"), ("email", "E-Mail"),
             ("account", "Account (ja/nein)"), ("favorite", "Oft besucht (ja/nein)"),
             ("paid", "Kostenpflichtig (ja/nein)"), ("amount", "Betrag €"), ("interval", "Intervall"),
             ("billing_day", "Abbuchungstag"), ("start_date", "Angemeldet seit"), ("end_date", "Läuft bis"),
             ("cancel_by", "Kündigen bis"), ("notes", "Notizen")]


# ------------------------------------------------------------------ Sicherung / Gast-Datei

def export_bundle(store, vault, with_settings=True):
    entries = store.q("SELECT * FROM entries")
    for e in entries:
        e["password"] = vault.dec(e["password"]) if e.get("password") else ""
        e["attachments"] = []
        for a in store.q("SELECT * FROM attachments WHERE entry_id=?", (e["id"],)):
            try:
                with open(os.path.join(store.files, a["file"]), "rb") as f:
                    e["attachments"].append({"name": a["name"], "data": base64.b64encode(f.read()).decode()})
            except OSError:
                pass
    settings = store.settings() if with_settings else {}
    settings.pop("setup_done", None)
    return {"app": "A3", "format": APP_FORMAT, "created": dt.datetime.now().isoformat(timespec="seconds"),
            "categories": store.q("SELECT * FROM categories"), "entries": entries,
            "series": store.q("SELECT * FROM series"), "settings": settings}


def bundle_summary(b):
    return {"created": b.get("created", ""), "categories": len(b.get("categories", [])),
            "entries": len(b.get("entries", [])), "series": len(b.get("series", [])),
            "passwords": sum(1 for e in b.get("entries", []) if e.get("password")),
            "attachments": sum(len(e.get("attachments") or []) for e in b.get("entries", []))}


def import_bundle(store, vault, b, mode="merge", with_settings=False):
    """mode: merge = ergänzen/aktualisieren, replace = vorher alles in diesem Profil löschen."""
    if b.get("app") != "A3":
        raise ValueError("Die Datei enthält keine A3-Daten.")
    if mode == "replace":
        for e in store.q("SELECT id FROM entries"):
            store.delete_entry(e["id"])
        store.x("DELETE FROM series")
        store.x("DELETE FROM categories")
    cat_map = {}
    for c in b.get("categories", []):
        existing = store.q("SELECT id FROM categories WHERE id=? OR LOWER(name)=LOWER(?)", (c["id"], c["name"]))
        if existing:
            cat_map[c["id"]] = existing[0]["id"]
        else:
            store.x("INSERT INTO categories VALUES(?,?,?,?)", (c["id"], c["name"], c.get("icon", ""), c.get("sort", 99)))
            cat_map[c["id"]] = c["id"]
    added = updated = 0
    for e in b.get("entries", []):
        cat = cat_map.get(e.get("category"), e.get("category"))
        d = {k: v for k, v in e.items() if k not in ("id", "password", "attachments", "created", "updated",
                                                       "visits", "last_opened")}
        d["category"] = cat
        old = store.find_entry(e.get("name", ""), e.get("url", ""), cat)
        if old:
            d["id"] = old
            updated += 1
        else:
            added += 1
        pw = vault.enc(e["password"]) if e.get("password") else (None if old else "")
        eid = store.save_entry(d, pw)
        have = {a["name"] for a in store.q("SELECT name FROM attachments WHERE entry_id=?", (eid,))}
        for a in e.get("attachments") or []:
            if a.get("name") in have:      # beim Zusammenführen keine doppelten Rechnungen
                continue
            try:
                store.add_attachment(eid, a["name"], base64.b64decode(a["data"]))
            except (ValueError, KeyError):
                pass
    series = 0
    for s in b.get("series", []):
        if store.q("SELECT 1 FROM series WHERE LOWER(title)=LOWER(?)", (s.get("title", ""),)):
            continue
        store.save_series({k: v for k, v in s.items() if k not in ("id", "created", "updated")})
        series += 1
    if with_settings and b.get("settings"):
        store.set_settings(b["settings"])
    return {"added": added, "updated": updated, "series": series}


# ------------------------------------------------------------------ Excel

def _yn(v):
    return "ja" if v else "nein"


def export_xlsx(store, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    wb.remove(wb.active)
    head_fill, head_font = PatternFill("solid", fgColor="14141A"), Font(bold=True, color="E3B23C")
    entries = store.q("SELECT * FROM entries ORDER BY LOWER(name)")
    used = set()
    for c in store.q("SELECT * FROM categories ORDER BY sort, name"):
        title = "".join(ch for ch in c["name"] if ch not in "[]:*?/\\")[:31] or c["id"]
        while title in used:
            title = title[:28] + "_" + str(len(used))
        used.add(title)
        ws = wb.create_sheet(title)
        ws.append([h for _, h in XLSX_COLS])
        for cell in ws[1]:
            cell.fill, cell.font = head_fill, head_font
        for e in entries:
            if e["category"] != c["id"]:
                continue
            ws.append([_yn(e[k]) if k in ("account", "favorite", "paid") else (e[k] if e[k] not in (None, 0) or k == "amount" else "")
                       for k, _ in XLSX_COLS])
        for col, (k, _) in zip(ws.columns, XLSX_COLS):
            ws.column_dimensions[col[0].column_letter].width = 34 if k in ("url", "notes") else 18
        ws.freeze_panes = "A2"
    ws = wb.create_sheet("Serien")
    ws.append(["Titel", "Art", "Staffel", "Folge (gesehen)", "Status", "Nächste Folge", "Termin", "Notiz"])
    for cell in ws[1]:
        cell.fill, cell.font = head_fill, head_font
    for s in store.q("SELECT * FROM series ORDER BY LOWER(title)"):
        ws.append([s["title"], s["kind"], s["season"], s["episode"], s["status"], s["next_label"], s["next_air"][:16],
                   s["note"]])
    for row in wb.worksheets:
        for r in row.iter_rows(min_row=2):
            for cell in r:
                cell.alignment = Alignment(vertical="top")
    wb.save(path)


def import_xlsx(store, data):
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    by_head = {h.lower(): k for k, h in XLSX_COLS}
    by_head.update({"webseite / url": "url", "url": "url", "benutzer": "login", "login": "login", "betrag": "amount",
                    "kosten": "amount", "titel": "name"})
    added = updated = 0
    for ws in wb.worksheets:
        if ws.title.lower() == "serien":
            continue
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        keys = [by_head.get(str(h or "").strip().lower()) for h in rows[0]]
        if "name" not in keys:
            continue
        cat = store.ensure_category(ws.title)
        for r in rows[1:]:
            d = {k: v for k, v in zip(keys, r) if k}
            if not d.get("name"):
                continue
            for k in ("account", "favorite", "paid"):
                if k in d:
                    d[k] = str(d[k] or "").strip().lower() in ("ja", "x", "1", "true", "yes")
            for k in ("start_date", "end_date", "cancel_by"):
                if isinstance(d.get(k), (dt.date, dt.datetime)):
                    d[k] = d[k].strftime("%Y-%m-%d")
            d["category"] = cat
            old = store.find_entry(str(d["name"]), str(d.get("url") or ""), cat)
            if old:
                d["id"] = old
                updated += 1
            else:
                added += 1
            store.save_entry(d, None if old else "")
    return {"added": added, "updated": updated}


# ------------------------------------------------------------------ KeePass

def _kp_open(path, password, keyfile=""):
    from pykeepass import PyKeePass
    from pykeepass.exceptions import CredentialsError
    if not path or not os.path.exists(path):
        raise ValueError("KeePass-Datei nicht gefunden. Bitte den Pfad prüfen.")
    try:
        return PyKeePass(path, password=password or None, keyfile=keyfile or None)
    except CredentialsError:
        raise ValueError("Falsches KeePass-Master-Passwort (oder falsche Schlüsseldatei).")


def keepass_list(path, password, keyfile=""):
    kp = _kp_open(path, password, keyfile)
    out = []
    for e in kp.entries:
        grp = e.group.name if e.group else ""
        if grp and grp.lower() in ("recycle bin", "papierkorb"):
            continue
        out.append({"uuid": str(e.uuid), "title": e.title or "", "username": e.username or "", "url": e.url or "",
                    "group": grp, "has_password": bool(e.password), "notes": (e.notes or "")[:500]})
    out.sort(key=lambda x: (x["group"].lower(), x["title"].lower()))
    return out


def keepass_passwords(path, password, keyfile=""):
    kp = _kp_open(path, password, keyfile)
    return {str(e.uuid): (e.password or "") for e in kp.entries}
