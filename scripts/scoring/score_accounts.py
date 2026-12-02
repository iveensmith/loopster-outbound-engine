"""Deterministic stage 5. Usage: python scripts/scoring/score_accounts.py runs/ID"""
import argparse
import collections
import csv
import datetime
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/signals'))
from brain_lists import signal_table, why_now  # noqa: E402
ADDS = 'fit_score signal_points persona_points total tier tier_reason'.split()


def norm(value):
    return re.sub(r'[^a-z0-9]+', ' ', value.lower()).strip()


def icp_lists():
    """Industry aliases and geo countries come from brain/context/icp.md, never from this file."""
    text = (ROOT / 'brain/context/icp.md').read_text(encoding='utf-8')
    ind = re.search(r'core = (.+?); adjacent = (.+?)\. Others', text, re.S)
    geo = re.search(r'Geo must name a country: (.+?)\. City-only', text, re.S)
    if not ind or not geo:
        raise ValueError('icp.md: industry aliases or geo country lists not found in the expected format')
    split = lambda value, sep: {norm(x) for x in value.split(sep) if norm(x)}
    tiers = []
    for part in geo.group(1).split(';'):
        names, points = part.strip().rsplit(' ', 1)
        if int(points) > 0:  # the 'unknown/other 0' entry is a default, not a country list
            tiers.append((int(points), split(names, '/')))
    return split(ind.group(1), ','), split(ind.group(2), ','), sorted(tiers, reverse=True)


def size_rules():
    """Size bands from icp.md ('Size 5-50 earns 15; 2-4 or 51-200 earns 11; other known sizes earn 5; unknown earns 0; under 2 excluded')."""
    text = (ROOT / 'brain/context/icp.md').read_text(encoding='utf-8')
    m = re.search(r'Size (.+?) earns 15; (.+?) earns 11; other known sizes earn 5; unknown earns 0; under (\d+) excluded', text, re.S)
    if not m:
        raise ValueError('icp.md: size bands not found in the expected format')
    ranges = lambda part: [(int(lo), int(hi)) for lo, hi in re.findall(r'(\d+)\s*-\s*(\d+)', part)]
    return ranges(m.group(1)), ranges(m.group(2)), int(m.group(3))


def excluded_industry_words():
    """Words that exclude an industry label, from the '- Excluded industry words:' line of icp.md (none if absent)."""
    text = (ROOT / 'brain/context/icp.md').read_text(encoding='utf-8')
    line = next((x for x in text.splitlines() if x.startswith('- Excluded industry words:')), '')
    body = line.split(':', 1)[1].split('[source')[0].strip().rstrip('.') if line else ''
    return [w.strip().lower() for w in body.split(',') if w.strip()]


def exclusion(row):
    if row.get('own_product_tech', '').strip():
        return 'existing customer (own_product_tech)'
    text = (ROOT / 'brain/context/icp.md').read_text(encoding='utf-8')
    for label in ('Competitors', 'Existing customers, public logos', 'Partners'):
        line = next((x for x in text.splitlines() if x.startswith('- ' + label + (':' if label != 'Partners' else ' ('))), None)
        if line is None:
            if label == 'Partners': continue  # older brains have no partner line
            raise StopIteration(label)
        names = line.split('):', 1)[1].split('[source:')[0].strip().rstrip('.') if label == 'Partners' else line.split(':', 1)[1].split('[source:')[0].strip().rstrip('.')
        for name in names.split(','):
            aliases = re.split(r'[()]', name)
            for alias in aliases:
                key = norm(alias)
                domain = norm(row.get('canonical_domain') or row.get('domain', '')).split()
                if key and (norm(row.get('company_name', '')) == key or ''.join(key.split()) in domain):
                    return label.lower()
    employees = integer(row, 'employee_count', optional=True)
    minimum = size_rules()[2]
    if employees is not None and employees < minimum:
        return f'under {minimum} FTE'
    if not (row.get('domain', '').strip() or row.get('canonical_domain', '').strip()):
        return 'no website'
    words = excluded_industry_words()
    if words and re.search(r'\b(' + '|'.join(re.escape(w) for w in words) + r')\b', row.get('industry', ''), re.I):
        return 'excluded industry (' + ', '.join(words) + ')'
    return ''


def integer(row, key, optional=False):
    value = row.get(key, '').strip()
    if optional and not value:
        return None
    if not re.fullmatch(r'\d+', value):
        raise ValueError(f'{key}: expected nonnegative integer, got {value!r}')
    return int(value)


