import sys, datetime, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts/signals"))
import stack_mentions as sm

TODAY = datetime.date(2026, 12, 2)

def fake(pages):
    return lambda url: (200, url, pages[url]) if url in pages else (404, url, "")

class StackMentions(unittest.TestCase):
    def ids(self, pages): return {c["id"] for c in sm.check("acme.example", TODAY, fake(pages))["candidates"]}
    def test_tools_and_builders_are_named_from_the_pages(self):
        r = sm.check("acme.example", TODAY, fake({"https://acme.example/": "<p>We build in Clay, send with Instantly and ship with Claude Code.</p>"}))
        self.assertEqual({c["id"] for c in r["candidates"]}, {"clay_user", "sender_stack", "mcp_builder"})
        self.assertTrue(all(c["date_source"] == "observed" and c["date"] == "2026-12-02" for c in r["candidates"]))
        self.assertIn("quality_guarantee", r["checked"]); self.assertIn("clay_partner_outbound", r["checked"])
    def test_quality_guarantee_needs_a_promise(self):
        self.assertIn("quality_guarantee", self.ids({"https://acme.example/pricing": "<p>We are paid per held meeting and keep bounce rate under 2%.</p>"}))
        self.assertNotIn("quality_guarantee", self.ids({"https://acme.example/pricing": "<p>We love meetings and email.</p>"}))
    def test_partner_badge_needs_outbound_language(self):
        self.assertIn("clay_partner_outbound", self.ids({"https://acme.example/about": "<p>We are a Clay Solutions Partner running outbound for B2B teams.</p>"}))
        self.assertNotIn("clay_partner_outbound", self.ids({"https://acme.example/about": "<p>We are a Clay Expert for inbound routing only.</p>"}))
    def test_lowercase_clay_and_unreadable_sites_are_not_signals(self):
        self.assertNotIn("clay_user", self.ids({"https://acme.example/": "<p>We make clay mugs.</p>"}))
        r = sm.check("acme.example", TODAY, fake({}))
        self.assertEqual((r["found"], r["checked"]), (False, []))

if __name__ == "__main__":
    unittest.main()
