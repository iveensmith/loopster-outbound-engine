#!/usr/bin/env python3
"""Free trust-center checker: finds a company's trust center, identifies the vendor behind it, and
emits candidate competitor_trust_center / trust_gap signals plus tech slugs (own_product_tech inputs).

  trust.py check <domain> [--as-of YYYY-MM-DD]

Reads raw HTML only. Vanta-style trust centers render updates and subprocessors client-side, so this does NOT
check new_framework or vendor_list; the agent uses Firecrawl (rendered) for those. `checked` lists what was really checked."""
import re, sys, json, datetime, argparse, pathlib, urllib.request, urllib.error, urllib.parse
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from brain_lists import tech_lists

VENDORS = {  # slug -> regex over raw HTML that only matches URLs/handles, not prose mentions
    "vanta": r"//[a-z0-9.-]*vanta\.com",
    "safebase": r"//[a-z0-9.-]*safebase\.(?:io|us)|getsafebase",
    "drata": r"//[a-z0-9.-]*drata\.com",
    "secureframe": r"//[a-z0-9.-]*secureframe\.com",
    "conveyor": r"//[a-z0-9.-]*conveyor\.com",
    "whistic": r"//[a-z0-9.-]*whistic\.com",
    "thoropass": r"//[a-z0-9.-]*thoropass\.com",
    "sprinto": r"//[a-z0-9.-]*sprinto\.com",
    "hyperproof": r"//[a-z0-9.-]*hyperproof\.io",
    "onetrust": r"//[a-z0-9.-]*onetrust\.com",
    "scrut": r"//[a-z0-9.-]*scrut\.io",
}
SECURITY_PATHS = ["/security", "/trust", "/trust-center", "/compliance", "/security-and-compliance", "/legal/security"]
CLAIM = re.compile(r"\b(SOC ?2(?: Type (?:I|II|1|2))?|ISO ?27001)\b", re.I)
GATED = re.compile(r"(?:e-?mail|contact|reach out|request)[^.<>]{0,80}\b(?:SOC ?2|report)\b|\b(?:SOC ?2|report)\b[^.<>]{0,80}(?:e-?mail|contact (?:us|our)|reach out|upon request|by request)", re.I)
LINK = re.compile(r"""https?://[^\s"'<>)]+""")

