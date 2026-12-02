import sys, json, tempfile, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/discovery"))
import rank_candidates as rc

def row(name, domain, industry, hq, n, src="Clay"):
    return dict(company_name=name, domain=domain, linkedin_url="", industry=industry, hq_location=hq, employee_count=n, source=src, source_ref="r")

class Rank(unittest.TestCase):
    def test_orders_by_icp_fit_with_stable_ties(self):
        page = [row("Meh", "meh.io", "Retail", "Paris, France", "300"),
                row("Best", "best.com", "Software Development", "Austin, United States", "300"),
                row("Good", "good.com", "Financial Services", "London, United Kingdom", "300"),
                row("Tie A", "a.com", "Financial Services", "London, United Kingdom", "300")]
        ranked, _ = rc.rank([page])
        self.assertEqual([r["company_name"] for _, _, r in ranked], ["Best", "Good", "Tie A", "Meh"])
        self.assertEqual([f for f, _, _ in ranked], [40, 37, 37, 22])

    def test_ranges_and_blanks_do_not_crash_and_score_zero_size(self):
        ranked, _ = rc.rank([[row("Range", "r.com", "Financial Services", "New York, United States", "51-200"), row("Blank", "b.com", "Financial Services", "New York, United States", "")]])
        self.assertEqual([f for f, _, _ in ranked], [25, 25])

    def test_known_competitors_customers_and_duplicates_are_dropped(self):
        page = [row("Vanta", "vanta.com", "Software Development", "San Francisco, United States", "500"),
                row("GitLab", "gitlab.com", "Software Development", "San Francisco, United States", "500"),
                row("Dup", "dup.com", "Software Development", "Austin, United States", "300"),
                row("Dup Again", "https://www.dup.com/x", "Software Development", "Austin, United States", "300")]
        ranked, dropped = rc.rank([page])
        self.assertEqual([r["company_name"] for _, _, r in ranked], ["Dup"])
        self.assertEqual(len(dropped), 2)  # Vanta (competitor) and GitLab (customer); the duplicate Dup rows are merged into one, not dropped

    def test_description_keywords_break_ties_and_are_stripped(self):
        def r(name, d, desc): return dict(row(name, d, "Software Development", "Austin, United States", "300"), description=desc)
        page = [r("Plain", "p.com", "A tool for designers."), r("Regulated", "r.com", "SOC 2 compliant platform for banks and insurance carriers."),
                r("Some", "s.com", "Enterprise security software.")]
        ranked, _ = rc.rank([page])
        self.assertEqual([x["company_name"] for _, _, x in ranked], ["Regulated", "Some", "Plain"])
        self.assertTrue(all("description" not in x for _, _, x in ranked))
        self.assertEqual({f for f, _, _ in ranked}, {40})  # reported fit stays the firmographic score

    def test_lane_weights_come_from_icp_md(self):
        self.assertEqual(rc.lane_weights(), {"fit": 0, "hiring": 3, "tech": 2, "buyer": 1, "lookalike": 4})  # lookalike is a code default until icp.md lists the lane

    def test_lanes_outrank_fit_and_merge_across_pages(self):
        def r(n, d, lanes, ind="Software Development", hq="Austin, United States"):
            return dict(row(n, d, ind, hq, "300"), lanes=lanes)
        p1 = [r("Plain", "plain.com", ["fit"]), r("Hirer", "hirer.com", ["hiring"], hq="London, United Kingdom"), r("Techie", "techie.com", ["tech"])]
        p2 = [r("Both", "both.com", ["tech"]), r("Both", "both.com", ["hiring"]), r("Buyer", "buyer.com", ["buyer"])]
        ranked, _ = rc.rank([p1, p2])
        self.assertEqual([x["company_name"] for _, _, x in ranked], ["Both", "Hirer", "Techie", "Buyer", "Plain"])  # 5 > 3 (even with a worse geo) > 2 > 1 > 0
        both = ranked[0]
        self.assertEqual(both[1], ["hiring", "tech"]); self.assertTrue(both[2]["source_ref"].endswith("| lanes: hiring, tech"))
        self.assertEqual(len([1 for _, _, x in ranked if x["company_name"] == "Both"]), 1)

    def test_noise_is_dropped(self):
        pe = dict(row("Thoma Bravo", "tb.com", "Financial Services", "Chicago, United States", "337"), description="The world's largest software-focused investment firm with $170B in assets under management.")
        parent = dict(row("Roper", "roper.com", "Software Development", "Sarasota, United States", "406"), size="10,001+")
        ok = dict(row("Real Co", "real.com", "Software Development", "Austin, United States", "300"), size="201-500")
        ranked, dropped = rc.rank([[pe, parent, ok]])
        self.assertEqual([x["company_name"] for _, _, x in ranked], ["Real Co"])
        self.assertEqual({n for n, _ in dropped}, {"Thoma Bravo", "Roper"})

    def test_fields_are_untouched(self):
        r0 = row("Best", "best.com", "Software Development", "Austin, United States", "300")
        self.assertEqual(rc.rank([[dict(r0)]])[0][0][2], r0)

if __name__ == "__main__":
    unittest.main()
