import sys, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/outreach")); sys.path.insert(0, str(ROOT / "scripts/scoring"))
import draft_outreach as d

URL = "https://trust.unlimit.com/"
SIG = "hire_gtm_engineer|2026-11-25|https://trust.unlimit.com/|observed"
def row(fact, body=None, subject="unlimit trust center"):
    r = dict(observed_fact=fact, observed_fact_url=URL, observed_fact_signal="hire_gtm_engineer", signal_list=SIG,
             fact_used=fact, fact_url=URL, subject=subject, body=body or "")
    return r

GOOD = ("Unlimit runs its trust center on Vanta. Teams that answer to several regulators often end up refreshing the same "
        "evidence by hand for each audit and each customer security review. Is that how it works at Unlimit today, or is most of it already automated?")

class OutreachQuality(unittest.TestCase):
    def test_uppercase_subject_is_rejected_in_saved_copy(self):
        fact = 'Unlimit runs its trust center on Vanta.'
        self.assertIn('subject must be lowercase', d.check_draft(row(fact, GOOD, subject='Unlimit Trust Center')))

    def test_scraper_jargon_facts_are_sent_back_to_stage_3(self):
        for bad in ["Unlimit's trust center is served with Vanta assets.", "The CNAME for trust.unlimit.com points to Vanta.", "The page loads scripts from vanta.com."]:
            self.assertIn("scraper output", d.fact_problem(row(bad)), bad)
        self.assertEqual(d.fact_problem(row("Unlimit runs its trust center on Vanta.")), "")

    def test_facts_with_a_url_or_hostname_are_sent_back_to_stage_3(self):
        for bad in ["Keeper runs its trust center (trust.keeper.io) on Vanta.", "See https://trust.keeper.io for details on Vanta.", "Unlimit is on Vanta at www.unlimit.com today."]:
            self.assertIn("URL or hostname", d.fact_problem(row(bad)), bad)
        self.assertEqual(d.fact_problem(row("Unlimit runs its trust center on Vanta.")), "")

    def test_a_well_written_draft_passes_the_checks(self):
        fact = "Unlimit runs its trust center on Vanta."
        self.assertEqual(d.check_draft(row(fact, GOOD)), [])

    def test_checks_reject_the_usual_failures(self):
        fact = "Unlimit runs its trust center on Vanta."
        self.assertTrue(any("include the supplied" in e for e in d.check_draft(row(fact, "Hello there. " + GOOD.replace(fact, "An unsupported statement.")))))
        self.assertTrue(any("one question" in e for e in d.check_draft(row(fact, GOOD.replace("today,", "today? Or")))))
        self.assertTrue(any("40-80" in e for e in d.check_draft(row(fact, fact + " Is that right?"))))
        self.assertTrue(any("meeting" in e for e in d.check_draft(row(fact, GOOD + " Can we schedule a call?"))))

if __name__ == "__main__":
    unittest.main()
