#!/usr/bin/env python3
"""Stage 3 post-processor: validate signal_list, drop stale signals, compute signal_score and tech fields.

Usage: score_signals.py <in.csv> <out.csv> [--as-of YYYY-MM-DD]
Input columns needed: tech_stack (slugs), signal_list ("id|date|url|date_source;..."), signals_checked ("id;id"), plus any prior columns.
Writes: must_have_tech_hits, competitor_tech, signal_list (stale/invalid removed), signal_score, and appends to evidence_notes.
"""
import csv, sys, datetime, argparse, pathlib, json
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from brain_lists import signal_table, tech_lists, slugify, trigger_points, compound_table, lead_trigger
from signal_inputs import merge_feeds, reply_weights
from fractions import Fraction

CAP = 30
FUTURE_OK = {"conference": 60}  # forward-looking signals: an event up to this many days AFTER the as-of date still counts, as fresh
DATE_SOURCES = {"ats", "page", "press", "observed"}

def score_row(row, table, techs, as_of):
    notes, kept, total = [], [], 0
    checked = {x.strip() for x in (row.get("signals_checked") or "").split(";") if x.strip()}
    seen = set()
    pts_by_id = {}
    for item in [x for x in (row.get("signal_list") or "").split(";") if x.strip()]:
        parts = [p.strip() for p in item.split("|")]
        if len(parts) != 4:
            notes.append(f"dropped malformed signal '{item}' (need id|date|url|date_source)"); continue
        sid, date, url, dsrc = parts
        if sid in table: checked.add(sid)
        if dsrc not in DATE_SOURCES:
            notes.append(f"dropped {sid}: date_source '{dsrc}' not in {sorted(DATE_SOURCES)} (aggregator dates are not accepted)"); continue
        if sid == "website_visit" and dsrc != "observed":
            notes.append("dropped website_visit: requires an observed date"); continue
        if sid not in table:
            notes.append(f"dropped unknown signal id '{sid}'"); continue
        if not url.startswith("http"):
            notes.append(f"dropped {sid}: no source url"); continue
        try:
            d = datetime.date.fromisoformat(date)
        except ValueError:
            notes.append(f"dropped {sid}: bad date '{date}'"); continue
        age = (as_of - d).days
        if age < 0 and sid in FUTURE_OK and -age <= FUTURE_OK[sid]:
            age = 0  # upcoming event inside its forward window: counts as fresh
        elif age < 0:
            notes.append(f"dropped {sid}: date {date} is in the future"); continue
        if age > table[sid]["window"]:
            notes.append(f"dropped {sid}: {age}d old, window {table[sid]['window']}d"); continue
        if sid in seen:
            notes.append(f"ignored duplicate {sid}"); continue
        seen.add(sid)
        kept.append(f"{sid}|{date}|{url}|{dsrc}")
        pts = trigger_points(table[sid]["points"], age) if table[sid]["type"] == "trigger" else table[sid]["points"]
        pts_by_id[sid] = pts
        total += pts
    bonus_notes = []
    for cid, c in compound_table().items():
        if c["requires"] and all(r in seen for r in c["requires"]):
            total += c["bonus"]; bonus_notes.append(f"{cid}(+{c['bonus']})")
    score = min(total, CAP)
    stack = {slugify(t) for t in (row.get("tech_stack") or "").split(";") if t.strip()}
    pos = sorted(stack & techs["positive"])
    comp = sorted(stack & techs["competitor"])
    own = sorted(stack & techs["own"])
    row["own_product_tech"] = ";".join(own)
    if own:
        notes.append("EXISTING CUSTOMER: own-product tech detected (" + ",".join(own) + "); exclude from outreach")
    unchecked = sorted(set(table) - checked)
    row["signals_checked"] = ";".join(sorted(checked & set(table)))
    if unchecked:
        notes.append("unchecked (score may be understated): " + ",".join(unchecked))
    row["signal_list"] = ";".join(kept)
    row["signal_score"] = str(score)
    row["must_have_tech_hits"] = str(len(pos))
    row["competitor_tech"] = ";".join(comp)
    detail = " + ".join(f"{k.split('|')[0]}({pts_by_id[k.split('|')[0]]}{'' if pts_by_id[k.split('|')[0]] == table[k.split('|')[0]]['points'] else ', aged'})" for k in kept) or "none"
    if not any(table[k.split("|")[0]]["type"] == "trigger" for k in kept):
        notes.append("no why-now trigger among scored signals: account cannot reach Tier A")
    if bonus_notes: detail += " + combined " + " + ".join(bonus_notes)
    lead = lead_trigger(";".join(kept), table, as_of)
    if lead: notes.append(f"lead signal for outreach: {lead[0]} ({lead[1]}); freshest trigger within 30 days, else the highest-scoring one. Other signals support it, they do not get their own email")
    notes.insert(0, f"score {score} = min({total},{CAP}) from {detail}; positive tech: {','.join(pos) or 'none'}")
    prior = row.get("evidence_notes") or ""
    row["evidence_notes"] = (prior + " | " if prior else "") + "; ".join(notes)
    return row

