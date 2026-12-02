import csv, json, sys, tempfile, unittest, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/outreach"))
import author_copy as a

ROW = dict(company_name="Acme", domain="acme.example", canonical_domain="acme.example", tier="A", persona_status="VERIFIED", persona_role="PRIMARY", person_name="Pat Lee", title="Chief Information Security Officer", email="pat@acme.example", email_status="FOUND", signal_list="hire_gtm_engineer|2026-11-10|https://acme.example/jobs/1|ats")
HOOK = "Acme is hiring a Senior Compliance Program Manager."
VALUE = "Continuous evidence collection across frameworks."
BODY = "Hi Pat, could collecting audit evidence once instead of requesting it again help your team?"
ITEM = dict(domain="acme.example", pattern_id="clear_offer", subject="repeat evidence requests", body=BODY, hook=HOOK, hook_signal="hire_gtm_engineer", value_statement=VALUE, offer=dict(deliverable="Reuse audit evidence", seller_work="Documented automation", recipient_effort="Interest reply", status="proposed"), risks="Unconfirmed need", angle=dict(pillar="Automate the grind",why_it_matters="Evidence reuse"), context_used=["brain/context/positioning.md","brain/context/personas/ciso-security-leader.md",*a.EMAIL_SKILL_CONTEXT])
F2 = "Hi Pat, approved security answers can also support customer questionnaires. Is reducing that review work a priority?"
F3 = "Pat, this is my final email about evidence collection. Is this useful to explore, or should I leave it here?"
ITEM["followups"]=[dict(touch=2,subject="customer security answers",body=F2,pillar="Prove trust faster"),dict(touch=3,subject="last note from me",body=F3,pillar="Automate the grind")]