def fetch(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (gtm-signals)", "Accept": "text/html"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.geturl(), r.read(2_000_000).decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, url, ""
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return 0, url, ""

def vendors_in(html):
    return [v for v, pat in VENDORS.items() if re.search(pat, html, re.I)]

def text_of(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style)[^>]*>.*?</\1>", " ", html)))

def snippet(text, m, width=110):
    a, b = max(0, m.start() - width), min(len(text), m.end() + width)
    return text[a:b].strip()

def looks_like_center(final_url, html):
    host = final_url.split("/")[2].lower() if "//" in final_url else ""
    return host.startswith(("trust.", "trustcenter.", "trust-center.", "security.")) or bool(vendors_in(html))

def find_trust_center(domain, get):
    """Return (url, html) of the trust center, or (None, ''). A small page still counts: shells are normal."""
    for host in (f"trust.{domain}", f"trustcenter.{domain}", f"trust-center.{domain}", f"trust.www.{domain}"):
        st, final, html = get(f"https://{host}/")
        if st == 200 and len(html) > 200 and looks_like_center(final, html): return final, html
    return None, ""

ANCHOR = re.compile(r"""<a\s[^>]*href=["']([^"']+)["'][^>]*>\s*(?:<[^>]+>\s*)*([^<]{0,60})""", re.I)
CENTER_TEXT = re.compile(r"trust (?:center|centre|portal)|security (?:center|portal)", re.I)

SECURITY_LINK = re.compile(r"secur|trust|complian|certif|soc-?2|iso-?27001", re.I)
SKIP_LINK = re.compile(r"use-cases?|solutions?|products?|industries|customers?|case-stud|platform|/bank\b|login|log-in|sign-?in|sign-?up|blog|careers|jobs|press|news|webinar|podcast|pricing|cookie|terms|\.(?:pdf|png|jpe?g|svg|zip)$", re.I)

def homepage_links(domain, get, limit=4):
    """Same-site links from the homepage whose URL or text mentions security, trust, compliance or certifications."""
    st, final, html = get(f"https://{domain}/")
    if st != 200: return []
    found = []
    for m in ANCHOR.finditer(html):
        href, text = m.group(1), m.group(2)
        if not (SECURITY_LINK.search(href) or SECURITY_LINK.search(text)) or SKIP_LINK.search(href): continue
        url = urllib.parse.urljoin(final, href.split("#")[0])
        host = urllib.parse.urlsplit(url).netloc.lower()
        if host.removeprefix("www.").endswith(domain) and url not in found: found.append(url)
    return found[:limit]

def security_pages(domain, get):
    pages = []
    for path in SECURITY_PATHS:
        st, final, html = get(f"https://{domain}{path}")
        if st == 200 and len(html) > 2000: pages.append((final, html))
    if not pages:  # the page is not at a standard path: follow security-looking links from the homepage
        for url in homepage_links(domain, get):
            st, final, html = get(url)
            if st == 200 and len(html) > 2000: pages.append((final, html))
    return pages

def check(domain, as_of, get=fetch):
    tl = tech_lists(); competitors, own = tl["competitor"], tl["own"]
    res = {"domain": domain, "as_of": as_of.isoformat(), "trust_center_url": None, "vendor": None, "vendor_class": None,
           "tech_slugs": [], "candidates": [], "checked": [], "not_checked": ["new_framework", "vendor_list"], "notes": []}
    url, html = find_trust_center(domain, get)
    pages = security_pages(domain, get)
    if not url:  # follow a "Trust center" link or a portal-vendor link from a security page
        for page_url, h in pages:
            links = [m.group(1) for m in ANCHOR.finditer(h) if CENTER_TEXT.search(m.group(2))]
            links += [l for l in LINK.findall(h) if any(re.search(pat, l, re.I) for pat in VENDORS.values())]
            for link in dict.fromkeys(links):
                link = urllib.parse.urljoin(page_url, link)
                st, final, th = get(link)
                if st == 200 and len(th) > 200 and (looks_like_center(final, th) or CENTER_TEXT.search(th)):
                    url, html = final, th; break
            if url: break
    if url:
        vs = vendors_in(html)
        res["trust_center_url"] = url
        # a trust center page can reference several vendors (e.g. SafeBase page naming Drata); keep all as tech slugs
        vendor = next((v for v in vs if v in own), None) or next((v for v in vs if v in competitors), None) or (vs[0] if vs else None)
        res["vendor"], res["tech_slugs"] = vendor, vs
        res["vendor_class"] = "own" if vendor in own else "competitor" if vendor in competitors else "other" if vendor else "unknown"
        if res["vendor_class"] == "competitor":
            res["candidates"].append({"id": "competitor_trust_center", "date": as_of.isoformat(), "url": url, "date_source": "observed",
                                      "evidence": f"trust center at {url} loads assets from {vendor}"})
        res["checked"] += ["competitor_trust_center", "trust_gap"]  # trust center exists, so no gap; both are answered
        return res
    if not pages:
        res["notes"].append("no trust.<domain> and no readable security page: trust_gap and competitor_trust_center NOT checked (use Firecrawl)")
        return res
    res["checked"] += ["competitor_trust_center", "trust_gap"]
    for u, h in pages:
        t = text_of(h); m = CLAIM.search(t)
        if not m: continue
        g = GATED.search(t)
        if g:
            res["candidates"].append({"id": "trust_gap", "date": as_of.isoformat(), "url": u, "date_source": "observed", "confidence": "medium",
                                      "evidence": snippet(t, g), "report_gated_by_email": True,
                                      "verify": "no trust center was found by URL guessing; confirm with a search for '<company> trust center' before scoring"})
        else:
            res["notes"].append(f"{u} claims SOC 2/ISO 27001 but shows no sign the report is email-gated: not a trust_gap")
        break
    else:
        res["notes"].append("no trust center and no SOC 2 / ISO 27001 claim on the security pages: not a trust_gap by definition")
    return res

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("domain"); c.add_argument("--as-of")
    a = ap.parse_args()
    as_of = datetime.date.fromisoformat(a.as_of) if a.as_of else datetime.date.today()
    print(json.dumps(check(a.domain, as_of), indent=2))
