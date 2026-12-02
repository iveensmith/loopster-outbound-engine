import argparse
import csv
import json
import re
from pathlib import Path

from write_candidates import COLUMNS

ENRICHMENT_COLUMNS = (
    "size", "annual_revenue", "total_funding_amount_range_usd", "city",
    "type", "description", "location", "country", "clay_company_id", "tech_stack",
)
MAPPED_CLAY_COLUMNS = {"name", "domain", "linkedin_url", "industry", *ENRICHMENT_COLUMNS}


def load_clay_records(paths):
    records = {}
    for path in paths:
        page = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(page.get("data"), list):
            raise ValueError(f"{path}: expected Clay's data array")
        for record in page["data"]:
            company_id = record.get("clay_company_id")
            if company_id is not None:
                records.setdefault(str(company_id), record)
    return records


def csv_value(value):
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return value


def export_candidates(run_dir, paths):
    records = load_clay_records(paths)
    with (run_dir / "01_candidates.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(COLUMNS):
            raise ValueError("01_candidates.csv does not have the discovery contract header")
        candidates = list(reader)

    extras = set()
    for candidate in candidates:
        if candidate["source"].strip().casefold() != "clay":
            continue
        match = re.match(r"Clay \S+ company (\d+)\b", candidate["source_ref"], re.IGNORECASE)
        record = records.get(match[1]) if match else None
        if record is None or (record.get("name") or "") != candidate["company_name"]:
            raise ValueError(f"Could not match source provenance for {candidate['company_name']!r}")
        if (record.get("domain") or "") != candidate["domain"]:
            raise ValueError(f"Clay domain mismatch for {candidate['company_name']!r}")
        candidate.update({key: csv_value(record[key]) for key in ENRICHMENT_COLUMNS if key in record})
        for key in set(record) - MAPPED_CLAY_COLUMNS:
            column = f"clay_extra.{key}"
            candidate[column] = csv_value(record[key])
            extras.add(column)
        if not candidate.get("city"):
            city, comma, region = (record.get("location") or "").partition(",")
            if comma and region.strip():
                candidate["city"] = city.strip()

    output = run_dir / "01_candidates_clay_enriched.csv"
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, (*COLUMNS, *ENRICHMENT_COLUMNS, *sorted(extras)))
        writer.writeheader()
        writer.writerows(candidates)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Export fields already returned by Clay company search.")
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("pages", type=Path, nargs="+")
    args = parser.parse_args()
    try:
        print(export_candidates(args.run_dir, args.pages))
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"{error}\n")