class Author(unittest.TestCase):
    def errs(self, **kw): return a.problems(dict(ITEM, **kw), ROW, ROW)
    def test_short_buyer_copy_without_recital_or_brand(self):
        self.assertEqual(self.errs(), [])
        self.assertNotIn(HOOK, BODY)
        self.assertNotIn("Drata", BODY + F2 + F3)
        self.assertLess(len(BODY.split()),40)
    def test_internal_hook_still_required_and_scored(self):
        self.assertEqual(self.errs(hook=""), [])
        self.assertTrue(any("scored signals" in e for e in self.errs(hook_signal="funding")))
    def test_sensitive_hook_blocked(self):
        self.assertTrue(any("never open" in e for e in self.errs(hook="Acme was sued by an attorney general.")))
    def test_all_tiers_without_trigger_but_never_exclusions(self):
        item=dict(ITEM,hook='',hook_signal='',offer=dict(ITEM['offer'],source_ref='https://seller.example/product'))
        for tier in ('A','B','C'):
            row=dict(ROW,tier=tier,signal_list='')
            self.assertEqual(a.problems(item,row,row),[])
        for extra in (dict(own_product_tech='safebase'),dict(tier_reason='EXCLUDED competitor')):
            row=dict(ROW,**extra)
            self.assertTrue(any('excluded account' in e for e in a.problems(item,row,row)))
        self.assertTrue(any('VERIFIED' in e for e in a.problems(item,ROW,dict(ROW,persona_status='UNVERIFIED'))))
    def test_copy_length_no_floor_and_ceiling(self):
        self.assertEqual(self.errs(body="Useful?"), [])
        self.assertTrue(any("1-50" in e for e in self.errs(body="")))
        self.assertTrue(any("1-50" in e for e in self.errs(body="word "*50+"Useful?")))
    def test_numbers_links_banned_and_meetings(self):
        for text,match in [(BODY+" Save 90 days.","unsupported number"),(BODY+" Visit acme.com.","links"),(BODY+" A game-changer.","banned"),("Can we schedule a call?","meeting ask")]:
            self.assertTrue(any(match in e for e in self.errs(body=text)))
    def test_field_guide_first_touch_subjects(self):
        for subject in ("quick question", "quick  question?", "re: list handoff", "fwd: list handoff"):
            with self.subTest(subject=subject):
                self.assertTrue(any("first-touch subject" in error for error in self.errs(subject=subject)))
        self.assertEqual(self.errs(
            subject="list handoff",
            body="You can push enriched lists into Smartlead. Would that help with your list handoff?",
        ), [])
    def test_proof_must_be_supported(self):
        proof=dict(customer="Prospeqt",figure="at least 2x")
        self.assertEqual(self.errs(pattern_id="result_first",proof=proof,body="Prospeqt says build speed is up at least 2x. Would that outcome matter to your team?"),[])
        self.assertTrue(any("not in that customer" in e for e in self.errs(proof=dict(customer="Prospeqt",figure="900 hours"))))
        self.assertTrue(any("needs a proof point" in e for e in self.errs(pattern_id="result_first")))
    def test_outcome_and_offer_remain_internal(self):
        self.assertTrue(any("value_statement is required" in e for e in self.errs(value_statement="")))
        self.assertTrue(any("offer.deliverable is required" in e for e in self.errs(offer={})))
        self.assertIn("PROPOSED OFFER",a.notes_for(ITEM,ROW,ROW))
        self.assertTrue(any("approved but no approved offer" in e for e in a.problems(dict(ITEM,offer=dict(ITEM["offer"],status="approved")),ROW,ROW,[])))
    def test_followup_rules(self):
        def fu(f2=F2,f3=F3,p2="Prove trust faster"):
            return [dict(touch=2,subject="customer security answers",body=f2,pillar=p2),dict(touch=3,subject="last note from me",body=f3,pillar="Automate the grind")]
        self.assertEqual(self.errs(followups=fu()),[])
        self.assertTrue(any("final email" in e for e in self.errs(followups=fu(f3=F3.replace("final","next")))))
        self.assertTrue(any("pressure" in e for e in self.errs(followups=fu(f3=F3+" Act now."))))
        self.assertTrue(any("1-50" in e for e in self.errs(followups=fu(f2="word "*51+"Useful?"))))
        self.assertTrue(any("different benefit" in e for e in self.errs(followups=fu(p2="Automate the grind"))))
        self.assertTrue(any("exactly touch" in e for e in self.errs(followups=[])))
    def test_required_context_and_risks(self):
        self.assertTrue(any("risks is required" in e for e in self.errs(risks="")))
        for path in a.EMAIL_SKILL_CONTEXT:
            self.assertTrue(any(path in e for e in self.errs(context_used=[p for p in ITEM['context_used'] if p!=path])))
    def test_build_writes_drafts_and_contact_two(self):
        with tempfile.TemporaryDirectory() as d:
            run = pathlib.Path(d)
            cols = list(ROW)
            with open(run / "05_scored.csv", "w", newline="") as f: w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerow(ROW)
            with open(run / "04_contacts.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["domain", "contact_rank"] + a.PERSON_FIELDS); w.writeheader()
                w.writerow(dict(domain="acme.example", contact_rank="2", persona_status="VERIFIED", persona_role="SECONDARY", person_name="Sam Roe", title="Chief Compliance Officer", email="sam@acme.example", email_status="FOUND"))
            (run / "06_copy.json").write_text(json.dumps([ITEM, dict(ITEM, contact_rank=2), dict(ITEM, contact_rank=3)]))
            out = a.build(run)
            self.assertEqual([(r["contact_rank"], r["draft_status"]) for r in out], [("1", "DRAFT"), ("2", "DRAFT"), ("3", "NO_DRAFT")])
            self.assertEqual(out[1]["person_name"], "Sam Roe")
            self.assertIn("secondary buyer", out[1]["draft_notes"])
            self.assertEqual(a.check(run)[0:1] and [e for e in a.check(run) if "#3" in e], [])

if __name__ == "__main__":
    unittest.main()
