import sys, json, csv, tempfile, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/lookalike")); sys.path.insert(0, str(ROOT / "scripts/discovery"))
import lookalike as lk
import rank_candidates as rc

WINS = [dict(company_name="Won A", domain="won-a.example", industry="Financial Services", employee_count="400", hq_location="Austin, Texas, United States", tech_stack="okta;aws", trigger="hire_grc"),
        dict(company_name="Won B", domain="won-b.example", industry="Insurance", employee_count="700", hq_location="New York, New York, United States", tech_stack="okta;workday"),
        dict(company_name="Won C", domain="won-c.example", industry="Hospitals and Health Care", employee_count="300", hq_location="Boston, Massachusetts, United States", tech_stack="okta;gcp")]
def cand(name, domain, ind, n, hq, tech=""):
    r = dict(company_name=name, domain=domain, linkedin_url="", industry=ind, hq_location=hq, employee_count=n, source="Clay", source_ref="q")
    if tech: r["tech_stack"] = tech
    return r

class Lookalike(unittest.TestCase):
    def write(self, rows, cols=None):
        d = pathlib.Path(tempfile.mkdtemp()); p = d / "w.csv"
        cols = cols or ["company_name", "domain", "industry", "employee_count", "hq_location", "tech_stack"]
        with open(p, "w", newline="") as f:
            w = csv.DictWriter(f, cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
        return p, d

    def test_needs_three_deals_and_required_columns(self):
        p, _ = self.write(WINS[:2])
        with self.assertRaises(ValueError): lk.load_wins(p)
        p, _ = self.write(WINS, cols=["company_name", "domain"])
        with self.assertRaises(ValueError): lk.load_wins(p)

    def test_duplicate_domains_rejected(self):
        p, _ = self.write(WINS + [dict(WINS[0], company_name="Again", domain="https://www.won-a.example/x")])
        with self.assertRaises(ValueError): lk.load_wins(p)

    def test_profile_keeps_industry_casing_and_flags_thin(self):
        prof = lk.build_profile(WINS)
        self.assertTrue(prof["thin"])
        self.assertIn("Financial Services", prof["search_hints"]["industries"])
        self.assertEqual(prof["search_hints"]["tech_vendors"][0], "okta")

    def test_identical_profile_scores_high_and_picks_nearest_win(self):
        s, w, traits, flags = lk.similarity(cand("Twin", "twin.example", "Insurance", "680", "New York, New York, United States", "okta;workday"), WINS)
        self.assertEqual(w["domain"], "won-b.example"); self.assertGreaterEqual(s, 90); self.assertEqual(flags, [])

    def test_unknown_size_and_tech_score_zero_and_are_flagged(self):
        s, _, _, flags = lk.similarity(cand("Blank", "blank.example", "Insurance", "", "New York, New York, United States"), WINS)
        self.assertEqual(s, 35 + 15); self.assertEqual(sorted(flags), ["size_unknown", "tech_unknown"])

    def test_size_points_fall_with_distance(self):
        self.assertEqual(lk.size_points(400, 400), 25); self.assertEqual(lk.size_points(400, 1600), 0); self.assertLess(lk.size_points(400, 800), 25)

    def test_rank_drops_customers_competitors_duplicates_and_weak_matches(self):
        page = [cand("Won A again", "won-a.example", "Financial Services", "400", "Austin, Texas, United States"),
                cand("Vanta", "vanta.com", "Software Development", "500", "San Francisco, United States"),
                cand("Good", "good.example", "Financial Services", "420", "Dallas, Texas, United States", "okta;aws"),
                cand("Good dup", "good.example", "Financial Services", "420", "Dallas, Texas, United States"),
                cand("Far", "far.example", "Retail", "30000", "Paris, France")]
        kept, dropped = lk.rank(WINS, [page])
        self.assertEqual([r["company_name"] for _, r, *_ in kept], ["Good"])
        self.assertEqual(len(dropped), 3)

    def test_outputs_feed_the_ranker_with_lookalike_lane(self):
        kept, _ = lk.rank(WINS, [[cand("Good", "good.example", "Financial Services", "420", "Dallas, Texas, United States", "okta")]])
        d = pathlib.Path(tempfile.mkdtemp()); lk.write_outputs(d, kept)
        page = json.loads((d / "lookalike_page.json").read_text())
        self.assertEqual(page[0]["lanes"], ["lookalike"]); self.assertIn("lookalike of won-a.example", page[0]["source_ref"])
        ranked, _ = rc.rank([page])
        self.assertIn("lanes: lookalike", ranked[0][2]["source_ref"])
        self.assertEqual(set(ranked[0][2]), {"company_name", "domain", "linkedin_url", "industry", "hq_location", "employee_count", "source", "source_ref"})
        self.assertIn("similarity", (d / "01a_lookalikes.csv").read_text())

class TestimonialSeed(unittest.TestCase):
    def test_public_testimonial_seed_is_a_valid_seed_with_sources(self):
        seed = ROOT / "seeds/testimonial-customers.csv"
        wins = lk.load_wins(seed)
        self.assertGreaterEqual(len(wins), 3)
        for w in wins:
            self.assertNotIn("example", w["domain"])
            self.assertIn("Read 2026-12-03", w["notes"]); self.assertIn("Testimonial on loopster.ai", w["notes"])
        # every testimonial customer is a public logo in icp.md, so it is dropped from lookalike results
        icp = (ROOT / "brain/context/icp.md").read_text()
        for w in wins: self.assertIn(w["company_name"], icp)
        kept, dropped = lk.rank(wins, [[cand("Scalantec", "scalantec.com", "Business Consulting and Services", "5", "Berlin, Germany")]])
        self.assertEqual(kept, []); self.assertEqual(dropped[0][1], "closed-won customer")

if __name__ == "__main__":
    unittest.main()
