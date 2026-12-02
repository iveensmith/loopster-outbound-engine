#!/usr/bin/env python3
"""Pre-send check for runs/<id>/06_drafts.csv. Adapted from the "pre-send-check" idea in kristian-presso/claude-gtm-skills (MIT):
automated research is good at choosing who to contact and bad at knowing what is already true about them, so every draft gets a
verdict before a human approves it. This script runs the checks that need only local files; checks that need a mailbox, calendar
or CRM are listed as NOT RUN, never as passed.

Usage: presend_check.py runs/<id>          writes runs/<id>/presend_report.md and prints one verdict per draft
Verdicts: send as is | needs edit | drop.   The script never sends and never edits a draft."""
import csv, re, sys, datetime, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPAM = re.compile(r"\b(free|guarantee[d]?|risk[- ]free|act now|limited time|click here|100%|urgent|winner|dear friend)\b|\$\$\$|!{2,}", re.I)
ALLCAPS = re.compile(r"\b[A-Z]{5,}\b")  # case-sensitive: shouting words; acronyms of 5+ letters are rare in our copy
EU_UK_CA = re.compile(r"\b(united kingdom|uk|england|ireland|germany|france|netherlands|sweden|norway|denmark|finland|spain|italy|belgium|austria|poland|canada|ontario|quebec|british columbia)\b", re.I)
NOT_RUN = ["open email thread or recent reply from this person (needs mailbox access)", "meeting coming up with this company (needs calendar access)",
           "commercial history: open deals, renewals, owed follow-ups (needs CRM access)", "account owner is someone else (needs CRM access)",
           "company-wide opt-out or suppression list beyond icp.md (needs the real list)", "mailbox health: bounces above 3% or spam complaints above 0.1% pause sending (only measurable once sending starts)"]
MONTHS = "january february march april may june july august september october november december".split()
DATE_IN_TEXT = re.compile(r"\b(" + "|".join(m.title() for m in MONTHS) + r")\s+(\d{1,2})(?:st|nd|rd|th)?(?:,\s*(\d{4}))?\b")

def read(p):
    p = pathlib.Path(p)
    return list(csv.DictReader(open(p, newline="", encoding="utf-8-sig"))) if p.exists() else []

def blocked_names():
    """Competitor, public-customer and partner names from the Anti-ICP section of icp.md."""
    text = (ROOT / "brain/context/icp.md").read_text(encoding="utf-8")
    sec = text.split("## Anti-ICP and do-not-contact", 1)[1].split("\n## ", 1)[0]
    names = set()
    for line in sec.splitlines():
        m = re.match(r"- (Competitors|Existing customers, public logos|Partners \([^)]*\)):\s*(.+)", line)
        if m:
            body = re.sub(r"\[[^\]]*\]", "", m.group(2)).split(". ")[0]
            names |= {re.sub(r"\(.*?\)", "", n).strip().lower() for n in body.split(",") if n.strip()}
    return names

def earlier_drafts(run):
    """{(domain, email): (run name, subject)} for DRAFT rows in every other run folder."""
    seen = {}
    for p in sorted(run.parent.glob("*/06_drafts.csv")):
        if p.parent.name == run.name: continue
        for r in read(p):
            if r.get("draft_status") == "DRAFT" and r.get("email"):
                seen[(r.get("email", "").lower())] = (p.parent.name, r.get("subject", ""))
    return seen

def sender_ok(run):
    p = pathlib.Path(run) / "sender.json"
    if not p.exists(): return False
    import json
    s = json.loads(p.read_text(encoding="utf-8"))
    return all((s.get(k) or "").strip() for k in ("name", "company", "address", "optout_line"))

