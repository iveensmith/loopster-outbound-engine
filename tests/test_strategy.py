import sys, pathlib, tempfile, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/strategy"))
import check_strategy as cs

HEAD = "| Segment | Product fit | Pain evidence | Live trigger | Reachability | Proof | Total | Evidence |\n|---|---|---|---|---|---|---|---|\n"
def seg(rows, chosen="Agencies", why="It has the highest total.", buyer=None):
    buyer = buyer if buyer is not None else "- Signs the deal: founder\n- Uses it: GTM engineer\n- Cares about: margin\n- Broken today: metered data [source: x]\n- Objections: migration risk"
    return f"# Segment\n## Candidates\n{HEAD}{rows}\n## Chosen segment\n{chosen}\n## Why this one\n{why}\n## Out of scope\nNone.\n## Buyer and problem\n{buyer}\n## Open questions\nSize.\n"
ROWS = ("| Agencies | 5 | 4 | 4 | 4 | 4 | 21 | [source: icp.md] |\n| In-house teams | 4 | 3 | 3 | 3 | 2 | 15 | [assumption] |\n| Enterprise RevOps | 2 | 2 | 1 | 2 | 1 | 8 | [source: vs-clay page] |")

THESIS = ("# Thesis\n## Point of view\nMargin is set by what a meeting costs, and metered data hides that cost.\n"
          "## Economic story\nLoopster Unlimited is $1,299 a month [source: company.md].\nClay Growth at $495 times three clients is $1,485 [illustration]\n"
          "## Proof\n- Prospeqt says build speed is up at least 2x [source: case-studies.md]\n## What we do not have\nNo revenue or time-saved figures.\n"
          "## Message map\n| Reader | Outcome | Ask |\n|---|---|---|\n| Founder | Fixed data cost | Interested? |\n")

class Segment(unittest.TestCase):
    def test_valid(self): self.assertEqual(cs.check_segment(seg(ROWS)), [])
    def test_total_must_be_the_sum(self):
        self.assertTrue(any("should be 21" in e for e in cs.check_segment(seg(ROWS.replace("| 21 |", "| 22 |")))))
    def test_scores_range_and_evidence_tags(self):
        self.assertTrue(any("1-5" in e for e in cs.check_segment(seg(ROWS.replace("| 5 | 4 | 4 | 4 | 4 | 21 |", "| 9 | 4 | 4 | 4 | 4 | 25 |")))))
        self.assertTrue(any("tag" in e for e in cs.check_segment(seg(ROWS.replace("[assumption]", "trust me")))))
    def test_needs_three_candidates_and_the_columns(self):
        self.assertTrue(any("at least 3" in e for e in cs.check_segment(seg(ROWS.splitlines()[0]))))
        self.assertTrue(any("columns" in e for e in cs.check_segment(seg(ROWS).replace("Reachability", "Reach"))))
    def test_chosen_must_be_a_candidate_and_the_highest_unless_overridden(self):
        self.assertTrue(any("one of the candidates" in e for e in cs.check_segment(seg(ROWS, chosen="Startups"))))
        self.assertTrue(any("highest Total" in e for e in cs.check_segment(seg(ROWS, chosen="In-house teams"))))
        self.assertEqual(cs.check_segment(seg(ROWS, chosen="In-house teams", why="Override: we already have their data.")), [])
    def test_buyer_lines_and_headings(self):
        self.assertTrue(any("Objections" in e for e in cs.check_segment(seg(ROWS, buyer="- Signs the deal: x\n- Uses it: y\n- Cares about: z\n- Broken today: w"))))
        self.assertTrue(any("missing heading" in e for e in cs.check_segment("# x\n## Candidates\n")))

class Thesis(unittest.TestCase):
    def test_valid(self): self.assertEqual(cs.check_thesis(THESIS), [])
    def test_untagged_numbers_are_rejected(self):
        bad = THESIS.replace("is $1,299 a month [source: company.md]", "is $1,299 a month")
        self.assertTrue(any("needs a [source" in e for e in cs.check_thesis(bad)))
        self.assertTrue(any("needs a [source" in e for e in cs.check_thesis(THESIS.replace("[illustration]", "").replace("[source: case-studies.md]", ""))))
    def test_proof_may_only_name_customers_from_the_proof_table(self):
        real, cs.proof_customers = cs.proof_customers, (lambda: {"prospeqt"})
        try:
            errs = cs.check_thesis(THESIS.replace("- Prospeqt says", "- SalesCaptain says"))
        finally:
            cs.proof_customers = real
        self.assertTrue(any("SalesCaptain" in e and "proof table" in e for e in errs))
        self.assertEqual(cs.check_thesis(THESIS), [])
    def test_point_of_view_length_banned_phrases_and_missing_gaps(self):
        self.assertTrue(any("90 words" in e for e in cs.check_thesis(THESIS.replace("Margin is set", "word " * 95 + "Margin is set"))))
        self.assertTrue(any("banned phrase" in e for e in cs.check_thesis(THESIS.replace("Margin is set", "A game-changer: margin is set"))))
        self.assertTrue(any("What we do not have" in e for e in cs.check_thesis(THESIS.replace("No revenue or time-saved figures.", ""))))

class Cli(unittest.TestCase):
    def test_cli_exit_codes(self):
        import subprocess
        d = pathlib.Path(tempfile.mkdtemp()); (d / "00a_segment.md").write_text(seg(ROWS)); (d / "00b_thesis.md").write_text(THESIS)
        r = subprocess.run([sys.executable, str(ROOT / "scripts/strategy/check_strategy.py"), str(d)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout)
        (d / "00b_thesis.md").write_text(THESIS.replace("[illustration]", ""))
        self.assertEqual(subprocess.run([sys.executable, str(ROOT / "scripts/strategy/check_strategy.py"), str(d)], capture_output=True, text=True).returncode, 1)

if __name__ == "__main__":
    unittest.main()
