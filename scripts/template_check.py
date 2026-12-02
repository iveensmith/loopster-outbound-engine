#!/usr/bin/env python3
"""List what still belongs to the original company, so a copied repo can be retargeted.

  template_check.py [--strict]
Scans brain/, .claude/, scripts/ and the root docs (not tests/ or fixtures/) for the brand in brain/company.json and for
compliance-software terms the code was tuned to. Prints counts per file in three groups: brain (rebuild with brainstarter),
agents (edit the prompts) and code (re-point the rules). --strict exits 1 while the brand is still present."""
import json, re, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
brand = json.loads((ROOT / "brain/company.json").read_text(encoding="utf-8"))["brand"]
TERMS = [brand] + [t for t in json.loads((ROOT / "brain/company.json").read_text(encoding="utf-8")).get("market_terms", [])]
RX = re.compile("|".join(re.escape(t) for t in TERMS), re.I)
SKIP = {"tests", "fixtures", "runs", "private", ".git", "docs", "__pycache__"}
groups = {"brain (rebuild with the brainstarter skill)": [], "agents (edit the prompts in .claude/)": [], "code (re-point the rules in scripts/)": [], "root docs": []}
for p in sorted(ROOT.rglob("*")):
    if not p.is_file() or set(p.relative_to(ROOT).parts) & SKIP or p.suffix not in (".md", ".py", ".json", ".txt", ".csv", ".sh"): continue
    if p.name in ("template_check.py", "TEMPLATE.md"): continue
    n = len(RX.findall(p.read_text(encoding="utf-8", errors="ignore")))
    if not n: continue
    rel = p.relative_to(ROOT).as_posix()
    g = "brain (rebuild with the brainstarter skill)" if rel.startswith("brain/") else "agents (edit the prompts in .claude/)" if rel.startswith(".claude/") else "code (re-point the rules in scripts/)" if rel.startswith("scripts/") else "root docs"
    groups[g].append((n, rel))
total_brand = 0
for g, items in groups.items():
    print(f"\n{g}: {len(items)} files")
    for n, rel in sorted(items, reverse=True)[:25]: print(f"  {n:4d}  {rel}")
    if len(items) > 25: print(f"  ... and {len(items) - 25} more")
for p in (q for q in ROOT.rglob("*.md") if q.is_file()):
    if set(p.relative_to(ROOT).parts) & SKIP or p.name == "TEMPLATE.md": continue
    total_brand += len(re.findall(re.escape(brand), p.read_text(encoding="utf-8", errors="ignore"), re.I))
print(f"\nbrand '{brand}' appears {total_brand} times in markdown outside tests, fixtures and docs")
if "--strict" in sys.argv and total_brand: sys.exit(1)
