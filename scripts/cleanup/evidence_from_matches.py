"""Build cleanup evidence from the company's own customer and partner pages that were checked against this run's own candidates.

  evidence_from_matches.py names runs/ID                    -> JSON list of {company_name, domain} to paste into a page query
  evidence_from_matches.py build runs/ID matches.json OUT   -> OUT.csv (domain,reason,source_ref) + EVIDENCE GAP lines in run.log.md

matches.json: [{"source": url, "reason": "existing_customer|partner|competitor",
                "names": ["names found on that page"], "read": true, "complete": true}]
  read=false      the page could not be read          -> logged as an EVIDENCE GAP
  complete=false  the page lists only a subset        -> logged as an EVIDENCE GAP (a miss proves nothing)"""
import csv, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from cleanup import canonical_domain, name_key, read_csv, COLUMNS, EVIDENCE_REASONS

def candidates(run):
    return list(read_csv(pathlib.Path(run) / "01_candidates.csv", COLUMNS))

def names(run):
    return [{"company_name": r["company_name"], "domain": canonical_domain(r["domain"])} for r in candidates(run)]

def build(run, matches, out):
    rows, index = candidates(run), {}
    for r in rows:
        d = canonical_domain(r["domain"])
        for key in {name_key(r["company_name"]), name_key(d.split(".")[0]) if d else ""}:
            if key: index.setdefault(key, d)
    evidence, gaps, unmatched = [], [], []
    for m in matches:
        if m["reason"] not in EVIDENCE_REASONS:
            raise ValueError(f"unknown reason {m['reason']!r}")
        if not m.get("read", True):
            gaps.append(f"{m['source']} could not be read; {m['reason']} screening incomplete"); continue
        if not m.get("complete", True):
            gaps.append(f"{m['source']} lists only a subset; absence proves nothing for {m['reason']}")
        for n in m.get("names", []):
            d = index.get(name_key(n))
            if d: evidence.append((d, m["reason"], m["source"]))
            else: unmatched.append(n)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["domain", "reason", "source_ref"]); w.writerows(dict.fromkeys(evidence))
    with (pathlib.Path(run) / "run.log.md").open("a", encoding="utf-8") as log:
        for g in gaps: log.write(f"\n- EVIDENCE GAP: {g}\n")
        log.write(f"\n- Cleanup evidence: {len(set(evidence))} matches from {len(matches)} sources; {len(gaps)} gaps.\n")
    return evidence, gaps, unmatched

if __name__ == "__main__":
    if sys.argv[1] == "names":
        print(json.dumps(names(sys.argv[2]), indent=1))
    elif sys.argv[1] == "build":
        ev, gaps, un = build(sys.argv[2], json.load(open(sys.argv[3])), sys.argv[4])
        print(f"{len(set(ev))} evidence rows, {len(gaps)} gaps, {len(un)} names on the pages that are not candidates")
    else:
        sys.exit(__doc__)
