import sys, datetime, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts/signals"))
import trust

D = datetime.date(2026, 11, 25)
PAD = "<p>" + "x" * 2200 + "</p>"
def fake(pages):
    def get(url):
        return (200, url, pages[url]) if url in pages else (404, url, "")
    return get

VANTA = '<html><title>Acme Trust Center</title><script src="https://assets.vanta.com/static/x.js"></script></html>' + PAD
SAFEBASE = '<html><meta name="twitter:site" content="@getsafebase"/><script>"NEXT_PUBLIC_DRATA_APP_DOMAIN":"app.drata.com"</script></html>' + PAD

class Trust(unittest.TestCase):
    def test_vanta_center_is_competitor_signal(self):
        r = trust.check("acme.com", D, fake({"https://trust.acme.com/": VANTA}))
        self.assertEqual((r["vendor"], r["vendor_class"]), ("vanta", "competitor"))
        self.assertEqual([c["id"] for c in r["candidates"]], ["competitor_trust_center"])
        self.assertEqual(r["candidates"][0]["date_source"], "observed")
        self.assertEqual(set(r["checked"]), {"competitor_trust_center", "trust_gap"})
        self.assertIn("vendor_list", r["not_checked"])
    def test_safebase_center_is_own_product(self):
        r = trust.check("acme.com", D, fake({"https://trust.acme.com/": SAFEBASE}))
        self.assertEqual(r["vendor_class"], "own"); self.assertEqual(r["candidates"], [])
        self.assertIn("safebase", r["tech_slugs"])
    def test_gap_when_no_center_and_report_by_email(self):
        page = "<html><body><h2>Security</h2><p>We are SOC 2 Type II compliant. If you need our SOC 2 report, email security@acme.com.</p></body></html>" + PAD
        r = trust.check("acme.com", D, fake({"https://acme.com/security": page}))
        c = r["candidates"][0]
        self.assertEqual(c["id"], "trust_gap"); self.assertTrue(c["report_gated_by_email"]); self.assertIn("SOC 2", c["evidence"])
    def test_claim_without_email_gating_is_not_a_gap(self):
        page = "<html><body><p>Figma has a SOC 2 Type 2 report that shows our commitment to security.</p></body></html>" + PAD
        r = trust.check("acme.com", D, fake({"https://acme.com/security": page}))
        self.assertEqual(r["candidates"], []); self.assertTrue(any("not a trust_gap" in n for n in r["notes"]))
    def test_gap_is_medium_confidence_and_needs_verification(self):
        page = "<html><body><p>SOC 2 reports can be provided upon request.</p></body></html>" + PAD
        c = trust.check("acme.com", D, fake({"https://acme.com/security": page}))["candidates"][0]
        self.assertEqual(c["confidence"], "medium"); self.assertIn("confirm", c["verify"])
    def test_small_trust_page_still_counts_as_a_center(self):
        r = trust.check("acme.com", D, fake({"https://trust.acme.com/": "<html><title>Acme Trust</title>" + "x" * 400 + "</html>"}))
        self.assertEqual(r["trust_center_url"], "https://trust.acme.com/"); self.assertEqual(r["candidates"], [])
    def test_labelled_trust_center_link_is_followed(self):
        sec = '<html><a href="https://trust.acme.com/"><span>Trust center</span></a><p>SOC 2</p></html>' + PAD
        r = trust.check("acme.com", D, fake({"https://acme.com/security": sec, "https://trust.acme.com/": VANTA}))
        self.assertEqual(r["vendor"], "vanta")
    def test_security_page_found_through_homepage_links(self):
        home = '<html><a href="/legal/security-policy">Security</a><a href="/blog/security-tips">Blog</a><a href="/login">Log in</a></html>' + PAD
        page = "<html><body><p>We are SOC 2 Type II compliant. Email security@acme.com to request our SOC 2 report.</p></body></html>" + PAD
        r = trust.check("acme.com", D, fake({"https://acme.com/": home, "https://acme.com/legal/security-policy": page}))
        self.assertEqual([c["id"] for c in r["candidates"]], ["trust_gap"])
        self.assertEqual(r["candidates"][0]["url"], "https://acme.com/legal/security-policy")
    def test_homepage_link_filter_skips_blog_login_and_other_sites(self):
        home = '<a href="/blog/trust-us">Trust</a><a href="/login-security">Secure login</a><a href="https://other.com/security">Sec</a><a href="/trust-and-safety">Trust</a>' + PAD
        links = trust.homepage_links("acme.com", fake({"https://acme.com/": home}))
        self.assertEqual(links, ["https://acme.com/trust-and-safety"])
        mk = '<a href="/use-cases/governance-risk-compliance">GRC</a><a href="/solutions/compliance">Compliance</a><a href="/platform/security">Security</a>' + PAD
        self.assertEqual(trust.homepage_links("acme.com", fake({"https://acme.com/": mk})), [])  # product pages are not their own compliance
    def test_no_gap_without_a_compliance_claim(self):
        page = "<html><body><p>We take security seriously and encrypt everything.</p></body></html>" + PAD
        r = trust.check("acme.com", D, fake({"https://acme.com/security": page}))
        self.assertEqual(r["candidates"], []); self.assertTrue(any("not a trust_gap" in n for n in r["notes"]))
    def test_nothing_readable_means_not_checked(self):
        r = trust.check("acme.com", D, fake({}))
        self.assertEqual((r["checked"], r["candidates"]), ([], [])); self.assertTrue(r["notes"])
    def test_portal_link_from_security_page_is_followed(self):
        sec = '<html><a href="https://trust.whistic.com/acme">Trust portal</a><p>SOC 2</p></html>' + PAD
        portal = '<html><script src="https://cdn.whistic.com/app.js"></script></html>' + PAD
        r = trust.check("acme.com", D, fake({"https://acme.com/security": sec, "https://trust.whistic.com/acme": portal}))
        self.assertEqual((r["vendor"], r["vendor_class"]), ("whistic", "competitor"))
    def test_prose_mention_is_not_a_fingerprint(self):
        self.assertEqual(trust.vendors_in("<p>We use Vanta for compliance</p>"), [])
        self.assertEqual(trust.vendors_in('<img src="https://assets.vanta.com/a.png">'), ["vanta"])

if __name__ == "__main__":
    unittest.main()
