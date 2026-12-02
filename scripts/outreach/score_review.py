#!/usr/bin/env python3
"""Validate and tabulate an independent copy review. Rubric adapted from prosyo-ai/gtm-skill "email-copy-review" (MIT):
six dimensions scored 1-5 (relevance, clarity, proof, ask, brevity, deliverability), total out of 30, verdict 25-30 send,
18-24 fix first, under 18 rewrite. The reviewer is a separate agent so the writer does not grade its own work.

Usage: score_review.py runs/<id>     reads runs/<id>/06_scorecard.json, checks it against 06_drafts.csv, writes 06_scorecard.csv
Each scorecard item: {domain, contact_rank, scores {six ints}, issues [{quote, why, fix}], summary}
Rules enforced: every DRAFT is scored; a dimension scored 3 or less needs an issue whose quote is an exact line of that email;
the script computes the total and verdict itself (a reviewer cannot award a verdict). Nothing is edited or sent."""
import csv, json, sys, pathlib

DIMS = ["relevance", "clarity", "proof", "ask", "brevity", "deliverability"]

def verdict(total):
    return "send" if total >= 25 else "fix first" if total >= 18 else "rewrite"

def read(p):
    p = pathlib.Path(p)
    return list(csv.DictReader(open(p, newline="", encoding="utf-8-sig"))) if p.exists() else []

def check(run):
    run = pathlib.Path(run); drafts = [d for d in read(run / "06_drafts.csv") if d.get("draft_status") == "DRAFT"]
    cards = json.loads((run / "06_scorecard.json").read_text(encoding="utf-8")) if (run / "06_scorecard.json").exists() else []
    by = {((c.get("domain") or "").lower(), str(c.get("contact_rank") or 1)): c for c in cards}
    errs, rows = [], []
    for d in drafts:
        key = ((d.get("canonical_domain") or d.get("domain") or "").lower(), str(d.get("contact_rank") or 1)); who = f"{d.get('company_name')} #{key[1]}"
        c = by.get(key)
        if not c: errs.append(f"{who}: no scorecard"); continue
        s = c.get("scores") or {}
        if set(s) != set(DIMS) or not all(isinstance(s[k], int) and 1 <= s[k] <= 5 for k in DIMS):
            errs.append(f"{who}: scores must be integers 1-5 for exactly {DIMS}"); continue
        text = "\n".join([d.get("subject", ""), d.get("body", ""), d.get("followup_2_body", ""), d.get("followup_3_body", "")])
        issues = c.get("issues") or []
        for i in issues:
            if not (i.get("quote") and i["quote"] in text): errs.append(f"{who}: an issue quotes text that is not in the email: {i.get('quote')!r}")
            if not (i.get("why") and i.get("fix")): errs.append(f"{who}: every issue needs why and fix")
        if any(v <= 3 for v in s.values()) and not issues: errs.append(f"{who}: a dimension scored 3 or less needs at least one quoted issue")
        total = sum(s.values())
        rows.append({"company_name": d.get("company_name"), "contact_rank": key[1], "person_name": d.get("person_name"), **s, "total": total, "verdict": verdict(total),
                     "top_issues": " | ".join(f"\"{i.get('quote')}\": {i.get('why')} -> {i.get('fix')}" for i in issues[:3]), "summary": c.get("summary", "")})
    for k in set(by) - {((d.get("canonical_domain") or d.get("domain") or "").lower(), str(d.get("contact_rank") or 1)) for d in drafts}:
        errs.append(f"scorecard for {k} matches no DRAFT row")
    if rows:
        with open(run / "06_scorecard.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    return rows, errs

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    rows, errs = check(sys.argv[1])
    for r in rows: print(f"{r['company_name']} #{r['contact_rank']}: {r['total']}/30 {r['verdict']}")
    for e in errs: print("ERROR", e)
    sys.exit(1 if errs else 0)
