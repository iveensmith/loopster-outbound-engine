import sys, csv, tempfile, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/report"))
from run_report import report

def write(d, name, rows):
    cols = list(rows[0]); w = csv.DictWriter(open(d / name, "w", newline=""), fieldnames=cols); w.writeheader(); w.writerows(rows)

class Report(unittest.TestCase):
    def test_flags_and_sections(self):
        d = pathlib.Path(tempfile.mkdtemp())
        write(d, "03_signals.csv", [
            {"company_name": "A", "signal_score": "12", "signals_checked": "hire_gtm_engineer;sender_stack", "signal_list": "hire_gtm_engineer|2026-11-10|https://a|ats", "observed_fact": "x", "own_product_tech": "", "competitor_tech": "vanta", "evidence_notes": "dropped funding: stale"},
            {"company_name": "B", "signal_score": "0", "signals_checked": "hire_gtm_engineer", "signal_list": "", "observed_fact": "", "own_product_tech": "safebase", "competitor_tech": "", "evidence_notes": ""}])
        write(d, "04_personas.csv", [
            {"canonical_domain": "a.com", "persona_status": "RESEARCH_HOLD", "persona_role": "", "person_name": "", "title": "", "person_linkedin_url": "", "email": "", "email_source": "", "email_status": "NOT_FOUND", "verification_notes": "tried clay", "signal_score": "12"}])
        (d / "run.log.md").write_text("- Credits: Firecrawl 40\n")
        text = report(d)
        for frag in ["3 signals: 2 rows", "2 cleanup: missing", "checks done: 3/", "existing customers (own_product_tech): 1", "signals the script dropped (stale/unsourced/aggregator): 1",
                     "rows with an observed fact: 1/2", "validator: 0 errors", "Firecrawl 40", "signals never checked on any row:"]:
            self.assertIn(frag, text)

    def test_missing_run_dir_files_do_not_crash(self):
        d = pathlib.Path(tempfile.mkdtemp())
        text = report(d)
        self.assertIn("1 discovery: missing", text)
        self.assertTrue(text.rstrip().endswith("- none"))

    def test_evidence_gaps_are_flagged(self):
        d = pathlib.Path(tempfile.mkdtemp())
        (d / "run.log.md").write_text("- EVIDENCE GAP: https://drata.com/customers lists only a subset; absence proves nothing\n")
        self.assertIn("EVIDENCE GAP: https://drata.com/customers lists only a subset", report(d).split("## Flags")[1])

    def test_old_format_run_is_not_flagged_as_unchecked(self):
        d = pathlib.Path(tempfile.mkdtemp())
        write(d, "03_signals.csv", [{"company_name": "A", "signal_score": "5", "signal_list": "", "observed_fact": "x", "evidence_notes": ""}])
        text = report(d)
        self.assertIn("predates the signals_checked column", text)
        self.assertNotIn("signals never checked", text)

if __name__ == "__main__":
    unittest.main()
