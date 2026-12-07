# Wie A3 entstanden ist – Zusammenfassung des Chats mit Claude

A3 – All Accounts App wurde vom **30.11. bis 07.12.2026** im Chat mit **Claude Code** (Desktop-App, Windows) gebaut –
von der Idee bis zur Version 2. Diese Datei fasst den ganzen Weg zusammen, damit man jederzeit (auch mit einer anderen KI
oder auf einem anderen PC) **genau dort weiterarbeiten** kann, wo aufgehört wurde.

Der vollständige Chat-Verlauf wird bewusst **nicht** veröffentlicht: Er enthält persönliche Pfade, PC-Namen und
Kontodaten. Alles Inhaltliche steht hier, in [GEPLANT.md](GEPLANT.md), [KONZEPT.md](KONZEPT.md),
[ANLEITUNG.md](ANLEITUNG.md), bei den [Releases](https://github.com/VrilyaSSLuxion/A3-All-Accounts-App/releases)
und im Programm selbst.

## 1. Die Idee

Der Nutzer hat das Programm per **Spracheingabe** ausführlich beschrieben. Wichtigste Wünsche:

- **Ein Ort für alle Konten:** Webseiten mit Account, E-Mail-Adressen, Newsletter, Abos und Verträge, oft besuchte
  Webseiten, Social Media, Trading, Anime, Kino, Games, Downloads/Warez, Hobby – und eigene Kategorien.
- **Wie eine Excel-Tabelle**, pro Kategorie ein Reiter. Beim Hinzufügen eine Auswahlliste (Facebook, X, Instagram …)
  oder frei eintragen.
- **Pro Eintrag:** Login, E-Mail, Passwort, seit wann angemeldet, kostenpflichtig ja/nein, Betrag, wie oft, Abbuchungstag,
  Laufzeit-Ende, Kündigungsfrist, Notizen und Rechnungen als Anhang (Beispiel: iCloud-Abo vom iPhone).
- Eine Seite kann **„oft besucht“ und „Account“ zugleich** sein.
- **Passwörter** sicher in A3 **und** aus **KeePass** lesbar.
- **Erinnerungen frei einstellbar** – Beispiel TradingView: ab 4 Wochen vor Ablauf jede Woche erinnern (4 – 3 – 2 – 1).
  Per Windows-Meldung, Push aufs Handy und E-Mail.
- **Serien verfolgen** mit automatischem Termin der nächsten Folge (Beispiele: *The Curse of Oak Island*, *One Piece*),
  Alarm am Erscheinungstag, „warte auf deutsche Synchro“.
- Suche, Filter, Kostenübersicht, Export/Import, **Backup als eine Datei**.
- **Gast-Konto:** Ein Freund bringt seine Save-Datei mit und lädt sie bei sich als eigenes Profil.
- **Installer**, der einen Ordner **A3** anlegt, und ein **Einrichtungs-Assistent**, der Kategorie für Kategorie fragt.
- **Aussehen** wie die anderen Programme des Nutzers (ABEM Vault, ARGOS-Tracker, Fear & Greed): Schwarz · Violett · Gold.
  Später änderbar.
- Zuerst **Windows**, dann Mac/Linux, danach Android/iPhone.

## 2. Feste Arbeitsregeln im Chat

- Erst das **Konzept** zusammenfassen und bestätigen lassen, dann bauen („Ja, passt so“ am 02.12.2026).
- **Keine Fehler:** jede Funktion wird automatisch getestet, die Oberfläche im Browser angesehen und die fertige
  `A3.exe` gestartet.
- **Tests nie mit echten Daten:** eigener Testordner und eigener Port über `A3_DATA` und `A3_PORT`. Die installierte
  A3 des Nutzers (Port 8790) wird nie beendet.
- Jeder Wunsch wird eine **neue Version** (`VERSION` in `app/main.py` erhöhen, `python installer\build.py`).
  **Alte Versionen werden nie gelöscht** – alle liegen als Release auf GitHub.
- **Keine privaten Daten** auf GitHub, in Bildern oder in der Setup.exe. README-Bilder nur mit erfundenen Beispieldaten.
- Vor dem Hochladen eine **Vorschau** zeigen; hochgeladen wird erst nach „Ja“.

## 3. Der Weg durch die Versionen

| Datum | Version | Was passierte |
|---|---|---|
| 30.11. – 02.12. | Konzept | Wünsche per Sprache aufgenommen, Stil der ARGOS-/ABEM-Programme übernommen, Konzept bestätigt ([KONZEPT.md](KONZEPT.md)). |
| 02.12. – 03.12. | **v1** | Ganzes Programm gebaut: lokaler Dienst mit Datenbank, Verschlüsselung, Oberfläche mit 4 Farbwelten, Einrichtungs-Assistent, Kategorien-Tabellen, Eintrags-Fenster, Erinnerungen, Serien (TVmaze/AniList), Telegram/E-Mail/Windows-Meldungen, Kostenübersicht, Excel, KeePass, Backup und Gast-Profil, eigenes Fenster mit Symbol neben der Uhr, Installer. 38 automatische Tests bestanden. |
| 06.12. | – | Umzug auf einen neuen PC: Übergabe-Notiz geschrieben, Projekt dort weitergeführt, Build auf dem neuen PC geprüft (Python 3.14). |
| 07.12. | **v2** | Wünsche nach dem Test: **Rahmen deutlicher** (1,5 px, Goldrahmen ums ganze Fenster wie in der ABEM Vault) und **Logo wie ABEM/ARGOS** mit Ringschrift „ALL ACCOUNTS“ / „APP“. Danach Veröffentlichung auf GitHub mit Releases v1 und v2. |

### Was sich zwischen den Versionen geändert hat

**v1 (03.12.2026)** – erste Version mit allen Funktionen aus dem Konzept.

**v2 (07.12.2026)**
- Neues Logo: Symbol der ABEM Vault, außen die Ringschrift **„ALL ACCOUNTS“** (oben) und **„APP“** (unten), innen
  „A3 · LOGINS · ABOS · E-MAILS · SERIEN“. Erzeugt mit `app/web/make_logo.py` aus `app/web/vault_logo_vorlage.svg`,
  daraus auch das Programm-Symbol `installer/a3.ico`.
- Deutlichere Rahmen um Karten, Tabellen, Knöpfe und Eingabefelder (1,5 px), Goldrahmen um das ganze Fenster.
- Größeres Logo in Seitenleiste, Titelleiste und auf dem Sperr-Bildschirm.

## 4. Probleme und wie sie gelöst wurden

| Problem | Lösung |
|---|---|
| Schlüssel aus dem Master-Passwort ließ sich nicht berechnen („Not enough memory“), weil der Arbeitsspeicher des alten PCs fast voll war. | scrypt mit festem Speicher-Limit (256 MB) und zweitem Versuch über eine andere Bibliothek. |
| Excel erlaubt kein „/“ in Blattnamen – beim Import entstand „Downloads / Warez“ doppelt. | Kategorien werden beim Import über einen vereinfachten Namen (nur Buchstaben und Ziffern) erkannt. |
| Beim Zusammenführen eines Backups wurden Rechnungs-Anhänge doppelt angelegt. | Anhänge mit gleichem Namen werden übersprungen. |
| Im Einrichtungs-Assistenten blieb der Zähler „0 ausgewählt“ stehen; schon vorhandene Einträge konnten doppelt gewählt werden. | Zähler zählt mit; vorhandene Einträge erscheinen als ausgegraute ✓-Knöpfe. |
| Automatische Tests öffneten Explorer-Fenster. | Im Testbetrieb (`A3_DATA` gesetzt) wird kein Ordner geöffnet. |
| Testport war schon von einem anderen Programm belegt. | Anderen Port für Tests verwenden. |
| Ausgaben eines Testskripts gingen verloren. | Python mit `-u` (ungepuffert) starten. |
| Die ersten Bildschirmfotos für die README zeigten versehentlich auch andere, private Fenster. | Sofort gelöscht (nie hochgeladen). Neue Bilder fotografieren nur noch das A3-Fenster selbst (Windows-Funktion `PrintWindow`) mit erfundenen Daten. |
| Zwei A3-Fenster gleichzeitig offen. | Das zweite war die installierte A3 des Nutzers – sie blieb unangetastet, nur die Testinstanz wurde beendet. |
| Logo sah zuerst nicht wie ABEM/ARGOS aus. | Logo-Generator nach dem Vorbild des ARGOS-Trackers aus derselben Vorlage gebaut und mit beiden Logos verglichen. |

## 5. Wichtige Entscheidungen

- **Technik:** Python, lokaler Dienst nur auf `127.0.0.1:8790` mit zufälligem Schlüssel je Start, Oberfläche
  `app/web/index.html` im eigenen Fenster (pywebview), Symbol neben der Uhr (pystray), Daten in SQLite je Profil.
  Installer: PyInstaller-Ordner als `payload.zip` in einem eigenen tkinter-Setup (wie ARGOS), Standardordner `C:\A3`,
  ohne Administratorrechte.
- **Passwörter:** **beides** – verschlüsselt in A3 (Master-Passwort → scrypt → AES-256-GCM) **und** aus KeePass (.kdbx).
  Beim KeePass-Import entscheidet man, ob Passwörter kopiert werden oder in KeePass bleiben.
- **Handy-Push:** über **Telegram** (Code-Idee aus dem ARGOS-Tracker), dazu E-Mail und Windows-Meldung.
- **„Excel“:** Tabellen in der App, dazu Export/Import als Excel-Datei – **ohne Passwörter**.
- **Serien-Termine:** TVmaze für TV-Serien, AniList für Anime (japanischer Sendetermin). Für deutsche Synchro gibt es keinen
  freien Dienst → von Hand („warte auf deutsche Synchro“, Notiz).
- **Daten bleiben lokal** im Unterordner `daten` der Installation. Telegram-/E-Mail-Zugangsdaten liegen dort
  unverschlüsselt, damit Erinnerungen auch bei gesperrter A3 verschickt werden können → Ordner nie weitergeben.
- **GitHub:** öffentlich wie die anderen Projekte; jede Version als Release mit Setup.exe.

## 6. Offen und geplant (Stand 07.12.2026)

Vollständige Liste: [GEPLANT.md](GEPLANT.md). Wichtigste Punkte:
1. Weitere Wünsche des Nutzers nach dem Test von v2 (→ v3).
2. Mac- und Linux-Version.
3. Android- und iPhone-App.

## 7. So arbeitest du weiter

1. Repository herunterladen (grüner Knopf **Code → Download ZIP**) oder
   `git clone https://github.com/VrilyaSSLuxion/A3-All-Accounts-App`.
2. Pakete installieren: `pip install pywebview pystray pillow pyinstaller cryptography pykeepass openpyxl`.
3. Ordner mit Claude Code (oder einer anderen KI) öffnen und sagen: *„Lies README.md, CHAT-ZUSAMMENFASSUNG.md und
   GEPLANT.md. Wir machen mit Version 3 weiter: …“*
4. Die Arbeitsregeln aus Abschnitt 2 gelten weiter. Neue Version: `VERSION`/`VERSION_DATE` in `app/main.py` erhöhen,
   `python installer\build.py`, Änderungen hier in Abschnitt 3 und in README.md (Tabelle „Versionen“) eintragen,
   committen, dann die Setup.exe als neues Release hochladen:
   `gh release create v3 Versionen\v3\A3_v3_Setup.exe --title "A3 v3" --latest`.

**Wichtig:** Die installierte A3 (`C:\A3`) mit dem Ordner `daten` ist **nicht** auf GitHub und darf nicht gelöscht
werden – dort liegen die echten Einträge. Zum Umziehen in A3 ein Backup (.a3-Datei) erstellen.
