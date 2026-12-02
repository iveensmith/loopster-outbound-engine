import sys, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/outreach")); sys.path.insert(0, str(ROOT / "scripts/scoring"))
import draft_outreach as d

def offer(name, signals, approved=True, roles=("PRIMARY",)):
    return dict(approved=approved, source_ref="test", offer=name, seller_work="w", recipient_effort="e", cta="c", signal_ids=list(signals), persona_roles=list(roles))

class OfferChoice(unittest.TestCase):
    A = offer("A", ["competitor_trust_center"]); B = offer("B", ["hire_grc"])
    def row(self, sig, role="PRIMARY"): return dict(observed_fact_signal=sig, persona_role=role)

    def test_single_offer_behaves_as_before(self):
        self.assertIs(d.choose_offer(self.A, self.row("hire_grc")), self.A)
        self.assertIsNone(d.choose_offer(None, self.row("hire_grc")))

    def test_list_picks_the_offer_that_covers_the_row(self):
        offers = [self.A, self.B]
        self.assertEqual(d.choose_offer(offers, self.row("hire_grc"))["offer"], "B")
        self.assertEqual(d.choose_offer(offers, self.row("competitor_trust_center"))["offer"], "A")

    def test_unapproved_offers_are_never_picked(self):
        draft = offer("B", ["hire_grc"], approved=False)
        self.assertEqual(d.choose_offer([self.A, draft], self.row("hire_grc"))["offer"], "A")  # falls back so the reason reads 'does not cover'
        self.assertTrue(any("does not cover" in e for e in d.offer_problems(d.choose_offer([self.A, draft], self.row("hire_grc")), self.row("hire_grc"))))
        self.assertEqual(d.offer_problems(d.choose_offer([draft], self.row("hire_grc")), self.row("hire_grc")), ["missing human-confirmed offer; supply outreach_offer.json"])

    def test_role_scope_is_respected(self):
        self.assertTrue(any("persona_roles" in e for e in d.offer_problems(d.choose_offer([self.B], self.row("hire_grc", "SECONDARY")), self.row("hire_grc", "SECONDARY"))))

if __name__ == "__main__":
    unittest.main()
