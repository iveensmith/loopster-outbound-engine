#!/usr/bin/env python3
"""Copy this pipeline into a fresh folder for another company, without any run data, history or the demo page.

  make_template.py DEST
Copies every git-tracked file except: docs/ (presentation page), runs/ and private/ contents, the original company's
insight notes and log. Keeps the agents, commands, scripts, tests, contract, skills and the brain as a WORKED EXAMPLE to
overwrite. Then write TEMPLATE.md in DEST. Run `python3 scripts/template_check.py` in DEST to see what is left to retarget."""
import os, pathlib, shutil, subprocess, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
EXCLUDE_PREFIX = ("docs/", "runs/", "private/", "brain/knowledge/insights/", "brain/_inbox/", "brain/outputs/", "brain/examples/")
KEEP_EMPTY = ("runs/.gitkeep", "brain/knowledge/insights/.gitkeep", "brain/_inbox/.gitkeep", "brain/outputs/.gitkeep", "brain/examples/.gitkeep")
TEMPLATE_MD = (ROOT / "scripts/template_readme.md").read_text(encoding="utf-8")

def main(dest):
    dest = pathlib.Path(dest)
    if dest.exists() and any(dest.iterdir()): sys.exit(f"{dest} is not empty")
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    n = 0
    for f in filter(None, files):
        if f.startswith(EXCLUDE_PREFIX) and f not in KEEP_EMPTY: continue
        src, out = ROOT / f, dest / f
        out.parent.mkdir(parents=True, exist_ok=True)
        if src.is_symlink(): os.symlink(os.readlink(src), out)
        else: shutil.copy2(src, out)
        n += 1
    (dest / "brain/knowledge/log.md").parent.mkdir(parents=True, exist_ok=True)
    (dest / "brain/knowledge/log.md").write_text("# Brain log\nOne line per change: date, what, which note.\n", encoding="utf-8")
    (dest / "TEMPLATE.md").write_text(TEMPLATE_MD, encoding="utf-8")
    for d in ("runs", "private"): (dest / d).mkdir(exist_ok=True)
    print(f"copied {n} files to {dest}")

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])
