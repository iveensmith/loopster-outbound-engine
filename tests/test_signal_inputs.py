import csv
import datetime
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/report"))
from export_workbook import build


class SignalInputsTest(unittest.TestCase):
    def test_all_feeds_and_mature_reply_weights_reach_workbook(self):
        with tempfile.TemporaryDirectory() as directory:
            run = Path(directory)
            raw = run / "03_signals_raw.csv"
            raw.write_text("domain,canonical_domain\nold.example,example.com\n", encoding="utf-8")
            feeds = []
            for sid, source in [("hire_gtm_engineer", "ats"), ("funding", "press"),
                                ("tool_change", "observed"), ("website_visit", "observed")]:
                feed = run / f"{sid}.csv"
                feed.write_text(
                    "domain,signal_id,date,url,date_source\n"
                    f"WWW.Example.com.,{sid},2026-11-29,https://example.org/{sid},{source}\n",
                    encoding="utf-8",
                )
                feeds.extend(["--feed", str(feed)])
            history = run / "history.csv"
            history.write_text(
                "send_id,sent_date,reply_date,signal_ids\n"
                + "".join(f"h{i},2026-10-01,2026-10-02,hire_gtm_engineer\n" for i in range(10))
                + "".join(f"f{i},2026-10-01,,funding\n" for i in range(10))
                + "h0,2026-10-01,2026-10-02,hire_gtm_engineer\n"
                + "recent,2026-11-29,2026-11-30,funding\n",
                encoding="utf-8",
            )
            output = run / "03_signals.csv"
            subprocess.run(
                [sys.executable, str(ROOT / "scripts/signals/score_signals.py"),
                 str(raw), str(output), "--as-of", "2026-12-02",
                 "--reply-history", str(history), *feeds],
                check=True, capture_output=True, text=True,
            )
            with output.open(newline="", encoding="utf-8") as handle:
                row = next(csv.DictReader(handle))
            self.assertEqual(row["signal_score"], "25")
            self.assertEqual(set(row["signals_checked"].split(";")),
                             {"hire_gtm_engineer", "funding", "tool_change", "website_visit"})
            counts = json.loads(output.with_suffix(".weights.json").read_text(encoding="utf-8"))["signals"]
            self.assertEqual((counts["hire_gtm_engineer"]["replies"], counts["hire_gtm_engineer"]["sends"]), (10, 10))
            self.assertEqual((counts["funding"]["replies"], counts["funding"]["sends"]), (0, 10))
            header, values = build(run, datetime.date(2027, 1, 2))["Signals"]
            self.assertEqual([values[header.index(f"pts_{sid}")] for sid in
                              ["hire_gtm_engineer", "funding", "tool_change", "website_visit"]], [11, 4, 7, 3])
            self.assertNotIn("website_visit", values[header.index("why_now_triggers")])
