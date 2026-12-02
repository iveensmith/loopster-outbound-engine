"""Stage 6: local, source-bound drafts only. Usage: draft_outreach.py runs/ID"""
import argparse
import collections
import json
from decimal import Decimal, InvalidOperation
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/scoring'))
from score_accounts import exclusion, read_csv, write_csv, log, signal_table
from pattern_rules import PATTERNS, pattern_problems

ADDS = 'subject body fact_used fact_url draft_status no_draft_reason'.split()
# Hypotheses and questions, never additional assertions about the recipient.
ANGLES = {
    'hire_gtm_engineer': ('Data stack for new seat', 'A new GTM builder often inherits a credit budget and row limits.', 'Who decides the data stack for that seat?'),
    'hiring_burst': ('Staffing outbound', 'A hiring wave in GTM roles often means the stack is being chosen now.', 'Is the data stack part of that plan?'),
    'new_leader': ('Reviewing the outbound stack', 'A new growth or RevOps leader often reviews tools in the first months.', 'Is data cost part of that review?'),
    'funding': ('First outbound build', 'Fresh funding can mean the first real outbound budget.', 'How are you planning the data side of outbound?'),
    'new_offering': ('Stack for a new service', 'A new GTM service can mean a fresh stack choice.', 'Have you picked the data tool for it yet?'),
    'client_growth': ('Data cost per client', 'More clients can mean data cost grows with every new client.', 'How is data cost tracking per client today?'),
    'credit_pain': ('Credit costs', 'Per-credit data can squeeze margin as lists grow.', 'Would a flat data cost change your margins?'),
    'tool_change': ('Changing the data tool', 'A tool change is a natural time to compare data cost models.', 'What is driving the change?'),
    'competitor_change': ('Pricing change at your tool', 'A pricing or limit change can reopen the tool decision.', 'Has the change affected your plan?'),
    'gtm_content': ('Build content', 'Publishing build content often means workflows are productised.', 'Do you reuse those workflows across clients?'),
    'conference': ('Event follow-up', 'Event season often brings new list-building work.', 'Is list building part of the follow-up?'),
    'acquisition': ('Stack consolidation', 'An acquisition can mean two data stacks to merge.', 'How are you planning to consolidate data tools?'),
    'tool_in_job': ('Data tooling', 'A named tool in a posting can mean a per-credit bill that grows with volume.', 'How is that bill tracking as volume grows?'),
    'clay_user': ('Credit-based tooling', 'Two credit meters can make costs hard to predict as lists grow.', 'How predictable is that bill month to month?'),
    'sender_stack': ('Feeding the sender', 'A sending stack needs a steady supply of verified contacts.', 'Where do the verified contacts come from today?'),
    'mcp_builder': ('Building in code', 'Code-first teams often hit UI and row limits.', 'Do row limits ever slow your builds?'),
    'multi_client': ('Running many clients', 'Many clients can mean many separate data bills.', 'Do clients share one data budget?'),
    'data_margin': ('Data inside the price', 'Per-lead pricing makes every data credit a margin cost.', 'How do you track data cost per booked meeting?'),
    'clay_legacy_plan': ('Legacy Clay plan', 'Any plan change can trigger a forced move to the new pricing.', 'Does a plan change worry you?'),
    'clay_community_question': ('Managing credit costs', 'Credit and action costs can be hard to forecast across clients.', 'How do you forecast those costs today?'),
    'clay_partner_outbound': ('Clay partner outbound work', 'Partner agencies often run many client tables.', 'How many client tables do you run?'),
    'scripts_off_clay': ('Building around Clay', 'Code-first builders often move heavy steps into scripts.', 'Which steps run in scripts today?'),
    'quality_guarantee': ('Data behind guarantees', 'A meeting guarantee puts data quality on your margin.', 'How do you keep bounce rates down?'),
    'directory_listing': ('Active operator', 'Listed operators often run several client programs.', 'How many clients do you run at once?'),
}


def banned_terms():
    text = (ROOT / 'brain/context/voice.md').read_text(encoding='utf-8')
    section = text.split('## Banned', 1)[1].split('##', 1)[0]
    return re.findall(r'"([^"]+)"', section) + ['\u2014']


