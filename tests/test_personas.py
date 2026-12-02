import sys, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts/persona"))
from persona_rules import match_title, load_personas, preferred_persona, fits_signal
from validate_personas import check

class Titles(unittest.TestCase):
    def test_matches(self):
        self.assertEqual(match_title("Chief Information Security Officer"), ("ciso-security-leader", "PRIMARY"))
        self.assertEqual(match_title("CISO"), ("ciso-security-leader", "PRIMARY"))
        self.assertEqual(match_title("Head of GRC & Compliance"), ("grc-trust-leader", "PRIMARY"))
        self.assertEqual(match_title("IT Director"), ("it-director", "SECONDARY"))
        self.assertEqual(match_title("VP Sales"), ("sales-revops-leader", "SECONDARY"))
    def test_titles_seen_in_live_run(self):
        self.assertEqual(match_title("Head of Information Security"), ("ciso-security-leader", "PRIMARY"))
        self.assertEqual(match_title("Chief Compliance Officer"), ("compliance-officer", "SECONDARY"))  # regulatory, not the usual buyer
        self.assertEqual(match_title("Director, Compliance"), ("compliance-officer", "SECONDARY"))
        self.assertEqual(match_title("Head of Security Assurance"), ("grc-trust-leader", "PRIMARY"))
        self.assertEqual(match_title("Security Compliance Manager"), ("grc-trust-leader", "PRIMARY"))
        self.assertEqual(match_title("Head of IT Security"), ("ciso-security-leader", "PRIMARY"))
        self.assertEqual(match_title("Head of Product Compliance"), None)  # product role, not a GRC buyer
        self.assertEqual(match_title("Information Security GRC"), None)    # individual contributor
        self.assertEqual(match_title("IT Audit Leader"), None)

    def test_floqast_titles_from_int_3(self):
        self.assertEqual(match_title("VP Information Security & Compliance"), ("ciso-security-leader", "PRIMARY"))
        self.assertEqual(match_title("Director, Risk & Compliance"), ("compliance-officer", "SECONDARY"))
        self.assertEqual(match_title("Sr Director of Governance Risk and Compliance"), ("grc-trust-leader", "PRIMARY"))  # governance, risk and compliance is GRC
        self.assertEqual(match_title("Director of Risk and Compliance"), ("compliance-officer", "SECONDARY"))
        self.assertIsNone(match_title("Head of Compliance GTM"))            # go-to-market role
        self.assertIsNone(match_title("Director of Sales Compliance"))
        self.assertEqual(match_title("VP Sales"), ("sales-revops-leader", "SECONDARY"))  # sales persona itself still matches

    def test_vice_president_is_vp(self):
        self.assertEqual(match_title("Vice President, Information Security & Compliance"), ("ciso-security-leader", "PRIMARY"))  # Clay's long form (FloQast)
        self.assertEqual(match_title("Vice President of Security"), ("ciso-security-leader", "PRIMARY"))
        self.assertEqual(match_title("Senior Vice President, Information Security"), ("ciso-security-leader", "PRIMARY"))  # an SVP is at least a VP
        self.assertEqual(match_title("EVP Security"), ("ciso-security-leader", "PRIMARY"))
        self.assertEqual(match_title("V.P. Sales"), ("sales-revops-leader", "SECONDARY"))

    def test_engineering_roles_are_not_security_buyers(self):
        for t in ["Director, Security Engineering", "Head of Security Architecture", "Director of Detection Engineering"]:
            self.assertIsNone(match_title(t), t)
        self.assertEqual(match_title("Security Compliance Engineer Manager"), None)  # no persona title matches it anyway
        self.assertEqual(match_title("Director of Security"), ("ciso-security-leader", "PRIMARY"))

    def test_blocked_and_unknown(self):
        for t in ["Security Intern", "Recruiter, Security", "Former CISO", "Marketing Manager", "", "Security Advisor"]:
            self.assertIsNone(match_title(t), t)
    def test_primary_beats_secondary(self):
        self.assertEqual(match_title("Head of IT and Security"), ("ciso-security-leader", "PRIMARY"))

class Preference(unittest.TestCase):
    def test_signal_to_persona(self):
        self.assertEqual(preferred_persona("hire_grc"), "grc-trust-leader")
        self.assertEqual(preferred_persona("trust_gap"), "ciso-security-leader")
        self.assertIsNone(preferred_persona("questionnaire_pain_unknown"))
        self.assertIsNone(preferred_persona("hire_grc", [p for p in load_personas() if p["role"] == "SECONDARY"]))

def row(**k):
    base = dict(canonical_domain="acme.com", persona_status="VERIFIED", persona_role="PRIMARY", person_name="A B", title="CISO",
                person_linkedin_url="https://linkedin.com/in/ab", email="a@acme.com", email_source="clay", email_status="FOUND",
                verification_notes="Clay: current role confirmed 2026-11", signal_score="12", employment_sources="1", role_start="2024-03")
    base.update(k); return base

