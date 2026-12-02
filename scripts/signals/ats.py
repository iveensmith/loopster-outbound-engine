#!/usr/bin/env python3
"""Read a company's public job board (Greenhouse, Ashby, Gem, Lever) and emit candidate hiring signals.

  ats.py scan <domain> [--name "Company"] [--as-of YYYY-MM-DD] [--slug x --ats greenhouse]
  ats.py detect <text-or-file>      # find ATS board links inside a careers page

Free (public JSON APIs), dates come from the ATS itself (date_source=ats).
Candidates are keyword-based: the agent must still read the quoted evidence before scoring.
Unsupported or unreachable boards (Workday, BambooHR, SmartRecruiters, ...) return found=false so the agent falls back to Firecrawl."""
import re, sys, json, html, datetime, argparse, pathlib, urllib.request, urllib.error
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from brain_lists import signal_table, tech_lists

APIS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{slug}",
    "gem": "https://api.gem.com/job_board/v0/{slug}/job_posts/",
    "lever": "https://api.lever.co/v0/postings/{slug}?mode=json",
}
DETECT = {
    "greenhouse": r"(?:boards|job-boards)(?:\.eu)?\.greenhouse\.io/(?:embed/job_board\?for=)?([a-z0-9_-]+)",
    "ashby": r"jobs\.ashbyhq\.com/([A-Za-z0-9_.-]+)",
    "gem": r"jobs\.gem\.com/([a-z0-9_-]+)",
    "lever": r"jobs\.lever\.co/([a-z0-9_-]+)",
}
UNSUPPORTED = {"keka": r"(keka)\.com/careers", "zoho_recruit": r"(zohorecruit|recruit\.zoho)", "workable": r"apply\.workable\.com/([a-z0-9-]+)", "recruitee": r"([a-z0-9-]+)\.recruitee\.com", "teamtailor": r"([a-z0-9-]+)\.teamtailor\.com", "personio": r"([a-z0-9-]+)\.jobs\.personio", "bamboohr": r"([a-z0-9-]+)\.bamboohr\.com", "workday": r"([a-z0-9-]+)\.wd\d+\.myworkdayjobs\.com", "smartrecruiters": r"jobs\.smartrecruiters\.com/([A-Za-z0-9_-]+)"}
SLUG_STOP = {"embed", "api", "v1", "boards", "jobs"}

def detect(text):
    found = []
    for ats, pat in {**DETECT, **UNSUPPORTED}.items():
        for slug in dict.fromkeys(re.findall(pat, text)):
            if slug not in SLUG_STOP: found.append({"ats": ats, "slug": slug, "supported": ats in APIS})
    return found