def check_draft(row, offer=None):
    errors = []
    subject, body = row.get('subject', ''), row.get('body', '')
    if not subject or len(subject.split()) >= 6:
        errors.append('subject must have 1-5 words')
    if subject != subject.lower():
        errors.append('subject must be lowercase')
    if not 40 <= len(body.split()) <= 80:
        errors.append('body must have 40-80 words (killer-cold-emails)')
    text = subject + ' ' + body
    if re.search(r'https?://|www\.|\[[^\]]+\]\([^)]+\)|\b(?:[a-z0-9-]+\.)+[a-z]{2,}(?:/\S*)?', text, re.I):
        errors.append('no links in email copy; keep sources in run metadata')
    for term in banned_terms():
        if term.casefold() in text.casefold():
            errors.append(f'banned phrase: {term}')
    question_led = isinstance(offer, dict) and offer.get('style') == 'question_proof'
    expected_questions = 2 if question_led else 1
    pattern_mode = isinstance(offer, dict) and offer.get('style') == 'pattern'
    if pattern_mode and offer.get('pattern_id') in PATTERNS:
        expected_questions = PATTERNS[offer['pattern_id']][2]
    if body.count('?') != expected_questions:
        errors.append('expected outcome question and permission question' if question_led else f'expected {expected_questions} questions for pattern' if pattern_mode else 'expected one question')
    if '\n' in subject or '\r' in subject or any(x in body for x in ('<', '>')):
        errors.append('plain text required')
    if row.get('fact_used') != row.get('observed_fact') or row.get('fact_url') != row.get('observed_fact_url'):
        errors.append('fact provenance changed')
    fact = row.get('observed_fact', '')
    if not fact or fact.rstrip('.!') + '.' not in body:
        errors.append('body must include the supplied observed fact unchanged')
    if offer is not None:
        errors.extend(offer_problems(offer, row))
    if isinstance(offer, dict):
        components = ('offer', 'cta') if pattern_mode else ('offer', 'seller_work', 'recipient_effort', 'cta')
        for key in components:
            if offer.get(key) and offer[key] not in body:
                errors.append(f'missing confirmed offer component: {key}')
        if pattern_mode:
            for key in ('proof', 'benchmark', 'asset'):
                evidence = offer.get(key)
                if isinstance(evidence, dict) and evidence.get('statement') and evidence['statement'] not in body:
                    errors.append(f'approved {key} claim changed or missing')
            conditions = offer.get('conditions', [])
            for condition in conditions if isinstance(conditions, list) else []:
                if condition not in body:
                    errors.append('approved fit condition missing')
        elif not proof_problems(offer):
            proof = proof_sentence(offer.get('proof'))
            if proof and proof not in body:
                errors.append('proof figures or attribution changed')
            opening = offer.get('opening_question') if question_led else proof if offer.get('style') == 'proof_led' else offer.get('offer')
            if opening and not body.startswith(opening):
                errors.append('lead with approved outcome question' if question_led else 'lead with approved proof' if offer.get('style') == 'proof_led' else 'lead with what the recipient gets')
    if re.search(r'\b(book|schedule)\b.{0,30}\b(call|meeting|demo)\b|\b(?:15|30)[ -]minute\b', body, re.I):
        errors.append('no meeting ask in first touch')
    if re.search(r'\b(guaranteed?|risk.free|free audit|free trial)\b', body, re.I):
        errors.append('unsupported guarantee or commercial offer; human review required')
    return errors


def offer_problems(offer, row):
    if not isinstance(offer, dict) or offer.get('approved') is not True:
        return ['missing human-confirmed offer; supply outreach_offer.json']
    errors = []
    if offer.get('style', 'offer_led') not in ('offer_led', 'proof_led', 'question_proof', 'pattern'):
        errors.append('unsupported outreach style')
    if offer.get('style') == 'question_proof':
        opener = offer.get('opening_question')
        if not isinstance(opener, str) or not opener.strip().endswith('?') or opener.count('?') != 1:
            errors.append('question_proof requires one approved opening_question')
    errors.extend(proof_problems(offer))
    if offer.get('style') == 'pattern':
        errors.extend(pattern_problems(offer))
    for key in ('offer', 'seller_work', 'recipient_effort', 'cta', 'source_ref'):
        if not isinstance(offer.get(key), str) or not offer[key].strip():
            errors.append(f'confirmed offer missing {key}')
    for key, value in (('signal_ids', row.get('observed_fact_signal')), ('persona_roles', row.get('persona_role'))):
        if not isinstance(offer.get(key), list) or value not in offer[key]:
            errors.append(f'confirmed offer does not cover {key}={value}')
    return errors


