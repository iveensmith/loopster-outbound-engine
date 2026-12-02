import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts/outreach"))
import presend_check as p

D = dict(company_name="Acme", canonical_domain="acme.example", email="pat@acme.example", email_status="FOUND", person_name="Pat Lee", persona_status="VERIFIED",
         body="Hi Pat, Acme is hiring a manager. We can help.", fact_url="https://acme.example/jobs/1", own_product_tech="", draft_notes="",
         signal_list="hire_gtm_engineer|2026-11-10|https://acme.example/jobs/1|ats")
B = p.blocked_names()
D.update(person_linkedin_url="https://www.linkedin.com/in/pat-lee-123", subject="hi", followup_2_body="", followup_3_body="", hq_location="Austin, United States")

class Presend(unittest.TestCase):
    def v(self, **kw): return p.check(dict(D, **kw), B, {}, True)
    def test_clean_draft(self): self.assertEqual(self.v()[0], "send as is")
    def test_blocked_company_and_customer(self):
        self.assertEqual(self.v(company_name="Clay")[0], "drop"); self.assertEqual(self.v(own_product_tech="loopster")[0], "drop")
    def test_email_rules(self):
        self.assertEqual(self.v(email="")[0], "drop"); self.assertEqual(self.v(email="pat@other.example")[0], "drop")
    def test_greeting_must_match_contact(self):
        v, fails, _ = self.v(body="Hi Sam, Acme is hiring."); self.assertEqual(v, "drop"); self.assertTrue(any("greeting" in f for f in fails))
    def test_dates_must_match_sources(self):
        self.assertEqual(self.v(body="Hi Pat, on November 10, 2026 Acme posted a role.")[0], "send as is")
        self.assertEqual(self.v(body="Hi Pat, on November 12, 2026 Acme posted a role.")[0], "drop")
    def test_warnings_and_cross_run_duplicate(self):
        self.assertEqual(self.v(persona_status="UNVERIFIED")[0], "needs edit")
        v, _, w = p.check(dict(D), B, {"pat@acme.example": ("sched-2", "old subject")}, True); self.assertEqual(v, "needs edit"); self.assertTrue(any("sched-2" in x for x in w))
        self.assertEqual(self.v(draft_notes="PROPOSED OFFER, not yet approved")[0], "needs edit")

    def test_wrong_person_spam_and_compliance(self):
        v, f, _ = self.v(person_linkedin_url="https://www.linkedin.com/in/someone-else-9"); self.assertEqual(v, "drop"); self.assertTrue(any("wrong person" in x for x in f))
        self.assertEqual(self.v(body="Hi Pat, Acme is hiring. It is a free review!!")[0], "drop")
        self.assertTrue(any("sender identity" in x for x in p.check(dict(D), B, {}, False)[2]))
        self.assertTrue(any("EU, UK or Canada" in x for x in self.v(hq_location="Dublin, Ireland")[2]))

if __name__ == "__main__":
    unittest.main()
