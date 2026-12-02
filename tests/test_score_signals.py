import sys, datetime, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts/signals"))
from brain_lists import signal_table, tech_lists
from score_signals import score_row, check_fact

TODAY = datetime.date(2026, 11, 25)
T, TECH = signal_table(), tech_lists()

def run(signals, stack=""):
    return score_row({"signal_list": signals, "tech_stack": stack}, T, TECH, TODAY)

class ScoreSignals(unittest.TestCase):
    def test_basic_sum(self):
        r = run("hire_grc|2026-11-10|https://a.com/job|ats;funding|2026-06-01|https://n.com/x|press")
        self.assertEqual(r["signal_score"], "11")  # hire_grc 15d old: 8; funding 177d old: half of 5, rounded up = 3

    def test_trigger_recency_weighting(self):
        fresh = run("hire_grc|2026-11-10|https://a.com/job|ats")   # 15 days: full 8
        aging = run("hire_grc|2026-10-10|https://a.com/job|ats")   # 46 days: half 4
        self.assertEqual((fresh["signal_score"], aging["signal_score"]), ("8", "4"))
        self.assertIn("aged", aging["evidence_notes"])

    def test_context_signal_not_aged(self):
        r = run("competitor_trust_center|2026-09-01|https://trust.a.com|observed")  # 85 days, still full 6
        self.assertEqual(r["signal_score"], "6")
        self.assertIn("no why-now trigger", r["evidence_notes"])

    def test_signal_types(self):
        self.assertEqual({k for k, v in T.items() if v["type"] == "context"}, {"tool_in_job", "competitor_trust_center", "trust_gap", "vendor_list"})
        from brain_lists import why_now
        self.assertEqual(why_now("hire_grc|2026-11-10|https://a.com/j|ats;trust_gap|2026-11-25|https://a.com|observed", T), ["hire_grc (2026-11-10)"])

    def test_stale_signal_dropped(self):
        r = run("hire_grc|2026-08-01|https://a.com/job|ats")  # 116 days, window 60
        self.assertEqual(r["signal_score"], "0")
        self.assertIn("window 60d", r["evidence_notes"])

    def test_cap_at_30(self):
        s = ";".join(f"{k}|2026-11-20|https://x.com/{k}|ats" for k in ["hire_grc","tool_in_job","questionnaire_pain","trust_gap","new_leader"])
        self.assertEqual(run(s)["signal_score"], "30")  # 8+6+7+7+6 = 34 capped

    def test_missing_url_unknown_id_future_and_duplicate(self):
        r = run("hire_grc|2026-11-10||ats;bogus|2026-11-10|https://a.com|ats;funding|2027-01-01|https://a.com|press;trust_gap|2026-11-20|https://a.com|observed;trust_gap|2026-11-21|https://a.com|observed")
        self.assertEqual(r["signal_score"], "7")
        self.assertEqual(r["signal_list"].count("trust_gap"), 1)
        for frag in ["no source url", "unknown signal id", "in the future", "duplicate"]:
            self.assertIn(frag, r["evidence_notes"])

    def test_aggregator_date_and_old_format_rejected(self):
        r = run("hire_grc|2026-11-10|https://retool.com/careers/x|indeed;funding|2026-06-01|https://n.com/x")
        self.assertEqual(r["signal_score"], "0")
        self.assertIn("aggregator dates are not accepted", r["evidence_notes"])
        self.assertIn("malformed", r["evidence_notes"])

    def test_unchecked_signals_are_reported(self):
        r = score_row({"signal_list": "funding|2026-06-01|https://n.com/x|press", "signals_checked": "hire_grc;trust_gap", "tech_stack": ""}, T, TECH, TODAY)
        self.assertIn("unchecked (score may be understated)", r["evidence_notes"])
        self.assertNotIn("hire_grc,", r["evidence_notes"].split("unchecked")[1])
        self.assertEqual(set(r["signals_checked"].split(";")), {"hire_grc", "trust_gap", "funding"})

    def test_tech_fields(self):
        r = run("", "aws;okta;vanta;somethingelse")
        self.assertEqual(r["must_have_tech_hits"], "2")
        self.assertEqual(r["competitor_tech"], "vanta")

    def test_own_product_flags_existing_customer(self):
        r = run("", "aws;safebase")
        self.assertEqual(r["own_product_tech"], "safebase")
        self.assertIn("EXISTING CUSTOMER", r["evidence_notes"])
        self.assertEqual(run("", "aws")["own_product_tech"], "")

    def test_competitor_trust_center_signal_exists(self):
        self.assertEqual({k: T["competitor_trust_center"][k] for k in ("window", "points", "type")}, {"window": 90, "points": 6, "type": "context"})
        self.assertEqual(T["competitor_trust_center"]["label"], "Trust center run on a competitor")
        r = run("competitor_trust_center|2026-11-25|https://trust.x.com|observed")
        self.assertEqual(r["signal_score"], "6")

    def test_observed_fact_must_come_from_a_scored_signal(self):
        def go(fact_signal, signals):
            r = score_row({"signal_list": signals, "tech_stack": ""}, T, TECH, TODAY)
            r.update(observed_fact="Hiring a GRC analyst", observed_fact_url="https://a.com/j", observed_fact_signal=fact_signal)
            return check_fact(r)
        ok = go("hire_grc", "hire_grc|2026-11-10|https://a.com/j|ats")
        self.assertEqual((ok["observed_fact"], ok["observed_fact_signal"]), ("Hiring a GRC analyst", "hire_grc"))
        stale = go("hire_grc", "hire_grc|2026-06-01|https://a.com/j|ats")   # outside 60-day window, dropped
        self.assertEqual((stale["observed_fact"], stale["observed_fact_url"], stale["observed_fact_signal"]), ("", "", ""))
        self.assertIn("not among scored signals", stale["evidence_notes"])
        wrong = go("funding", "hire_grc|2026-11-10|https://a.com/j|ats")   # fact names a signal that was never scored
        self.assertEqual(wrong["observed_fact"], "")
        half = check_fact({"observed_fact": "x", "observed_fact_url": "", "signal_list": "", "evidence_notes": ""})
        self.assertEqual(half["observed_fact"], "")

    def test_empty(self):
        r = run("")
        self.assertEqual((r["signal_score"], r["signal_list"]), ("0", ""))

if __name__ == "__main__":
    unittest.main()