def proof_problems(offer):
    proof = offer.get('proof')
    if proof is None and offer.get('style') not in ('proof_led', 'question_proof'):
        return []
    if not isinstance(proof, dict) or proof.get('approved') is not True:
        return ['proof-led copy requires a human-confirmed result, not example numbers']
    errors = []
    if proof.get('kind') == 'case_study':
        for key in ('statement', 'source_ref', 'relevance'):
            if not isinstance(proof.get(key), str) or not proof[key].strip():
                errors.append(f'confirmed case study missing {key}')
        return errors
    for key in ('customer', 'timeframe', 'qualification', 'source_ref'):
        if not isinstance(proof.get(key), str) or not proof[key].strip():
            errors.append(f'confirmed proof missing {key}')
    for key in ('qualified_contacts', 'opportunities'):
        if type(proof.get(key)) is not int or proof[key] < 0:
            errors.append(f'proof {key} must be a nonnegative integer')
    if type(proof.get('qualified_contacts')) is int and type(proof.get('opportunities')) is int and proof['opportunities'] > proof['qualified_contacts']:
        errors.append('opportunities cannot exceed contacts in this proof cohort')
    try:
        amount = Decimal(str(proof.get('revenue_amount')))
        if not amount.is_finite() or amount < 0:
            raise InvalidOperation
    except InvalidOperation:
        errors.append('proof revenue_amount must be a finite nonnegative number')
    if proof.get('revenue_type') not in ('closed_won_revenue', 'pipeline_value'):
        errors.append('proof must distinguish closed_won_revenue from pipeline_value')
    if not re.fullmatch(r'[A-Z]{3}', str(proof.get('currency', ''))):
        errors.append('proof requires a three-letter currency code')
    return errors


def proof_sentence(proof):
    if proof is None:
        return ''
    if proof.get('kind') == 'case_study':
        return proof['statement']
    label = 'closed-won revenue' if proof['revenue_type'] == 'closed_won_revenue' else 'pipeline value'
    amount = format(Decimal(str(proof['revenue_amount'])), ',f')
    return (f'We helped {proof["customer"]} reach {proof["qualified_contacts"]} qualified ICP contacts '
            f'({proof["qualification"]}) in {proof["timeframe"]}, resulting in {proof["opportunities"]} '
            f'opportunities and {proof["currency"]} {amount} in {label}.')


def load_offer(run):
    path = Path(run) / 'outreach_offer.json'
    return json.loads(path.read_text(encoding='utf-8')) if path.exists() else None


def choose_offer(offers, row):
    """outreach_offer.json may hold one offer or a list. Pick the APPROVED offer whose signal_ids and persona_roles cover this row;
    if none covers it, return the first approved offer so offer_problems() reports exactly why. Unapproved offers are never picked."""
    if not isinstance(offers, list):
        return offers
    approved = [o for o in offers if isinstance(o, dict) and o.get('approved') is True]
    for o in approved:
        if row.get('observed_fact_signal') in (o.get('signal_ids') or []) and row.get('persona_role') in (o.get('persona_roles') or []):
            return o
    return approved[0] if approved else (offers[0] if offers else None)


def fact_problem(row):
    fact = row.get('observed_fact', '').strip()
    if not fact:
        return 'missing observed fact'
    if len(fact.split()) < 5 or re.search(r'\b(unverified|unknown|maybe|rumou?r|TODO)\b', fact, re.I):
        return 'weak or unverified observed fact; human research required'
    if re.search(r'\b(assets?|cname|dns|javascript|scripts?|html|iframe|footer|badge|fingerprint|scrape[dr]?|served with)\b', fact, re.I):
        return 'observed fact reads like scraper output; stage 3 must rewrite it in plain English'
    if re.search(r'https?://|www\.|\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:com|io|co|net|org|app|ai|dev|bank|cloud|so|us|uk)\b', fact, re.I):
        return 'observed fact contains a URL or hostname; stage 3 must remove it (the source belongs in observed_fact_url)'
    if any(c in fact for c in ('\n', '\r', '?')):
        return 'observed fact must be one declarative sentence'
    url = row.get('observed_fact_url', '').strip()
    parsed = urlsplit(url)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname:
        return 'missing or invalid source URL'
    signal = row.get('observed_fact_signal', '')
    if signal not in ANGLES:
        return 'unknown observed_fact_signal; no supported Play'
    if signal_table().get(signal, {}).get('type') != 'trigger':
        return f'observed fact ({signal}) is context, not a dated why-now trigger; stage 3 must use a trigger signal as the fact, or the account waits'
    scored = [x.split('|') for x in row.get('signal_list', '').split(';') if x]
    if not any(len(x) == 4 and x[0] == signal and x[2] == url for x in scored):
        return 'fact signal and URL not present together in scored signal_list'
    return ''


