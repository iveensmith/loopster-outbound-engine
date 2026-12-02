#!/usr/bin/env python3
"""Build every sheet tab for a run as JSON value grids, ready to upload to Google Sheets.
Usage: export_workbook.py runs/<id> <out_dir>
Writes <out_dir>/<tab>.json (a list of rows) for: Review (ALL columns of every stage plus the draft and decision columns),
Contacts, Dropped, Run report, Run log. Nothing is dropped or abbreviated except cells over 45,000 characters."""
import csv, json, re, sys, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "scripts/signals"))
from brain_lists import signal_table, trigger_points, why_now, compound_table

LIMIT = 45000
DATEISH = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")

def cell(v):
    v = "" if v is None else str(v)
    if len(v) > LIMIT: v = v[:LIMIT] + " [truncated]"
    if re.fullmatch(r"0|[1-9]\d{0,8}", v): return int(v)
    if v and (DATEISH.match(v) or v[0] in "=+-@"): return "'" + v
    return v

def read(p):
    p = pathlib.Path(p)
    return list(csv.DictReader(open(p, newline="", encoding="utf-8-sig"))) if p.exists() else None

def grid(rows, cols): return [cols] + [[cell(r.get(c, "")) for c in cols] for r in rows]

def guide_grid(table):
    head = ["Signal", "Type", "What it means", "Why it matters for us", "Where the data comes from", "Points", "Counts if it happened within (days)"]
    rows = [[v["label"], "WHY NOW (a dated event)" if v["type"] == "trigger" else "FIT (a static fact, no timing)", v["meaning"], v["play"], v["source"], v["points"], v["window"]] for v in table.values()]
    notes = [[], ["How scoring works"], ["Each company gets at most 30 signal points. A WHY NOW event earns full points if it is 30 days old or less and half after that. A FIT fact earns full points. n/c in a points column means we did not check it; 0 means we checked and found nothing."],
             ["Tier A scoring needs a WHY NOW event. Drafts cover all verified, non-excluded contacts across tiers; tier only prioritizes review."]]
    return [head] + rows + notes


def signal_points(r, table, as_of):
    """{signal_id: points awarded or 0 (checked, none) or 'n/c' (not checked)} for one row, as score_signals.py scored it."""
    hits = {}
    for item in [x for x in (r.get("signal_list") or "").split(";") if x.strip()]:
        parts = item.split("|")
        if len(parts) == 4 and parts[0] in table:
            sid, date = parts[0], parts[1]
            age = (as_of - datetime.date.fromisoformat(date)).days
            hits[sid] = trigger_points(table[sid]["points"], age) if table[sid]["type"] == "trigger" else table[sid]["points"]
    checked = {x for x in (r.get("signals_checked") or "").split(";") if x} | set(hits)
    return {i: hits.get(i, 0 if i in checked else "n/c") for i in table}

def signals_grid(rows, as_of, table=None):
    """One row per company: a points column per signal id, then a detail column per signal id.
    Points are what score_signals.py awarded (triggers older than 30 days earn half). 0 = checked, no hit; n/c = not checked."""
    table = signal_table() if table is None else table
    ids = list(table)
    head = ["company_name", "tier", "total", "signal_score", "why_now_triggers"] + [f"pts_{i}" for i in ids] + [f"detail_{i}" for i in ids]
    out = [head]
    for r in rows:
        hits = {}
        for item in [x for x in (r.get("signal_list") or "").split(";") if x.strip()]:
            parts = item.split("|")
            if len(parts) == 4 and parts[0] in table:
                sid, date, url, src = parts
                age = (as_of - datetime.date.fromisoformat(date)).days
                pts = trigger_points(table[sid]["points"], age) if table[sid]["type"] == "trigger" else table[sid]["points"]
                hits[sid] = (pts, f"{table[sid]['type']}; {date} ({age} days old); source {src}; {url}" + ("; half points (older than 30 days)" if pts != table[sid]["points"] else ""))
        checked = {x for x in (r.get("signals_checked") or "").split(";") if x} | set(hits)
        pts_cols = [hits[i][0] if i in hits else (0 if i in checked else "n/c") for i in ids]
        det_cols = [cell(hits[i][1]) if i in hits else ("checked, nothing found" if i in checked else "not checked") for i in ids]
        out.append([r.get("company_name", ""), r.get("tier", ""), cell(r.get("total", "")), cell(r.get("signal_score", "")), "; ".join(why_now(r.get("signal_list"), table))] + pts_cols + det_cols)
    return out