def check_fact(r):
    """Clear an observed_fact that is incomplete or not backed by a scored signal."""
    if bool(r.get("observed_fact")) != bool(r.get("observed_fact_url")):
        r["evidence_notes"] += "; observed_fact and url must both be set: cleared"
        r["observed_fact"] = r["observed_fact_url"] = ""
    kept_ids = {x.split("|")[0] for x in (r.get("signal_list") or "").split(";") if x}
    kept_ids.discard("website_visit")
    if r.get("observed_fact") and (r.get("observed_fact_signal") or "") not in kept_ids:
        r["evidence_notes"] += f"; observed_fact cleared: signal '{r.get('observed_fact_signal')}' is not among scored signals"
        r["observed_fact"] = r["observed_fact_url"] = ""
    if not r.get("observed_fact"):
        r["observed_fact_signal"] = ""
    return r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out"); ap.add_argument("--as-of")
    ap.add_argument("--feed", action="append", default=[], help="Normalized local or HTTPS signal CSV; repeatable")
    ap.add_argument("--reply-history", help="Local or HTTPS send-level reply history CSV")
    a = ap.parse_args()
    as_of = datetime.date.fromisoformat(a.as_of) if a.as_of else datetime.date.today()
    table, techs = signal_table(), tech_lists()
    if not table:
        sys.exit("no signals table found in brain/context/signals.md")
    with open(a.inp, newline="", encoding="utf-8-sig") as f:
        rd = csv.DictReader(f); rows = list(rd); cols = rd.fieldnames or []
    try:
        if a.feed and not {"domain", "canonical_domain"}.intersection(cols):
            raise ValueError("account CSV must contain domain or canonical_domain to join feeds")
        merge_feeds(rows, a.feed, table, DATE_SOURCES, as_of)
        weights = reply_weights(a.reply_history, table, as_of) if a.reply_history else {}
    except (OSError, ValueError, csv.Error) as error:
        ap.error(f"signal inputs: {error}")
    calibration = {}
    for sid, (multiplier, replies, sends) in sorted(weights.items()):
        points = int(table[sid]["points"] * multiplier + Fraction(1, 2))
        table[sid]["points"] = points
        calibration[sid] = {"replies": replies, "sends": sends, "multiplier": float(multiplier), "points": points}
    for c in ["tech_stack","must_have_tech_hits","competitor_tech","own_product_tech","signal_list","signals_checked","signal_score","observed_fact","observed_fact_signal","observed_fact_url","evidence_notes"]:
        if c not in cols: cols.append(c)
    for r in rows:
        score_row(r, table, techs, as_of)
        check_fact(r)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    if a.reply_history:
        sidecar = pathlib.Path(a.out).with_suffix(".weights.json")
        sidecar.write_text(json.dumps({"as_of": as_of.isoformat(), "signals": calibration}, indent=2) + "\n", encoding="utf-8")
    else:
        pathlib.Path(a.out).with_suffix(".weights.json").unlink(missing_ok=True)
    print(f"scored {len(rows)} rows; with score>0: {sum(int(r['signal_score'])>0 for r in rows)}")
    for sid in table:
        n = sum(sid in (r["signals_checked"] or "").split(";") for r in rows)
        print(f"  coverage {sid:20s} {n}/{len(rows)}")

if __name__ == "__main__":
    main()
