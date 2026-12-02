#!/usr/bin/env python3
"""Rank raw provider rows by ICP company fit so discovery never hand-picks.

  rank_candidates.py [--skip-seen runs/ [--cooldown 30] [--this-run RUN_ID]] OUT.json page1.json [page2.json ...]
  --skip-seen drops companies an earlier run already scored within the cooldown (default 30 days) so repeat or weekly runs find new companies.

Each input is a JSON array of the eight contract fields (company_name, domain, linkedin_url, industry, hq_location,
employee_count, source, source_ref) plus optional extras that are stripped from the output: `description` (the provider's
description, used for keyword tie-breaks and noise filtering), `lanes` (list of discovery lanes the row matched: hiring,
tech, buyer, fit; see icp.md "Discovery lanes") and `size` (the provider's size bucket).
Rows for the same domain are MERGED across pages (lanes unioned, the most complete row kept). Rank = lane weight sum first
(hiring 3, tech 2, buyer 1, read from icp.md), then company fit, then description keywords; the lanes are appended to
source_ref so later stages can see why a company was found. Output keeps every field untouched and is ordered by company fit out of 40 using the
SAME rules as scoring (brain/context/icp.md), best first; ties keep provider order. Rows that are known competitors or
existing customers by name are dropped here (logged), duplicates by domain keep the first occurrence.
write_candidates.py then takes the first N."""
import json, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/scoring")); sys.path.insert(0, str(ROOT / "scripts/cleanup"))
from score_accounts import company_fit, exclusion, excluded_industry_words
from cleanup import canonical_domain

def keyword_terms():
    text = (ROOT / "brain/context/icp.md").read_text(encoding="utf-8")
    m = re.search(r"## Discovery ranking keywords.*?- Positive terms: (.+)", text, re.S)
    return [t.strip() for t in m.group(1).split("\n")[0].split(",") if t.strip()] if m else []

def agency_terms():
    text = (ROOT / "brain/context/icp.md").read_text(encoding="utf-8")
    m = re.search(r"^- Agency terms: ([^.]+)\.", text, re.M)
    return [t.strip() for t in m.group(1).split(",") if t.strip()] if m else []

def keyword_hits(row, terms):
    desc = row.get("description", "") or ""
    hits = min(3, sum(bool(re.search(r"\b" + re.escape(t) + r"\b", desc, re.I)) for t in terms))
    return hits + (2 if any(re.search(r"\b" + re.escape(t) + r"\b", desc, re.I) for t in agency_terms()) else 0)

NOISE = re.compile(r"assets under management|\bAUM\b|investment firm|growth equity|hedge fund", re.I)
WEAK_NOISE = re.compile(r"private equity|venture capital", re.I)  # also used by software firms that serve funds, so only counts for finance-type industries

def lane_weights():
    text = (ROOT / "brain/context/icp.md").read_text(encoding="utf-8")
    weights = {"lookalike": 4}  # default until a person adds Lane `lookalike` to icp.md (see insight 2026-11-28-lookalike-lane)
    weights.update({m.group(1): int(m.group(2)) for m in re.finditer(r"Lane `(\w+)`\*{0,2} \(weight (\d+)\)", text)})
    return weights

def size_floor(bucket):
    m = re.match(r"\s*([\d,]+)", bucket or "")
    return int(m.group(1).replace(",", "")) if m else 0

def noise_reason(row):
    if NOISE.search(row.get("description", "") or "") or (WEAK_NOISE.search(row.get("description", "") or "") and re.search(r"financ|invest|capital", row.get("industry", ""), re.I)): return "investment firm, not an operating company"
    words = excluded_industry_words()  # icp.md "Excluded industry words" also apply to the description (staffing and recruiting firms post sales roles for clients)
    hit = next((w for w in words if re.search(r"\b" + re.escape(w) + r"\b", row.get("description", "") or "", re.I)), None)
    if hit: return f"description names an excluded industry word ({hit})"
    count = re.sub(r"[^\d]", "", str(row.get("employee_count", "")))
    if size_floor(row.get("size", "")) > 5000 and (not count or int(count) > 200):  # a small count with a huge bucket is a small company; a mid-size count with a huge bucket is a parent sharing the name
        return f"size bucket {row['size']} (parent company sharing the name)"
    return ""

