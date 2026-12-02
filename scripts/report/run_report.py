#!/usr/bin/env python3
"""Run-quality report for runs/<run-id>/. Reads whichever stage files exist and prints a markdown report
(also saved to runs/<run-id>/report.md). Flags problems; it never edits data.
Usage: run_report.py runs/<run-id> [--gate 8]"""
import csv, re, sys, pathlib, collections, argparse
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts/signals")); sys.path.insert(0, str(ROOT / "scripts/persona"))
from brain_lists import signal_table, why_now
from validate_personas import check as check_personas

STAGES = [("01_candidates.csv", "1 discovery"), ("02_clean.csv", "2 cleanup"), ("03_signals.csv", "3 signals"),
          ("04_personas.csv", "4 persona"), ("05_scored.csv", "5 scoring"), ("06_drafts.csv", "6 outreach")]

def read(p):
    p = pathlib.Path(p)
    return list(csv.DictReader(open(p, newline="", encoding="utf-8"))) if p.exists() else None

def pct(n, d): return f"{(100 * n / d):.0f}%" if d else "n/a"
def counts(rows, col): return dict(sorted(collections.Counter((r.get(col) or "(blank)") for r in rows).items()))

def report(run, gate=8):
    run = pathlib.Path(run); out, flags = [], []
    out.append(f"# Run report: {run.name}\n")
    data = {f: read(run / f) for f, _ in STAGES}
    dropped = read(run / "02_dropped.csv")
    out.append("## Funnel")
    for f, label in STAGES:
        out.append(f"- {label}: " + (f"{len(data[f])} rows" if data[f] is not None else "missing"))
    if dropped is not None:
        out.append(f"- dropped in cleanup: {len(dropped)} ({', '.join(f'{k}: {v}' for k, v in counts(dropped, 'reason').items())})")
    s3 = data["03_signals.csv"]
    if s3:
        table = signal_table(); n = len(s3)
        out.append("\n## Signals (stage 3)")
        scores = sorted(int(r.get("signal_score") or 0) for r in s3)
        out.append(f"- score: min {scores[0]}, median {scores[n // 2]}, max {scores[-1]}; zero-score rows {pct(sum(x == 0 for x in scores), n)}")
        checked = collections.Counter(i for r in s3 for i in (r.get("signals_checked") or "").split(";") if i)
        if not any(r.get("signals_checked") for r in s3):
            out.append("- coverage: not recorded (run predates the signals_checked column), so unchecked signals cannot be told apart from misses")
            flags.append("no signals_checked data: rerun stage 3 with the current agent to get coverage")
        else:
            slots = len(table) * n; done = sum(checked[i] for i in table)
            out.append(f"- checks done: {done}/{slots} ({pct(done, slots)}); scores understated wherever a check is missing")
            out.append("- coverage per signal: " + ", ".join(f"{i} {checked[i]}/{n}" for i in table))
            never = [i for i in table if checked[i] == 0]
            if never: flags.append(f"signals never checked on any row: {', '.join(never)}")
        hits = collections.Counter(x.split("|")[0] for r in s3 for x in (r.get("signal_list") or "").split(";") if x)
        out.append("- hits per signal: " + (", ".join(f"{k} {v}" for k, v in hits.most_common()) or "none"))
        trig = sum(bool(why_now(r.get("signal_list"), table)) for r in s3)
        out.append(f"- rows with a why-now trigger: {trig}/{n} ({pct(trig, n)}); the rest cannot reach Tier A")
        trig_checked = [i for i in table if table[i]["type"] == "trigger" and checked[i] < n]
        if trig_checked: flags.append("why-now trigger checks incomplete (" + ", ".join(trig_checked) + "): scores and Tier A eligibility understated")
        fact = sum(bool(r.get("observed_fact")) for r in s3)
        out.append(f"- rows with an observed fact: {fact}/{n} ({pct(fact, n)})")
        own = [r.get("company_name") for r in s3 if r.get("own_product_tech")]
        comp = sum(bool(r.get("competitor_tech")) for r in s3)
        out.append(f"- existing customers (own_product_tech): {len(own)} {own or ''}; rows with competitor tech: {comp}")
        dropped_sig = sum(len(re.findall(r"dropped ", r.get("evidence_notes") or "")) for r in s3)
        out.append(f"- signals the script dropped (stale/unsourced/aggregator): {dropped_sig}")
        if fact < n * 0.5: flags.append(f"only {pct(fact, n)} of rows have an observed fact; outreach needs one")
        if sum(1 for x in scores if x == 0) > n * 0.5: flags.append("more than half of rows scored 0 on signals")
    s4 = data["04_personas.csv"]
    if s4:
        out.append("\n## Personas (stage 4)")
        out.append(f"- status: {counts(s4, 'persona_status')}; role: {counts(s4, 'persona_role')}; email: {counts(s4, 'email_status')}")
        errs = check_personas(s4, gate)
        out.append(f"- validator: {len(errs)} errors" + ("" if not errs else ": " + "; ".join(errs[:5])))
        if errs: flags.append(f"persona validator reports {len(errs)} errors")
        ver = sum(r.get("persona_status") == "VERIFIED" for r in s4)
        out.append(f"- VERIFIED {ver}/{len(s4)} ({pct(ver, len(s4))})")
    sc = read(run / "06_scorecard.csv")
    if sc:
        out.append("\n## Copy review (stage 6b)")
        out.append("- " + "; ".join(f"{r['company_name']} #{r['contact_rank']}: {r['total']}/30 {r['verdict']}" for r in sc))
        weak = [r for r in sc if r["verdict"] != "send"]
        if weak: flags.append("copy review: " + ", ".join(f"{r['company_name']} #{r['contact_rank']} ({r['verdict']})" for r in weak) + " need work before the human gate")
    elif data["06_drafts.csv"]:
        flags.append("no independent copy review (06_scorecard.csv) for this run's drafts")
    if (run / "presend_report.md").exists():
        txt = (run / "presend_report.md").read_text(encoding="utf-8")
        for m in re.finditer(r"## (.+?): (DROP|NEEDS EDIT)", txt): flags.append(f"pre-send check: {m.group(1)} is {m.group(2).lower()}")
    s5 = data["05_scored.csv"]
    if s5:
        out.append("\n## Scoring (stage 5)")
        t = counts(s5, "tier"); out.append(f"- tiers: {t}")
        fits = {r.get("fit_score") for r in s5}
        if len(s5) >= 4 and len(fits) == 1: flags.append("every account has the same fit_score, so tiers are decided by signals and persona alone: fit does not differentiate (discovery filters already force it); recalibrate the rubric against real outcomes after the pilot")
        out.append("- next action by tier: A drafts and reviews now; B is monitored and re-scored in 30 days or on a new trigger; C is parked (idea from LeadMagic signal-scoring, MIT)")
        if s5 and max(t.values()) > 0.4 * len(s5) and len(s5) >= 10: flags.append("more than 40% of rows in one tier: rubric needs tuning")
    s6 = data["06_drafts.csv"]
    if s6:
        out.append("\n## Outreach (stage 6)")
        out.append(f"- status: {counts(s6, 'draft_status')}")
        words = [len((r.get('body') or '').split()) for r in s6 if r.get("draft_status") == "DRAFT"]
        if words:
            out.append(f"- body words: max {max(words)}")
            if max(words) > 90: flags.append("a draft exceeds 90 words")
        nd = counts([r for r in s6 if r.get("draft_status") == "NO_DRAFT"], "no_draft_reason")
        if nd: out.append(f"- NO_DRAFT reasons: {nd}")
    log = run / "run.log.md"
    if log.exists():
        lines = [l.strip() for l in log.read_text().splitlines() if re.search(r"credit", l, re.I)]
        out.append("\n## Cost lines from run.log.md")
        out += [f"- {l.lstrip('- ')[:200]}" for l in lines[:12]] or ["- none logged"]
        if not lines: flags.append("run.log.md has no credit usage lines")
        for g in [l.strip("- ").strip() for l in log.read_text().splitlines() if "EVIDENCE GAP" in l]:
            flags.append(g)
    out.append("\n## Flags")
    out += [f"- {f}" for f in flags] or ["- none"]
    return "\n".join(out) + "\n"

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("run"); ap.add_argument("--gate", type=int, default=8)
    a = ap.parse_args()
    text = report(a.run, a.gate)
    (pathlib.Path(a.run) / "report.md").write_text(text)
    print(text)
