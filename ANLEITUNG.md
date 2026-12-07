# A3 – All Accounts App · Anleitung (Version 1)

## Installieren
1. `Versionen\v1\A3_v1_Setup.exe` doppelklicken.
2. Ordner bestätigen (Standard **C:\A3**) → Bestandteile (Desktop, Startmenü, Autostart) → Installieren.
3. Beim ersten Start: Namen und **Master-Passwort** festlegen (mind. 8 Zeichen).
   ⚠️ Das Master-Passwort kann niemand wiederherstellen – aufschreiben oder in KeePass speichern.
4. Der Einrichtungs-Assistent fragt Kategorie für Kategorie, wo du angemeldet bist (Social Media, E-Mail …).

Ohne Installation testen: `Start.bat` doppelklicken (braucht Python).

## Bedienung
| Bereich | Was du dort machst |
|---|---|
| **Übersicht** | Zahlen, anstehende Termine, nächste Folgen, Schnellstart (★ oft besucht) |
| **Kategorien** (links) | Tabelle je Kategorie: Öffnen ↗, Passwort anzeigen 👁 / kopieren 📋, bearbeiten ✎. Eigene Kategorien mit „＋ Kategorie“ |
| **Eintrag bearbeiten** | Login, E-Mail, Passwort (🎲 erzeugt ein sicheres), Kosten, Abbuchungstag, „Läuft bis“, „Kündigen bis“, Erinnerung, Notizen, Rechnungen (PDF/Bild) |
| **Serien & Folgen** | Serie suchen (TV-Serie oder Anime) → A3 holt die nächsten Termine automatisch. Gesehene Folge mit − / ＋ |
| **Kosten** | Summe pro Monat/Jahr, nach Kategorie, nächste Abbuchungen |
| **Mitteilungen** | Alle verschickten Erinnerungen |
| **Einstellungen** | Farben, Benachrichtigungen (Windows, Telegram, E-Mail), KeePass, Sicherung, Excel, Profile, Sperren |

### Erinnerungen (Beispiel TradingView)
Eintrag öffnen → „Läuft bis“ eintragen → Haken „An Ablauf erinnern“ → „4 Wochen vorher, wöchentlich“.
Dann kommt die Meldung nach 4, 3, 2 und 1 Woche, am Vortag und am Tag selbst – zur eingestellten Uhrzeit (Standard 10:00).
Erinnerungen kommen nur, wenn A3 läuft. Darum startet A3 mit Windows unsichtbar (Symbol unten rechts neben der Uhr).
Das ✕ am Fenster blendet A3 nur aus. Ganz beenden geht über das Symbol unten rechts → „Beenden“.

### Handy-Push über Telegram
Einstellungen → Telegram: Bot bei @BotFather anlegen → Token eintragen → dem Bot „Hallo“ schreiben → „Chat-ID finden“ → „Test“.

### KeePass
Einstellungen → KeePass → „Auf dem PC suchen“ oder Pfad eintragen → KeePass-Passwort eingeben → „Einträge lesen“.
Danach auswählen, Kategorie prüfen und „Ausgewählte übernehmen“.
- Haken „Passwörter übernehmen“ gesetzt: Die Passwörter werden verschlüsselt in A3 gespeichert.
- Haken nicht gesetzt: Die Passwörter bleiben in KeePass, und A3 fragt beim Anzeigen nach dem KeePass-Passwort.

### Sicherung & Gast-Profil
- **Sicherung erstellen:** Speichert alles in **einer** verschlüsselten `.a3`-Datei im Ordner `Export`, mit eigenem Passwort.
- **Gast-Datei:** Dasselbe, aber ohne deine Einstellungen. Dein Kumpel erstellt sie bei sich in A3. Bei dir lädt er sie über „Sicherung laden“ → „Als eigenes Gast-Profil“. Seine Daten bleiben getrennt, und er hat sein eigenes Master-Passwort.
- **Excel:** Exportiert eine Tabelle pro Kategorie (ohne Passwörter). Beim Import wird jedes Tabellenblatt zu einer Kategorie.

## Wichtig zu wissen
- Alle Daten liegen in `C:\A3\daten`. Passwörter sind mit AES-256 verschlüsselt, der Schlüssel kommt aus deinem Master-Passwort.
- Die Zugangsdaten für Telegram und E-Mail liegen unverschlüsselt in `daten`, damit Erinnerungen auch im gesperrten Zustand rausgehen (wie beim ARGOS-Tracker).
- Bei Anime ist der Termin die **japanische** Ausstrahlung. Den Termin der deutschen Synchro liefert kein Dienst, deshalb gibt es „warte auf Synchro“ und die Notiz.
- A3 sperrt sich nach 15 Minuten ohne Benutzung (einstellbar).

## Für Weiterentwicklung
| Datei | Inhalt |
|---|---|
| `app/main.py` | Hintergrund-Dienst, Schnittstelle, Erinnerungen (Port 8790) |
| `app/store.py` | Datenbank (SQLite) |
| `app/vault.py` | Verschlüsselung (scrypt + AES-GCM) |
| `app/transfer.py` | Sicherung, Excel, KeePass |
| `app/feeds.py` | Serien-Termine (TVmaze, AniList) |
| `app/notify.py` | Telegram, E-Mail, Windows-Meldung |
| `app/desktop.py`, `app/winhelp.py` | Programmfenster und Symbol unten rechts |
| `app/web/index.html` | Komplette Oberfläche |
| `installer/` | `python installer\build.py` baut `Versionen\vN\A3_vN_Setup.exe` |
