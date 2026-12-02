import sys, json, tempfile, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/discovery"))
import rank_candidates as rc

def row(name, domain, industry, hq, n, src="Clay"):
    return dict(company_name=name, domain=domain, linkedin_url="", industry=industry, hq_location=hq, employee_count=n, source=src, source_ref="r")

class Rank(unittest.TestCase):
    def test_orders_by_icp_fit_with_stable_ties(self):
        page = [row("Meh", "meh.io", "Retail", "Paris, France", "30"),
                row("Best", "best.com", "Software Development", "Austin, United States", "30"),
                row("Good", "good.com", "Financial Services", "London, United Kingdom", "30"),
                row("Tie A", "a.com", "Financial Services", "London, United Kingdom", "30")]
        ranked, _ = rc.rank([page])
        self.assertEqual([r["company_name"] for _, _, r in ranked], ["Best", "Good", "Tie A", "Meh"])
        self.assertEqual([f for f, _, _ in ranked], [40, 33, 33, 22])

    def test_ranges_and_blanks_do_not_crash_and_score_zero_size(self):
        ranked, _ = rc.rank([[row("Range", "r.com", "Financial Services", "New York, United States", "51-200"), row("Blank", "b.com", "Financial Services", "New York, United States", "")]])
        self.assertEqual([f for f, _, _ in ranked], [18, 18])

    def test_known_competitors_customers_and_duplicates_are_dropped(self):
        page = [row("Clay", "clay.com", "Software Development", "San Francisco, United States", "50"),
                row("SalesCaptain", "salescaptain.com", "Software Development", "San Francisco, United States", "50"),
                row("Dup", "dup.com", "Software Development", "Austin, United States", "30"),
                row("Dup Again", "https://www.dup.com/x", "Software Development", "Austin, United States", "30")]
        ranked, dropped = rc.rank([page])
        self.assertEqual([r["company_name"] for _, _, r in ranked], ["Dup"])
        self.assertEqual(len(dropped), 2)  # Clay (competitor) and SalesCaptain (customer); the duplicate Dup rows are merged into one, not dropped

    def test_description_keywords_break_ties_and_are_stripped(self):
        def r(name, d, desc): return dict(row(name, d, "Software Development", "Austin, United States", "30"), description=desc)
        page = [r("Plain", "p.com", "A tool for designers."), r("Regulated", "r.com", "Outbound lead generation and cold email agency."),
                r("Some", "s.com", "GTM enrichment software.")]
        ranked, _ = rc.rank([page])
        self.assertEqual([x["company_name"] for _, _, x in ranked], ["Regulated", "Some", "Plain"])
        self.assertTrue(all("description" not in x for _, _, x in ranked))
        self.assertEqual({f for f, _, _ in ranked}, {40})  # reported fit stays the firmographic score

    def test_lane_weights_come_from_icp_md(self):
        self.assertEqual(rc.lane_weights(), {"fit": 0, "hiring": 3, "tech": 2, "buyer": 1, "lookalike": 4})  # lookalike is a code default until icp.md lists the lane

    def test_lanes_outrank_fit_and_merge_across_pages(self):
        def r(n, d, lanes, ind="Software Development", hq="Austin, United States"):
            return dict(row(n, d, ind, hq, "30"), lanes=lanes)
        p1 = [r("Plain", "plain.com", ["fit"]), r("Hirer", "hirer.com", ["hiring"], hq="Paris, France"), r("Techie", "techie.com", ["tech"])]
        p2 = [r("Both", "both.com", ["tech"]), r("Both", "both.com", ["hiring"]), r("Buyer", "buyer.com", ["buyer"])]
        ranked, _ = rc.rank([p1, p2])
        self.assertEqual([x["company_name"] for _, _, x in ranked], ["Both", "Hirer", "Techie", "Buyer", "Plain"])  # 5 > 3 (even with a worse geo) > 2 > 1 > 0
        both = ranked[0]
        self.assertEqual(both[1], ["hiring", "tech"]); self.assertTrue(both[2]["source_ref"].endswith("| lanes: hiring, tech"))
        self.assertEqual(len([1 for _, _, x in ranked if x["company_name"] == "Both"]), 1)

    def test_description_language_outranks_lane_weight_and_staffing_is_noise(self):
        def r(n, d, lanes, desc): return dict(row(n, d, "Business Consulting and Services", "Austin, United States", "30"), lanes=lanes, description=desc)
        page = [r("Hirer", "hirer.com", ["hiring"], "Cloud software for hospitals."),
                r("Agency", "agency.com", ["fit"], "Outbound lead generation and cold email for B2B teams."),
                r("Recruiter", "rec.com", ["hiring"], "We are a staffing and recruiting partner for outbound lead generation roles.")]
        ranked, dropped = rc.rank([page])
        self.assertEqual([x["company_name"] for _, _, x in ranked], ["Agency", "Hirer"])   # 3 keyword hits beat a hiring lane with none
        self.assertEqual([n for n, _ in dropped], ["Recruiter"])

    def test_noise_is_dropped(self):
        pe = dict(row("Thoma Bravo", "tb.com", "Financial Services", "Chicago, United States", "337"), description="The world's largest software-focused investment firm with $170B in assets under management.")
        parent = dict(row("Roper", "roper.com", "Software Development", "Sarasota, United States", "406"), size="10,001+")
        ok = dict(row("Real Co", "real.com", "Software Development", "Austin, United States", "30"), size="201-500")
        ranked, dropped = rc.rank([[pe, parent, ok]])
        self.assertEqual([x["company_name"] for _, _, x in ranked], ["Real Co"])
        self.assertEqual({n for n, _ in dropped}, {"Thoma Bravo", "Roper"})

    def test_small_company_with_a_huge_size_bucket_is_kept_and_partners_and_weak_noise_are_handled(self):
        small = dict(row("Grow Co", "grow.com", "Business Consulting and Services", "Austin, United States", "13"), size="10,001+", description="Outbound agency.")
        sw = dict(row("Termgrid", "termgrid.com", "Software Development", "Austin, United States", "48"), description="Software for private equity portfolio teams.")
        fund = dict(row("Fund Co", "fund.com", "Financial Services", "Austin, United States", "48"), description="A private equity firm.")
        partner = row("Smartlead", "smartlead.ai", "Software Development", "Austin, United States", "158")
        ranked, dropped = rc.rank([[small, sw, fund, partner]])
        self.assertEqual({x["company_name"] for _, _, x in ranked}, {"Grow Co", "Termgrid"})
        self.assertEqual({n for n, _ in dropped}, {"Fund Co", "Smartlead"})
    def test_agency_terms_outrank_platform_vendors_with_the_same_keywords(self):
        def r(n, d, desc): return dict(row(n, d, "Business Consulting and Services", "Austin, United States", "30"), description=desc)
        ranked, _ = rc.rank([[r("Tool", "tool.com", "Outbound lead generation platform for SDR teams."), r("Shop", "shop.com", "A done-for-you outbound and lead generation agency.")]])
        self.assertEqual([x["company_name"] for _, _, x in ranked], ["Shop", "Tool"])

    def test_fields_are_untouched(self):
        r0 = row("Best", "best.com", "Software Development", "Austin, United States", "30")
        self.assertEqual(rc.rank([[dict(r0)]])[0][0][2], r0)

if __name__ == "__main__":
    unittest.main()
