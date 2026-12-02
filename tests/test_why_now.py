import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts/scoring"))
from score_accounts import score_row

BASE = {"company_name": "Acme", "domain": "acme.example", "industry": "Software Development", "hq_location": "Austin, United States",
        "employee_count": "30", "own_product_tech": "", "competitor_tech": "", "must_have_tech_hits": "2", "persona_status": "VERIFIED",
        "persona_role": "PRIMARY", "signal_score": "6"}

class WhyNow(unittest.TestCase):
    def test_context_only_capped_at_b(self):
        r = score_row(dict(BASE, signal_list="clay_user|2026-11-25|https://trust.acme.example|observed"))
        self.assertEqual(int(r["total"]), 76)
        self.assertEqual(r["tier"], "B")
        self.assertIn("no dated why-now trigger", r["tier_reason"])

    def test_trigger_allows_a(self):
        r = score_row(dict(BASE, signal_score="8", signal_list="hire_gtm_engineer|2026-11-10|https://acme.example/jobs/1|ats"))
        self.assertEqual(r["tier"], "A")
        self.assertIn("Why now: hire_gtm_engineer (2026-11-10)", r["tier_reason"])

    def test_below_a_unaffected(self):
        r = score_row(dict(BASE, persona_status="UNVERIFIED", persona_role="", signal_score="0", signal_list=""))
        self.assertEqual(r["tier"], "B" if int(r["total"]) >= 50 else "C")
        self.assertNotIn("capped at B", r["tier_reason"])

if __name__ == "__main__":
    unittest.main()
