#!/usr/bin/env python3
"""Free stack check: reads a company's own pages and reports which tools from the brain it names, as candidate signals.

  stack_mentions.py check <domain> [--as-of YYYY-MM-DD]

Reads raw HTML only (no JavaScript rendering) from the homepage and common service, pricing, case-study and blog paths.
Candidates: clay_user (a credit-based competitor tool from signals.md is named), sender_stack (HeyReach, Instantly or Smartlead),
mcp_builder (Claude Code, Cursor, MCP or n8n), quality_guarantee (held or qualified meetings, bounce or deliverability promises),
clay_partner_outbound (a Clay partner or expert badge next to outbound language). directory_listing and the Clay directory itself are left to the agent. All are context signals with
date_source=observed (the date is the fetch date). `checked` lists what was really checked; a missing page means unchecked."""
import re, sys, json, datetime, argparse, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from brain_lists import tech_lists, signal_table
from web import fetch, text_of, snippet

PATHS = ["/", "/services", "/pricing", "/case-studies", "/clients", "/about", "/blog", "/tools", "/stack"]
SENDERS = re.compile(r"\b(heyreach|instantly(?:\.ai)?|smartlead(?:\.ai)?)\b", re.I)
QUALITY = re.compile(r"\b(held meetings?|qualified meetings?|bounce rate|deliverability guarantee|replacement leads?|guaranteed (?:meetings?|appointments?))\b", re.I)
PARTNER_BADGE = re.compile(r"\bclay\s+(?:solutions?\s+partner|expert|certified|partner)\b", re.I)
OUTBOUND = re.compile(r"\b(outbound|lead generation|cold email|appointment setting)\b", re.I)
BUILDERS = re.compile(r"\b(claude code|cursor|model context protocol|mcp server|n8n)\b|(?-i:\bMCP\b)", re.I)
OVERRIDES = {"clay": r"(?-i:\bClay\b)(?!\s+(?:county|pottery))", "cargo": r"(?-i:\bCargo\.so\b)", "apollo": r"(?-i:\bApollo\.io\b)"}

def competitor_regex():
    names = sorted(tech_lists()["competitor"])
    return re.compile("|".join(OVERRIDES.get(n, r"\b" + re.escape(n) + r"\b") for n in names), re.I)

def check(domain, as_of, get=fetch):
    table, comp = signal_table(), competitor_regex()
    cands, pages_read = {}, []
    for path in PATHS:
        st, final, html = get(f"https://{domain}{path}")
        if st != 200 or not html: continue
        pages_read.append(final); text = text_of(html)
        for sid, pat in (("clay_user", comp), ("sender_stack", SENDERS), ("mcp_builder", BUILDERS), ("quality_guarantee", QUALITY)):
            m = pat.search(text)
            if m and sid not in cands:
                cands[sid] = {"id": sid, "date": as_of.isoformat(), "url": final, "date_source": "observed", "evidence": snippet(text, m)}
        badge = PARTNER_BADGE.search(text)
        if badge and OUTBOUND.search(text) and "clay_partner_outbound" not in cands:
            cands["clay_partner_outbound"] = {"id": "clay_partner_outbound", "date": as_of.isoformat(), "url": final, "date_source": "observed", "evidence": snippet(text, badge)}
    checked = ["clay_user", "sender_stack", "mcp_builder", "quality_guarantee", "clay_partner_outbound"] if pages_read else []
    return {"found": bool(pages_read), "domain": domain, "pages_read": pages_read, "checked": checked,
            "signal_list": ";".join(f"{c['id']}|{c['date']}|{c['url']}|observed" for c in cands.values() if c["id"] in table),
            "candidates": list(cands.values()),
            "note": "" if pages_read else "no page could be read; these signals stay unchecked"}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check"); c.add_argument("domain"); c.add_argument("--as-of")
    a = ap.parse_args()
    as_of = datetime.date.fromisoformat(a.as_of) if a.as_of else datetime.date.today()
    print(json.dumps(check(a.domain, as_of), indent=2))