class Validate(unittest.TestCase):
    def test_treg_requires_named_provider_and_keeps_verification_gates(self):
        self.assertEqual(self.errs(row(email_source='treg:apollo')), [])
        for source in ['treg', 'treg:', 'treg:guessed email']:
            self.assertTrue(self.errs(row(email_source=source)))
        self.assertTrue(self.errs(row(email_source='treg:apollo', employment_sources='0')))
        self.assertTrue(self.errs(row(email_source='treg:apollo', role_start='2026-10', employment_sources='1')))
        self.assertTrue(self.errs(row(email_source='treg:apollo', email='a@other.com')))

    def errs(self, *rows): return check(list(rows), as_of=__import__('datetime').date(2026, 11, 25))
    def test_good_rows(self):
        self.assertEqual(self.errs(row()), [])
        self.assertEqual(self.errs(row(persona_status="RESEARCH_HOLD", persona_role="", person_name="", title="", person_linkedin_url="", email="", email_source="", email_status="NOT_FOUND", verification_notes="Clay, Sumble: no security or GRC titles")), [])
    def test_guessed_email_rejected(self):
        self.assertTrue(any("never guess" in e for e in self.errs(row(email_source=""))))
        self.assertTrue(any("never guess" in e for e in self.errs(row(email_source="pattern-guess"))))
    def test_wrong_role_and_title(self):
        self.assertTrue(any("persona_role should be" in e for e in self.errs(row(persona_role="SECONDARY"))))
        self.assertTrue(any("matches no persona" in e for e in self.errs(row(title="Marketing Manager"))))
    def test_domain_mismatch_and_duplicates(self):
        self.assertTrue(any("does not match" in e for e in self.errs(row(email="a@gmail.com"))))
        self.assertTrue(any("duplicate" in e for e in self.errs(row(), row())))
    def test_new_hire_needs_two_sources(self):
        one = self.errs(row(role_start="2026-09", employment_sources="1"))
        self.assertTrue(any("under 6 months" in e for e in one))
        self.assertEqual(self.errs(row(role_start="2026-09", employment_sources="2")), [])
        self.assertEqual(self.errs(row(role_start="2025-07", employment_sources="1")), [])  # long tenure, one source is fine
        self.assertTrue(any("role_start" in e for e in self.errs(row(role_start=""))))
        self.assertTrue(any("employment_sources" in e for e in self.errs(row(employment_sources="0"))))

    def test_a_secondary_buyer_must_fit_the_signal(self):
        sales = dict(title="VP Sales EMEA", persona_role="SECONDARY", observed_fact_signal="trust_gap")
        self.assertTrue(any("does not fit the observed signal" in e for e in self.errs(row(**sales))))
        self.assertEqual(self.errs(row(title="VP Sales EMEA", persona_role="SECONDARY", observed_fact_signal="questionnaire_pain")), [])
        self.assertEqual(self.errs(row(title="IT Director", persona_role="SECONDARY", observed_fact_signal="trust_gap")), [])  # generic persona fits any signal
        self.assertEqual(self.errs(row(**dict(sales, persona_status="UNVERIFIED", email="", email_source="", email_status="SKIPPED_LOW_SIGNAL", signal_score="3"))), [])
        self.assertFalse(fits_signal("sales-revops-leader", "trust_gap")); self.assertTrue(fits_signal("it-director", "trust_gap"))

    def test_company_linkedin_url_never_trips_a_hold_row(self):
        hold = row(persona_status="RESEARCH_HOLD", persona_role="", person_name="", title="", person_linkedin_url="", email="", email_source="",
                   email_status="NOT_FOUND", verification_notes="Clay: nobody", linkedin_url="https://www.linkedin.com/company/acme")  # stage 1 company page
        self.assertEqual(self.errs(hold), [])
        self.assertTrue(any("must not name" in e for e in self.errs(dict(hold, person_linkedin_url="https://linkedin.com/in/x"))))

    def test_hold_must_be_empty(self):
        self.assertTrue(any("must not name" in e for e in self.errs(row(persona_status="RESEARCH_HOLD"))))
    def test_skipped_low_signal(self):
        ok = row(persona_status="UNVERIFIED", email="", email_source="", email_status="SKIPPED_LOW_SIGNAL", signal_score="3", verification_notes="email lookup skipped, signal below gate")
        self.assertEqual(self.errs(ok), [])
        self.assertTrue(any("cannot be VERIFIED" in e for e in self.errs({**ok, "persona_status": "VERIFIED"})))
        self.assertTrue(any("gate" in e for e in self.errs({**ok, "signal_score": "20"})))

if __name__ == "__main__":
    unittest.main()


class GrcExpansion(unittest.TestCase):
    def test_governance_risk_compliance_is_grc(self):
        from persona_rules import match_title
        for t in ("Sr Director of Governance Risk and Compliance", "Director, Governance, Risk & Compliance"):
            self.assertEqual(match_title(t), ("grc-trust-leader", "PRIMARY"), t)