def completeness(row):
    return sum(bool(str(v).strip()) for k, v in row.items() if k not in ("lanes", "size"))

def fit_of(row):
    probe = dict(row, employee_count=row["employee_count"].strip().replace(",", "") if re.fullmatch(r"[\d,]+", row["employee_count"].strip()) else "")
    return company_fit(probe)[0]  # ranges like "51-200" count as unknown size (0 points), never an error

def rank(pages):
    weights, terms = lane_weights(), keyword_terms()
    merged, order, dropped = {}, {}, []
    for n, row in enumerate(r for page in pages for r in page):
        d = canonical_domain(row.get("domain", ""))
        reason = exclusion(dict(row, canonical_domain=d, employee_count="")) or ""
        if reason.startswith(("competitor", "existing")) or reason in ("competitors", "existing customers, public logos", "partners"):
            dropped.append((row["company_name"], reason)); continue
        noise = noise_reason(row)
        if noise:
            dropped.append((row["company_name"], noise)); continue
        key = d or f"_{n}"
        lanes = set(row.get("lanes") or [])
        if key in merged:
            old = merged[key]
            old["lanes"] |= lanes
            if completeness(row) > completeness(old["row"]): old["row"] = row
        else:
            merged[key] = {"row": row, "lanes": lanes}; order[key] = n
    ranked = []
    for key, m in merged.items():
        row, lanes = m["row"], m["lanes"]
        fit, hits = fit_of(row), keyword_hits(row, terms)
        score = hits * 10000 + sum(weights.get(l, 0) for l in lanes) * 1000 + fit * 10  # ICP language in the description ranks first; lane evidence second
        out = {k: v for k, v in row.items() if k not in ("description", "lanes", "size")}
        if lanes:
            out["source_ref"] = f"{out['source_ref']} | lanes: {', '.join(sorted(lanes))}"
        ranked.append((-score, order[key], fit, sorted(lanes), out))
    ranked.sort(key=lambda t: (t[0], t[1]))
    return [(f, ln, r) for _, _, f, ln, r in ranked], dropped

if __name__ == "__main__":
    args = sys.argv[1:]
    skip_root = cooldown = exclude = None
    for flag in ("--skip-seen", "--cooldown", "--this-run"):
        if flag in args:
            i = args.index(flag); val = args[i + 1]; del args[i:i + 2]
            if flag == "--skip-seen": skip_root = val
            elif flag == "--cooldown": cooldown = int(val)
            else: exclude = val
    out, inputs = args[0], args[1:]
    if not inputs: sys.exit(__doc__)
    pages = [json.load(open(p, encoding="utf-8-sig")) for p in inputs]
    seen_note = ""
    if skip_root:
        sys.path.insert(0, str(ROOT / "scripts/discovery"))
        from seen import seen_domains
        seen = seen_domains(skip_root, cooldown or 30, exclude_run=exclude)
        before = sum(len(pg) for pg in pages)
        pages = [[r for r in pg if canonical_domain(r.get("domain", "")) not in seen] for pg in pages]
        seen_note = f"; skipped {before - sum(len(pg) for pg in pages)} rows already scored in the last {cooldown or 30} days ({len(seen)} seen domains)"
    ranked, dropped = rank(pages)
    json.dump([r for _, _, r in ranked], open(out, "w"), indent=1)
    multi = sum(len(ln) > 1 for _, ln, _ in ranked)
    print(f"ranked {len(ranked)} rows ({multi} matched more than one lane); dropped {len(dropped)}: {dropped}{seen_note}")
