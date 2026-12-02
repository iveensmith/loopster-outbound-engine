import json
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts/outreach'))
from draft_outreach import draft_row, check_draft
from test_scoring_outreach import fixture
from score_accounts import score_row


class PositiveReplyOffer(unittest.TestCase):
    def test_agreed_offer_drafts_and_billing_event_cannot_be_changed(self):
        offer = json.loads((ROOT / 'fixtures/outreach_offer.positive-replies.sample.json').read_text(encoding='utf-8'))
        draft = draft_row(score_row(fixture()[1]), offer)
        self.assertEqual(draft['draft_status'], 'DRAFT', draft['no_draft_reason'])
        self.assertEqual(check_draft(draft, offer), [])
        self.assertEqual(draft['subject'], draft['subject'].lower())
        specific = dict(offer, subject='Only If Replies Matter')
        self.assertEqual(draft_row(score_row(fixture()[1]), specific)['subject'], 'only if replies matter')
        self.assertIn('No qualified positive replies, no charge.', draft['body'])
        for replacement in ('You only pay for contacts delivered.', 'You only pay for closed deals.', 'You pay for all replies.'):
            altered = dict(draft, body=draft['body'].replace(offer['seller_work'], replacement))
            self.assertTrue(any('seller_work' in error for error in check_draft(altered, offer)))


if __name__ == '__main__':
    unittest.main()
