#!/usr/bin/env python3
"""Stage 6, brain-grounded authoring mode. The agent WRITES the emails; this script only VALIDATES them and writes 06_drafts.csv.
Usage: author_copy.py runs/<id>            validate runs/<id>/06_copy.json and write 06_drafts.csv
       author_copy.py runs/<id> --check    re-validate the saved 06_drafts.csv after human or editorial edits

06_copy.json is a list, one item per prospect (a Tier A company and a contact rank):
  {domain, contact_rank (1-3, default 1), pattern_id, subject, body,
   hook (verified company fact retained as internal evidence, not recited in copy), hook_signal (a signal id in the row's scored signal_list),
   offer {deliverable (the sentence in the body that says what the recipient gets), seller_work, recipient_effort, status ('approved' or 'proposed'), source_ref},
   value_statement (internal supported buyer outcome from positioning.md; no forced seller name or body sentence),
   risks (one sentence: why this may be a bad fit or bad timing),
   angle {pillar, why_it_matters}, context_used [brain files and company pages actually read],
   proof (optional) {customer, figure}}      # only from the proof table in brain/context/positioning.md
   followups [{touch: 2, subject, body, pillar}, {touch: 3, subject, body, pillar}]   # touch 2 leans on a different pillar than the first email   # the three-email sequence from the killer-cold-emails skill
  or {domain, contact_rank, no_draft_reason}   # the agent chose not to write one
The script never invents copy and never decides the angle. A passing draft is still not a good draft; a human reviews every one."""
import argparse, csv, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/outreach')); sys.path.insert(0, str(ROOT / 'scripts/signals'))
from pattern_rules import PATTERNS
from brain_lists import signal_table

PERSON_FIELDS = 'persona_status persona_role person_name title role_start employment_sources person_linkedin_url email email_source email_status verification_notes'.split()
ADDS = 'subject body fact_used fact_url draft_status no_draft_reason contact_rank draft_notes followup_2_subject followup_2_body followup_3_subject followup_3_body'.split()
FIRST_TOUCH = {k for k, v in PATTERNS.items() if v[0] == 'first' and k not in ('benchmark', 'conditional_fit', 'subject_message', 'tag_permission')}
BRAND = json.loads((ROOT / 'brain/company.json').read_text(encoding='utf-8'))['brand']  # the company whose brain this is (brain/company.json); the email must say who is writing and what they do for the reader
NEEDS_PROOF = {'straight_middle', 'result_first'}
EMAIL_SKILL_CONTEXT = (
    'brain/skills/killer-cold-emails/SKILL.md',
    'brain/skills/killer-cold-emails/references/carousel-patterns.md',
    'brain/skills/killer-cold-emails/references/50000-email-experiment.md',
    'brain/skills/killer-cold-emails/references/demonstration-activation-promotion.md',
    'brain/skills/killer-cold-emails/references/what-good-cold-email-copy-looks-like.md',
)
SENSITIVE = re.compile(r'\b(lawsuit|sues?|sued|suing|attorney general|investigations?|fined|penalt(?:y|ies)|settlement|breach(?:ed|es)?|layoffs?|laid off|bankrupt\w*|indict\w*)\b', re.I)
SCRAPER = re.compile(r'\b(assets?|cname|dns|javascript|scripts?|html|iframe|footer|badge|fingerprint|scrape[dr]?|served with)\b', re.I)
LINKS = re.compile(r'https?://|www\.|\[[^\]]+\]\([^)]+\)|\b(?:[a-z0-9-]+\.)+(?:com|io|co|net|org|app|ai|dev|bank|cloud|so|us|uk)\b', re.I)
NUMBER_OK = re.compile(r'\b(?:soc ?2|iso ?(?:27001|42001|27701)|nist|dora|hipaa|gdpr|pci(?: dss)?(?: ?4\.0)?|fedramp|nis ?2|cmmc)\b', re.I)


def banned_terms():
    text = (ROOT / 'brain/context/voice.md').read_text(encoding='utf-8')
    section = text.split('## Banned', 1)[1].split('##', 1)[0]
    return re.findall(r'"([^"]+)"', section) + ['—']


