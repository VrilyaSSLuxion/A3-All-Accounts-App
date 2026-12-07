"""Benachrichtigungen: Windows-Meldung, Telegram (Handy-Push) und E-Mail. Aufbau wie beim ARGOS-Tracker."""
import json
import smtplib
import ssl
import urllib.parse
import urllib.request
from email.message import EmailMessage

TIMEOUT = 20
WINDOWS_HOOK = None   # wird vom Programmfenster gesetzt: f(title, text)


def _post(url, data):
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=ssl.create_default_context()) as r:
        return r.read()


def send_telegram(s, title, text):
    token, chat = (s.get("telegram_token") or "").strip(), (s.get("telegram_chat_id") or "").strip()
    if not token or not chat:
        raise RuntimeError("Telegram: Bot-Token oder Chat-ID fehlt.")
    params = {"chat_id": chat, "text": f"🔔 {title}\n\n{text}"[:4000], "disable_web_page_preview": "true"}
    _post(f"https://api.telegram.org/bot{token}/sendMessage", urllib.parse.urlencode(params).encode())


def telegram_find_chat_id(token):
    with urllib.request.urlopen(f"https://api.telegram.org/bot{token.strip()}/getUpdates", timeout=TIMEOUT) as r:
        data = json.loads(r.read())
    for upd in reversed(data.get("result", [])):
        chat = (upd.get("message") or upd.get("channel_post") or {}).get("chat", {})
        if "id" in chat:
            return str(chat["id"])
    raise RuntimeError("Keine Nachricht gefunden. Schreib deinem Bot in Telegram zuerst eine Nachricht (z. B. „Hallo“) "
                       "und klick dann noch einmal.")


def send_email(s, title, text):
    host, user = (s.get("smtp_host") or "").strip(), (s.get("smtp_user") or "").strip()
    port = int(s.get("smtp_port") or 587)
    to = (s.get("email_to") or "").strip() or user
    if not host or not user:
        raise RuntimeError("E-Mail: Server oder Benutzer fehlt.")
    m = EmailMessage()
    m["Subject"], m["From"], m["To"] = f"A3: {title}", user, to
    m.set_content(text)
    ctx = ssl.create_default_context()
    if port == 465:
        with smtplib.SMTP_SSL(host, port, context=ctx, timeout=TIMEOUT) as srv:
            srv.login(user, s.get("smtp_password") or "")
            srv.send_message(m)
    else:
        with smtplib.SMTP(host, port, timeout=TIMEOUT) as srv:
            srv.starttls(context=ctx)
            srv.login(user, s.get("smtp_password") or "")
            srv.send_message(m)


def send_windows(title, text):
    if WINDOWS_HOOK:
        WINDOWS_HOOK(title, text)
        return True
    return False


def dispatch(s, title, text):
    """An alle eingeschalteten Kanäle senden. Gibt Fehlertexte zurück (leer = alles ok)."""
    errors = []
    if s.get("notify_windows"):
        try:
            send_windows(title, text)
        except Exception as e:  # noqa: BLE001
            errors.append(f"Windows: {e}")
    if s.get("notify_telegram"):
        try:
            send_telegram(s, title, text)
        except Exception as e:  # noqa: BLE001
            errors.append(f"Telegram: {e}")
    if s.get("notify_email"):
        try:
            send_email(s, title, text)
        except Exception as e:  # noqa: BLE001
            errors.append(f"E-Mail: {e}")
    return errors
