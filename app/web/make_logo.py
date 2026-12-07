"""Erzeugt das A3-Logo aus der Vault-Logo-Vorlage (wie beim ARGOS-Tracker): gleiches Symbol, nur die Schrift in den
Ringen wird ersetzt.

Aufruf: python make_logo.py   (schreibt logo.svg in diesen Ordner)
"""
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "vault_logo_vorlage.svg")
DST = os.path.join(HERE, "logo.svg")

TOP = "ALL ACCOUNTS"                              # oben im Goldring (Vault: CLAUDE)
BOTTOM = "APP"                                    # unten im Goldring (Vault: ABEMV)
RING = ["A3", "LOGINS", "ABOS", "E-MAILS", "SERIEN"]  # innerer schwarzer Ring (erstes Wort oben mittig)

C = 48.0


def letter(x, y, rot, ch, size, weight, fill, dy):
    ch = {"&": "&amp;", "<": "&lt;"}.get(ch, ch)
    return (f'<text x="{x:.2f}" y="{y:.2f}" transform="rotate({rot:.2f} {x:.2f} {y:.2f})" font-family="Arial" '
            f'font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="middle" dy="{dy}">{ch}</text>')


# Maße 1:1 aus dem Vault-Logo: Außenschrift 6.8 / fett 800 auf Radius 43.86, Innenschrift 5.1 / 700 auf 35.95,
# Abstand letzter Buchstabe → Raute 8.96° (wie CLAUDE/ABEMV)
OUTER_SIZE, OUTER_R, INNER_SIZE, GAP = 6.8, 43.86, 5.1, 8.96
STEP, HYPHEN = 7.35, 4.6     # Grad je Buchstabe; der Bindestrich ist schmaler


def arc_angles(text):
    widths = [HYPHEN if ch in "- " else STEP for ch in text]
    total = sum(widths) - widths[0] / 2 - widths[-1] / 2
    a, out = -total / 2, []
    for i, w in enumerate(widths):
        if i:
            a += (widths[i - 1] + w) / 2
        out.append(a)
    return out, total / 2


def top_arc(text, r=OUTER_R):
    angles, _ = arc_angles(text)
    out = []
    for ch, a in zip(text, angles):
        rad = math.radians(a)
        out.append(letter(C + r * math.sin(rad), C - r * math.cos(rad), a, ch, OUTER_SIZE, 800, "#16161b", 2.350))
    return out


def bottom_arc(text, r=OUTER_R):
    angles, _ = arc_angles(text)
    out = []
    for ch, a in zip(text, angles):
        a = -a                                  # liest sich unten von links nach rechts
        rad = math.radians(a)
        out.append(letter(C - r * math.sin(rad), C + r * math.cos(rad), a, ch, OUTER_SIZE, 800, "#16161b", 2.350))
    return out


DIAMOND_ANGLE = arc_angles(TOP)[1] + GAP
DIAMOND_ANGLE_BOTTOM = arc_angles(BOTTOM)[1] + GAP   # unten eigener Abstand (kurzes „APP“)


def ring(words, r):
    # Buchstaben breit, Trenner " · " schmaler; erstes Wort oben mittig
    letters = sum(len(w) for w in words)
    sep_units = 3 * len(words)          # je Wort ein " · " danach
    unit = 360 / (letters + sep_units * 0.62)
    seq = []
    for w in words:
        seq += [(ch, unit) for ch in w]
        seq += [(" ", unit * .62), ("·", unit * .62), (" ", unit * .62)]
    first = sum(s for _, s in seq[:len(words[0])])
    a = -first / 2 + unit / 2
    out = []
    for ch, s in seq:
        if ch != " ":
            rad = math.radians(a)
            out.append(letter(C + r * math.sin(rad), C - r * math.cos(rad), a, ch, INNER_SIZE, 700, "#d4a017", 1.800))
        a += s
    return out


svg = open(SRC, encoding="utf-8").read()
svg = re.sub(r"<text\b[^>]*>.*?</text>", "", svg, flags=re.S)
svg = svg.replace("<!-- Claude-ABEM Vault · finales Logo (Fassung A, S4 + F2 schwarz), 16.11.2026 -->",
                  "<!-- A3 · All Accounts App · Symbol aus der ABEM Vault, Schrift ersetzt (wie ARGOS-Tracker) -->")
def move_diamond(m):
    x, y = float(m.group(1)), float(m.group(2))
    if abs(y - C) < 1:                     # Rauten links/rechts bleiben
        return m.group(0)
    r = 43.853
    right, top = x > C, y < C
    a = DIAMOND_ANGLE if top else 180 - DIAMOND_ANGLE_BOTTOM
    if not right:
        a = -a if top else 180 + DIAMOND_ANGLE_BOTTOM
    rad = math.radians(a)
    return f'transform="translate({C + r * math.sin(rad):.3f} {C - r * math.cos(rad):.3f}) rotate({a})"'


svg = re.sub(r'transform="translate\(([\d.]+) ([\d.]+)\) rotate\([-\d.]+\)"', move_diamond, svg)
texts = top_arc(TOP) + bottom_arc(BOTTOM) + ring(RING, 35.95)
print(f"Rauten oben/unten bei ±{DIAMOND_ANGLE:.1f}° (Vault: ±31.7°, wegen des längeren Namens weiter außen)")
i = svg.index('<g opacity="0.85">')
svg = svg[:i] + "".join(texts) + svg[i:]
open(DST, "w", encoding="utf-8").write(svg)
print("geschrieben:", DST)