def proof_table():
    """{customer: result text} from the published proof-point table in positioning.md."""
    out = {}
    for line in (ROOT / 'brain/context/positioning.md').read_text(encoding='utf-8').splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if line.startswith('|') and len(cells) >= 3 and cells[0] not in ('Customer', '---', 'Use case'):
            out[cells[0].lower()] = cells[1]
    return out


def approved_offers(run):
    path = Path(run) / 'outreach_offer.json'
    if not path.exists(): return []
    data = json.loads(path.read_text(encoding='utf-8'))
    return [o for o in (data if isinstance(data, list) else [data]) if isinstance(o, dict) and o.get('approved') is True]


def sentences(text):
    return [s for s in re.split(r'(?<=[.?!])\s+', text.strip()) if s]


def read_csv(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        r = csv.DictReader(f)
        return r.fieldnames or [], list(r)


def scored_signals(row):
    return {p[0]: p for p in (x.split('|') for x in (row.get('signal_list') or '').split(';') if x) if len(p) == 4}


def problems(item, row, contact, offers=None, check_followups=True):
    errs = []
    if row.get('own_product_tech') or 'EXCLUDED' in (row.get('tier_reason') or '').upper(): errs.append('excluded account; never draft outreach')
    if contact.get('persona_status') != 'VERIFIED': errs.append('contact must be VERIFIED')
    subject, body, hook = item.get('subject', ''), item.get('body', ''), (item.get('hook') or '').strip()
    pattern = item.get('pattern_id', '')
    if pattern not in FIRST_TOUCH: errs.append(f'pattern_id must be one of {sorted(FIRST_TOUCH)}')
    if not subject or len(subject.split()) > 5: errs.append('subject must have 1-5 words')
    if subject != subject.lower(): errs.append('subject must be lowercase')
    if re.match(r'^\s*(?:re|fw|fwd)\s*:', subject, re.I):
        errs.append('first-touch subject must not imply a previous thread')
    if ' '.join(subject.lower().split()).rstrip('?!.,') == 'quick question':
        errs.append('first-touch subject must name the workflow or offer instead of quick question')
    n = len(body.split())
    if not 1 <= n <= 50: errs.append(f'body has {n} words; need 1-50; never pad short copy')
    text = subject + ' ' + body
    if LINKS.search(text): errs.append('no links, hostnames or domains in email copy')
    for t in banned_terms():
        if t.casefold() in text.casefold(): errs.append(f'banned phrase: {t}')
    if '\n' in subject or re.search(r'[<>]', text): errs.append('plain text only')
    expected_q = PATTERNS[pattern][2] if pattern in PATTERNS else 1
    if body.count('?') != expected_q: errs.append(f'pattern {pattern} needs exactly {expected_q} question(s), body has {body.count("?")}')
    if re.search(r'\b(book|schedule)\b.{0,30}\b(call|meeting|demo)\b|\b(?:15|30)[ -]minute\b', body, re.I): errs.append('no meeting ask in a first touch')
    if re.search(r'\b(guaranteed?|risk.free|free audit|free trial|free assessment)\b', body, re.I): errs.append('no guarantees or free-service offers unless a human approved one')
    sigs = scored_signals(row); sid = item.get('hook_signal', '')
    if sid and sid not in sigs: errs.append(f'hook_signal {sid!r} is not among this account\'s scored signals {sorted(sigs)}')
    if not sid and not (item.get('offer') or {}).get('source_ref'):
        errs.append('without a scored trigger, offer.source_ref must support the buyer-relevant capability')
    if hook and SENSITIVE.search(hook): errs.append('hook is legal, enforcement, breach or layoff news: never open on it; pick another hook')
    if hook and (SCRAPER.search(hook) or LINKS.search(hook)): errs.append('hook reads like scraper output or contains a hostname: rewrite in plain English')
    if SENSITIVE.search(body): errs.append('body mentions legal, enforcement, breach or layoff news')
    offer = item.get('offer') or {}
    deliverable = (offer.get('deliverable') or '').strip()
    if not deliverable: errs.append('offer.deliverable is required: lead with what the recipient gets (killer-cold-emails)')
    else:
        for k in ('seller_work', 'recipient_effort'):
            if not (offer.get(k) or '').strip(): errs.append(f'offer.{k} is required (what we do, what they must provide)')
        if offer.get('status') not in ('approved', 'proposed'): errs.append("offer.status must be 'approved' or 'proposed'")
        elif offer['status'] == 'approved' and offers is not None and not any(deliverable.rstrip('.!?') in (o.get('offer') or '') for o in offers): errs.append('offer.status is approved but no approved offer in outreach_offer.json contains this deliverable')
    value = (item.get('value_statement') or '').strip()
    if not value: errs.append('value_statement is required as internal evidence of the supported buyer outcome')
    elif LINKS.search(value) or re.search(r'\b(leading|best[- ]in[- ]class|#1|number one|world[- ]class|revolution\w*|cutting[- ]edge)\b', value, re.I): errs.append('value_statement must be plain and free of hype')
    if not (item.get('risks') or '').strip(): errs.append('risks is required: one sentence on why this might be a bad fit or bad timing (account-research-brief habit, prosyo MIT)')
    angle = item.get('angle') or {}
    if not (angle.get('pillar') and angle.get('why_it_matters')): errs.append('angle needs pillar (a positioning pillar or use case) and why_it_matters (the recipient\'s job problem)')
    ctx = ' '.join(item.get('context_used') or []).lower()
    if 'positioning' not in ctx or 'persona' not in ctx and 'personas/' not in ctx: errs.append('context_used must list positioning.md and the contact\'s persona file')
    cited_context = {str(p).replace('\\', '/').removeprefix('./').casefold() for p in item.get('context_used') or []}
    for path in EMAIL_SKILL_CONTEXT:
        if path.casefold() not in cited_context:
            errs.append(f'context_used must list required email skill source: {path}; read and apply it before drafting')
    allowed = hook + ' '
    proof = item.get('proof')
    if proof:
        table = proof_table(); cust = (proof.get('customer') or '').lower(); fig = proof.get('figure') or ''
        if cust not in table: errs.append(f'proof customer {proof.get("customer")!r} is not in the positioning.md proof table')
        elif fig not in table[cust]: errs.append(f'proof figure {fig!r} is not in that customer\'s published result: {table[cust]!r}')
        elif fig not in body: errs.append('proof figure must appear in the body')
        allowed += fig
    elif pattern in NEEDS_PROOF: errs.append(f'pattern {pattern} needs a proof point from positioning.md')
    stripped = NUMBER_OK.sub(' ', body)
    for num in re.findall(r'\d[\d,.]*', stripped):
        if num not in allowed and num.strip('.,') not in allowed: errs.append(f'unsupported number {num!r}: only the hook, a published proof figure or a framework name may carry digits')
    if contact.get('email_status') != 'FOUND' or not contact.get('email'): errs.append('contact has no provider email')
    if check_followups: errs += followup_problems(item)
    return errs


def followup_problems(item):
    """Short standalone follow-ups; research and seller name remain internal, not forced into copy."""
    errs, first = [], item.get('body', '')
    by_touch = {f.get('touch'): f for f in (item.get('followups') or []) if isinstance(f, dict)}
    if set(by_touch) != {2, 3}: return ['followups must contain exactly touch 2 and touch 3']
    first_sents = {s.strip().lower() for s in sentences(first)}
    for touch in (2, 3):
        f = by_touch[touch]; subject, body = f.get('subject', ''), f.get('body', ''); where = f'touch {touch}'
        if not subject or len(subject.split()) > 5 or subject != subject.lower(): errs.append(f'{where}: subject must be 1-5 lowercase words')
        if not 1 <= len(body.split()) <= 50: errs.append(f'{where}: body has {len(body.split())} words; need 1-50; never pad short copy')
        text = subject + ' ' + body
        if LINKS.search(text): errs.append(f'{where}: no links or domains')
        for term in banned_terms():
            if term.casefold() in text.casefold(): errs.append(f'{where}: banned phrase {term}')
        if re.search(r'\b(book|schedule)\b.{0,30}\b(call|meeting|demo)\b|\b(?:15|30)[ -]minute\b', body, re.I): errs.append(f'{where}: no meeting ask')
        if re.search(r'\b(guaranteed?|risk.free|free audit|free trial|free assessment|free)\b', body, re.I): errs.append(f'{where}: no free or guaranteed claims')
        if re.search(r'\b(last chance|running out of time|urgent|only \d+|expires?|don.t miss|act now|final reminder|ignored|haven.t heard|no response)\b', body, re.I): errs.append(f'{where}: no pressure, guilt or invented urgency')
        if SENSITIVE.search(body): errs.append(f'{where}: no legal, enforcement, breach or layoff news')
        if body.count('?') != 1: errs.append(f'{where}: exactly one question (the easy reply)')
        if sum(s.strip().lower() in first_sents for s in sentences(body)) > 1: errs.append(f'{where}: repeats the first email; restate the value more concisely or add a materially different benefit')
        for num in re.findall(r'\d[\d,.]*', NUMBER_OK.sub(' ', body)):
            if num not in (item.get('hook', '') + ' ' + (item.get('proof') or {}).get('figure', '') + ' ' + first): errs.append(f'{where}: unsupported number {num!r}')
    def pillar_name(s): return re.split(r'[:(]', (s or '').strip().lower())[0].strip()
    first_pillar = pillar_name((item.get('angle') or {}).get('pillar'))
    for touch in (2, 3):
        if not (by_touch[touch].get('pillar') or '').strip(): errs.append(f'touch {touch}: name the pillar or use case it leans on (pillar)')
    if pillar_name(by_touch[2].get('pillar')) and pillar_name(by_touch[2].get('pillar')) == first_pillar:
        errs.append('touch 2 must bring a different benefit (pillar) than the first email: change the value prop between emails (idea from ColdIQ cold-email guidance)')
    if not re.search(r'\b(final|last)\b', by_touch[3].get('body', ''), re.I): errs.append('touch 3 must say plainly that it is the final email about this offer')
    return errs


def notes_for(item, contact, row):
    bits = [f"pattern {item.get('pattern_id')}", f"angle: {(item.get('angle') or {}).get('pillar')}: {(item.get('angle') or {}).get('why_it_matters')}",
            f"hook signal {item.get('hook_signal')}", 'context: ' + ', '.join(item.get('context_used') or [])]
    bits.append('capability source: ' + ((item.get('offer') or {}).get('source_ref') or ''))
    if (item.get('offer') or {}).get('status') == 'proposed': bits.append('PROPOSED OFFER, not yet approved by a human: confirm ' + BRAND + ' can deliver it (' + (item['offer'].get('seller_work') or '') + ') before any send')
    if (item.get('risks') or '').strip(): bits.append('risk: ' + item['risks'].strip())
    if item.get('proof'): bits.append(f"uses published {BRAND} proof ({item['proof'].get('customer')}): needs customer-marketing approval before any send")
    if contact.get('persona_status') != 'VERIFIED': bits.append(f"contact is {contact.get('persona_status')}: confirm employment before sending")
    if (contact.get('persona_role') or '') == 'SECONDARY': bits.append('secondary buyer role')
    return ' | '.join(bits)


def build(run):
    run = Path(run)
    fields, rows = read_csv(run / '05_scored.csv')
    contacts = {}
    if (run / '04_contacts.csv').exists():
        for c in read_csv(run / '04_contacts.csv')[1]:
            contacts[((c.get('domain') or '').lower(), c.get('contact_rank') or '1')] = c
    copy = json.loads((run / '06_copy.json').read_text(encoding='utf-8')) if (run / '06_copy.json').exists() else []
    by_key = {((i.get('domain') or '').lower(), str(i.get('contact_rank') or 1)): i for i in copy}
    out, seen = [], set()
    for row in rows:
        dom = (row.get('canonical_domain') or row.get('domain') or '').lower()
        ranks = sorted({k[1] for k in by_key if k[0] == dom} | {k[1] for k in contacts if k[0] == dom} | {'1'})
        for rank in ranks:
            seen.add((dom, rank))
            r = dict(row)
            missing_contact = rank != '1' and (dom, rank) not in contacts
            if rank != '1':  # contacts 2 and 3 come from 04_contacts.csv; rank 1 is the lead already on the scored row
                r.update({k: contacts.get((dom, rank), {}).get(k, '') for k in PERSON_FIELDS})
            r.update(contact_rank=rank, subject='', body='', fact_used='', fact_url='', draft_status='NO_DRAFT', no_draft_reason='', draft_notes='')
            item = by_key.get((dom, rank))
            if row.get('own_product_tech') or 'EXCLUDED' in (row.get('tier_reason') or '').upper(): r['no_draft_reason'] = 'excluded account; never draft outreach'
            elif r.get('persona_status') != 'VERIFIED': r['no_draft_reason'] = 'contact is not VERIFIED; confirm relevant current employment and provider email'
            elif missing_contact: r['no_draft_reason'] = f'no contact with rank {rank} in 04_contacts.csv'
            elif not item: r['no_draft_reason'] = 'no copy authored for this prospect'
            elif item.get('no_draft_reason'): r['no_draft_reason'] = item['no_draft_reason']
            else:
                errs = problems(item, row, r, approved_offers(run))
                if errs: r['no_draft_reason'] = 'copy rejected: ' + '; '.join(errs)
                else:
                    sig = scored_signals(row).get(item.get('hook_signal'), [])
                    fu = {f['touch']: f for f in item['followups']}
                    r.update(followup_2_subject=fu[2]['subject'], followup_2_body=fu[2]['body'], followup_3_subject=fu[3]['subject'], followup_3_body=fu[3]['body'])
                    r.update(subject=item['subject'], body=item['body'], fact_used=item.get('hook',''), fact_url=sig[2] if sig else '', draft_status='DRAFT', draft_notes=notes_for(item, r, row))
            out.append(r)
    for key in set(by_key) - seen:
        print(f'WARNING: copy for {key} matches no scored prospect; ignored')
    cols = fields + [c for c in ADDS if c not in fields]
    cols += [k for r in out for k in r if k not in cols]
    with open(run / '06_drafts.csv', 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(out)
    drafted = sum(r['draft_status'] == 'DRAFT' for r in out)
    summary = f'Outreach (brain-grounded authoring) {len(rows)} accounts; {len(out)} contact rows across all tiers; DRAFT {drafted}, NO_DRAFT {len(out) - drafted}; structural checks passed; editorial and source review by a human still required'
    with open(run / 'run.log.md', 'a', encoding='utf-8') as f: f.write('\n' + summary + '\n')
    print(summary)
    for r in out:
        if r['draft_status'] == 'NO_DRAFT': print(f"  NO_DRAFT {r.get('company_name')} #{r['contact_rank']}: {r['no_draft_reason']}")
    return out


def check(run):
    run = Path(run)
    _, drafts = read_csv(run / '06_drafts.csv')
    _, rows = read_csv(run / '05_scored.csv')
    scored = {(r.get('canonical_domain') or r.get('domain') or '').lower(): r for r in rows}
    copy = {((i.get('domain') or '').lower(), str(i.get('contact_rank') or 1)): i for i in json.loads((run / '06_copy.json').read_text())} if (run / '06_copy.json').exists() else {}
    errs = []
    for i, d in enumerate(drafts, 2):
        dom = (d.get('canonical_domain') or d.get('domain') or '').lower()
        if d.get('draft_status') != 'DRAFT':
            if not d.get('no_draft_reason') or d.get('subject') or d.get('body'): errs.append(f'row {i}: NO_DRAFT needs a reason and empty subject/body')
            continue
        item = dict(copy.get((dom, d.get('contact_rank') or '1'), {}), subject=d['subject'], body=d['body'])
        item['followups'] = [dict(f, subject=d.get(f"followup_{f['touch']}_subject", ''), body=d.get(f"followup_{f['touch']}_body", '')) for f in (item.get('followups') or [{'touch': 2}, {'touch': 3}])]
        item['hook'] = item.get('hook') or d.get('fact_used', '')
        errs += [f'row {i} ({d.get("company_name")} #{d.get("contact_rank")}): {e}' for e in problems(item, scored.get(dom, d), d, approved_offers(run))]
    return errs


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument('run'); ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if a.check:
        e = check(a.run); print('\n'.join(e) if e else 'Structural checks passed; editorial and source review still required.'); sys.exit(bool(e))
    build(a.run)
