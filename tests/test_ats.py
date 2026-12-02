import sys, datetime, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts/signals"))
import ats

TODAY = datetime.date(2026, 11, 25)

GH = {"jobs": [
    {"title": "Third Party Risk Manager", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/1", "first_published": "2026-11-06T10:00:00-05:00",
     "updated_at": "2026-11-24T10:00:00-05:00", "departments": [{"name": "Risk"}], "content": "&lt;p&gt;Own our TPRM program. We use &lt;b&gt;Vanta&lt;/b&gt; today.&lt;/p&gt;"},
    {"title": "Product Security Engineer", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/2", "first_published": "2026-11-10T10:00:00-05:00", "content": "&lt;p&gt;Appsec.&lt;/p&gt;"},
    {"title": "Staff Strategic Operations Program Manager - GTM", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/3", "first_published": "2026-11-05T10:00:00-05:00", "content": ""},
    {"title": "Solutions Engineer", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/4", "first_published": "2026-11-01T10:00:00-05:00",
     "content": "&lt;p&gt;You will answer security questionnaires and RFPs for prospects.&lt;/p&gt;"},
    {"title": "BSA/AML Compliance Officer", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/5", "first_published": "2026-11-10T10:00:00-05:00", "content": ""},
    {"title": "Head of Compliance", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/6", "first_published": "2026-06-01T10:00:00-05:00", "content": ""},  # outside 60d window
]}
ASHBY = {"jobs": [
    {"title": "Account Executive, Enterprise", "jobUrl": "https://jobs.ashbyhq.com/acme/9", "publishedAt": "2026-10-06T08:00:00.000+00:00", "department": "GTM", "descriptionPlain": "Sell.", "isListed": True},
    {"title": "Unlisted GRC Lead", "jobUrl": "https://jobs.ashbyhq.com/acme/10", "publishedAt": "2026-11-10T08:00:00.000+00:00", "descriptionPlain": "", "isListed": False},
]}
GEM = [{"title": "Senior Strategic Sales Engineer - West", "absolute_url": "https://jobs.gem.com/acme/7", "first_published_at": "2026-11-16T18:00:00.000Z", "updated_at": "2026-11-20T00:00:00.000Z",
        "departments": [{"name": "Sales"}], "content_plain": "Sell to strategic accounts."}]

class Normalize(unittest.TestCase):
    def test_greenhouse_uses_first_published_not_updated_at(self):
        p = ats.normalize("greenhouse", GH)[0]
        self.assertEqual(p["posted"], "2026-11-06")
        self.assertIn("Own our TPRM program. We use Vanta today.", p["text"])  # escaped html decoded and stripped
    def test_ashby_skips_unlisted_and_gem_dates(self):
        a = ats.normalize("ashby", ASHBY); self.assertEqual([x["title"] for x in a], ["Account Executive, Enterprise"])
        self.assertEqual(ats.normalize("gem", GEM)[0]["posted"], "2026-11-16")

class Classify(unittest.TestCase):
    def test_title_rules(self):
        for t in ["Third Party Risk Manager", "Head of Information Security", "Security Compliance Engineer", "GRC Analyst", "Director of Compliance"]:
            self.assertTrue(ats.is_grc_title(t), t)
        for t in ["Product Security Engineer", "BSA/AML Compliance Officer", "Senior Credit Risk Analyst", "Detection and Response Engineer", "Trust & Safety Lead", "Software Engineer"]:
            self.assertFalse(ats.is_grc_title(t), t)
    def test_candidates_from_greenhouse(self):
        c = {x["id"]: x for x in ats.candidates(ats.normalize("greenhouse", GH), TODAY)}
        self.assertEqual(c["hire_grc"]["title"], "Third Party Risk Manager")
        self.assertEqual(c["hire_grc"]["date"], "2026-11-06")
        self.assertIn("Vanta", c["tool_in_job"]["evidence"])
        self.assertEqual(c["questionnaire_pain"]["title"], "Solutions Engineer")
        self.assertNotIn("upmarket", c)  # the ops program manager in GTM is not enterprise selling
    def test_window_and_noise_excluded(self):
        titles = [x["title"] for x in ats.candidates(ats.normalize("greenhouse", GH), TODAY)]
        self.assertNotIn("Head of Compliance", titles)       # 177 days, window is 60
        self.assertNotIn("Product Security Engineer", titles)
        self.assertNotIn("BSA/AML Compliance Officer", titles)
    def test_upmarket_ashby_and_gem(self):
        self.assertEqual(ats.candidates(ats.normalize("ashby", ASHBY), TODAY)[0]["id"], "upmarket")
        self.assertEqual(ats.candidates(ats.normalize("gem", GEM), TODAY)[0]["title"], "Senior Strategic Sales Engineer - West")

LEVER = [{"text": "VP Enterprise Sales", "hostedUrl": "https://jobs.lever.co/acme/1", "createdAt": 1788905281510,
          "categories": {"department": "Sales"}, "descriptionPlain": "Lead enterprise sales.", "additionalPlain": ""}]
AML = {"jobs": [{"title": "Compliance Analyst", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/8", "first_published": "2026-11-17T10:00:00-05:00",
                 "content": "&lt;p&gt;Review AML alerts, BSA and OFAC cases, KYC and fraud escalations.&lt;/p&gt;"},
                {"title": "Compliance Analyst", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/9", "first_published": "2026-11-17T10:00:00-05:00",
                 "content": "&lt;p&gt;Run SOC 2 and ISO 27001 audits; manage vendor risk.&lt;/p&gt;"}]}

class LeverAndGuessing(unittest.TestCase):
    def test_lever_dates_come_from_createdAt_ms(self):
        p = ats.normalize("lever", LEVER)[0]
        self.assertEqual((p["title"], p["posted"], p["department"]), ("VP Enterprise Sales", "2026-09-08", "Sales"))
        self.assertEqual(ats.candidates(ats.normalize("lever", LEVER), datetime.date(2026, 11, 25))[0]["id"], "upmarket")
    def test_aml_compliance_role_is_not_grc_but_soc2_role_is(self):
        c = ats.candidates(ats.normalize("greenhouse", AML), TODAY)
        self.assertEqual([x["url"][-1] for x in c if x["id"] == "hire_grc"], ["9"])
    def test_regulatory_compliance_needs_security_grc_text(self):
        def post(text): return [{"title": "Head of Regulatory Compliance - Brazil", "url": "u", "posted": "2026-11-18", "department": "", "text": text}]
        self.assertEqual([c["id"] for c in ats.candidates(post("Liaise with the central bank and licensing authorities."), TODAY)], [])
        self.assertEqual([c["id"] for c in ats.candidates(post("Own our SOC 2 and ISO 27001 programs."), TODAY)], ["hire_grc", "framework_in_progress"])
    def test_slug_guesses_include_hyphenated_name(self):
        tried = []
        def fake_fetch(a, s, timeout=20):
            tried.append((a, s))
            if (a, s) == ("ashby", "allica-bank"): return {"jobs": [{"title": "Head of Compliance", "jobUrl": "u", "publishedAt": "2026-11-10T00:00:00Z", "descriptionPlain": "x", "isListed": True}]}
            raise OSError("no")
        real, ats.fetch = ats.fetch, fake_fetch
        try:
            a, s_, posts = ats.find_board("allica.bank", name="Allica Bank")
        finally:
            ats.fetch = real
        self.assertEqual((a, s_, len(posts)), ("ashby", "allica-bank", 1))

class SiteDiscovery(unittest.TestCase):
    def test_gtm_and_sales_governance_is_not_a_grc_hire(self):
        for t in ["Manager, GTM Governance", "Sales Compliance Analyst", "Revenue Governance Lead", "Partnerships Governance Manager"]:
            self.assertFalse(ats.is_grc_title(t), t)
        self.assertTrue(ats.is_grc_title("Senior Compliance Program Manager, GRC"))
    def test_board_found_from_careers_page_links_when_guessing_fails(self):
        pages = {"https://acme.com/careers": '<a href="https://boards.greenhouse.io/embed/job_board?for=acmeinc">Open roles</a>' + "x" * 50}
        get = lambda url: (200, url, pages[url]) if url in pages else (404, url, "")
        self.assertEqual([(d["ats"], d["slug"]) for d in ats.discover_boards("acme.com", get)], [("greenhouse", "acmeinc")])
    def test_unsupported_systems_are_named(self):
        pages = {"https://acme.com/careers": '<script src="https://keka.com/careers/api/embedjobs/js/abc"></script> and https://apply.workable.com/acme-co/'}
        get = lambda url: (200, url, pages[url]) if url in pages else (404, url, "")
        names = {d["ats"] for d in ats.discover_boards("acme.com", get)}
        self.assertEqual(names, {"keka", "workable"})
        self.assertTrue(all(not d["supported"] for d in ats.discover_boards("acme.com", get)))
    def test_homepage_career_link_is_followed(self):
        pages = {"https://acme.com/": '<a href="/join-the-team">Careers</a>', "https://acme.com/join-the-team": 'https://jobs.lever.co/acme-labs'}
        get = lambda url: (200, url, pages[url]) if url in pages else (404, url, "")
        self.assertEqual([(d["ats"], d["slug"]) for d in ats.discover_boards("acme.com", get)], [("lever", "acme-labs")])
    def test_find_board_falls_back_to_site_links(self):
        calls = []
        def fake_fetch(a, s_, timeout=20):
            calls.append((a, s_))
            if (a, s_) == ("greenhouse", "acmeinc"): return {"jobs": [{"title": "Head of GRC", "absolute_url": "u", "first_published": "2026-11-10T00:00:00Z", "content": ""}]}
            raise OSError("no")
        pages = {"https://acme.com/careers": 'https://boards.greenhouse.io/acmeinc'}
        get = lambda url: (200, url, pages[url]) if url in pages else (404, url, "")
        real, ats.fetch = ats.fetch, fake_fetch
        try:
            a, s_, posts = ats.find_board("acme.com", name="Acme", get=get)
        finally:
            ats.fetch = real
        self.assertEqual((a, s_, len(posts)), ("greenhouse", "acmeinc", 1))

class Detect(unittest.TestCase):
    def test_detect_links(self):
        txt = 'href="https://boards.greenhouse.io/embed/job_board?for=mercury" and https://jobs.ashbyhq.com/linear and https://jobs.lever.co/palantir and https://cexio.bamboohr.com/careers'
        got = {(d["ats"], d["slug"], d["supported"]) for d in ats.detect(txt)}
        self.assertEqual(got, {("greenhouse", "mercury", True), ("ashby", "linear", True), ("lever", "palantir", True), ("bamboohr", "cexio", False)})

if __name__ == "__main__":
    unittest.main()