HEADERS = {}  # column id -> plain-English header, filled in by build


def build(run, as_of=None):
    as_of = as_of or datetime.date.today()
    run = pathlib.Path(run)
    scored = read(run / "05_scored.csv") or read(run / "04_personas.csv") or read(run / "03_signals.csv") or []
    drafts = {}
    for r in (read(run / "06_drafts.csv") or []):
        drafts.setdefault(r.get("canonical_domain") or r.get("domain"), []).append(r)
    extra = ["subject", "body", "fact_used", "fact_url", "draft_status", "no_draft_reason"]
    review = []
    for r in scored:
        ds = drafts.get(r.get("canonical_domain") or r.get("domain")) or [None]
        for d in ds:  # one row per prospect that has a draft row (ranked contacts), else one row for the company
            row = dict(r)
            if d: row.update({k: v for k, v in d.items() if k in r or k in extra or k in ("contact_rank", "draft_notes") or k.startswith("followup_")})
            if not d:
                row.update({k: "" for k in extra}); row["draft_status"] = "NO_DRAFT"; row["no_draft_reason"] = "outreach stage has not produced a draft or eligibility reason for this account"
            row.setdefault("contact_rank", "1" if not d else d.get("contact_rank", "1")); row.setdefault("draft_notes", "")
            for k in ("followup_2_subject", "followup_2_body", "followup_3_subject", "followup_3_body"): row.setdefault(k, "")
            row.update(decision="", edited_subject="", edited_body="", reviewer_notes="")
            review.append(row)
    table = signal_table()
    calibration_path = run / "03_signals.weights.json"
    if calibration_path.exists():
        calibration = json.loads(calibration_path.read_text(encoding="utf-8"))
        as_of = datetime.date.fromisoformat(calibration["as_of"])
        for sid, weight in calibration["signals"].items():
            if sid in table:
                table[sid]["points"] = weight["points"]
    for row in review:
        row["tech_stack_list"] = (row.get("tech_stack") or "").replace(";", ", ")
        row["pts_technographic"] = min(int(row.get("must_have_tech_hits") or 0), 2) * 5
        for sid, pts in signal_points(row, table, as_of).items():
            row[f"pts_{sid}"] = pts
        kept = {x.split("|")[0] for x in (row.get("signal_list") or "").split(";") if x}
        row["pts_combined"] = sum(c["bonus"] for c in compound_table().values() if c["requires"] and all(r in kept for r in c["requires"]))
    cols = list(scored[0].keys()) if scored else []
    if "signal_score" in cols:  # separate columns for tech stack and every signal, then the single total (signal_score)
        at = cols.index("signal_score")
        cols[at:at] = ["tech_stack_list", "pts_technographic"] + [f"pts_{i}" for i in table] + ["pts_combined"]
        HEADERS.update({"tech_stack_list": "Tools they use (tech stack)", "pts_technographic": "FIT | Tech stack fit (points)", "signal_score": "TOTAL signal points (max 30)", "pts_combined": "WHY NOW | Combined signals bonus (points)"})
        for i, v in table.items():
            HEADERS[f"pts_{i}"] = ("WHY NOW | " if v["type"] == "trigger" else "FIT | ") + v["label"] + " (points)"
    cols += [c for c in extra + ["decision", "edited_subject", "edited_body", "reviewer_notes", "contact_rank", "draft_notes", "followup_2_subject", "followup_2_body", "followup_3_subject", "followup_3_body"] if c not in cols]
    g = grid(review, cols)
    g[0] = [HEADERS.get(c, c) for c in g[0]]  # readable headers; the underlying ids stay in the scripts
    tabs = {"Review": g, "Signals": signals_grid(review, as_of, table), "Signal guide": guide_grid(table)}
    contacts = read(run / "04_contacts.csv")
    if contacts: tabs["Contacts"] = grid(contacts, list(contacts[0].keys()))
    dropped = read(run / "02_dropped.csv")
    if dropped: tabs["Dropped"] = grid(dropped, list(dropped[0].keys()))
    for name, f in (("Run report", "report.md"), ("Run log", "run.log.md")):
        p = run / f
        if p.exists():
            lines = [l for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
            tabs[name] = [[name]] + [[cell(l)] for l in lines]
    return tabs

if __name__ == "__main__":
    run, out = sys.argv[1], pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    for name, g in build(run).items():
        (out / f"{name.replace(' ', '_')}.json").write_text(json.dumps(g), encoding="utf-8")
        print(f"{name}: {len(g)-1} rows x {len(g[0]) if g and g[0] else 0} cols")
