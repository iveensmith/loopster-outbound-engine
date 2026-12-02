"""Parse machine-readable pieces of brain/context/signals.md (single source of truth)."""
import re, pathlib

SIGNALS_MD = pathlib.Path(__file__).resolve().parents[2] / "brain/context/signals.md"

def slugify(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")

def signal_table(path=SIGNALS_MD):
    """Return {id: {'points': int, 'window': int, 'type': 'trigger'|'context'}} from the signals table."""
    out = {}
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 7 and re.fullmatch(r"[a-z_]+", cells[0]) and cells[4].isdigit() and cells[5].isdigit():
            kind = cells[7].lower() if len(cells) > 7 else "context"
            out[cells[0]] = {"window": int(cells[4]), "points": int(cells[5]), "type": kind if kind in ("trigger", "context") else "context",
                             "label": cells[8] if len(cells) > 8 and cells[8] else cells[0], "meaning": cells[1], "source": cells[2], "play": cells[6]}
    if out:
        out.setdefault("website_visit", {
            "window": 14, "points": 3, "type": "context",
            "label": "Account website visit",
            "meaning": "An account-level visit recorded by first-party analytics",
            "source": "First-party account analytics export",
            "play": "Prioritize the account internally",
        })
    return out

FRESH_DAYS = 30  # a trigger this young earns full points; older (still in window) earns half, rounded up

def trigger_points(points, age_days):
    return points if age_days <= FRESH_DAYS else -(-points // 2)

def why_now(signal_list, table=None, as_of=None):
    """Triggers among the scored signals as 'id (date)' strings, newest first. Empty list means no why-now reason."""
    table = table or signal_table()
    found = []
    for item in [x for x in (signal_list or "").split(";") if x.strip()]:
        parts = item.split("|")
        if len(parts) == 4 and table.get(parts[0], {}).get("type") == "trigger":
            found.append((parts[1], parts[0]))
    return [f"{sid} ({date})" for date, sid in sorted(found, reverse=True)]

def tech_lists(path=SIGNALS_MD):
    """Return {'positive': set(slugs), 'competitor': set(slugs)} from the Tech stack bullets."""
    text = pathlib.Path(path).read_text(encoding="utf-8")
    res = {"positive": set(), "competitor": set(), "own": set(), "negative_text": ""}
    for line in text.splitlines():
        m = re.match(r"- \*\*(Positive|Competitor tech|Own product|Negative)[^*]*\*\*:?\s*(.*)", line)
        if not m:
            continue
        body = re.sub(r"\[[^\]]*\]", "", m.group(2))  # drop [source ...] tags
        body = body.split(". ")[0] if m.group(1) in ("Competitor tech", "Own product") else body
        names = [slugify(x) for x in re.split(r",|;", body.replace("Detect via Sumble and job posts.", "")) if slugify(x)]
        if m.group(1) == "Positive":
            res["positive"] = set(names)
        elif m.group(1) == "Competitor tech":
            res["competitor"] = set(names)
        elif m.group(1) == "Own product":
            res["own"] = set(names)
        else:
            res["negative_text"] = body.strip()
    return res


def compound_table(path=SIGNALS_MD):
    """{id: {'requires': [signal ids], 'bonus': int, 'label': str, 'meaning': str}} from the 'Combined signals' table."""
    out, on = {}, False
    for line in pathlib.Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("## "): on = line.startswith("## Combined signals")
        if not on or not line.startswith("|"): continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) >= 5 and re.fullmatch(r"[a-z_]+", c[0]) and c[2].isdigit():
            out[c[0]] = {"requires": [x.strip() for x in c[1].split(";") if x.strip()], "bonus": int(c[2]), "label": c[3], "meaning": c[4]}
    return out


def lead_trigger(signal_list, table=None, as_of=None):
    """The one trigger an email should lead with: freshest within FRESH_DAYS, else the highest-points trigger. Returns (id, date) or None.
    Rule from signal-scoring (LeadMagic/gtm-skills, MIT): one primary signal drives outreach per account, recency plus specificity decides."""
    import datetime
    table = table or signal_table(); as_of = as_of or datetime.date.today()
    cands = []
    for item in [x for x in (signal_list or "").split(";") if x.strip()]:
        parts = item.split("|")
        if len(parts) == 4 and table.get(parts[0], {}).get("type") == "trigger":
            try: age = (as_of - datetime.date.fromisoformat(parts[1])).days
            except ValueError: continue
            cands.append((age, parts[0], parts[1]))
    if not cands: return None
    fresh = [c for c in cands if 0 <= c[0] <= FRESH_DAYS]
    if fresh:
        a, sid, d = min(fresh, key=lambda c: (c[0], -table[c[1]]["points"]))
    else:
        a, sid, d = max(cands, key=lambda c: (table[c[1]]["points"], -c[0]))
    return sid, d
