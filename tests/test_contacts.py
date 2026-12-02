import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts/persona"))
from validate_contacts import validate

def c(rank, name, title="Chief Information Security Officer", dom="acme.example", **kw):
    r = dict(domain=dom, contact_rank=str(rank), persona_status="UNVERIFIED", persona_role="PRIMARY", person_name=name, title=title,
             email="", email_source="", email_status="SKIPPED_LOW_SIGNAL", verification_notes="Clay, 2026-11-25", person_linkedin_url="https://linkedin.example/in/x")
    r.update(kw); return r

class Contacts(unittest.TestCase):
    def test_three_valid(self):
        rows = [c(1, "A One"), c(2, "B Two", "Head of GRC"), c(3, "C Three", "Director of Security Compliance")]
        self.assertEqual(validate(rows, gate=8), [])
    def test_more_than_three_and_rank_gaps(self):
        rows = [c(i, f"P {i}") for i in (1, 2, 3, 4)]
        self.assertTrue(any("maximum 3" in e for e in validate(rows)))
        self.assertTrue(any("contact_rank" in e for e in validate([c(1, "A"), c(3, "B")])))
    def test_duplicate_person_and_lead_mismatch(self):
        self.assertTrue(any("twice" in e for e in validate([c(1, "A One"), c(2, "A One")])))
        leads = {"acme.example": {"person_name": "Someone Else"}}
        self.assertTrue(any("must be the lead" in e for e in validate([c(1, "A One")], leads)))
    def test_bad_title_rejected(self):
        self.assertTrue(validate([c(1, "A One", "VP Sales EMEA")]))

if __name__ == "__main__":
    unittest.main()

class AssistantTitles(unittest.TestCase):
    def test_assistants_to_executives_are_not_buyers(self):
        from persona_rules import match_title
        self.assertIsNone(match_title("Sr Executive Assistant to the CTO, CISO and VPE/GM of Financial Intelligence Platform"))
        self.assertIsNone(match_title("Chief of Staff to the CISO"))
        self.assertEqual(match_title("Chief Information Security Officer")[0], "ciso-security-leader")
