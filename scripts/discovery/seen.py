"""Companies an earlier run already scored, so a repeat run (or a weekly schedule) surfaces new companies instead of the same eight.
Idea from the "weekly sweeps for fresh triggers" and "already in touch" checks in kristian-presso/claude-gtm-skills (MIT).
seen_domains(runs_root, cooldown_days, as_of, exclude_run) -> {domain: (run name, days ago)}. A run counts as seen when its 05_scored.csv is newer
than the cooldown. Run folders are not in git (they hold prospect data), so a fresh cloud checkout has no memory: keep runs/ on a persistent disk."""
import csv, datetime, pathlib

def seen_domains(runs_root, cooldown_days=30, as_of=None, exclude_run=None):
    as_of = as_of or datetime.datetime.now()
    out = {}
    for p in sorted(pathlib.Path(runs_root).glob("*/05_scored.csv")):
        run = p.parent.name
        if run == exclude_run: continue
        age = (as_of - datetime.datetime.fromtimestamp(p.stat().st_mtime)).days
        if age > cooldown_days: continue
        with open(p, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                d = (r.get("canonical_domain") or r.get("domain") or "").lower()
                if d and (d not in out or age < out[d][1]): out[d] = (run, age)
    return out
