# A3 – All Accounts App · Konzept (bestätigt am 02.12.2026)

## Ziel
Windows-Programm, in dem alle Accounts, E-Mails, Newsletter, Abos, Verträge, Webseiten, Social Media usw. an einem Ort stehen.
Später: Mac/Linux, danach Android/iPhone.

## Aussehen
Wie ARGOS-Tracker / ABEM Vault: schwarz, violett, gold. Seitenleiste links mit Reitern, Karten mit Goldrand.
Farbwelten umschaltbar (Gold/Violett, Gold/Grau, Klassisch hell).
Vorlage: ARGOS Tracker (CSS-Variablen oben im <style>).

## Funktionen
- Installer legt Ordner **A3** an (Standard `C:\A3`), Desktop-/Startmenü-Verknüpfung, Autostart.
- Einrichtungs-Assistent beim ersten Start: Kategorie für Kategorie abfragen (später ergänzbar).
- Kategorien als Reiter mit Tabelle: Social Media, E-Mail, Newsletter, Abos & Verträge, Webseiten, Trading, Anime, Kino, Games, Downloads/Warez, Hobby + eigene.
- Auswahlliste beim Hinzufügen (Facebook, X, Instagram …) oder frei eintragen.
- Pro Eintrag: Name, URL (per Klick öffnen), Login/E-Mail, Passwort, angemeldet seit, kostenpflichtig ja/nein, Betrag, Abbuchungstag, Ablaufdatum, Kündigungsfrist, Notizen, Rechnungen anhängen (PDF/Bild).
- Eine Seite kann „oft besucht“ UND „Account“ sein (z. B. aniworld.to).
- Erinnerungen frei einstellbar (z. B. TradingView: ab 4 Wochen vor Ablauf wöchentlich). Kanäle: Windows-Meldung, E-Mail, Handy-Push.
- Serien-Bereich: Serie, Staffel/Folge, „warte auf deutsche Synchro“. Nächste Folge automatisch: TVmaze (TV-Serien), AniList (Anime, japan. Termin). Deutsche Synchro manuell. Morgens Meldung „heute neue Folge“.
- Suche, Filter, Kostenübersicht (Monat/Jahr), Export/Import (Excel), Backup als eine Datei.
- Gast-Profil: Freund bringt verschlüsselte Save-Datei mit, lädt sie in eigenes Profil.

## Entscheidungen (Empfehlungen übernommen, Nutzer: „Ja, passt so“)
- Passwörter: **beides** – verschlüsselt in A3 (Master-Passwort) UND aus KeePass (.kdbx) lesen.
- Handy-Push: **Telegram** (wie ARGOS, Code in `ARGOS app\alerts.py` wiederverwendbar), ntfy optional.
- „Excel“: Tabellen in der App + Export/Import als Excel. Keine Passwörter in Excel.

## Technik (wie ARGOS)
- Python 3.12, lokaler Server 127.0.0.1 (eigener Port, z. B. 8790), Oberfläche `app/web/index.html`.
- Fenster: pywebview (frameless, eigene Titelleiste), Symbol neben der Uhr: pystray.
- Daten: SQLite in `daten/`, Passwörter mit `cryptography` (AES-GCM, Schlüssel aus Master-Passwort per scrypt).
- KeePass: `pykeepass` (noch **nicht installiert** → `pip install pykeepass`).
- Installer: wie ARGOS `installer\build.py` + `setup.py` (PyInstaller, tkinter-Assistent). Vorhanden: pywebview, cryptography, PyInstaller.

## Stand / Nächste Schritte
- [x] Anforderungen geklärt, Stil analysiert
- [x] Backend (DB, Verschlüsselung, API)
- [x] Oberfläche im ARGOS-Stil (4 Farbwelten inkl. „Fear & Greed“)
- [x] Erinnerungen, Serien, Telegram, Backup/Gast-Profil, Excel, KeePass
- [x] Fenster, Start.bat, Installer → `Versionen\v1\A3_v1_Setup.exe` (03.12.2026)
- [x] Getestet: 38 automatische Tests + Oberfläche im Browser + gepackte A3.exe startet
- [x] Nutzer testet Version 1 (installiert unter C:\A3)
- [x] Version 2 (07.12.2026): Logo wie ARGOS/ABEM (Symbol der Vault, Ringschrift „ALL ACCOUNTS“ / „APP“, innen
      „A3 · LOGINS · ABOS · E-MAILS · SERIEN“; erzeugt mit `app/web/make_logo.py`), deutlichere Rahmen (1,5 px,
      Goldrahmen ums Fenster wie ABEM Vault) → `Versionen\v2\A3_v2_Setup.exe`
- [ ] Später: Mac/Linux, dann Android/iPhone

