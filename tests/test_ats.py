import sys, datetime, pathlib, unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts/signals"))
import ats

TODAY = datetime.date(2026, 11, 25)

GH = {"jobs": [
    {"title": "GTM Engineer", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/1", "first_published": "2026-11-06T10:00:00-05:00",
     "updated_at": "2026-11-24T10:00:00-05:00", "departments": [{"name": "Growth"}], "content": "&lt;p&gt;Build workflows in &lt;b&gt;Clay&lt;/b&gt; and Claude Code. We send with Instantly.&lt;/p&gt;"},
    {"title": "Sales Development Representative", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/2", "first_published": "2026-11-10T10:00:00-05:00", "content": "&lt;p&gt;Outbound.&lt;/p&gt;"},
    {"title": "Software Engineer", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/3", "first_published": "2026-11-05T10:00:00-05:00", "content": "&lt;p&gt;Backend.&lt;/p&gt;"},
    {"title": "GTM Intern", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/5", "first_published": "2026-11-10T10:00:00-05:00", "content": ""},
    {"title": "Revenue Operations Manager", "absolute_url": "https://job-boards.greenhouse.io/acme/jobs/6", "first_published": "2026-06-01T10:00:00-05:00", "content": ""},  # outside the 60 day window
]}
ASHBY = {"jobs": [
    {"title": "Growth Engineer", "jobUrl": "https://jobs.ashbyhq.com/acme/9", "publishedAt": "2026-10-06T08:00:00.000+00:00", "department": "Growth", "descriptionPlain": "Build.", "isListed": True},
    {"title": "Unlisted GTM Engineer", "jobUrl": "https://jobs.ashbyhq.com/acme/10", "publishedAt": "2026-11-10T08:00:00.000+00:00", "descriptionPlain": "", "isListed": False},
]}
GEM = [{"title": "Outbound Specialist", "absolute_url": "https://jobs.gem.com/acme/7", "first_published_at": "2026-11-16T18:00:00.000Z", "updated_at": "2026-11-20T00:00:00.000Z",
        "departments": [{"name": "Sales"}], "content_plain": "Run outbound."}]

class Normalize(unittest.TestCase):
    def test_greenhouse_uses_first_published_not_updated_at(self):
        p = ats.normalize("greenhouse", GH)[0]
        self.assertEqual(p["posted"], "2026-11-06")
        self.assertIn("Build workflows in Clay and Claude Code. We send with Instantly.", p["text"])  # escaped html decoded and stripped
    def test_ashby_skips_unlisted_and_gem_dates(self):
        a = ats.normalize("ashby", ASHBY); self.assertEqual([x["title"] for x in a], ["Growth Engineer"])
        self.assertEqual(ats.normalize("gem", GEM)[0]["posted"], "2026-11-16")

class Classify(unittest.TestCase):
    def test_title_rules(self):
        for t in ["GTM Engineer", "Growth Engineer", "Clay Expert", "Revenue Operations Manager", "Outbound Specialist", "Lead Researcher", "Head of GTM Engineering"]:
            self.assertTrue(ats.is_builder_title(t), t)
        for t in ["Software Engineer", "Account Executive", "GTM Intern", "Customer Success Manager", "Staff Accountant"]:
            self.assertFalse(ats.is_builder_title(t), t)
        for t in ["SDR", "Sales Development Representative", "Head of Growth", "Demand Generation Manager"]:
            self.assertTrue(ats.is_gtm_title(t), t)
        self.assertFalse(ats.is_gtm_title("Growth Intern"))
    def test_candidates_from_greenhouse(self):
        c = {x["id"]: x for x in ats.candidates(ats.normalize("greenhouse", GH), TODAY)}
        self.assertEqual(c["hire_gtm_engineer"]["title"], "GTM Engineer")
        self.assertEqual(c["hire_gtm_engineer"]["date"], "2026-11-06")
        self.assertIn("Clay", c["tool_in_job"]["evidence"])
        self.assertIn("Instantly", c["sender_stack"]["evidence"])
        self.assertIn("Claude Code", c["mcp_builder"]["evidence"])
        self.assertIn("hiring_burst", c)   # GTM Engineer and the SDR are two distinct roles inside 45 days
    def test_window_and_noise_excluded(self):
        titles = [x["title"] for x in ats.candidates(ats.normalize("greenhouse", GH), TODAY)]
        self.assertNotIn("Revenue Operations Manager", titles)  # 177 days, window is 60
        self.assertNotIn("Software Engineer", titles)
        self.assertNotIn("GTM Intern", titles)
    def test_ashby_skips_unlisted_and_gem_outbound(self):
        self.assertEqual(ats.candidates(ats.normalize("ashby", ASHBY), datetime.date(2026, 11, 1))[0]["id"], "hire_gtm_engineer")
        self.assertEqual(ats.candidates(ats.normalize("gem", GEM), TODAY)[0]["title"], "Outbound Specialist")
    def test_competitor_names_need_the_right_form(self):
        def ids(text): return [c["id"] for c in ats.candidates([{"title": "GTM Engineer", "url": "u", "posted": "2026-11-18", "department": "", "text": text}], TODAY)]
        self.assertIn("tool_in_job", ids("You will build in Clay."))
        self.assertNotIn("tool_in_job", ids("We shape clay pots on weekends."))          # lowercase word, not the tool
        self.assertNotIn("tool_in_job", ids("We ship cargo across the Atlantic."))        # Cargo only counts as cargo.so

LEVER = [{"text": "Revenue Operations Manager", "hostedUrl": "https://jobs.lever.co/acme/1", "createdAt": 1788905281510,
          "categories": {"department": "Sales"}, "descriptionPlain": "Run revenue operations.", "additionalPlain": ""}]
class LeverAndGuessing(unittest.TestCase):
    def test_lever_dates_come_from_createdAt_ms(self):
        p = ats.normalize("lever", LEVER)[0]
        self.assertEqual((p["title"], p["posted"], p["department"]), ("Revenue Operations Manager", "2026-09-08", "Sales"))
        self.assertEqual(ats.candidates(ats.normalize("lever", LEVER), datetime.date(2026, 10, 20))[0]["id"], "hire_gtm_engineer")
    def test_slug_guesses_include_hyphenated_name(self):
        tried = []
        def fake_fetch(a, s, timeout=20):
            tried.append((a, s))
            if (a, s) == ("ashby", "acme-growth"): return {"jobs": [{"title": "GTM Engineer", "jobUrl": "u", "publishedAt": "2026-11-10T00:00:00Z", "descriptionPlain": "x", "isListed": True}]}
            raise OSError("no")
        real, ats.fetch = ats.fetch, fake_fetch
        try:
            a, s_, posts = ats.find_board("acme-growth.io", name="Acme Growth")
        finally:
            ats.fetch = real
        self.assertEqual((a, s_, len(posts)), ("ashby", "acme-growth", 1))

class SiteDiscovery(unittest.TestCase):
    def test_non_gtm_titles_are_not_builder_roles(self):
        for t in ["Manager, Legal Governance", "Sales Compliance Analyst", "Partnerships Lead", "Finance Operations Lead"]:
            self.assertFalse(ats.is_builder_title(t), t)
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
            if (a, s_) == ("greenhouse", "acmeinc"): return {"jobs": [{"title": "GTM Engineer", "absolute_url": "u", "first_published": "2026-11-10T00:00:00Z", "content": ""}]}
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