def company_fit(r):
    """Company fit out of 40 from icp.md: (total, industry, size, geo). Shared with discovery ranking."""
    industry = norm(r.get('industry', ''))
    core, adjacent, geo_tiers = icp_lists()
    industry_points = 15 if industry in core else 8 if industry in adjacent else 0
    size = integer(r, 'employee_count', optional=True)  # strict on purpose: a malformed count halts scoring
    full, mid, _ = size_rules()
    size_points = 0 if size is None else 15 if any(lo <= size <= hi for lo, hi in full) else 11 if any(lo <= size <= hi for lo, hi in mid) else 5
    geo = norm(r.get('hq_location', ''))
    contains = lambda names: any(re.search(r'\b' + re.escape(x) + r'\b', geo) for x in names)
    geo_points = next((points for points, names in geo_tiers if contains(sorted(names))), 0)
    return industry_points + size_points + geo_points, industry_points, size_points, geo_points


def score_row(row):
    r = dict(row)
    signal = integer(r, 'signal_score')
    if not 0 <= signal <= 30:
        raise ValueError('signal_score must be already capped at 0-30')
    hits = integer(r, 'must_have_tech_hits')
    status, role = r.get('persona_status'), r.get('persona_role')
    if status not in ('VERIFIED', 'UNVERIFIED', 'RESEARCH_HOLD'):
        raise ValueError('invalid persona_status')
    if status == 'VERIFIED' and role not in ('PRIMARY', 'SECONDARY'):
        raise ValueError('VERIFIED requires PRIMARY or SECONDARY persona_role')
    persona = (20 if role == 'PRIMARY' else 10) if status == 'VERIFIED' else (3 if status == 'UNVERIFIED' else 0)
    company, industry_points, size_points, geo_points = company_fit(r)
    tech = min(hits, 2) * 5
    total = company + tech + signal + persona
    tier = 'A' if total >= 72 else 'B' if total >= 50 else 'C'
    reason = f'Company fit {company}/40 (industry {industry_points}, size {size_points}, geo {geo_points}), technographic {tech}/10, signals {signal}/30, persona {persona}/20; total {total}/100.'
    blocked = exclusion(r)
    capped = status == 'RESEARCH_HOLD' and tier == 'A'
    if capped:
        tier = 'B'
    triggers = why_now(r.get('signal_list', ''))
    no_trigger = tier == 'A' and not triggers
    if no_trigger:
        tier = 'B'
    if blocked:
        tier = 'C'
        reason = f'EXCLUDED: {blocked}; total {total}/100 retained for audit only.'
    else:
        verdict = {'A': 'Tier A (72 or more).', 'B': 'Tier B (capped).' if capped or no_trigger else f'Tier B ({72 - total} short of A).', 'C': f'Tier C ({50 - total} short of B).'}[tier]
        gaps = sorted([('signals', 30 - signal), ('persona', 20 - persona), ('company fit', 40 - company), ('technographic', 10 - tech)], key=lambda g: -g[1])[:2]
        reason += f' {verdict} Biggest gaps: {gaps[0][0]} ({gaps[0][1]} points short), {gaps[1][0]} ({gaps[1][1]} short).'
        if status == 'RESEARCH_HOLD':
            reason += f' No buyer found (RESEARCH_HOLD), persona 0/20.'
        if capped:
            reason += f' Would be A on {total} points. RESEARCH_HOLD caps at B.'
        if no_trigger:
            reason += f' Would be A on {total} points but has no dated why-now trigger, so it is capped at B (good fit, no reason to contact now).'
        elif triggers:
            reason += f' Why now: {triggers[0]}.'
        if not capped and r.get('competitor_tech', '').strip():
            reason += ' Competitor tool flags displacement, with no extra points.'
    r.update(zip(ADDS, map(str, [company + tech, signal, persona, total, tier, reason])))
    return r


def read_csv(path, required):
    with Path(path).open(newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        missing = set(required) - set(fields)
        if missing:
            raise ValueError(f'{path}: missing columns {sorted(missing)}')
        return fields, list(reader)


def write_csv(path, fields, rows, adds):
    with Path(path).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields + [x for x in adds if x not in fields])
        writer.writeheader()
        writer.writerows(rows)


def log(run, message):
    with (Path(run) / 'run.log.md').open('a', encoding='utf-8') as f:
        f.write(f'\n{datetime.datetime.now(datetime.timezone.utc).isoformat()} {message}; tools: Python stdlib; external calls 0; credits 0\n')


def run_stage(run):
    run = Path(run)
    fields, rows = read_csv(run / '04_personas.csv', ['signal_score', 'must_have_tech_hits', 'persona_status', 'persona_role', 'own_product_tech'])
    scored = sorted((score_row(r) for r in rows), key=lambda r: -int(r['total']))
    write_csv(run / '05_scored.csv', fields, scored, ADDS)
    counts = collections.Counter(r['tier'] for r in scored)
    warning = ' WARNING: more than 40% in one tier; rubric needs tuning.' if any(n > .4 * len(rows) for n in counts.values()) else ''
    totals = sorted(int(r['total']) for r in scored)
    summary = f'Scoring {len(rows)} in/{len(scored)} out; tiers {dict(counts)}; total distribution {totals}.{warning}'
    log(run, summary)
    print(summary)
    return scored


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run')
    run_stage(parser.parse_args().run)
