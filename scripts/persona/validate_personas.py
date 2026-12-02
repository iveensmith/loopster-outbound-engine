#!/usr/bin/env python3
"""Validate runs/<id>/04_personas.csv against the contract and brain/context/personas rules.
Usage: validate_personas.py <04_personas.csv> [--gate 8]   (--gate 0 turns the email gate off)
Exit code 1 if any hard error. Prints one line per issue."""
import csv, re, sys, argparse, pathlib, datetime
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from persona_rules import match_title, load_personas, fits_signal

STATUSES = {"VERIFIED", "UNVERIFIED", "RESEARCH_HOLD"}
EMAIL_STATUS = {"FOUND", "NOT_FOUND", "SKIPPED_LOW_SIGNAL"}
SOURCES = re.compile(r"^(clay|sumble|apollo|firecrawl(:[a-z0-9_-]+)?|treg:[a-z0-9_-]+)$")
EMAIL = re.compile(r"^[^@\s]+@([^@\s]+\.[a-z]{2,})$", re.I)

def check(rows, gate=8, personas=None, as_of=None):
    as_of = as_of or datetime.date.today()
    personas = personas or load_personas()
    errs, seen = [], set()
    for i, r in enumerate(rows, 2):
        dom = (r.get("canonical_domain") or r.get("domain") or "").lower()
        where = f"row {i} ({dom or '?'})"
        e = lambda m: errs.append(f"{where}: {m}")
        if dom in seen: e("duplicate company; exactly one person per company")
        seen.add(dom)
        st, es = r.get("persona_status", ""), r.get("email_status", "")
        if st not in STATUSES: e(f"bad persona_status '{st}'"); continue
        if es and es not in EMAIL_STATUS: e(f"bad email_status '{es}'")
        name, title, email = r.get("person_name", ""), r.get("title", ""), r.get("email", "")
        m = match_title(title, personas)
        notes = r.get("verification_notes", "").strip()
        if st == "RESEARCH_HOLD":
            if name or email or r.get("person_linkedin_url"): e("RESEARCH_HOLD must not name a person or email")
            if r.get("persona_role"): e("RESEARCH_HOLD must have blank persona_role")
            if not notes: e("RESEARCH_HOLD needs verification_notes listing what was tried")
            continue
        if not name or not title: e(f"{st} needs person_name and title")
        if m is None: e(f"title '{title}' matches no persona file (or is blocked)")
        elif r.get("persona_role") != m[1]: e(f"persona_role should be {m[1]} for '{title}', got '{r.get('persona_role')}'")
        if email and not (r.get("email_source") and SOURCES.match(r["email_source"])): e("email present without a valid provider email_source (never guess emails)")
        if email:
            mm = EMAIL.match(email)
            if not mm: e(f"malformed email '{email}'")
            elif dom and not (mm.group(1).lower() == dom or mm.group(1).lower().endswith("." + dom)): e(f"email domain {mm.group(1)} does not match company {dom}")
            if es != "FOUND": e("email present but email_status is not FOUND")
        if st == "VERIFIED" and m and m[1] == "SECONDARY" and r.get("observed_fact_signal") and not fits_signal(m[0], r["observed_fact_signal"], personas):
            e(f"{m[0]} (SECONDARY) does not fit the observed signal '{r['observed_fact_signal']}': use UNVERIFIED, or find a PRIMARY buyer")
        if st == "VERIFIED":
            if not (email and es == "FOUND"): e("VERIFIED requires a provider email with email_status FOUND")
            if not r.get("person_linkedin_url", "").startswith("http"): e("VERIFIED requires person_linkedin_url (stage 1 linkedin_url is the company)")
            if not notes: e("VERIFIED requires verification_notes (employment confirmed when, by what)")
            try: n_src = int(r.get("employment_sources") or 0)
            except ValueError: n_src = 0
            if n_src < 1: e("VERIFIED requires employment_sources >= 1")
            rs = (r.get("role_start") or "")[:7]
            try:
                start = datetime.date(int(rs[:4]), int(rs[5:7]), 1)
                if (as_of - start).days < 183 and n_src < 2:
                    e(f"role started {rs} (under 6 months): VERIFIED needs employment_sources >= 2, else UNVERIFIED")
            except (ValueError, IndexError):
                e("VERIFIED requires role_start as YYYY-MM")
        if es == "SKIPPED_LOW_SIGNAL":
            if st == "VERIFIED": e("SKIPPED_LOW_SIGNAL cannot be VERIFIED")
            try:
                if gate and int(r.get("signal_score") or 0) >= gate: e(f"email skipped but signal_score >= gate {gate}")  # gate 0 = no gate (pilot runs that look up emails for every row)
            except ValueError: e("signal_score is not an integer")
        if st == "UNVERIFIED" and not notes: e("UNVERIFIED needs verification_notes saying what is missing")
    return errs

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("path"); ap.add_argument("--gate", type=int, default=8); ap.add_argument("--as-of")
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.path, newline="", encoding="utf-8")))
    errs = check(rows, a.gate, as_of=datetime.date.fromisoformat(a.as_of) if a.as_of else None)
    for x in errs: print("ERROR", x)
    counts = {s: sum(r.get("persona_status") == s for r in rows) for s in sorted(STATUSES)}
    print(f"{len(rows)} rows {counts}; {len(errs)} errors")
    sys.exit(1 if errs else 0)