def check(draft, blocked, earlier, sender=False):
    fails, warns = [], []
    name = (draft.get("company_name") or "").lower()
    if any(b and (b == name or b in name.split()) for b in blocked): fails.append("company is on the competitor, customer or partner block list in icp.md")
    if (draft.get("own_product_tech") or "").strip(): fails.append("existing customer (own_product_tech)")
    email, dom = (draft.get("email") or "").strip().lower(), (draft.get("canonical_domain") or draft.get("domain") or "").lower()
    if not email or draft.get("email_status") != "FOUND": fails.append("no provider-verified email")
    elif dom and not (email.split("@")[-1] == dom or email.split("@")[-1].endswith("." + dom)): fails.append(f"email domain does not match {dom}")
    body = draft.get("body", "")
    first = re.sub(r"[^A-Za-z]", "", (draft.get("person_name") or "").split()[0]) if draft.get("person_name") else ""
    greet = re.match(r"\s*(?:Hi|Hello|Hey)\s+([A-Za-z]+)", body)
    if greet and first and greet.group(1).lower() != first.lower(): fails.append(f"greeting names {greet.group(1)} but the contact is {draft.get('person_name')}")
    if (draft.get("person_name") or "").count(" ") and re.search(r"\b[A-Z]\.$", draft.get("person_name", "")): warns.append("surname is truncated in the provider record: confirm the name before sending")
    for m in DATE_IN_TEXT.finditer(body):
        mon, day, yr = MONTHS.index(m.group(1).lower()) + 1, int(m.group(2)), int(m.group(3) or 0)
        sig_dates = [x.split("|")[1] for x in (draft.get("signal_list") or "").split(";") if x.count("|") >= 3]
        ok = any(d[5:7] == f"{mon:02d}" and d[8:10] == f"{day:02d}" and (not yr or d[:4] == str(yr)) for d in sig_dates)
        if not ok: fails.append(f"the date '{m.group(0)}' in the body is not among the dated sources (signal_list)")
    if re.search(r"\b(Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b", body): warns.append("a weekday is named: verify it against its source")
    if not (draft.get("fact_url") or "").startswith("http"):
        if not draft.get('fact_used') and re.search(r'capability source: https?://\S+', draft.get('draft_notes') or ''):
            warns.append('no dated account trigger; capability source recorded for human verification')
        else: fails.append("the hook has no source url")
    if draft.get("persona_status") != "VERIFIED": warns.append(f"contact is {draft.get('persona_status')}: confirm they are still in this role")
    if "PROPOSED OFFER" in (draft.get("draft_notes") or ""): warns.append("offer is a proposal a human has not approved")
    slug = ((draft.get("person_linkedin_url") or "").rstrip("/").split("/")[-1]).lower()
    toks = [re.sub(r"[^a-z]", "", x.lower()) for x in (draft.get("person_name") or "").split()]
    toks = [x for x in toks if len(x) > 2 and x not in ("cissp", "cgrc", "cism", "cisa", "phd", "mba")]
    if slug and toks and not any(x in slug for x in toks): fails.append(f"LinkedIn profile slug '{slug}' does not match the name {draft.get('person_name')}: possible wrong person")
    full = " ".join([draft.get("subject", ""), body, draft.get("followup_2_body", ""), draft.get("followup_3_body", "")])
    m = SPAM.search(full) or ALLCAPS.search(full)
    if m: fails.append(f"spam-risk wording in the sequence: '{m.group(0)}'")
    days = None
    for item in (draft.get("signal_list") or "").split(";"):
        parts = item.split("|")
        if len(parts) == 4 and parts[2] == draft.get("fact_url"):
            try: days = (datetime.date.today() - datetime.date.fromisoformat(parts[1])).days
            except ValueError: pass
    if days is not None and days > 30 and "hire_grc" in (draft.get("fact_url") or "") + (draft.get("draft_notes") or ""): warns.append(f"timing: the hiring post is {days} days old; hiring signals work best within about 7 days, so confirm the role is still open")
    elif days is not None and days > 60: warns.append(f"timing: the hook is {days} days old")
    if not sender: warns.append("no sender identity and opt-out line configured (runs/<id>/sender.json with name, company, address, optout_line): every commercial email needs them")
    if EU_UK_CA.search(draft.get("hq_location") or ""): warns.append("EU, UK or Canada contact: stricter consent rules; record the lawful basis and data source, and get counsel's view (checklist, not legal advice)")
    prior = earlier.get(email)
    if prior: warns.append(f"this person already has a draft in run {prior[0]} ('{prior[1]}'): do not send two first touches")
    verdict = "drop" if fails else ("needs edit" if warns else "send as is")
    return verdict, fails, warns

def main(run):
    run = pathlib.Path(run); drafts = [r for r in read(run / "06_drafts.csv") if r.get("draft_status") == "DRAFT"]
    blocked, earlier, sender = blocked_names(), earlier_drafts(run), sender_ok(run)
    lines = [f"# Pre-send check: {run.name}", "", f"Run {datetime.date.today().isoformat()}. {len(drafts)} draft(s) checked. Nothing was sent or edited.", ""]
    for d in drafts:
        v, fails, warns = check(d, blocked, earlier, sender)
        lines.append(f"## {d.get('company_name')} / {d.get('person_name') or '?'} (contact {d.get('contact_rank','1')}): {v.upper()}")
        lines += [f"- FAIL: {x}" for x in fails] + [f"- check: {x}" for x in warns] + ([] if fails or warns else ["- all local checks passed"])
        lines.append(""); print(f"{d.get('company_name')} #{d.get('contact_rank','1')}: {v}" + ("" if not fails else " (" + "; ".join(fails) + ")"))
    lines += ["## Checks NOT RUN (need a mailbox, calendar or CRM, so they are not marked as passed)"] + [f"- {x}" for x in NOT_RUN]
    (run / "presend_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