def draft_row(row, offer=None):
    if row.get('tier') != 'A':
        return None
    offer = choose_offer(offer, row)
    r = dict(row)
    r.update(dict.fromkeys(ADDS, ''))
    reason = exclusion(row)
    if reason:
        reason = 'EXCLUDED: ' + reason
    elif row.get('persona_status') != 'VERIFIED':
        reason = 'persona is not VERIFIED'
    elif not row.get('email', '').strip() or row.get('email_status') != 'FOUND' or not re.fullmatch(r'(clay|sumble|apollo|firecrawl(:[a-z0-9_-]+)?|treg:[a-z0-9_-]+)', row.get('email_source', '')):
        reason = 'VERIFIED persona has no provider email; rerun stage 4'
    else:
        reason = fact_problem(row)
    if not reason:
        reason = '; '.join(offer_problems(offer, row))
    if not reason:
        subject = offer.get('subject') or ANGLES[row['observed_fact_signal']][0]
        fact = row['observed_fact']
        proof = proof_sentence(offer.get('proof'))
        opening = [proof, offer['offer']] if offer.get('style') == 'proof_led' else [offer['offer'], proof]
        if offer.get('style') == 'question_proof':
            opening = [offer['opening_question'], proof, offer['offer']]
        body = ' '.join(x for x in opening + [fact.rstrip('.!') + '.', offer['seller_work'], offer['recipient_effort'], offer['cta']] if x)
        if offer.get('style') == 'pattern':
            subject, body = offer['authored_subject'], offer['authored_body']
        r.update(subject=subject.lower(), body=body, fact_used=fact, fact_url=row['observed_fact_url'])
        reason = '; '.join(check_draft(r, offer))
    if reason:
        r.update(subject='', body='', fact_used='', fact_url='', draft_status='NO_DRAFT', no_draft_reason=reason)
    else:
        r['draft_status'] = 'DRAFT'
    return r


def run_stage(run):
    run = Path(run)
    fields, rows = read_csv(run / '05_scored.csv', ['tier', 'persona_status', 'observed_fact', 'observed_fact_signal', 'observed_fact_url', 'signal_list'])
    offer = load_offer(run)
    drafts = [r for row in rows if (r := draft_row(row, offer)) is not None]
    write_csv(run / '06_drafts.csv', fields, drafts, ADDS)
    summary = f'Outreach {len(rows)} in/{len(drafts)} Tier A out; skipped {len(rows) - len(drafts)} non-A; {dict(collections.Counter(r["draft_status"] for r in drafts))}; structural checks passed; killer-cold-emails editorial review and source truth require human review'
    log(run, summary)
    print(summary)
    return drafts


def check_file(path):
    """Recheck saved drafts after editorial changes; nonzero CLI exit on errors."""
    _, rows = read_csv(path, ADDS + ['tier', 'persona_status', 'observed_fact'])
    errors = []
    offer = load_offer(Path(path).parent)
    for i, row in enumerate(rows, 2):
        issues = []
        if row['tier'] != 'A':
            issues.append('non-A row in outreach output')
        if row['draft_status'] == 'DRAFT':
            issues += check_draft(row, choose_offer(offer, row))
            if draft_row(row, offer)['draft_status'] != 'DRAFT':
                issues.append('draft fails eligibility or evidence gate')
        elif row['draft_status'] == 'NO_DRAFT':
            if not row['no_draft_reason'] or row['subject'] or row['body']:
                issues.append('NO_DRAFT requires reason and empty subject/body')
        else:
            issues.append('invalid draft_status')
        errors.extend(f'row {i}: {issue}' for issue in issues)
    return errors


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    parser.add_argument('--check', action='store_true', help='Validate existing 06_drafts.csv after editorial review, without rewriting it')
    args = parser.parse_args()
    if args.check:
        errors = check_file(Path(args.run) / '06_drafts.csv')
        print('\n'.join(errors) if errors else 'Structural checks passed; editorial and source review still required.')
        sys.exit(bool(errors))
    run_stage(args.run)
