import argparse
import csv
import io
import json
from collections import Counter
from pathlib import Path

COLUMNS = ("company_name", "domain", "linkedin_url", "industry", "hq_location",
           "employee_count", "source", "source_ref")


def write_candidates(run_dir, inputs, target):
    rows = []
    blank = 0
    for path in inputs:
        for line, record in enumerate(json.loads(path.read_text(encoding="utf-8-sig")), 1):
            if not isinstance(record, dict) or set(record) != set(COLUMNS):
                raise ValueError(f"{path}: record {line} needs the exact candidate columns")
            if any(not isinstance(value, str) for value in record.values()):
                raise ValueError(f"{path}: record {line} needs string values")
            if not any(record[field].strip() for field in COLUMNS[:-2]):
                blank += 1
                continue
            if not record["source"].strip() or not record["source_ref"].strip():
                raise ValueError(f"{path}: record {line} has missing provenance")
            rows.append(record)
    rows = rows[:target]
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "01_candidates.csv").write_bytes(buffer.getvalue().encode("utf-8"))
    counts = dict(Counter(row["source"] for row in rows))
    with (run_dir / "run.log.md").open("a", encoding="utf-8") as log:
        log.write(f"\n- Discovery: {len(rows)}/{target} candidates, {blank} wholly blank records skipped. "
                  f"Rows by provider: {counts}.\n")
    print(f"{len(rows)}/{target} candidates: {counts}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Write the candidate CSV from ordered JSON arrays.")
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("target", type=int)
    parser.add_argument("inputs", nargs="+", type=Path)
    args = parser.parse_args()
    if args.target < 1:
        parser.error("target must be positive")
    try:
        write_candidates(args.run_dir, args.inputs, args.target)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
