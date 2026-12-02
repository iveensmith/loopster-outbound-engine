import sys, json, csv, tempfile, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts/outreach"))
import score_review as s

class ScoreReview(unittest.TestCase):
    def run_check(self, cards):
        with tempfile.TemporaryDirectory() as d:
            run = pathlib.Path(d)
            with open(run / "06_drafts.csv", "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=["company_name", "domain", "contact_rank", "person_name", "draft_status", "subject", "body"]); w.writeheader()
                w.writerow(dict(company_name="Acme", domain="acme.example", contact_rank="1", person_name="Pat", draft_status="DRAFT", subject="hi", body="Acme is hiring a manager. Want it?"))
            (run / "06_scorecard.json").write_text(json.dumps(cards)); return s.check(run)
    GOOD = dict(domain="acme.example", contact_rank=1, scores=dict(relevance=5, clarity=5, proof=4, ask=5, brevity=5, deliverability=5), issues=[], summary="ok")
    def test_verdict_is_computed(self):
        rows, errs = self.run_check([self.GOOD]); self.assertEqual((errs, rows[0]["total"], rows[0]["verdict"]), ([], 29, "send"))
        low = dict(self.GOOD, scores=dict(relevance=2, clarity=3, proof=3, ask=3, brevity=3, deliverability=3), issues=[dict(quote="Want it?", why="vague", fix="name the thing")])
        rows, errs = self.run_check([low]); self.assertEqual((errs, rows[0]["verdict"]), ([], "rewrite"))
    def test_low_scores_need_exact_quotes(self):
        low = dict(self.GOOD, scores=dict(relevance=2, clarity=5, proof=5, ask=5, brevity=5, deliverability=5))
        self.assertTrue(any("quoted issue" in e for e in self.run_check([low])[1]))
        bad = dict(low, issues=[dict(quote="not in the email", why="x", fix="y")])
        self.assertTrue(any("not in the email" in e for e in self.run_check([bad])[1]))
    def test_every_draft_must_be_scored_and_scores_valid(self):
        self.assertTrue(any("no scorecard" in e for e in self.run_check([])[1]))
        self.assertTrue(any("integers 1-5" in e for e in self.run_check([dict(self.GOOD, scores=dict(relevance=9, clarity=5, proof=5, ask=5, brevity=5, deliverability=5))])[1]))

if __name__ == "__main__":
    unittest.main()
