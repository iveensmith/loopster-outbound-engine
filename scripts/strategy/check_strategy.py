#!/usr/bin/env python3
"""Validate the strategy files written by the segment and thesis agents. Scripts validate, agents write.

  check_strategy.py runs/<run-id>        checks 00a_segment.md and 00b_thesis.md (whichever exist; exit 1 on any error)

00a_segment.md  required headings: Candidates, Chosen segment, Why this one, Out of scope, Buyer and problem, Open questions.
  The Candidates table has the columns Segment | Product fit | Pain evidence | Live trigger | Reachability | Proof | Total | Evidence.
  Scores are integers 1-5, Total must equal their sum (the script does the arithmetic), every Evidence cell carries a
  [source: ...] or [assumption] tag, at least 3 candidates, the chosen segment must be one of them and have the highest
  Total unless 'Why this one' contains the word Override.
00b_thesis.md  required headings: Point of view, Economic story, Proof, What we do not have, Message map.
  Every line with a dollar amount or percentage needs a [source: ...], [illustration] or [assumption] tag; the point of view
  is at most 90 words; Proof may name only customers that are in the proof table of brain/context/positioning.md; banned
  phrases from voice.md are rejected."""
import re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/outreach"))

SEG_HEADINGS = ["Candidates", "Chosen segment", "Why this one", "Out of scope", "Buyer and problem", "Open questions"]
THESIS_HEADINGS = ["Point of view", "Economic story", "Proof", "What we do not have", "Message map"]
SEG_COLUMNS = ["Segment", "Product fit", "Pain evidence", "Live trigger", "Reachability", "Proof", "Total", "Evidence"]
BUYER_LABELS = ["Signs the deal", "Uses it", "Cares about", "Broken today", "Objections"]
TAG = re.compile(r"\[(?:source:[^\]]+|assumption|illustration)[^\]]*\]", re.I)

def sections(text):
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"##\s+(.+?)\s*$", line)
        if m: cur = m.group(1).strip(); out[cur] = []
        elif cur is not None: out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}

def banned_terms():
    text = (ROOT / "brain/context/voice.md").read_text(encoding="utf-8")
    sec = text.split("## Banned", 1)[1].split("##", 1)[0]
    return re.findall(r'"([^"]+)"', sec) + ["—"]

def proof_customers():
    from author_copy import proof_table
    return set(proof_table())

def known_customers():
    text = (ROOT / "brain/context/icp.md").read_text(encoding="utf-8")
    line = next((x for x in text.splitlines() if x.startswith("- Existing customers, public logos:")), "")
    body = line.split(":", 1)[1].split("[source")[0].strip().rstrip(".")
    return [n.strip() for n in body.split(",") if n.strip()]

def table_rows(block):
    rows = []
    for line in block.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if cells and not set("".join(cells)) <= set("-: "): rows.append(cells)
    return rows

def check_segment(text):
    errs, sec = [], sections(text)
    for h in SEG_HEADINGS:
        if h not in sec: errs.append(f"missing heading: {h}")
    if errs: return errs
    rows = table_rows(sec["Candidates"])
    if not rows or rows[0] != SEG_COLUMNS: return [f"Candidates table must have the columns: {' | '.join(SEG_COLUMNS)}"]
    body, best = rows[1:], {}
    if len(body) < 3: errs.append("Candidates needs at least 3 segments")
    for r in body:
        if len(r) != len(SEG_COLUMNS): errs.append(f"row '{r[0] if r else ''}' has {len(r)} cells, expected {len(SEG_COLUMNS)}"); continue
        try: scores = [int(x) for x in r[1:6]]; total = int(r[6])
        except ValueError: errs.append(f"{r[0]}: scores and Total must be integers"); continue
        if any(not 1 <= s <= 5 for s in scores): errs.append(f"{r[0]}: each score must be 1-5")
        if total != sum(scores): errs.append(f"{r[0]}: Total {total} should be {sum(scores)}")
        if not TAG.search(r[7]): errs.append(f"{r[0]}: Evidence needs a [source: ...] or [assumption] tag")
        best[r[0].lower()] = total
    chosen = next((l for l in sec["Chosen segment"].splitlines() if l.strip()), "").lower()
    match = [name for name in best if name and name in chosen]
    if not match: errs.append("Chosen segment must name one of the candidates")
    elif best[match[0]] < max(best.values()) and "override" not in sec["Why this one"].lower():
        errs.append("the chosen segment does not have the highest Total; explain with the word Override in 'Why this one'")
    for lab in BUYER_LABELS:
        if not re.search(rf"{re.escape(lab)}\s*:", sec["Buyer and problem"], re.I): errs.append(f"Buyer and problem needs a '{lab}:' line")
    return errs

def check_thesis(text):
    errs, sec = [], sections(text)
    for h in THESIS_HEADINGS:
        if h not in sec: errs.append(f"missing heading: {h}")
    if errs: return errs
    if len(sec["Point of view"].split()) > 90: errs.append("Point of view is over 90 words")
    for n, line in enumerate(text.splitlines(), 1):
        if re.search(r"\$\s?\d|\d\s?%|\d+(?:\.\d+)?\s?x\b", line) and not TAG.search(line):
            errs.append(f"line {n}: a number needs a [source: ...], [illustration] or [assumption] tag on the same line")
    proof_text = sec["Proof"].lower()
    allowed = proof_customers()
    for name in known_customers():
        if name.lower() in proof_text and name.lower() not in allowed:
            errs.append(f"Proof names {name}, who is not in the proof table in positioning.md")
    for term in banned_terms():
        if term.lower() in text.lower(): errs.append(f"banned phrase: {term}")
    if not sec["What we do not have"].strip(): errs.append("'What we do not have' must say what proof is missing")
    return errs

def main(run):
    run, bad = pathlib.Path(run), False
    for name, fn in (("00a_segment.md", check_segment), ("00b_thesis.md", check_thesis)):
        p = run / name
        if not p.exists(): print(f"{name}: not found"); continue
        errs = fn(p.read_text(encoding="utf-8"))
        print(f"{name}: " + ("ok" if not errs else f"{len(errs)} problem(s)"))
        for e in errs: print("  - " + e)
        bad = bad or bool(errs)
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
