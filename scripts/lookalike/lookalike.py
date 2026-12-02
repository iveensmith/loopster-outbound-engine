#!/usr/bin/env python3
"""Lookalike companies from closed-won deals. Scripts compute, the agent searches.

  lookalike.py profile  <closed-won.csv> <run-dir>
      Validates the closed-won list and writes <run-dir>/00_win_profile.json (industries, size band, countries,
      tech, triggers, search hints) and 00_win_profile.md. Needs at least 3 won deals; 3-9 prints a thin-profile warning.
  lookalike.py rank     <closed-won.csv> <run-dir> <provider-page.json> [<more.json> ...] [--min 55]
      Scores every provider row 0-100 against its NEAREST won deal, drops existing customers (the won domains),
      public-logo customers and competitors, keeps rows at or above --min, and writes
        <run-dir>/lookalike_page.json   candidate page for rank_candidates.py (lane `lookalike`)
        <run-dir>/01a_lookalikes.csv    human-readable: score, nearest win, matched traits

Similarity (100): industry 35 + size 25 + country 15 + tech 25. Unknown size or tech scores 0 for that part and is
flagged, so a row is never rewarded for a missing field. Won company names stay internal: they appear only in
01a_lookalikes.csv and source_ref, and must never be quoted in outreach unless icp.md lists them as public logos."""
import csv, json, math, re, statistics, sys, pathlib
from collections import Counter
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/scoring")); sys.path.insert(0, str(ROOT / "scripts/cleanup"))
from score_accounts import exclusion
from cleanup import canonical_domain

REQUIRED = ("company_name", "domain", "industry", "employee_count", "hq_location")
OPTIONAL = ("tech_stack", "won_date", "trigger", "persona_title", "deal_value", "notes")
MIN_DEALS = 3
THIN = 10

def norm(s): return re.sub(r"\s+", " ", (s or "").strip().lower())
def country(hq): return norm((hq or "").split(",")[-1])
def techs(s): return {norm(t) for t in re.split(r"[;,]", s or "") if norm(t)}

def to_int(v):
    v = (v or "").strip().replace(",", "")
    return int(v) if re.fullmatch(r"\d+", v) else None