def fetch(ats, slug, timeout=20):
    req = urllib.request.Request(APIS[ats].format(slug=slug), headers={"User-Agent": "gtm-signals/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)

def strip_html(s):
    s = html.unescape(html.unescape(s or ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()

def _date(s): return (s or "")[:10]

def normalize(ats, payload):
    """-> list of {title, url, posted, department, text}. posted is the ATS publish date, never the edit date."""
    out = []
    if ats == "greenhouse":
        for j in payload.get("jobs", []):
            out.append({"title": j.get("title", ""), "url": j.get("absolute_url", ""), "posted": _date(j.get("first_published")),
                        "department": ", ".join(d.get("name", "") for d in j.get("departments", []) or []), "text": strip_html(j.get("content"))})
    elif ats == "ashby":
        for j in payload.get("jobs", []):
            if j.get("isListed") is False: continue
            out.append({"title": j.get("title", ""), "url": j.get("jobUrl", ""), "posted": _date(j.get("publishedAt")),
                        "department": j.get("department") or j.get("team") or "", "text": j.get("descriptionPlain") or strip_html(j.get("descriptionHtml"))})
    elif ats == "gem":
        for j in payload if isinstance(payload, list) else []:
            out.append({"title": j.get("title", ""), "url": j.get("absolute_url", ""), "posted": _date(j.get("first_published_at")),
                        "department": ", ".join(d.get("name", "") for d in j.get("departments", []) or []), "text": j.get("content_plain") or strip_html(j.get("content"))})
    elif ats == "lever":
        for j in payload if isinstance(payload, list) else []:
            ms = j.get("createdAt")
            posted = datetime.datetime.fromtimestamp(int(ms) / 1000, datetime.timezone.utc).date().isoformat() if ms else ""
            cats = j.get("categories") or {}
            out.append({"title": j.get("text", ""), "url": j.get("hostedUrl", ""), "posted": posted,
                        "department": cats.get("department") or cats.get("team") or "",
                        "text": " ".join(filter(None, [j.get("descriptionPlain"), j.get("additionalPlain")]))})
    return out

# ---- classification rules (deterministic; the agent reviews the quoted evidence) ----
BUILDER = re.compile(r"\b(?:gtm|go[- ]to[- ]market|growth|revenue|sales|marketing)\s+(?:engineer\w*|operations|ops|automation)\b|\bclay\s+(?:expert|engineer|specialist|builder|operator)\b|\brevops\b|\blead\s+(?:research\w*|generation\s+(?:specialist|analyst))\b|\boutbound\s+(?:specialist|manager|lead|strategist|operator)\b|\b(?:growth|gtm)\s+(?:operator|hacker)\b", re.I)
GTM_ANY = re.compile(BUILDER.pattern + r"|\b(?:sdr|bdr|sales development|business development representative|demand generation|head of (?:growth|outbound|demand)|growth (?:marketer|manager|lead))\b", re.I)
INTERN = re.compile(r"\b(intern|internship|student|apprentice)\b", re.I)
SENDER_TOOLS = re.compile(r"\b(heyreach|instantly(?:\.ai)?|smartlead(?:\.ai)?)\b", re.I)
BUILD_TOOLS = re.compile(r"\b(claude code|cursor|model context protocol|mcp server|n8n)\b|(?-i:\bMCP\b)", re.I)
COMPETITOR_PATTERNS = {"clay": r"(?-i:\bClay\b)", "cargo": r"(?-i:\bCargo\.so\b)", "apollo": r"(?-i:\bApollo\.io\b)"}
CODE_WORK = re.compile(r"\b(python|scripts?|scripting|api calls?|apis?|webhooks?|http requests?|sql|javascript|typescript)\b", re.I)
CLAY_NAME = re.compile(r"(?-i:\bClay\b)")
BURST_DAYS, BURST_MIN = 45, 2

def _competitor_regex():
    names = sorted(tech_lists()["competitor"])
    parts = [COMPETITOR_PATTERNS.get(n, r"\b" + re.escape(n).replace("\\-", "[- ]?") + r"\b") for n in names]
    return re.compile("|".join(parts), re.I), names

def is_builder_title(title):
    return bool(BUILDER.search(title)) and not INTERN.search(title)

def is_gtm_title(title):
    return bool(GTM_ANY.search(title)) and not INTERN.search(title)

def snippet(text, pat, width=90):
    m = pat.search(text)
    if not m: return ""
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    return ("..." if a else "") + text[a:b].strip() + ("..." if b < len(text) else "")

def candidates(postings, as_of):
    table, comp_re, _ = signal_table(), *_competitor_regex()
    cands, gtm_posts = {}, []
    for p in postings:
        try: age = (as_of - datetime.date.fromisoformat(p["posted"])).days
        except ValueError: continue
        hits, full = [], p["title"] + " " + p["text"]
        if is_builder_title(p["title"]): hits.append(("hire_gtm_engineer", p["title"]))
        if is_gtm_title(p["title"]): gtm_posts.append((age, p))
        if comp_re.search(full): hits.append(("tool_in_job", snippet(full, comp_re)))
        if is_gtm_title(p["title"]) and SENDER_TOOLS.search(full): hits.append(("sender_stack", snippet(full, SENDER_TOOLS)))
        if is_gtm_title(p["title"]) and BUILD_TOOLS.search(full): hits.append(("mcp_builder", snippet(full, BUILD_TOOLS)))
        if is_gtm_title(p["title"]) and CLAY_NAME.search(full) and CODE_WORK.search(full): hits.append(("scripts_off_clay", snippet(full, CODE_WORK)))
        for sid, ev in hits:
            if 0 <= age <= table[sid]["window"]:
                c = cands.get(sid)
                if c is None or p["posted"] > c["date"]:
                    cands[sid] = {"id": sid, "date": p["posted"], "url": p["url"], "date_source": "ats", "title": p["title"], "evidence": ev}
    # hiring_burst: two or more distinct GTM, SDR, outbound or RevOps roles in the last BURST_DAYS days
    recent = sorted([(a, p) for a, p in gtm_posts if 0 <= a <= BURST_DAYS], key=lambda x: x[0])
    titles = list(dict.fromkeys(p["title"] for _, p in recent))
    if len(titles) >= BURST_MIN:
        a, p = recent[0]
        cands["hiring_burst"] = {"id": "hiring_burst", "date": p["posted"], "url": p["url"], "date_source": "ats", "title": p["title"], "evidence": f"{len(titles)} roles in {BURST_DAYS} days: " + "; ".join(titles[:5])}
    return list(cands.values())

CAREER_PATHS = ["/careers", "/jobs", "/company/careers", "/about/careers", "/join-us", "/careers/"]
CAREER_LINK = re.compile(r"career|jobs?\b|join|hiring|work-with-us", re.I)

def discover_boards(domain, get=None):
    """Find ATS board links on the company's own site (careers pages and homepage links). Returns detect()-style dicts."""
    if get is None:
        from web import fetch as get
    pages, found = [], []
    for path in CAREER_PATHS:
        st, final, html = get(f"https://{domain}{path}")
        if st == 200 and html: pages.append(html)
    if not pages:
        st, final, home = get(f"https://{domain}/")
        if st == 200:
            for m in re.finditer(r"""href=["']([^"']+)["']""", home):
                href = m.group(1)
                if CAREER_LINK.search(href) and not href.startswith(("mailto:", "#")):
                    import urllib.parse
                    url = urllib.parse.urljoin(final, href)
                    st2, _, h2 = get(url)
                    if st2 == 200 and h2: pages.append(h2)
                if len(pages) >= 3: break
    for html in pages:
        for d in detect(html):
            if d not in found: found.append(d)
    return found

def find_board(domain, name=None, slug=None, ats=None, get=None):
    stem = domain.split(".")[0]
    nm = (name or "").lower()
    slugs = [slug] if slug else list(dict.fromkeys([
        stem, stem.replace("-", ""), re.sub(r"[^a-z0-9]", "", nm),
        re.sub(r"[^a-z0-9]+", "-", nm).strip("-"),                       # "Allica Bank" -> allica-bank
        re.sub(r"[^a-z0-9]+", "-", re.sub(r"\b(inc|llc|ltd|corp|bank|international)\b", "", nm)).strip("-")]))
    for s in [x for x in slugs if x]:
        for a in ([ats] if ats else APIS):
            try:
                payload = fetch(a, s)
            except (urllib.error.URLError, ValueError, TimeoutError, OSError):
                continue
            posts = normalize(a, payload)
            if posts: return a, s, posts
    if not slug and not ats:  # guessing failed: read the board the company actually links to
        for d in discover_boards(domain, get):
            if d["supported"]:
                try: posts = normalize(d["ats"], fetch(d["ats"], d["slug"]))
                except (urllib.error.URLError, ValueError, TimeoutError, OSError): continue
                if posts: return d["ats"], d["slug"], posts
    return None, None, []

def scan(domain, as_of, name=None, slug=None, ats=None):
    a, s, posts = find_board(domain, name, slug, ats)
    if not a:
        try: seen = discover_boards(domain)
        except Exception: seen = []
        unsupported = sorted({d["ats"] for d in seen if not d["supported"]})
        note = (f"the company uses {', '.join(unsupported)}, which this script cannot read" if unsupported
                else "no supported board found by guessing names or by reading the careers pages (the careers page may be missing, custom, or load its jobs with JavaScript)")
        return {"found": False, "domain": domain, "unsupported_systems": unsupported, "note": note + "; hiring ids stay unchecked unless you read the postings another way"}
    return {"found": True, "domain": domain, "ats": a, "slug": s, "postings": len(posts), "undated": sum(not p["posted"] for p in posts),
            "signal_list": ";".join(f"{c['id']}|{c['date']}|{c['url']}|ats" for c in candidates(posts, as_of)),
            "candidates": candidates(posts, as_of), "checked": ["hire_gtm_engineer", "tool_in_job", "hiring_burst", "mcp_builder", "sender_stack", "scripts_off_clay"]}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    sc = sub.add_parser("scan"); sc.add_argument("domain"); sc.add_argument("--name"); sc.add_argument("--slug"); sc.add_argument("--ats", choices=list(APIS)); sc.add_argument("--as-of")
    de = sub.add_parser("detect"); de.add_argument("source")
    a = ap.parse_args()
    if a.cmd == "scan":
        as_of = datetime.date.fromisoformat(a.as_of) if a.as_of else datetime.date.today()
        print(json.dumps(scan(a.domain, as_of, a.name, a.slug, a.ats), indent=2))
    else:
        p = pathlib.Path(a.source); print(json.dumps(detect(p.read_text() if p.exists() else a.source), indent=2))
