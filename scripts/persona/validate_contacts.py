#!/usr/bin/env python3
"""Validate runs/<id>/04_contacts.csv: up to 3 reachable contacts per company, rank 1 = the lead in 04_personas.csv.
Usage: validate_contacts.py <04_contacts.csv> [--personas <04_personas.csv>] [--gate 8]
Each contact is checked with the same rules as a 04_personas.csv row. Exit 1 on any error."""
import csv, sys, argparse, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from validate_personas import check

MAX_CONTACTS = 3
COMMITTEE_ROLES = {"economic buyer", "champion", "technical evaluator", "blocker", "influencer", "user"}  # buying-committee roles (prosyo buying-committee-mapper, MIT)

def validate(contacts, leads=None, gate=8):
    errs, by_dom = [], collections.defaultdict(list)
    for i, r in enumerate(contacts, 2):
        by_dom[(r.get("canonical_domain") or r.get("domain") or "").lower()].append((i, r))
    for dom, items in by_dom.items():
        if len(items) > MAX_CONTACTS:
            errs.append(f"{dom}: {len(items)} contacts, maximum {MAX_CONTACTS}")
        ranks = sorted(r.get("contact_rank", "") for _, r in items)
        if ranks != [str(n) for n in range(1, len(items) + 1)]:
            errs.append(f"{dom}: contact_rank must be 1..{len(items)} with no gaps, got {ranks}")
        for _, r in items:
            cr = (r.get("committee_role") or "").strip().lower()
            if cr and cr not in COMMITTEE_ROLES: errs.append(f"{dom}: committee_role '{cr}' must be one of {sorted(COMMITTEE_ROLES)}")
        names = [r.get("person_name", "").strip().lower() for _, r in items if r.get("person_name")]
        if len(names) != len(set(names)):
            errs.append(f"{dom}: the same person appears twice")
        for _, r in items:
            if r.get("persona_status") == "RESEARCH_HOLD" and len(items) > 1:
                errs.append(f"{dom}: a RESEARCH_HOLD row cannot sit beside other contacts")
        if leads is not None:
            lead = leads.get(dom)
            rank1 = next((r for _, r in items if r.get("contact_rank") == "1"), None)
            if lead is None:
                errs.append(f"{dom}: not in 04_personas.csv")
            elif rank1 and (rank1.get("person_name", "") != lead.get("person_name", "")):
                errs.append(f"{dom}: contact_rank 1 ({rank1.get('person_name')}) must be the lead in 04_personas.csv ({lead.get('person_name')})")
        for rank in sorted({r.get("contact_rank", "") for _, r in items}):
            rows = [r for _, r in items if r.get("contact_rank", "") == rank]
            errs += [f"{dom} rank {rank}: {e}" for e in check(rows, gate)]
    return errs

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("contacts"); ap.add_argument("--personas"); ap.add_argument("--gate", type=int, default=8)
    a = ap.parse_args()
    contacts = list(csv.DictReader(open(a.contacts, newline="", encoding="utf-8")))
    leads = None
    if a.personas:
        leads = {(r.get("canonical_domain") or r.get("domain") or "").lower(): r for r in csv.DictReader(open(a.personas, newline="", encoding="utf-8"))}
    errs = validate(contacts, leads, a.gate)
    print(f"{len(contacts)} contacts, {len({(r.get('canonical_domain') or r.get('domain') or '').lower() for r in contacts})} companies; {len(errs)} errors")
    for e in errs: print("ERROR", e)
    sys.exit(1 if errs else 0)

if __name__ == "__main__":
    main()