def load_wins(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rd = csv.DictReader(f)
        missing = [c for c in REQUIRED if c not in (rd.fieldnames or [])]
        if missing: raise ValueError(f"closed-won file is missing columns: {', '.join(missing)}")
        wins = []
        for n, r in enumerate(rd, 2):
            d = canonical_domain(r["domain"])
            if not d: raise ValueError(f"line {n}: domain is required (it is the match key)")
            r = {k: (v or "").strip() for k, v in r.items() if k}
            r["domain"] = d
            wins.append(r)
    if len(wins) < MIN_DEALS:
        raise ValueError(f"need at least {MIN_DEALS} closed-won deals to describe a pattern, got {len(wins)}")
    if len({w["domain"] for w in wins}) != len(wins): raise ValueError("duplicate domains in the closed-won file")
    return wins

def build_profile(wins):
    sizes = sorted(s for s in (to_int(w["employee_count"]) for w in wins) if s)
    q = (lambda p: sizes[min(len(sizes) - 1, int(p * (len(sizes) - 1) + .5))]) if sizes else None
    industries = Counter(w["industry"].strip() for w in wins if w["industry"])
    countries = Counter(w["hq_location"].split(",")[-1].strip() for w in wins if w["hq_location"])
    tech = Counter(t for w in wins for t in techs(w.get("tech_stack", "")))
    triggers = Counter(norm(w.get("trigger", "")) for w in wins if w.get("trigger"))
    band = (int(q(.25) * .8), int(q(.75) * 1.2)) if sizes else None
    return {
        "deals": len(wins), "thin": len(wins) < THIN,
        "industries": industries.most_common(), "countries": countries.most_common(),
        "size": {"median": int(statistics.median(sizes)), "band": band, "known": len(sizes)} if sizes else None,
        "tech": tech.most_common(10), "triggers": triggers.most_common(),
        "persona_titles": Counter(norm(w.get("persona_title", "")) for w in wins if w.get("persona_title")).most_common(5),
        "search_hints": {
            "industries": [i for i, _ in industries.most_common(4)],
            "size_band": band, "countries": [c for c, _ in countries.most_common(3)],
            "tech_vendors": [t for t, c in tech.most_common(6) if c >= 2 or len(wins) < THIN],
            "triggers_before_win": [t for t, _ in triggers.most_common(3)]}}

def size_points(a, b):
    if not a or not b: return 0
    return round(25 * max(0.0, 1 - abs(math.log2(a / b)) / 2))

def similarity(row, wins):
    """(score, nearest win, traits, flags) against the closest won deal."""
    best = None
    ind_all = {norm(w["industry"]) for w in wins}
    size = to_int(re.sub(r"[^\d,]", "", row.get("employee_count", "") or "")) if re.fullmatch(r"[\d,]+", (row.get("employee_count", "") or "").strip()) else None
    ct, tech = country(row.get("hq_location", "")), techs(row.get("tech_stack", ""))
    for w in wins:
        pts, traits = 0, []
        ind = norm(row.get("industry", ""))
        if ind and ind == norm(w["industry"]): pts += 35; traits.append(f"same industry ({row['industry']})")
        elif ind and ind in ind_all: pts += 15; traits.append(f"industry seen in other wins ({row['industry']})")
        sp = size_points(size, to_int(w["employee_count"]))
        if sp: pts += sp; traits.append(f"size {size} vs {w['employee_count']}")
        if ct and ct == country(w["hq_location"]): pts += 15; traits.append(f"same country ({ct})")
        wt = techs(w.get("tech_stack", ""))
        shared = tech & wt
        if tech and wt: pts += round(25 * len(shared) / len(tech | wt))
        if shared: traits.append("shared tech: " + ", ".join(sorted(shared)))
        if best is None or pts > best[0]: best = (pts, w, traits)
    pts, w, traits = best
    flags = [f for f, bad in (("size_unknown", size is None), ("tech_unknown", not tech)) if bad]
    return pts, w, traits, flags

def rank(wins, pages, minimum=55):
    own = {w["domain"] for w in wins}
    kept, dropped, seen = [], [], set()
    for page in pages:
        for r in page:
            d = canonical_domain(r.get("domain", ""))
            if not d or d in seen: continue
            seen.add(d)
            if d in own: dropped.append((r["company_name"], "closed-won customer")); continue
            reason = exclusion(dict(r, canonical_domain=d, employee_count=""))
            if reason: dropped.append((r["company_name"], reason)); continue
            pts, w, traits, flags = similarity(r, wins)
            if pts < minimum: dropped.append((r["company_name"], f"similarity {pts} below {minimum}")); continue
            kept.append((pts, r, w, traits, flags))
    kept.sort(key=lambda t: -t[0])
    return kept, dropped

def write_outputs(run_dir, kept):
    run = pathlib.Path(run_dir)
    page = []
    for pts, r, w, traits, flags in kept:
        extra = {k: r[k] for k in ("description", "size") if r.get(k)}
        row = {k: r.get(k, "") for k in ("company_name", "domain", "linkedin_url", "industry", "hq_location", "employee_count", "source", "source_ref")}
        row["source_ref"] = f"{row['source_ref']} | lookalike of {w['domain']} (score {pts}): {'; '.join(traits) or 'weak match'}"
        page.append(dict(row, lanes=["lookalike"], **extra))
    (run / "lookalike_page.json").write_text(json.dumps(page, indent=1), encoding="utf-8")
    with open(run / "01a_lookalikes.csv", "w", encoding="utf-8", newline="") as f:
        wr = csv.writer(f, lineterminator="\n")
        wr.writerow(["company_name", "domain", "similarity", "nearest_win", "matched_traits", "flags", "source", "source_ref"])
        for pts, r, w, traits, flags in kept:
            wr.writerow([r["company_name"], r["domain"], pts, f"{w['company_name']} ({w['domain']})", "; ".join(traits), ";".join(flags), r.get("source", ""), r.get("source_ref", "")])

def profile_md(p):
    lines = [f"# Win profile ({p['deals']} closed-won deals)", ""]
    if p["thin"]: lines += [f"WARNING: thin profile. Fewer than {THIN} deals, so treat it as a hypothesis and widen searches.", ""]
    lines += ["- Industries: " + ", ".join(f"{i} ({c})" for i, c in p["industries"]),
              "- Countries: " + ", ".join(f"{i} ({c})" for i, c in p["countries"])]
    if p["size"]: lines.append(f"- Size: median {p['size']['median']}, search band {p['size']['band'][0]}-{p['size']['band'][1]} ({p['size']['known']} deals with a size)")
    lines.append("- Tech in the won accounts: " + (", ".join(f"{t} ({c})" for t, c in p["tech"]) or "none recorded"))
    lines.append("- Triggers seen before the win: " + (", ".join(f"{t} ({c})" for t, c in p["triggers"]) or "none recorded"))
    return "\n".join(lines) + "\n"

def main(argv):
    if len(argv) < 3 or argv[0] not in ("profile", "rank"): sys.exit(__doc__)
    cmd, wins_path, run_dir = argv[0], argv[1], argv[2]
    wins = load_wins(wins_path)
    run = pathlib.Path(run_dir); run.mkdir(parents=True, exist_ok=True)
    if cmd == "profile":
        p = build_profile(wins)
        (run / "00_win_profile.json").write_text(json.dumps(p, indent=1), encoding="utf-8")
        (run / "00_win_profile.md").write_text(profile_md(p), encoding="utf-8")
        print(profile_md(p)); return
    rest, minimum = argv[3:], 55
    if "--min" in rest:
        i = rest.index("--min"); minimum = int(rest[i + 1]); del rest[i:i + 2]
    if not rest: sys.exit(__doc__)
    pages = [json.load(open(p, encoding="utf-8-sig")) for p in rest]
    kept, dropped = rank(wins, pages, minimum)
    write_outputs(run, kept)
    print(f"kept {len(kept)} lookalikes at {minimum}+; dropped {len(dropped)}: {dropped}")

if __name__ == "__main__":
    main(sys.argv[1:])
