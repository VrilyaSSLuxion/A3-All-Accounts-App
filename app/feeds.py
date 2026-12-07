"""Termine für Serien: TVmaze (TV-Serien) und AniList (Anime, japanische Ausstrahlung). Beide kostenlos, ohne Konto."""
import datetime as dt
import json
import re
import ssl
import urllib.parse
import urllib.request

TIMEOUT = 20
UA = {"User-Agent": "A3-App/1.0", "Accept": "application/json"}


def _get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=ssl.create_default_context()) as r:
        return json.loads(r.read())


def _anilist(query, variables):
    data = json.dumps({"query": query, "variables": variables}).encode()
    req = urllib.request.Request("https://graphql.anilist.co", data=data, method="POST",
                                 headers={**UA, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT, context=ssl.create_default_context()) as r:
        out = json.loads(r.read())
    if out.get("errors"):
        raise RuntimeError(out["errors"][0].get("message", "AniList-Fehler"))
    return out["data"]


def _strip(html):
    return re.sub(r"<[^>]+>", "", html or "").strip()


# ------------------------------------------------------------------ Suche

def search(q, kind):
    q = (q or "").strip()
    if not q:
        return []
    if kind == "anime":
        d = _anilist("""query($s:String){Page(perPage:12){media(search:$s,type:ANIME,sort:SEARCH_MATCH){
              id title{romaji english native} siteUrl status episodes seasonYear coverImage{medium}
              nextAiringEpisode{airingAt episode}}}}""", {"s": q})
        out = []
        for m in d["Page"]["media"]:
            t = m["title"]
            out.append({"ext_id": str(m["id"]), "kind": "anime", "title": t.get("english") or t.get("romaji") or "",
                        "subtitle": " · ".join(x for x in (t.get("romaji") if t.get("english") else "",
                                                            str(m.get("seasonYear") or ""), _status(m.get("status")))
                                                if x),
                        "url": m.get("siteUrl") or "", "image": (m.get("coverImage") or {}).get("medium") or ""})
        return out
    d = _get("https://api.tvmaze.com/search/shows?q=" + urllib.parse.quote(q))
    out = []
    for hit in d[:12]:
        s = hit["show"]
        net = (s.get("network") or s.get("webChannel") or {}).get("name") or ""
        out.append({"ext_id": str(s["id"]), "kind": "tv", "title": s.get("name") or "",
                    "subtitle": " · ".join(x for x in ((s.get("premiered") or "")[:4], net, _status(s.get("status")))
                                           if x),
                    "url": s.get("officialSite") or s.get("url") or "",
                    "image": (s.get("image") or {}).get("medium") or ""})
    return out


def _status(s):
    return {"Running": "läuft", "Ended": "beendet", "To Be Determined": "unklar", "In Development": "in Planung",
            "RELEASING": "läuft", "FINISHED": "beendet", "NOT_YET_RELEASED": "noch nicht gestartet",
            "CANCELLED": "abgesetzt", "HIATUS": "Pause"}.get(s or "", s or "")


# ------------------------------------------------------------------ Aktualisieren

def refresh(kind, ext_id):
    """Gibt next_air (ISO UTC), next_label, latest_label, latest_air, show_status, image zurück."""
    if kind == "anime":
        d = _anilist("""query($id:Int){Media(id:$id,type:ANIME){status episodes coverImage{medium}
              nextAiringEpisode{airingAt episode}
              airingSchedule(notYetAired:false,perPage:1,page:1){nodes{airingAt episode}}}}""", {"id": int(ext_id)})
        m = d["Media"]
        nxt = m.get("nextAiringEpisode")
        out = {"show_status": _status(m.get("status")), "image": (m.get("coverImage") or {}).get("medium") or "",
               "next_air": "", "next_label": "", "latest_label": "", "latest_air": ""}
        if nxt:
            out["next_air"] = dt.datetime.fromtimestamp(nxt["airingAt"], dt.timezone.utc).isoformat()
            out["next_label"] = f"Folge {nxt['episode']}" + (f" von {m['episodes']}" if m.get("episodes") else "")
            if nxt["episode"] > 1:
                out["latest_label"] = f"Folge {nxt['episode'] - 1} (japanisch)"
        elif m.get("episodes"):
            out["latest_label"] = f"Alle {m['episodes']} Folgen erschienen"
        return out
    s = _get(f"https://api.tvmaze.com/shows/{int(ext_id)}?embed[]=nextepisode&embed[]=previousepisode")
    emb = s.get("_embedded") or {}
    out = {"show_status": _status(s.get("status")), "image": (s.get("image") or {}).get("medium") or "",
           "next_air": "", "next_label": "", "latest_label": "", "latest_air": ""}
    n = emb.get("nextepisode")
    if n:
        out["next_air"] = n.get("airstamp") or ""
        out["next_label"] = _ep_label(n)
    p = emb.get("previousepisode")
    if p:
        out["latest_label"] = _ep_label(p)
        out["latest_air"] = p.get("airstamp") or ""
    return out


def _ep_label(e):
    s, n = e.get("season"), e.get("number")
    code = f"S{int(s):02d}E{int(n):02d}" if s and n else (f"Special" if not n else f"Folge {n}")
    return f"{code} – {e.get('name')}" if e.get("name") else code
