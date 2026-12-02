import argparse
import csv
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

COLUMNS = ("company_name", "domain", "linkedin_url", "industry", "hq_location",
           "employee_count", "source", "source_ref")
EVIDENCE_REASONS = {
    "competitor", "existing_customer", "partner", "parked_domain",
    "agency_or_staffing", "b2c_without_security_reviews", "franchise_location",
    "subsidiary_of_excluded_parent", "needs_check",
}


def canonical_domain(value):
    value = value.strip()
    if not value:
        return ""
    try:
        url = urlsplit(value if "://" in value or value.startswith("//") else "//" + value)
        if url.scheme not in ("", "http", "https") or url.username is not None:
            return ""
        host = (url.hostname or "").rstrip(".").encode("idna").decode().lower()
    except (ValueError, UnicodeError):
        return ""
    host = host.removeprefix("www.")
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    return host if re.fullmatch(rf"(?:{label}\.)+{label}", host) and re.search(r"[a-z]", host.rsplit(".", 1)[1]) else ""


def name_key(value):
    return " ".join(re.findall(r"[^\W_]+", value.casefold()))


def icp_rules(path):
    markdown = path.read_text(encoding="utf-8")
    size = re.search(r"^- Employees: ([\d,]+)-([\d,]+)", markdown, re.M)
    if not size:
        raise ValueError(f"Employee range missing in {path}")
    names = {}
    for heading, reason in (("Competitors", "competitor"),
                            ("Existing customers, public logos", "existing_customer"),
                            (r"Partners \([^)]*\)", "partner")):
        line = re.search(rf"^- {heading}: (.+?)\. \[", markdown, re.M)
        if not line:
            if reason == "partner": continue  # older brains have no partner line
            raise ValueError(f"{heading} missing in {path}")
        for entry in line[1].split(", "):
            for alias in re.split(r"\s*\(|\)", entry):
                if alias.strip():
                    names[name_key(alias)] = reason
    low, high = (int(value.replace(",", "")) for value in size.groups())
    return low, high, names


def excluded_words(path):
    """Industry words that drop a company, from the '- Excluded industry words:' line of icp.md (none if the line is absent)."""
    line = re.search(r"^- Excluded industry words: (.+?)\.(?: \[|$)", path.read_text(encoding="utf-8"), re.M)
    return [name_key(w) for w in line[1].split(",") if name_key(w)] if line else []


def read_csv(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != list(fields):
            raise ValueError(f"{path}: expected header {', '.join(fields)}")
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path}: wrong column count on line {reader.line_num}")
            yield row


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows(rows)


def evidence_from(paths):
    evidence = {}
    for path in paths:
        for row in read_csv(path, ("domain", "reason", "source_ref")):
            domain = canonical_domain(row["domain"])
            reason = row["reason"].strip()
            source = row["source_ref"].strip()
            if not domain or reason not in EVIDENCE_REASONS or not source:
                raise ValueError(f"{path}: invalid evidence for {row['domain']!r}")
            evidence.setdefault(domain, set()).add((reason, source))
    return evidence


def size_check(value, low, high):
    number = r"(?:\d{1,3}(?:,\d{3})+|\d+)"
    match = re.fullmatch(rf"({number})(?:\s*[-–—]\s*({number})|(\+))?", value.strip())
    if not match:
        return "", True
    start = int(match[1].replace(",", ""))
    end = int(match[2].replace(",", "")) if match[2] else float("inf") if match[3] else start
    if end < start:
        return "", True
    if end < low or start > high:
        return f"employee_count_outside_{low}_{high}: {value}", False
    return "", start < low or end > high


