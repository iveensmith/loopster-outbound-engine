import sys, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/scoring"))
import score_accounts as sa

BASE = dict(company_name="Acme", domain="acme.com", canonical_domain="acme.com", industry="Software Development", hq_location="Austin, Texas, United States",
            employee_count="300", signal_score="10", must_have_tech_hits="2", persona_status="VERIFIED", persona_role="PRIMARY",
            own_product_tech="", competitor_tech="")

class Scoring(unittest.TestCase):
    def test_industry_and_geo_come_from_icp_md(self):
        core, adjacent, geo = sa.icp_lists()
        self.assertIn("software development", core)       # Clay's label, added to icp.md
        self.assertIn("hospitals and health care", core)
        self.assertEqual([p for p, _ in geo], [10, 7, 4])
        r = sa.score_row(dict(BASE))
        self.assertIn("industry 15", r["tier_reason"])

    def test_reason_explains_tier_and_gaps(self):
        r = sa.score_row(dict(BASE, signal_score="0", persona_status="UNVERIFIED", persona_role="PRIMARY"))
        self.assertEqual(r["tier"], "B")
        self.assertRegex(r["tier_reason"], r"Tier B \(\d+ short of A\)\. Biggest gaps: signals \(30 points short\)")

    def test_research_hold_cap_is_named_only_when_it_applies(self):
        capped = sa.score_row(dict(BASE, signal_score="30", persona_status="RESEARCH_HOLD", persona_role=""))
        self.assertEqual(capped["tier"], "B"); self.assertIn("RESEARCH_HOLD caps at B", capped["tier_reason"])
        low = sa.score_row(dict(BASE, signal_score="0", persona_status="RESEARCH_HOLD", persona_role="", industry="Retail", employee_count="30"))
        self.assertEqual(low["tier"], "C"); self.assertIn("No buyer found", low["tier_reason"]); self.assertNotIn("caps at B", low["tier_reason"])

    def test_existing_customer_is_excluded(self):
        r = sa.score_row(dict(BASE, own_product_tech="safebase"))
        self.assertEqual(r["tier"], "C"); self.assertTrue(r["tier_reason"].startswith("EXCLUDED"))

if __name__ == "__main__":
    unittest.main()
