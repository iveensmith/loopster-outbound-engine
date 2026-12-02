import sys, datetime, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/signals"))
import ats
from brain_lists import signal_table, tech_lists, compound_table
from score_signals import score_row

TODAY = datetime.date(2026, 11, 25)
T, TECH = signal_table(), tech_lists()

def posting(title, days_ago, text="Own outbound."):
    d = (TODAY - datetime.timedelta(days=days_ago)).isoformat()
    return {"title": title, "url": f"https://x.example/{title.replace(' ', '-')}", "posted": d, "department": "", "text": text}

class NewSignals(unittest.TestCase):
    def ids(self, posts): return [c["id"] for c in ats.candidates(posts, TODAY)]
    def test_hiring_burst_needs_two_distinct_recent_roles(self):
        one = [posting("GTM Engineer", 5)]
        two = one + [posting("Sales Development Representative", 20)]
        old = one + [posting("Sales Development Representative", 60)]
        self.assertNotIn("hiring_burst", self.ids(one)); self.assertIn("hiring_burst", self.ids(two)); self.assertNotIn("hiring_burst", self.ids(old))
        c = [c for c in ats.candidates(two, TODAY) if c["id"] == "hiring_burst"][0]
        self.assertIn("2 roles in 45 days", c["evidence"]); self.assertEqual(c["date_source"], "ats")
    def test_same_title_twice_is_not_a_burst(self):
        self.assertNotIn("hiring_burst", self.ids([posting("GTM Engineer", 5), posting("GTM Engineer", 9)]))
    def test_mcp_builder_reads_the_posting_text_of_gtm_roles_only(self):
        self.assertIn("mcp_builder", self.ids([posting("GTM Engineer", 5, "You will build workflows with Claude Code and our MCP server.")]))
        self.assertNotIn("mcp_builder", self.ids([posting("GTM Engineer", 5, "You will own list building.")]))
        self.assertNotIn("mcp_builder", self.ids([posting("Account Executive", 5, "We use Claude Code internally.")]))
    def test_new_signal_types_and_labels(self):
        triggers = ("hire_gtm_engineer", "hiring_burst", "new_leader", "funding", "new_offering", "client_growth", "credit_pain", "tool_change", "competitor_change", "gtm_content", "conference", "acquisition", "clay_legacy_plan", "clay_community_question")
        contexts = ("tool_in_job", "clay_user", "sender_stack", "mcp_builder", "multi_client", "data_margin", "directory_listing", "clay_partner_outbound", "scripts_off_clay", "quality_guarantee", "website_visit")
        for sid in triggers: self.assertEqual(T[sid]["type"], "trigger", sid); self.assertTrue(T[sid]["label"] and T[sid]["label"] != sid)
        for sid in contexts: self.assertEqual(T[sid]["type"], "context", sid)
        self.assertEqual(set(T), set(triggers) | set(contexts))
    def test_combined_bonus_adds_points_inside_the_cap(self):
        run = lambda s: score_row({"signal_list": s, "tech_stack": ""}, T, TECH, TODAY)
        a = "clay_user|2026-11-10|https://a.example/tools|observed"; b = "credit_pain|2026-11-12|https://p.example/post|page"
        self.assertEqual(run(a)["signal_score"], "6"); self.assertEqual(run(a + ";" + b)["signal_score"], "18")  # 6 + 8 + bonus 4
        self.assertIn("credit_squeeze(+4)", run(a + ";" + b)["evidence_notes"])
        self.assertEqual(set(compound_table()), {"credit_squeeze", "agency_scaling", "build_in_code", "legacy_squeeze", "margin_trap"})
    def test_new_clay_signals_score_and_combine(self):
        run = lambda s: score_row({"signal_list": s, "tech_stack": ""}, T, TECH, TODAY)
        a = "clay_legacy_plan|2026-11-20|https://community.example/t/1|page"; b = "clay_user|2026-11-10|https://a.example/tools|observed"
        self.assertEqual(run(a)["signal_score"], "7"); self.assertEqual(run(a + ";" + b)["signal_score"], "17")  # 7 + 6 + bonus 4
        self.assertIn("legacy_squeeze(+4)", run(a + ";" + b)["evidence_notes"])
        c = "data_margin|2026-11-10|https://a.example/pricing|observed"; d = "quality_guarantee|2026-11-10|https://a.example/pricing|observed"
        self.assertEqual(run(c + ";" + d)["signal_score"], "13")  # 5 + 5 + bonus 3
        self.assertIn("margin_trap(+3)", run(c + ";" + d)["evidence_notes"])
        self.assertEqual(run("clay_community_question|2026-09-01|https://community.example/t/2|page")["signal_score"], "0")  # 85 days, window 60
    def test_scripts_off_clay_needs_clay_and_code_in_a_gtm_post(self):
        self.assertIn("scripts_off_clay", self.ids([posting("GTM Engineer", 5, "You will build in Clay and write Python scripts for the heavy steps.")]))
        self.assertNotIn("scripts_off_clay", self.ids([posting("GTM Engineer", 5, "You will build in Clay.")]))
        self.assertNotIn("scripts_off_clay", self.ids([posting("GTM Engineer", 5, "You will write Python scripts.")]))
        self.assertNotIn("scripts_off_clay", self.ids([posting("Account Executive", 5, "Clay and Python are used here.")]))
    def test_upcoming_conference_counts_but_other_future_dates_do_not(self):
        run = lambda s: score_row({"signal_list": s, "tech_stack": ""}, T, TECH, TODAY)
        self.assertEqual(run("conference|2026-12-08|https://e.example/c|page")["signal_score"], "3")      # 13 days ahead
        self.assertEqual(run("conference|2027-03-01|https://e.example/c|page")["signal_score"], "0")      # beyond 60 days
        self.assertEqual(run("hire_gtm_engineer|2026-12-08|https://e.example/j|ats")["signal_score"], "0")  # future posting is invalid
    def test_total_stays_capped_at_30(self):
        s = ";".join(f"{i}|2026-11-20|https://e.example/{i}|ats" for i in ("hiring_burst", "credit_pain", "tool_change", "new_leader", "new_offering"))
        self.assertEqual(score_row({"signal_list": s, "tech_stack": ""}, T, TECH, TODAY)["signal_score"], "30")

