"""Import dated account evidence and calibrate signal points against replies."""

import csv
from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction
from io import StringIO
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import urlopen


def csv_records(source, required):
    if str(source).startswith("https://"):
        with urlopen(source, timeout=30) as response:
            raw = response.read(10_000_001)
        if len(raw) > 10_000_000:
            raise ValueError("remote CSV exceeds 10 MB")
        content = raw.decode("utf-8-sig")
    else:
        content = Path(source).read_text(encoding="utf-8-sig")
    reader = csv.DictReader(StringIO(content, newline=""), strict=True)
    if not required <= set(reader.fieldnames or []):
        raise ValueError(f"CSV requires columns: {', '.join(sorted(required))}")
    for row in reader:
        if None in row or None in row.values():
            raise ValueError(f"CSV line {reader.line_num}: wrong number of columns")
        yield reader.line_num, {key: value.strip() for key, value in row.items()}


def account_key(domain):
    domain = domain.lower().strip().rstrip(".")
    return domain.removeprefix("www.")


def merge_feeds(rows, sources, table, date_sources, as_of):
    """Merge the newest eligible observation per account and signal from the feeds."""
    events = defaultdict(dict)
    for source in sources:
        for line, row in csv_records(source, {"domain", "signal_id", "date", "url", "date_source"}):
            domain = account_key(row["domain"])
            sid, url, provenance = row["signal_id"], row["url"], row["date_source"]
            parsed = urlsplit(url)
            if (not domain or sid not in table or provenance not in date_sources
                    or (sid == "website_visit" and provenance != "observed")
                    or parsed.scheme not in {"https", "http"} or not parsed.hostname
                    or any(c in url for c in "|;\r\n")):
                raise ValueError(f"feed CSV line {line}: invalid domain, signal ID, evidence URL or date source")
            occurred = date.fromisoformat(row["date"])
            age = (as_of - occurred).days
            if age > table[sid]["window"] or age < (-60 if sid == "conference" else 0):
                continue
            event = (occurred, url, provenance)
            if sid not in events[domain] or event > events[domain][sid]:
                events[domain][sid] = event
    for row in rows:
        domain = account_key(row.get("canonical_domain") or row.get("domain") or "")
        # Preserve agent-selected evidence, particularly the URL supporting observed_fact.
        current = row.get("signal_list") or ""
        imported = [f"{sid}|{occurred}|{url}|{source}"
                    for sid, (occurred, url, source) in sorted(events.get(domain, {}).items())]
        row["signal_list"] = ";".join(item for item in [current, *imported] if item)


def reply_weights(source, table, as_of):
    """Return per-signal (multiplier, replies, sends), using only mature sends."""
    sends = {}
    for line, row in csv_records(source, {"send_id", "sent_date", "reply_date", "signal_ids"}):
        sent = date.fromisoformat(row["sent_date"])
        reply = date.fromisoformat(row["reply_date"]) if row["reply_date"] else None
        signals = frozenset(part.strip() for part in row["signal_ids"].split(";") if part.strip())
        if not row["send_id"] or (reply and reply < sent) or signals - table.keys():
            raise ValueError(f"reply CSV line {line}: invalid send ID, reply date or signal IDs")
        value = (sent, reply, signals)
        previous = sends.setdefault(row["send_id"], value)
        if previous != value:
            raise ValueError(f"reply CSV line {line}: conflicting records for the same send ID")

    mature = [(signals, bool(reply and reply <= sent + timedelta(days=14)))
              for sent, reply, signals in sends.values() if sent + timedelta(days=14) < as_of]
    baseline = Fraction(1 + sum(replied for _, replied in mature), 2 + len(mature))
    counts = defaultdict(lambda: [0, 0])
    for signals, replied in mature:
        for sid in signals:
            counts[sid][0] += replied
            counts[sid][1] += 1
    weights = {}
    for sid, (replies, total) in counts.items():
        estimate = (replies + 20 * baseline) / (total + 20)
        multiplier = min(Fraction(2), max(Fraction(1, 2), estimate / baseline))
        weights[sid] = (multiplier, replies, total)
    return weights
