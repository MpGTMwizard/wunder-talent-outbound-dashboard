"""Plusvibe API v1. Key: a Plusvibe x-api-key (read access). Needs plusvibe_workspace_id in config.json.

Totals only. Maps the /campaign/list-all fields to the shape in providers/__init__.py.
reached = lead_contacted_count (people who got email 1); emails_sent = sent_count (all steps).
"""
import json, re, urllib.request

BASE = "https://api.plusvibe.ai/api/v1"
STATUS = {"ACTIVE": "live", "COMPLETED": "finished", "DRAFT": "draft",
          "PAUSED": "paused", "INACTIVE": "paused"}


def _get(key, path):
    req = urllib.request.Request(BASE + path,
                                 headers={"x-api-key": key, "User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=120))


def _clean(name):
    """A client-safe display name: drop brand/number/NEW/parenthetical and collapse dash separators."""
    n = re.sub(r"wunder talent", "", name, flags=re.I)
    n = re.sub(r"#\d+", "", n)
    n = re.sub(r"\bnew\b", "", n, flags=re.I)
    n = re.sub(r"\(.*?\)", "", n)
    n = n.replace("-", " ")
    n = re.sub(r"\s+", " ", n).strip()
    return n or name.strip()


def fetch(key, cfg):
    ws = cfg.get("plusvibe_workspace_id")
    if not ws:
        raise RuntimeError("Set plusvibe_workspace_id in config.json")
    d = _get(key, f"/campaign/list-all?workspace_id={ws}")
    camps = d if isinstance(d, list) else (d.get("data") or d.get("campaigns") or [])
    # name_filter guards shared workspaces: only campaigns whose raw name matches are returned,
    # so a public page can never leak another client's campaigns. Set it in config.json.
    nf = cfg.get("name_filter")
    rx = re.compile(nf, re.I) if nf else None
    out = []
    for c in camps:
        if rx and not rx.search(c.get("camp_name", "")):
            continue
        out.append({
            "name": _clean(c.get("camp_name", "")),
            "status": STATUS.get(str(c.get("status", "")).upper(), "other"),
            "leads": c.get("lead_count") or 0,
            "reached": c.get("lead_contacted_count") or 0,
            "emails_sent": c.get("sent_count") or 0,
            "replies": c.get("replied_count") or 0,
            "positive": c.get("positive_reply_count") or 0,
            "not_interested": c.get("negative_reply_count") or 0,
            "bounced": c.get("bounced_count") or 0,
            "unsubscribed": c.get("unsubscribed_count") or 0,
            "ab": [],
        })
    return out