if __name__ == "__main__":
    unittest.main()


class LeadAndSeen(unittest.TestCase):
    def test_lead_trigger_prefers_fresh_then_points(self):
        from brain_lists import lead_trigger
        s = "hire_gtm_engineer|2026-10-20|https://a.example/j|ats;acquisition|2026-11-20|https://a.example/a|press;clay_user|2026-11-25|https://t.example|observed"
        self.assertEqual(lead_trigger(s, T, TODAY), ("acquisition", "2026-11-20"))      # fresh beats a heavier but older trigger; context never leads
        old = "hire_gtm_engineer|2026-10-01|https://a.example/j|ats;acquisition|2026-08-01|https://a.example/a|press"
        self.assertEqual(lead_trigger(old, T, TODAY)[0], "hire_gtm_engineer")                      # nothing fresh: most points
        self.assertIsNone(lead_trigger("clay_user|2026-11-25|https://t.example|observed", T, TODAY))
    def test_seen_memory(self):
        import tempfile, csv, os, time
        sys.path.insert(0, str(ROOT / "scripts/discovery"))
        from seen import seen_domains
        with tempfile.TemporaryDirectory() as d:
            for name, age in (("r1", 2), ("r2", 90)):
                os.makedirs(f"{d}/{name}"); path = f"{d}/{name}/05_scored.csv"
                with open(path, "w", newline="") as f:
                    w = csv.writer(f); w.writerow(["domain"]); w.writerow([f"{name}.example"])
                t = time.time() - age * 86400; os.utime(path, (t, t))
            self.assertEqual(set(seen_domains(d, 30)), {"r1.example"})
            self.assertEqual(set(seen_domains(d, 30, exclude_run="r1")), set())
            self.assertEqual(set(seen_domains(d, 365)), {"r1.example", "r2.example"})