def classify(row, domain, low, high, names, evidence, named_domains, excluded=()):
    if not row["domain"].strip():
        return "missing_website", False
    for reason, source in sorted(evidence.get(domain, ())):
        if reason != "needs_check":
            return f"{reason}: {source}", False
    name_reason = names.get(name_key(row["company_name"]))
    if name_reason:
        return f"{name_reason}: {row['company_name']} (ICP list)", False
    if domain in named_domains:
        return named_domains[domain], False
    industry = name_key(row["industry"])
    if any(re.search(rf"\b{re.escape(word)}\b", industry) for word in excluded):
        return f"excluded_industry: {row['industry']}", False
    reason, ambiguous_size = size_check(row["employee_count"], low, high)
    needs_check = (ambiguous_size or not domain or not row["company_name"].strip()
                   or not row["industry"].strip() or not row["hq_location"].strip()
                   or any(kind == "needs_check" for kind, _ in evidence.get(domain, ())))
    return reason, needs_check


def cleanup(run_dir, icp_path, evidence_paths):
    low, high, names = icp_rules(icp_path)
    excluded = excluded_words(icp_path)
    evidence = evidence_from(evidence_paths)
    rows = list(read_csv(run_dir / "01_candidates.csv", COLUMNS))
    domains = [canonical_domain(row["domain"]) for row in rows]
    named_domains = {}
    for row, domain in zip(rows, domains):
        reason = names.get(name_key(row["company_name"]))
        if domain and reason:
            named_domains.setdefault(domain, f"{reason}: {row['company_name']} (ICP list, same domain)")
    dropped = {}
    groups = {}
    clean = {}
    for index, (row, domain) in enumerate(zip(rows, domains)):
        reason, needs_check = classify(row, domain, low, high, names, evidence, named_domains, excluded)
        if reason:
            dropped[index] = reason
            continue
        item = dict(row, canonical_domain=domain, needs_check=str(needs_check).lower())
        if domain:
            groups.setdefault(domain, []).append((index, item))
        else:
            clean[index] = item

    for domain, group in groups.items():
        def quality(entry):
            return sum(bool(entry[1][key].strip()) for key in COLUMNS)

        winner, item = max(group, key=quality)
        for field in ("source", "source_ref"):
            item[field] = " | ".join(dict.fromkeys(
                row[field] for _, row in group if row[field].strip()
            ))
        counts = {row["employee_count"].strip() for _, row in group if row["employee_count"].strip()}
        if len(counts) > 1 or any(row["needs_check"] == "true" for _, row in group):
            item["needs_check"] = "true"
        clean[winner] = item
        for index, _ in group:
            if index != winner:
                dropped[index] = f"duplicate_canonical_domain: {domain} (kept input row {winner + 1})"

    write_csv(run_dir / "02_clean.csv", (*COLUMNS, "canonical_domain", "needs_check"),
              (clean[index] for index in sorted(clean)))
    write_csv(run_dir / "02_dropped.csv", ("domain", "reason"),
              ({"domain": rows[index]["domain"], "reason": dropped[index]} for index in sorted(dropped)))
    counts = Counter(reason.split(":", 1)[0] for reason in dropped.values())
    flagged = sum(row["needs_check"] == "true" for row in clean.values())
    with (run_dir / "run.log.md").open("a", encoding="utf-8") as log:
        log.write(f"\n- Cleanup (offline Python): {len(rows)} in, {len(clean)} clean "
                  f"({flagged} needs check), {len(dropped)} dropped. Reasons: {dict(sorted(counts.items()))}. "
                  f"Evidence files: {', '.join(path.name for path in evidence_paths) or 'none'}.\n")
    print(f"{len(rows)} in, {len(clean)} clean, {len(dropped)} dropped, {flagged} needs check")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean company candidates offline.")
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--icp", type=Path, default=Path(__file__).resolve().parents[2] / "brain/context/icp.md")
    parser.add_argument("--evidence", type=Path, action="append", default=[])
    args = parser.parse_args()
    try:
        cleanup(args.run_dir, args.icp, args.evidence)
    except (OSError, ValueError, csv.Error) as error:
        parser.exit(1, f"{error}\n")
