"""Verschlüsselung für A3.

Aus dem Master-Passwort wird mit scrypt ein Schlüssel abgeleitet. Passwörter werden mit AES-256-GCM verschlüsselt.
Ohne Master-Passwort kann niemand die Passwörter lesen – auch nicht wir. Es gibt keine Hintertür.
"""
import base64
import hashlib
import json
import os
import time

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

CHECK_TEXT = b"A3-Schluessel-OK"
SCRYPT_N = 2 ** 15


def b64e(b):
    return base64.b64encode(b).decode("ascii")


def b64d(s):
    return base64.b64decode(s.encode("ascii"))


def derive_key(password, salt, n=SCRYPT_N):
    """scrypt (n=2^15, r=8, p=1) braucht 32 MB. Mit großzügigem Speicherlimit, damit OpenSSL nicht knapp abbricht."""
    pw = password.encode("utf-8")
    for attempt in range(3):
        try:
            return hashlib.scrypt(pw, salt=salt, n=n, r=8, p=1, maxmem=256 * 1024 * 1024, dklen=32)
        except (MemoryError, ValueError):
            if attempt == 2:
                return Scrypt(salt=salt, length=32, n=n, r=8, p=1).derive(pw)
            time.sleep(0.3)


def encrypt(key, data):
    """bytes/str -> Text 'v1:<base64(nonce+ciphertext)>'"""
    if isinstance(data, str):
        data = data.encode("utf-8")
    nonce = os.urandom(12)
    return "v1:" + b64e(nonce + AESGCM(key).encrypt(nonce, data, None))


def decrypt(key, token):
    if not token:
        return b""
    if not token.startswith("v1:"):
        raise ValueError("Unbekanntes Format")
    raw = b64d(token[3:])
    return AESGCM(key).decrypt(raw[:12], raw[12:], None)


def decrypt_str(key, token):
    return decrypt(key, token).decode("utf-8") if token else ""


class Vault:
    """Hält den Schlüssel eines Profils, solange es entsperrt ist (nur im Arbeitsspeicher)."""

    def __init__(self, path):
        self.path = path      # vault.json des Profils
        self.key = None

    def exists(self):
        return os.path.exists(self.path)

    def create(self, password):
        salt = os.urandom(16)
        key = derive_key(password, salt)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"format": "A3-Vault", "version": 1, "salt": b64e(salt), "n": SCRYPT_N,
                       "check": encrypt(key, CHECK_TEXT)}, f)
        self.key = key

    def _meta(self):
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def unlock(self, password):
        m = self._meta()
        key = derive_key(password, b64d(m["salt"]), m.get("n", SCRYPT_N))
        try:
            ok = decrypt(key, m["check"]) == CHECK_TEXT
        except (InvalidTag, ValueError):
            ok = False
        if ok:
            self.key = key
        return ok

    def lock(self):
        self.key = None

    @property
    def unlocked(self):
        return self.key is not None

    def enc(self, text):
        if not text:
            return ""
        return encrypt(self.key, text)

    def dec(self, token):
        return decrypt_str(self.key, token)


# ------------------------------------------------------------------ Save-Dateien (Sicherung / Gast-Datei)

def seal(obj, password):
    """Beliebige Daten mit eigenem Passwort verschlüsseln -> Text für eine .a3-Datei."""
    salt = os.urandom(16)
    key = derive_key(password, salt)
    payload = json.dumps(obj, ensure_ascii=False).encode("utf-8")
    return json.dumps({"format": "A3-Save", "version": 1, "salt": b64e(salt), "n": SCRYPT_N,
                       "data": encrypt(key, payload)}, ensure_ascii=False)


def unseal(text, password):
    try:
        m = json.loads(text)
    except (ValueError, TypeError):
        raise ValueError("Das ist keine A3-Datei.")
    if m.get("format") != "A3-Save":
        raise ValueError("Das ist keine A3-Sicherungsdatei.")
    key = derive_key(password, b64d(m["salt"]), m.get("n", SCRYPT_N))
    try:
        return json.loads(decrypt(key, m["data"]).decode("utf-8"))
    except InvalidTag:
        raise ValueError("Falsches Passwort für diese Datei.")
