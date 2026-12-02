import sys, datetime, pathlib, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/signals"))
import ats
from brain_lists import signal_table, tech_lists, compound_table
from score_signals import score_row

TODAY = datetime.date(2026, 11, 25)
T, TECH = signal_table(), tech_lists()

def posting(title, days_ago, text="Own audits."):
    d = (TODAY - datetime.timedelta(days=days_ago)).isoformat()
    return {"title": title, "url": f"https://x.example/{title.replace(' ', '-')}", "posted": d, "department": "", "text": text}

class NewSignals(unittest.TestCase):
    def ids(self, posts): return [c["id"] for c in ats.candidates(posts, TODAY)]
    def test_hiring_burst_needs_two_distinct_recent_roles(self):
        one = [posting("GRC Analyst", 5)]
        two = one + [posting("Security Compliance Manager", 20)]
        old = one + [posting("Security Compliance Manager", 60)]
        self.assertNotIn("hiring_burst", self.ids(one)); self.assertIn("hiring_burst", self.ids(two)); self.assertNotIn("hiring_burst", self.ids(old))
        c = [c for c in ats.candidates(two, TODAY) if c["id"] == "hiring_burst"][0]
        self.assertIn("2 roles in 45 days", c["evidence"]); self.assertEqual(c["date_source"], "ats")
    def test_same_title_twice_is_not_a_burst(self):
        self.assertNotIn("hiring_burst", self.ids([posting("GRC Analyst", 5), posting("GRC Analyst", 9)]))
    def test_framework_in_progress_reads_the_posting_text(self):
        self.assertIn("framework_in_progress", self.ids([posting("GRC Analyst", 5, "You will run our SOC 2 Type II and ISO 27001 audits.")]))
        self.assertNotIn("framework_in_progress", self.ids([posting("GRC Analyst", 5, "You will own risk processes.")]))
        self.assertNotIn("framework_in_progress", self.ids([posting("Sales Executive", 5, "We are SOC 2 compliant.")]))
    def test_new_signal_types_and_labels(self):
        for sid in ("hiring_burst", "first_compliance_owner", "framework_in_progress", "new_leader", "funding", "acquisition", "tool_change", "conference"):
            self.assertEqual(T[sid]["type"], "trigger", sid); self.assertTrue(T[sid]["label"] and T[sid]["label"] != sid)
    def test_combined_bonus_adds_points_inside_the_cap(self):
        run = lambda s: score_row({"signal_list": s, "tech_stack": ""}, T, TECH, TODAY)
        a = "funding|2026-11-10|https://n.example/f|press"; b = "upmarket|2026-11-12|https://j.example/u|ats"
        self.assertEqual(run(a)["signal_score"], "6"); self.assertEqual(run(a + ";" + b)["signal_score"], "15")  # 6 + 5 + bonus 4
        self.assertIn("unblocked_deal(+4)", run(a + ";" + b)["evidence_notes"])
        self.assertEqual(set(compound_table()), {"unblocked_deal", "audit_pain", "program_build"})
    def test_upcoming_conference_counts_but_other_future_dates_do_not(self):
        run = lambda s: score_row({"signal_list": s, "tech_stack": ""}, T, TECH, TODAY)
        self.assertEqual(run("conference|2026-12-08|https://e.example/c|page")["signal_score"], "3")      # 13 days ahead
        self.assertEqual(run("conference|2027-03-01|https://e.example/c|page")["signal_score"], "0")      # beyond 60 days
        self.assertEqual(run("hire_grc|2026-12-08|https://e.example/j|ats")["signal_score"], "0")         # future posting is invalid
    def test_total_stays_capped_at_30(self):
        s = ";".join(f"{i}|2026-11-20|https://e.example/{i}|ats" for i in ("hiring_burst", "first_compliance_owner", "tool_change", "new_leader", "hire_grc"))
        self.assertEqual(score_row({"signal_list": s, "tech_stack": ""}, T, TECH, TODAY)["signal_score"], "30")

if __name__ == "__main__":
    unittest.main()


class LeadAndSeen(unittest.TestCase):
    def test_lead_trigger_prefers_fresh_then_points(self):
        from brain_lists import lead_trigger
        s = "hire_grc|2026-10-20|https://a.example/j|ats;acquisition|2026-11-20|https://a.example/a|press;competitor_trust_center|2026-11-25|https://t.example|observed"
        self.assertEqual(lead_trigger(s, T, TODAY), ("acquisition", "2026-11-20"))      # fresh beats a heavier but older trigger; context never leads
        old = "hire_grc|2026-10-01|https://a.example/j|ats;acquisition|2026-08-01|https://a.example/a|press"
        self.assertEqual(lead_trigger(old, T, TODAY)[0], "hire_grc")                      # nothing fresh: most points
        self.assertIsNone(lead_trigger("competitor_trust_center|2026-11-25|https://t.example|observed", T, TODAY))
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
