import csv
import json
import tempfile
import unittest
from pathlib import Path

from scripts.cleanup.cleanup import canonical_domain, cleanup
from scripts.discovery.write_candidates import write_candidates

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "fixtures" / "cleanup"
ICP = ROOT / "brain" / "context" / "icp.md"
HEADER = ["company_name", "domain", "linkedin_url", "industry", "hq_location",
          "employee_count", "source", "source_ref"]


def read_rows(path):
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class CleanupTests(unittest.TestCase):
    def test_fixture_accounts_for_every_row(self):
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder)
            source = FIXTURE / "01_candidates.csv"
            (run / source.name).write_bytes(source.read_bytes())
            cleanup(run, ICP, [FIXTURE / "evidence.csv"])
            clean = read_rows(run / "02_clean.csv")
            dropped = read_rows(run / "02_dropped.csv")
            self.assertEqual(len(read_rows(source)), 30)
            self.assertEqual(len(clean), 22)
            self.assertEqual(list(clean[0]), HEADER + ["canonical_domain", "needs_check"])
            self.assertEqual(list(dropped[0]), ["domain", "reason"])
            self.assertEqual(len(dropped), 8)
            self.assertEqual(
                {row["domain"]: row["reason"].split(":", 1)[0] for row in dropped},
                {"anchor.example": "duplicate_canonical_domain",
                 "rival.example": "competitor", "customer.example": "existing_customer",
                 "parked.example": "parked_domain", "large.example": "employee_count_outside_20_5000",
                 "partner.example": "drata_partner", "agency.example": "agency_or_staffing",
                 "": "missing_website"},
            )
            self.assertEqual([row["company_name"] for row in clean if row["needs_check"] == "true"],
                             ["Mock Boundary"])
            self.assertEqual(clean[0]["canonical_domain"], "anchor.example")
            self.assertEqual(clean[0]["company_name"], "Mock Anchor")
            self.assertIn("synthetic-Mock-Anchor-Copy", clean[0]["source_ref"])
            expected = [(run / name).read_bytes() for name in ("02_clean.csv", "02_dropped.csv")]
            cleanup(run, ICP, [FIXTURE / "evidence.csv"])
            self.assertEqual([(run / name).read_bytes() for name in
                              ("02_clean.csv", "02_dropped.csv")], expected)

    def test_named_exclusions_apply_to_matching_domain(self):
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder)
            icp = run / "icp.md"
            icp.write_text(
                "- Employees: 20-5,000\n"
                "- Competitors: Mock Rival. [source: synthetic]\n"
                "- Existing customers, public logos: Mock Client. [source: synthetic]\n",
                encoding="utf-8",
            )
            write_input = run / "01_candidates.csv"
            with write_input.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, HEADER)
                writer.writeheader()
                for name, domain in (("Mock Client", "client.example"),
                                     ("Client Alias", "www.client.example"),
                                     ("Mock Rival", "rival.example")):
                    writer.writerow(dict(company_name=name, domain=domain, employee_count="80",
                                         source="fixture", source_ref="synthetic"))
            cleanup(run, icp, [])
            self.assertEqual(read_rows(run / "02_clean.csv"), [])
            self.assertEqual([row["reason"].split(":", 1)[0]
                              for row in read_rows(run / "02_dropped.csv")],
                             ["existing_customer", "existing_customer", "competitor"])

    def test_domains(self):
        self.assertEqual(canonical_domain("HTTPS://WWW.Mock.Example:443/test?key=1"), "mock.example")
        self.assertEqual(canonical_domain("docs.Mock.Example."), "docs.mock.example")
        self.assertEqual(canonical_domain("not a domain"), "")


class DiscoveryTests(unittest.TestCase):
    def test_writes_contract_preserves_duplicates_and_skips_blank_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder)
            page = run / "page.json"
            blank = dict.fromkeys(HEADER, "")
            candidate = dict(blank, company_name="Mock Org", source="fixture", source_ref="synthetic")
            page.write_text(json.dumps([blank, candidate, candidate]), encoding="utf-8")
            write_candidates(run, [page], 20)
            rows = read_rows(run / "01_candidates.csv")
            self.assertEqual(list(rows[0]), HEADER)
            self.assertEqual(rows, [candidate, candidate])

    def test_rejects_missing_provenance_without_replacing_output(self):
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder)
            page = run / "page.json"
            candidate = dict(dict.fromkeys(HEADER, ""), company_name="Mock Org")
            page.write_text(json.dumps([candidate]), encoding="utf-8")
            output = run / "01_candidates.csv"
            output.write_bytes(b"previous output")
            with self.assertRaisesRegex(ValueError, "missing provenance"):
                write_candidates(run, [page], 20)
            self.assertEqual(output.read_bytes(), b"previous output")
