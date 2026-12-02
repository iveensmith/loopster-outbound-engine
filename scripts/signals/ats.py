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
ENGINEERING = re.compile(r"\b(engineer\w*|developer|software|sre|devops|detection|appsec|application security|product security|offensive|red team|penetration|researcher|architect|intern)\b", re.I)
GRC_STRICT = re.compile(r"\b(grc|compliance|governance|third[- ]party risk|vendor risk|information security risk|cyber(?:security)? risk|it risk|technology risk|security assurance|ciso|chief information security officer|head of (?:information |it |cyber)?security|director,? (?:of )?(?:information |it |cyber)?security|vp,? (?:of )?(?:information |it |cyber)?security|security (?:program|compliance) (?:manager|lead|analyst))\b", re.I)
NOT_GRC = re.compile(r"\b(gtm|go[- ]to[- ]market|sales|revenue|marketing|partner(?:ship)?s?|customer success|people|hr|aml|bsa|kyc|sanctions|fraud|anti[- ]money|financial crimes?|trade compliance|credit risk|market risk|trust (?:and|&) safety)\b", re.I)
SALES_TECH = re.compile(r"\b(sales engineer|solutions? (?:engineer|consultant|architect)|revenue operations|rfp)\b", re.I)
QUESTIONNAIRE = re.compile(r"\b(security questionnaires?|due diligence questionnaires?|ddq|rfps?|rfis?|vendor security (?:review|assessment)s?)\b", re.I)
ENTERPRISE_SALES = re.compile(r"\b(enterprise|strategic|named accounts?|large accounts?|major accounts?)\b.*\b(account executive|sales|sales engineer)\b|\b(account executive|sales)\b.*\b(enterprise|strategic)\b", re.I)
NOT_SALES_ROLE = re.compile(r"\b(operations|program manager|enablement|marketing|recruit\w*|finance|legal|support|success)\b", re.I)
COMPETITOR_PATTERNS = {"archer": r"\bArcher\b"}
FRAMEWORKS = re.compile(r"\b(soc ?2(?: type (?:1|2|i|ii))?|iso ?27001|iso ?42001|iso ?27701|fedramp|hipaa|hitrust|pci[- ]dss|pci|cmmc|nist (?:800-53|csf|ai rmf)|dora)\b", re.I)
BURST_DAYS, FRAMEWORK_DAYS, BURST_MIN = 45, 60, 2

def _competitor_regex():
    names = sorted(tech_lists()["competitor"])
    parts = [COMPETITOR_PATTERNS.get(n, r"\b" + re.escape(n).replace("\\-", "[- ]?") + r"\b") for n in names]
    return re.compile("|".join(parts), re.I), names

def is_grc_title(title):
    if NOT_GRC.search(title): return False
    if ENGINEERING.search(title) and not re.search(r"\b(grc|compliance)\b", title, re.I): return False
    return bool(GRC_STRICT.search(title))

AML_TEXT = re.compile(r"\b(aml|bsa|ofac|sanctions|kyc|fraud|anti[- ]money|financial crimes?|suspicious activity)\b", re.I)
GRC_TEXT = re.compile(r"\b(soc ?2|iso ?27001|grc|information security|vendor risk|third[- ]party risk|security compliance|hipaa|pci)\b", re.I)

def is_regulator_facing_role(title, text):
    """'Regulatory compliance' roles are about banking/health regulators unless the text shows security GRC work."""
    return bool(re.search(r"\bregulatory\b", title, re.I)) and not GRC_TEXT.search(text)

def is_financial_crimes_role(text):
    """A 'compliance' posting that is really AML/BSA/fraud work, not security GRC (Drata's buyers)."""
    return len(AML_TEXT.findall(text)) >= 3 and len(GRC_TEXT.findall(text)) == 0

def snippet(text, pat, width=90):
    m = pat.search(text)
    if not m: return ""
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    return ("..." if a else "") + text[a:b].strip() + ("..." if b < len(text) else "")

def candidates(postings, as_of):
    table, comp_re, _ = signal_table(), *_competitor_regex()
    cands, grc_posts = {}, []
    for p in postings:
        try: age = (as_of - datetime.date.fromisoformat(p["posted"])).days
        except ValueError: continue
        hits = []
        if is_grc_title(p["title"]) and not is_financial_crimes_role(p["text"]) and not is_regulator_facing_role(p["title"], p["text"]):
            hits.append(("hire_grc", p["title"])); grc_posts.append((age, p))
        m = comp_re.search(p["title"] + " " + p["text"])
        if m: hits.append(("tool_in_job", snippet(p["title"] + " " + p["text"], comp_re)))
        if SALES_TECH.search(p["title"]) and QUESTIONNAIRE.search(p["text"]): hits.append(("questionnaire_pain", snippet(p["text"], QUESTIONNAIRE)))
        if ENTERPRISE_SALES.search(p["title"]) and not NOT_SALES_ROLE.search(p["title"]): hits.append(("upmarket", p["title"]))
        for sid, ev in hits:
            if 0 <= age <= table[sid]["window"]:
                c = cands.get(sid)
                if c is None or p["posted"] > c["date"]:
                    cands[sid] = {"id": sid, "date": p["posted"], "url": p["url"], "date_source": "ats", "title": p["title"], "evidence": ev}
    # hiring_burst: two or more distinct qualifying GRC/security/compliance roles in the last BURST_DAYS days
    recent = sorted([(a, p) for a, p in grc_posts if 0 <= a <= BURST_DAYS], key=lambda x: x[0])
    titles = list(dict.fromkeys(p["title"] for _, p in recent))
    if len(titles) >= BURST_MIN:
        a, p = recent[0]
        cands["hiring_burst"] = {"id": "hiring_burst", "date": p["posted"], "url": p["url"], "date_source": "ats", "title": p["title"], "evidence": f"{len(titles)} roles in {BURST_DAYS} days: " + "; ".join(titles[:5])}
    # framework_in_progress: a qualifying role whose text names a compliance framework
    fw = [(a, p) for a, p in grc_posts if 0 <= a <= FRAMEWORK_DAYS and FRAMEWORKS.search(p["text"])]
    if fw:
        a, p = min(fw, key=lambda x: x[0])
        cands["framework_in_progress"] = {"id": "framework_in_progress", "date": p["posted"], "url": p["url"], "date_source": "ats", "title": p["title"], "evidence": snippet(p["text"], FRAMEWORKS)}
    return list(cands.values())

CAREER_PATHS = ["/careers", "/jobs", "/company/careers", "/about/careers", "/join-us", "/careers/"]
CAREER_LINK = re.compile(r"career|jobs?\b|join|hiring|work-with-us", re.I)

def discover_boards(domain, get=None):
    """Find ATS board links on the company's own site (careers pages and homepage links). Returns detect()-style dicts."""
    if get is None:
        from trust import fetch as get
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
            "candidates": candidates(posts, as_of), "checked": ["hire_grc", "tool_in_job", "questionnaire_pain", "upmarket", "hiring_burst", "framework_in_progress"]}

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
