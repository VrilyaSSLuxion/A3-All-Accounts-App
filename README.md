<p align="center"><img src="app/web/logo.svg" width="150" alt="A3-Logo"></p>

<h1 align="center">A3 – All Accounts App</h1>
<p align="center"><b>Logins · Abos · E-Mails · Serien</b><br>
Alle Accounts, Abos, Verträge, Webseiten und Serien an einem Ort – verschlüsselt, auf dem eigenen PC.</p>

<p align="center">
<a href="https://github.com/VrilyaSSLuxion/A3-All-Accounts-App/releases/latest"><b>⬇ Setup.exe (neueste Version)</b></a> ·
<a href="ANLEITUNG.md">Anleitung</a> ·
<a href="CHAT-ZUSAMMENFASSUNG.md">Wie es gebaut wurde</a> ·
<a href="GEPLANT.md">Geplant</a> ·
<a href="KONZEPT.md">Konzept</a> ·
<a href="#english">English</a>
</p>

<p align="center"><img src="docs/uebersicht.png" width="820" alt="Übersicht"></p>

---

## Was das Programm macht

- **Kategorien als Tabellen:** Social Media, E-Mail, Newsletter, Abos & Verträge, Webseiten, Trading, Anime,
  Kino & Serien, Games, Downloads, Hobby – und eigene Kategorien.
- **Einrichtungs-Assistent** beim ersten Start: Kategorie für Kategorie anklicken, was man hat (Facebook, X, Netflix …)
  oder frei eintragen.
- **Pro Eintrag:** Webseite (per Klick öffnen), Login, E-Mail, Passwort, angemeldet seit, kostenpflichtig ja/nein,
  Betrag, Abbuchungstag, Laufzeit-Ende, Kündigungsfrist, Notizen, Rechnungen als Anhang (PDF/Bild).
- **Passwörter verschlüsselt** (Master-Passwort, scrypt + AES-256-GCM) – oder direkt aus **KeePass** (.kdbx) lesen bzw. übernehmen.
- **Erinnerungen frei einstellbar**, z. B. TradingView: ab 4 Wochen vor Ablauf jede Woche (4 – 3 – 2 – 1).
  Meldung über **Windows**, **Telegram** aufs Handy oder **E-Mail**.
- **Serien & Folgen:** nächste Folge automatisch (TVmaze für TV-Serien, AniList für Anime mit japanischem Termin),
  „warte auf deutsche Synchro“, Meldung am Erscheinungstag.
- **Suche & Filter**, **Kostenübersicht** (pro Monat / Jahr), **Excel-Export/-Import**.
- **Backup als eine Datei** (.a3, verschlüsselt) und **Gast-Profil**: ein Freund bringt seine Save-Datei mit.
- 4 Farbwelten (Gold/Violett, Fear & Greed, Gold/Grau, Klassisch hell), eigenes Fenster, Symbol neben der Uhr, Autostart.

| | |
|---|---|
| <img src="docs/abos.png" alt="Abos & Verträge"> | <img src="docs/serien.png" alt="Serien & Folgen"> |
| <img src="docs/kosten.png" alt="Kostenübersicht"> | <img src="docs/eintrag.png" alt="Eintrag bearbeiten"> |

<sub>Alle Bilder zeigen erfundene Beispieldaten.</sub>

## Installieren

1. Unter [Releases](https://github.com/VrilyaSSLuxion/A3-All-Accounts-App/releases/latest) die Datei **`A3_v2_Setup.exe`** herunterladen.
2. Starten. Windows zeigt evtl. „Der Computer wurde durch Windows geschützt“ (das Programm ist nicht signiert):
   **Weitere Informationen → Trotzdem ausführen**.
3. Der Installer legt den Ordner **`C:\A3`** an (änderbar), dazu Desktop-/Startmenü-Verknüpfung und auf Wunsch Autostart.
4. Beim ersten Start ein **Master-Passwort** festlegen – es wird nirgends gespeichert und lässt sich nicht wiederherstellen.

Bedienung im Detail: [ANLEITUNG.md](ANLEITUNG.md)

## Versionen

| Version | Datum | Was ist neu | Download |
|---|---|---|---|
| **v2** | 07.12.2026 | Logo wie ABEM Vault / ARGOS-Tracker („ALL ACCOUNTS APP“), deutlichere Rahmen, Goldrahmen ums Fenster | [A3_v2_Setup.exe](https://github.com/VrilyaSSLuxion/A3-All-Accounts-App/releases/tag/v2) |
| v1 | 03.12.2026 | Erste Version mit allen Funktionen | [A3_v1_Setup.exe](https://github.com/VrilyaSSLuxion/A3-All-Accounts-App/releases/tag/v1) |

Wie das Programm entstanden ist, welche Probleme es gab und wie es weitergeht:
[CHAT-ZUSAMMENFASSUNG.md](CHAT-ZUSAMMENFASSUNG.md) · [GEPLANT.md](GEPLANT.md)

## Daten & Sicherheit

- Alles bleibt **lokal** im Ordner `daten\` neben dem Programm (SQLite). Es gibt keinen Server und kein Konto.
- Das Programm hört nur auf `127.0.0.1` und prüft bei jeder Anfrage einen zufälligen Schlüssel.
- Ins Internet geht A3 nur für: Serien-Termine (TVmaze, AniList), Telegram/E-Mail-Meldungen (wenn eingerichtet).
- Excel-Export enthält **keine** Passwörter.

## Selbst bauen

Voraussetzung: Windows, Python 3.12 oder neuer.

```powershell
pip install pywebview pystray pillow pyinstaller cryptography pykeepass openpyxl
```

- Starten ohne Installation: `Start.bat`
- Installer bauen: `python installer\build.py` → `Versionen\vN\A3_vN_Setup.exe`
- Logo neu erzeugen: `python app\web\make_logo.py`

## Aufbau

| Datei | Aufgabe |
|---|---|
| `app/main.py` | lokaler Server, API, Erinnerungen, Serien-Abfrage |
| `app/vault.py` | Verschlüsselung (scrypt + AES-GCM) |
| `app/store.py` | Datenbank (SQLite) |
| `app/feeds.py` | TVmaze / AniList |
| `app/notify.py` | Windows, Telegram, E-Mail |
| `app/transfer.py` | Backup, Gast-Profil, Excel, KeePass |
| `app/desktop.py` | Fenster (pywebview) und Symbol neben der Uhr |
| `app/web/index.html` | gesamte Oberfläche |
| `installer/` | PyInstaller-Build und Setup-Assistent |

Geplant: Mac und Linux, danach Android/iPhone – Einzelheiten in [GEPLANT.md](GEPLANT.md).

---

## English

**A3 – All Accounts App** keeps all your accounts, subscriptions, contracts, websites and TV/anime series in one place
on your own Windows PC. Passwords are encrypted with a master password (scrypt + AES-256-GCM) or read from KeePass.
Configurable reminders (Windows, Telegram, e-mail) for renewals and cancellation deadlines, automatic next-episode
dates (TVmaze, AniList), cost overview, Excel export/import, encrypted one-file backup and guest profiles.
The interface is German.

Download: **[latest release](https://github.com/VrilyaSSLuxion/A3-All-Accounts-App/releases/latest)** →
`A3_v2_Setup.exe` (unsigned – SmartScreen: *More info → Run anyway*).
