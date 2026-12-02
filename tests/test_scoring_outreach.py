import collections
import csv
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/scoring'))
sys.path.insert(0, str(ROOT / 'scripts/outreach'))
from score_accounts import signal_table, score_row, run_stage as score_stage
from draft_outreach import draft_row as generate_draft, check_draft, check_file, ANGLES, run_stage as outreach_stage


OFFER = json.loads((ROOT / 'fixtures/outreach_offer.sample.json').read_text(encoding='utf-8'))

def draft_row(row):
    return generate_draft(row, OFFER)


def fixture():
    with (ROOT / 'fixtures/04_personas.scoring-outreach.sample.csv').open(newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


class ScoringOutreach(unittest.TestCase):
    def test_treg_provider_email_passes_existing_outreach_gate(self):
        base = score_row(fixture()[0])
        self.assertEqual(draft_row(dict(base, email_source='treg:apollo'))['draft_status'], 'DRAFT')
        self.assertEqual(draft_row(dict(base, email_source='treg:'))['draft_status'], 'NO_DRAFT')

    def test_offer_must_be_confirmed_relevant_and_present_in_copy(self):
        from draft_outreach import offer_problems
        row = score_row(fixture()[0])
        self.assertEqual(generate_draft(row)['draft_status'], 'NO_DRAFT')
        self.assertIn('human-confirmed offer', generate_draft(row)['no_draft_reason'])
        for changes in ({'approved': False}, {'source_ref': ''}, {'recipient_effort': ''}, {'signal_ids': []}, {'persona_roles': []}):
            self.assertTrue(offer_problems(dict(OFFER, **changes), row))
            self.assertEqual(generate_draft(row, dict(OFFER, **changes))['draft_status'], 'NO_DRAFT')
        draft = generate_draft(row, OFFER)
        self.assertEqual(check_draft(draft, OFFER), [])
        body = draft['body'].replace(OFFER['cta'], 'How are you handling requests today?')
        self.assertTrue(any('cta' in e for e in check_draft(dict(draft, body=body), OFFER)))
        with tempfile.TemporaryDirectory() as directory:
            path = pathlib.Path(directory) / '06_drafts.csv'
            with path.open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=list(draft))
                writer.writeheader()
                writer.writerow(draft)
            self.assertTrue(any('eligibility or evidence gate' in e for e in check_file(path)))

    def test_fixture_end_to_end(self):
        with tempfile.TemporaryDirectory() as directory:
            run = pathlib.Path(directory)
            (run / '04_personas.csv').write_bytes((ROOT / 'fixtures/04_personas.scoring-outreach.sample.csv').read_bytes())
            (run / 'outreach_offer.json').write_text(json.dumps(OFFER), encoding='utf-8')
            scored = score_stage(run)
            self.assertEqual(collections.Counter(r['tier'] for r in scored), {'A': 8, 'B': 8, 'C': 9})
            self.assertEqual([int(r['total']) for r in scored], sorted([int(r['total']) for r in scored], reverse=True))
            drafts = outreach_stage(run)
            self.assertEqual(check_file(run / '06_drafts.csv'), [])
            self.assertEqual(collections.Counter(r['draft_status'] for r in drafts), {'DRAFT': 7, 'NO_DRAFT': 1})
            for r in scored:
                for k, v in next(x for x in fixture() if x['domain'] == r['domain']).items():
                    self.assertEqual(r[k], v)
            for r in drafts:
                if r['draft_status'] == 'DRAFT':
                    self.assertEqual(check_draft(r), [])
                    self.assertIn(r['observed_fact'], r['body'])
                    self.assertTrue(r['body'].startswith(OFFER['offer']))
                else:
                    self.assertTrue(r['no_draft_reason'])
                    self.assertFalse(r['body'])

    def test_arithmetic_and_boundaries(self):
        base = fixture()[0]
        self.assertEqual([score_row(dict(base, must_have_tech_hits=str(h)))['fit_score'] for h in (0, 1, 2, 99)], ['40', '45', '50', '50'])
        for points, expected in [(1, ('71', 'B')), (2, ('72', 'A'))]:
            r = score_row(dict(base, signal_score=str(points)))
            self.assertEqual((r['total'], r['tier']), expected)
        for points, expected in [(29, ('49', 'C')), (30, ('50', 'B'))]:
            r = score_row(dict(base, industry='', employee_count='', hq_location='', must_have_tech_hits='0', signal_score=str(points)))
            self.assertEqual((r['total'], r['tier']), expected)
        for status, role, expected in [('VERIFIED', 'PRIMARY', 20), ('VERIFIED', 'SECONDARY', 10), ('UNVERIFIED', '', 3), ('RESEARCH_HOLD', '', 0)]:
            r = score_row(dict(base, persona_status=status, persona_role=role))
            self.assertEqual(int(r['persona_points']), expected)
        r = score_row(dict(base, persona_status='RESEARCH_HOLD', persona_role='', signal_score='30'))
        self.assertEqual((r['total'], r['tier']), ('80', 'B'))
        self.assertIn('caps at B', r['tier_reason'])
        self.assertEqual(score_row(dict(base, own_product_tech='loopster'))['tier'], 'C')
        self.assertIn('EXCLUDED', score_row(dict(base, own_product_tech='loopster'))['tier_reason'])
        self.assertEqual(score_row(dict(base, competitor_tech='clay'))['total'], score_row(base)['total'])

    def test_invalid_and_unknown_inputs(self):
        base = fixture()[0]
        for changes in [dict(signal_score='31'), dict(signal_score='-1'), dict(must_have_tech_hits='x'), dict(employee_count='1,000'), dict(persona_status='UNKNOWN'), dict(persona_role='')]:
            with self.assertRaises(ValueError):
                score_row(dict(base, **changes))
        self.assertEqual(score_row(dict(base, industry='', hq_location='', employee_count=''))['fit_score'], '10')
        for changes in [dict(company_name='Clay'), dict(domain='salescaptain.com'), dict(employee_count='1'), dict(industry='Staffing'), dict(domain='')]:
            self.assertIn('EXCLUDED', score_row(dict(base, **changes))['tier_reason'])

    def test_outreach_gates_and_validation(self):
        base = score_row(fixture()[0])
        self.assertIsNone(draft_row(dict(base, tier='B')))
        for changes in [dict(persona_status='UNVERIFIED'), dict(observed_fact=''), dict(observed_fact='Maybe a new tool is needed'), dict(observed_fact_url='javascript:alert(1)'), dict(observed_fact_signal='fake'), dict(signal_list=''), dict(email=''), dict(own_product_tech='loopster'), dict(observed_fact='I hope this finds you well today'), dict(observed_fact='A ' * 90)]:
            self.assertEqual(draft_row(dict(base, **changes))['draft_status'], 'NO_DRAFT')
        r = draft_row(base)
        for changes in [dict(subject='one two three four five six'), dict(body='a ' * 90), dict(body='Could synergy help?'), dict(body='A risk — could it help?'), dict(fact_used='invented'), dict(body='No question.')]:
            self.assertTrue(check_draft(dict(r, **changes)))

    def test_all_signal_plays(self):
        base = score_row(fixture()[0])
        for signal in ANGLES:
            row = dict(base, observed_fact_signal=signal, signal_list=f'{signal}|2026-11-20|{base["observed_fact_url"]}|page')
            result = draft_row(row)
            if signal_table()[signal]['type'] == 'trigger':
                self.assertEqual(result['draft_status'], 'DRAFT', signal)
            else:  # context signals say who fits, not why now: no draft
                self.assertEqual(result['draft_status'], 'NO_DRAFT', signal)
                self.assertIn('why-now trigger', result['no_draft_reason'])

    def test_skill_length_boundaries_and_editorial_guardrails(self):
        row = draft_row(score_row(fixture()[0]))
        fact = row['observed_fact']
        for count in (39, 40, 80, 81):
            body = fact + ' ' + ' '.join(['evidence'] * (count - len(fact.split()) - 1)) + ' Why?'
            errors = check_draft(dict(row, body=body))
            self.assertEqual(any('40-80' in e for e in errors), count not in (40, 80))
        for tail in ('Can we schedule a demo?', 'Want a free audit?', 'Results are guaranteed.', 'Can we book a call?'):
            self.assertTrue(check_draft(dict(row, body=row['body'] + ' ' + tail)))
        self.assertTrue(check_draft(dict(row, body=row['body'].replace(fact, 'An invented company claim.'))))

    def test_missing_input_and_empty_file(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                score_stage(directory)
            fields = list(fixture()[0])
            p = pathlib.Path(directory) / '04_personas.csv'
            p.write_text(','.join(fields) + '\n', encoding='utf-8')
            self.assertEqual(score_stage(directory), [])
            self.assertEqual(outreach_stage(directory), [])

    def test_concentration_warning_even_for_small_run(self):
        with tempfile.TemporaryDirectory() as directory:
            row = fixture()[0]
            with (pathlib.Path(directory) / '04_personas.csv').open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
                writer.writerow(row)
            score_stage(directory)
            self.assertIn('more than 40%', (pathlib.Path(directory) / 'run.log.md').read_text())


if __name__ == '__main__':
    unittest.main()
