import sys, csv, json, tempfile, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/cleanup"))
import evidence_from_matches as e
import cleanup

HEAD = "company_name,domain,linkedin_url,industry,hq_location,employee_count,source,source_ref\n"
ROWS = ("Acme Inc,https://www.acme.com/x,,Software,US,300,Clay,r1\n"
        "Widget Co,widget.io,,Software,US,300,Clay,r2\n"
        "Beta Bank,beta.bank,,Financial Services,UK,500,Clay,r3\n")

def run_dir():
    d = pathlib.Path(tempfile.mkdtemp()); (d / "01_candidates.csv").write_text(HEAD + ROWS); return d

class Evidence(unittest.TestCase):
    def test_names_lists_candidates_with_canonical_domains(self):
        self.assertEqual(e.names(run_dir())[0], {"company_name": "Acme Inc", "domain": "acme.com"})

    def test_matches_become_evidence_and_feed_cleanup(self):
        d = run_dir(); out = d / "ev.csv"
        matches = [{"source": "https://drata.com/partners/x", "reason": "drata_partner", "names": ["Widget Co", "Someone Else"], "read": True, "complete": True}]
        ev, gaps, unmatched = e.build(d, matches, out)
        self.assertEqual(ev, [("widget.io", "drata_partner", "https://drata.com/partners/x")]); self.assertEqual(unmatched, ["Someone Else"]); self.assertEqual(gaps, [])
        cleanup.cleanup(d, ROOT / "brain/context/icp.md", [out])
        dropped = list(csv.DictReader(open(d / "02_dropped.csv")))
        self.assertEqual([x["domain"] for x in dropped], ["widget.io"]); self.assertIn("drata_partner", dropped[0]["reason"])
        self.assertEqual(len(list(csv.DictReader(open(d / "02_clean.csv")))), 2)

    def test_unreadable_or_partial_sources_are_logged_as_gaps(self):
        d = run_dir()
        _, gaps, _ = e.build(d, [{"source": "https://drata.com/customers", "reason": "existing_customer", "names": [], "read": True, "complete": False},
                                 {"source": "https://drata.com/partners/y", "reason": "drata_partner", "names": [], "read": False}], d / "ev.csv")
        self.assertEqual(len(gaps), 2)
        log = (d / "run.log.md").read_text()
        self.assertEqual(log.count("EVIDENCE GAP"), 2); self.assertIn("lists only a subset", log); self.assertIn("could not be read", log)

if __name__ == "__main__":
    unittest.main()
