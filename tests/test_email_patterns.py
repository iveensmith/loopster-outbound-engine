import copy
import csv
import json
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/outreach'))
from pattern_rules import eligible_patterns
from draft_outreach import draft_row, check_draft, run_stage, check_file
from test_scoring_outreach import fixture
from score_accounts import score_row


CASES = json.loads((ROOT / 'fixtures/email-patterns.sample.json').read_text(encoding='utf-8'))


def row_for(case):
    row = score_row(fixture()[1])
    row.update(company_name='Fictional ' + case['name'], industry=case['industry'], observed_fact=case['observed_fact'])
    return row


class EmailPatterns(unittest.TestCase):
    def test_different_offers_use_different_metrics_and_rhetorical_structures(self):
        for case in CASES:
            offer = case['config']
            row = row_for(case)
            result = draft_row(row, offer)
            self.assertEqual(result['draft_status'], 'DRAFT', result['no_draft_reason'])
            self.assertEqual(result['body'], offer['authored_body'])
            self.assertEqual(result['subject'], offer['authored_subject'])
            self.assertEqual(check_draft(result, offer), [])
            self.assertNotIn('We helped Fictional Customer reach', result['body'])
            self.assertNotIn('seven-day test', result['body'])
            self.assertEqual(result['fact_url'], row['observed_fact_url'])

    def test_selection_requires_real_offer_and_supporting_evidence(self):
        self.assertEqual(eligible_patterns({}), [])
        brief = {'approved': True, 'offer': 'Confirmed useful offer'}
        self.assertEqual(eligible_patterns(brief), ['clear_offer'])
        benchmark = copy.deepcopy(CASES[2]['config'])
        self.assertIn('benchmark', eligible_patterns(benchmark))
        self.assertNotIn('result_first', eligible_patterns(benchmark))
        benchmark['benchmark']['approved'] = False
        self.assertNotIn('benchmark', eligible_patterns(benchmark))

    def test_followups_never_leak_into_first_touch(self):
        case = copy.deepcopy(CASES[0])
        offer = case['config']
        offer.update(pattern_id='case_followup', previous_touch=True)
        self.assertNotIn('case_followup', eligible_patterns(offer, 'first'))
        self.assertIn('case_followup', eligible_patterns(offer, 'followup_2'))
        self.assertIn('follow-up patterns', draft_row(row_for(case), offer)['no_draft_reason'])

    def test_missing_or_changed_claims_and_unsupported_assets_fail(self):
        for case in CASES:
            offer = copy.deepcopy(case['config'])
            key = 'benchmark' if 'benchmark' in offer else 'proof'
            offer[key]['approved'] = False
            self.assertEqual(draft_row(row_for(case), offer)['draft_status'], 'NO_DRAFT')
            offer = copy.deepcopy(case['config'])
            offer['authored_body'] = offer['authored_body'].replace(offer[key]['statement'], 'An invented result.')
            self.assertEqual(draft_row(row_for(case), offer)['draft_status'], 'NO_DRAFT')
        case = copy.deepcopy(CASES[0])
        case['config'].update(pattern_id='tag_permission', asset={'approved': True, 'statement': 'A post exists.', 'source_ref': 'fixture', 'fulfillment_confirmed': True})
        self.assertIn('existing post', draft_row(row_for(case), case['config'])['no_draft_reason'])

    def test_authored_pattern_runs_and_rechecks_without_flattening_copy(self):
        case = CASES[2]
        with tempfile.TemporaryDirectory() as directory:
            run = pathlib.Path(directory)
            row = row_for(case)
            with (run / '05_scored.csv').open('w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=list(row))
                writer.writeheader()
                writer.writerow(row)
            (run / 'outreach_offer.json').write_text(json.dumps(case['config']), encoding='utf-8')
            result = run_stage(run)
            self.assertEqual(result[0]['draft_status'], 'DRAFT')
            self.assertEqual(check_file(run / '06_drafts.csv'), [])


if __name__ == '__main__':
    unittest.main()
