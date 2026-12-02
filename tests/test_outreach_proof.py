import copy
import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/outreach'))
from draft_outreach import draft_row, check_draft
from test_scoring_outreach import fixture
from score_accounts import score_row


class ProofLed(unittest.TestCase):
    def setUp(self):
        self.offer = json.loads((ROOT / 'fixtures/outreach_offer.proof.sample.json').read_text(encoding='utf-8'))
        self.row = score_row(fixture()[1])

    def test_proof_funnel_without_links_preserves_internal_source(self):
        draft = draft_row(self.row, self.offer)
        self.assertEqual(draft['draft_status'], 'DRAFT', draft['no_draft_reason'])
        self.assertTrue(draft['body'].startswith('We helped Fictional Customer reach 50 qualified ICP contacts'))
        self.assertIn('3 opportunities and USD 60,000 in closed-won revenue', draft['body'])
        self.assertNotIn('http', draft['body'])
        self.assertEqual(draft['fact_url'], self.row['observed_fact_url'])
        self.assertEqual(check_draft(draft, self.offer), [])

    def test_pipeline_is_not_presented_as_revenue(self):
        self.offer['proof']['revenue_type'] = 'pipeline_value'
        draft = draft_row(self.row, self.offer)
        self.assertEqual(draft['draft_status'], 'DRAFT')
        self.assertIn('USD 60,000 in pipeline value', draft['body'])
        self.assertNotIn('closed-won revenue', draft['body'])

    def test_question_then_result_then_permission(self):
        self.offer.update(style='question_proof', opening_question='Would more qualified opportunities matter to your team?')
        draft = draft_row(self.row, self.offer)
        self.assertEqual(draft['draft_status'], 'DRAFT', draft['no_draft_reason'])
        self.assertTrue(draft['body'].startswith(self.offer['opening_question'] + ' We helped'))
        self.assertEqual(draft['body'].count('?'), 2)
        self.assertEqual(check_draft(draft, self.offer), [])
        self.assertTrue(check_draft(dict(draft, body=draft['body'] + ' Another question?'), self.offer))
        self.offer['opening_question'] = ''
        self.assertEqual(draft_row(self.row, self.offer)['draft_status'], 'NO_DRAFT')

    def test_missing_invalid_or_unapproved_results_cannot_generate(self):
        for key, value in [('approved', False), ('source_ref', ''), ('qualified_contacts', '50'), ('opportunities', 51), ('revenue_amount', 'NaN'), ('revenue_amount', '-1'), ('currency', '$'), ('revenue_type', 'money'), ('timeframe', '')]:
            offer = copy.deepcopy(self.offer)
            offer['proof'][key] = value
            self.assertEqual(draft_row(self.row, offer)['draft_status'], 'NO_DRAFT', key)
        del self.offer['proof']
        self.assertEqual(draft_row(self.row, self.offer)['draft_status'], 'NO_DRAFT')

    def test_link_or_changed_results_in_saved_copy_fail(self):
        draft = draft_row(self.row, self.offer)
        for link in [' https://example.com', ' www.example.com', ' [proof](https://example.com)', ' example.com/results']:
            errors = check_draft(dict(draft, body=draft['body'] + link), self.offer)
            self.assertTrue(any('no links' in e for e in errors))
        errors = check_draft(dict(draft, body=draft['body'].replace('USD 60,000', 'USD 90,000')), self.offer)
        self.assertIn('proof figures or attribution changed', errors)


if __name__ == '__main__':
    unittest.main()
