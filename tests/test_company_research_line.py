import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.company_research_line import (
    SEC_COMPANY_TICKERS_URL,
    SEC_COMPANYFACTS_URL,
    SEC_SUBMISSIONS_URL,
    build_dossier,
    load_fixture,
    resolve_identity,
)
from src.research_frontend import extract_json_payload, stream_dossier_events, stream_omp_payload, validate_omp_payload

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "microsoft_2024.json"
FACT_SCHEMA = ROOT / "schemas" / "fact.schema.json"
SOURCE_SCHEMA = ROOT / "schemas" / "source.schema.json"


class FakeHttpClient:
    def __init__(self, payloads):
        self.payloads = payloads
        self.urls = []

    def get_json(self, url, headers=None):
        self.urls.append(url)
        if url not in self.payloads:
            raise AssertionError(f"Unexpected live fetch: {url}")
        payload = self.payloads[url]
        if isinstance(payload, Exception):
            raise payload
        return payload


def live_sec_payloads():
    cik = "0000789019"
    submissions_url = SEC_SUBMISSIONS_URL.format(cik=cik)
    companyfacts_url = SEC_COMPANYFACTS_URL.format(cik=cik)
    return {
        SEC_COMPANY_TICKERS_URL: {
            "0": {"cik_str": 789019, "ticker": "MSFT", "title": "MICROSOFT CORP"}
        },
        submissions_url: {
            "name": "MICROSOFT CORP",
            "tickers": ["MSFT"],
            "exchanges": ["Nasdaq"],
            "fiscalYearEnd": "0630",
            "filings": {
                "recent": {
                    "form": ["10-Q", "10-K"],
                    "accessionNumber": ["0000000000-24-000001", "0000950170-24-087843"],
                    "primaryDocument": ["msft-20240331.htm", "msft-20240630.htm"],
                    "filingDate": ["2024-04-25", "2024-07-30"],
                    "reportDate": ["2024-03-31", "2024-06-30"],
                }
            },
        },
        companyfacts_url: {
            "facts": {
                "us-gaap": {
                    "Revenues": {
                        "units": {
                            "USD": [
                                {"form": "10-K", "fp": "FY", "fy": 2023, "val": 211915000000, "end": "2023-06-30", "accn": "old"},
                                {"form": "10-K", "fp": "FY", "fy": 2024, "val": 245122000000, "end": "2024-06-30", "accn": "0000950170-24-087843"},
                            ]
                        }
                    },
                    "OperatingIncomeLoss": {
                        "units": {
                            "USD": [
                                {"form": "10-K", "fp": "FY", "fy": 2024, "val": 109433000000, "end": "2024-06-30", "accn": "0000950170-24-087843"}
                            ]
                        }
                    },
                    "NetIncomeLoss": {
                        "units": {
                            "USD": [
                                {"form": "10-K", "fp": "FY", "fy": 2024, "val": 88136000000, "end": "2024-06-30", "accn": "0000950170-24-087843"}
                            ]
                        }
                    },
                    "Assets": {
                        "units": {
                            "USD": [
                                {"form": "10-K", "fp": "FY", "fy": 2024, "val": 512163000000, "end": "2024-06-30", "accn": "0000950170-24-087843"}
                            ]
                        }
                    },
                    "CashAndCashEquivalentsAtCarryingValue": {
                        "units": {
                            "USD": [
                                {"form": "10-K", "fp": "FY", "fy": 2024, "val": 18315000000, "end": "2024-06-30", "accn": "0000950170-24-087843"}
                            ]
                        }
                    },
                }
            }
        },
    }


class CompanyResearchLineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = load_fixture(FIXTURE)
        cls.dossier = build_dossier("MSFT", FIXTURE)
        cls.fact_schema = json.loads(FACT_SCHEMA.read_text(encoding="utf-8"))
        cls.source_schema = json.loads(SOURCE_SCHEMA.read_text(encoding="utf-8"))

    def test_identity_resolution_accepts_required_input_shapes(self):
        cases = {
            "Microsoft Corporation": "canonical_name",
            "microsoft.com": "official_domain",
            "MSFT": "ticker",
            "https://www.microsoft.com/en-us/Investor": "investor_relations_url"
        }
        for company_input, expected_match in cases.items():
            with self.subTest(company_input=company_input):
                resolved = resolve_identity(company_input, self.fixture)
                self.assertEqual(resolved.company_id, "microsoft-corp")
                self.assertEqual(resolved.canonical_name, "Microsoft Corporation")
                self.assertEqual(resolved.confidence, "confirmed")
                self.assertEqual(resolved.match_kind, expected_match)
                self.assertEqual(resolved.ambiguity, [])

    def test_identity_resolution_records_ambiguity(self):
        resolved = resolve_identity("ms", self.fixture)
        self.assertEqual(resolved.company_id, "microsoft-corp")
        self.assertEqual(resolved.confidence, "ambiguous")
        self.assertEqual(resolved.match_kind, "ambiguous_alias")
        self.assertGreaterEqual(len(resolved.ambiguity), 1)
        self.assertIn("Morgan Stanley", " ".join(resolved.ambiguity))

    def test_identity_resolution_does_not_confirm_partial_inputs(self):
        for company_input in ["m", "micro", "Investor"]:
            with self.subTest(company_input=company_input):
                resolved = resolve_identity(company_input, self.fixture)
                self.assertEqual(resolved.company_id, "microsoft-corp")
                self.assertEqual(resolved.confidence, "ambiguous")
                self.assertEqual(resolved.match_kind, "fuzzy_partial")
                self.assertIn("partial", " ".join(resolved.ambiguity))

    def test_live_identity_requires_exact_confirmation_before_collection(self):
        client = FakeHttpClient(live_sec_payloads())
        unresolved = build_dossier("microsoft.com", FIXTURE, source_mode="live", http_client=client)
        self.assertEqual(unresolved["identity"]["confidence"], "ambiguous")
        self.assertEqual(unresolved["identity"]["matchKind"], "unresolved_live_identity")
        self.assertEqual(unresolved["sources"], [])
        self.assertEqual(unresolved["facts"], [])
        self.assertIn("Source collection did not proceed", unresolved["reportMarkdown"])
        self.assertEqual(client.urls, [])

        confirmed_client = FakeHttpClient(live_sec_payloads())
        confirmed = build_dossier("MSFT", FIXTURE, source_mode="live", http_client=confirmed_client)
        self.assertEqual(confirmed["identity"]["confidence"], "confirmed")
        self.assertEqual(confirmed["identity"]["matchKind"], "ticker")
        self.assertEqual(confirmed["identity"]["cik"], "0000789019")
        self.assertIn(SEC_COMPANY_TICKERS_URL, confirmed_client.urls)

    def test_live_sec_sources_preserve_schema_and_stable_ids(self):
        dossier = build_dossier("MSFT", FIXTURE, source_mode="live", http_client=FakeHttpClient(live_sec_payloads()))
        allowed = set(self.source_schema["properties"])
        required = set(self.source_schema["required"])
        sources = {source["id"]: source for source in dossier["sources"]}

        self.assertEqual({"S-SEC-SUBMISSIONS", "S-SEC-LATEST-10K", "S-SEC-COMPANYFACTS"}, set(sources))
        for source in sources.values():
            self.assertTrue(required.issubset(source), source)
            self.assertTrue(set(source).issubset(allowed), source)
            self.assertRegex(source["id"], r"^S-[A-Z0-9-]+$")
            self.assertEqual(source["reliabilityTier"], "primary")
            self.assertEqual(source["identityConfidence"], "confirmed")

        self.assertEqual(sources["S-SEC-SUBMISSIONS"]["sourceType"], "regulator")
        self.assertEqual(sources["S-SEC-LATEST-10K"]["sourceType"], "official_filing")
        self.assertIn("financials", sources["S-SEC-COMPANYFACTS"]["safeFor"])

    def test_source_map_uses_source_schema_shape(self):
        allowed = set(self.source_schema["properties"])
        required = set(self.source_schema["required"])
        source_type_enum = set(self.source_schema["properties"]["sourceType"]["enum"])
        reliability_enum = set(self.source_schema["properties"]["reliabilityTier"]["enum"])
        safe_for_enum = set(self.source_schema["properties"]["safeFor"]["items"]["enum"])

        sources = self.dossier["sources"]
        self.assertGreaterEqual(len(sources), 5)
        for source in sources:
            self.assertTrue(required.issubset(source), source)
            self.assertTrue(set(source).issubset(allowed), source)
            self.assertRegex(source["id"], r"^S-[A-Z0-9-]+$")
            self.assertIn(source["sourceType"], source_type_enum)
            self.assertIn(source["reliabilityTier"], reliability_enum)
            self.assertTrue(set(source["safeFor"]).issubset(safe_for_enum), source)

        official_or_company_linked = [
            source for source in sources
            if source["reliabilityTier"] in {"primary", "company_linked"}
        ]
        self.assertGreaterEqual(len(official_or_company_linked), 5)

    def test_facts_use_fact_schema_shape_and_distinguish_claim_types(self):
        allowed = set(self.fact_schema["properties"])
        required = set(self.fact_schema["required"])
        claim_type_enum = set(self.fact_schema["properties"]["claimType"]["enum"])

        facts = self.dossier["facts"]
        self.assertGreaterEqual(len(facts), 20)
        claim_types = {fact["claimType"] for fact in facts}
        self.assertTrue({"fact", "derived", "inference", "estimate", "opinion", "synthesis"}.issubset(claim_types))

        for fact in facts:
            self.assertTrue(required.issubset(fact), fact)
            self.assertTrue(set(fact).issubset(allowed), fact)
            self.assertRegex(fact["id"], r"^(F|D|C)-[A-Z0-9-]+$")
            self.assertIn(fact["claimType"], claim_type_enum)
            for source_id in fact["sourceIds"]:
                self.assertRegex(source_id, r"^S-[A-Z0-9-]+$")
            self.assertIn(fact["confidence"], {"high", "medium", "low"})

    def test_live_facts_preserve_provenance_and_gate(self):
        dossier = build_dossier("MSFT", FIXTURE, source_mode="live", http_client=FakeHttpClient(live_sec_payloads()))
        sources = {source["id"] for source in dossier["sources"]}
        facts = {fact["id"]: fact for fact in dossier["facts"]}
        gate = {item["id"]: item for item in dossier["sourceGate"]}

        for fact in facts.values():
            self.assertTrue(set(fact["sourceIds"]).issubset(sources), fact)
            self.assertIn("locator", fact)
            self.assertIn("quote", fact)
            self.assertIn("period", fact)
            self.assertEqual(gate[fact["id"]]["reviewStatus"], "passed")

        self.assertEqual(facts["F-REVENUE"]["value"], 245122000000)
        self.assertEqual(facts["F-REVENUE"]["unit"], "USD")
        self.assertEqual(facts["F-REVENUE"]["period"], "FY2024")
        self.assertIn("us-gaap:Revenues", facts["F-REVENUE"]["locator"])
        self.assertEqual(facts["D-OPERATING-MARGIN"]["formula"], "F-OPERATING-INCOME / F-REVENUE")
        self.assertEqual(facts["D-OPERATING-MARGIN"]["inputFactIds"], ["F-OPERATING-INCOME", "F-REVENUE"])
        self.assertAlmostEqual(facts["D-OPERATING-MARGIN"]["value"], 109433000000 / 245122000000, places=4)

    def test_derived_values_have_formulas_inputs_and_expected_math(self):
        derived = {item["id"]: item for item in self.dossier["derivedValues"]}
        self.assertGreaterEqual(len(derived), 5)
        for item in derived.values():
            self.assertEqual(item["claimType"], "derived")
            self.assertIn("formula", item)
            self.assertIn("inputFactIds", item)
            self.assertGreaterEqual(len(item["inputFactIds"]), 2)
            self.assertEqual(item["reviewStatus"], "passed")

        self.assertAlmostEqual(derived["D-REVENUE-GROWTH"]["value"], 245122 / 211915 - 1, places=4)
        self.assertAlmostEqual(derived["D-GROSS-MARGIN"]["value"], 171008 / 245122, places=4)
        self.assertAlmostEqual(derived["D-OPERATING-MARGIN"]["value"], 109433 / 245122, places=4)
        self.assertEqual(derived["D-FCF"]["value"], 118548 - 44477)
        self.assertAlmostEqual(derived["D-FCF-MARGIN"]["value"], (118548 - 44477) / 245122, places=4)
        self.assertEqual(derived["D-NET-CASH"]["value"], 75543 - 44937)

    def test_source_gate_passes_downgrades_and_rejects_claims(self):
        gate = {item["id"]: item for item in self.dossier["sourceGate"]}
        self.assertEqual(gate["F-REVENUE"]["reviewStatus"], "passed")
        self.assertEqual(gate["D-GROSS-MARGIN"]["reviewStatus"], "passed")
        self.assertEqual(gate["F-CAPEX-OUTLOOK"]["reviewStatus"], "passed")
        self.assertEqual(gate["F-GATE-UNSUPPORTED"]["reviewStatus"], "rejected")
        self.assertEqual(gate["F-GATE-WEAK-FINANCIAL"]["reviewStatus"], "downgraded")
        self.assertEqual(gate["F-GATE-WEAK-FINANCIAL"]["confidence"], "low")
        self.assertEqual(gate["F-GATE-INFERENCE-AS-FACT"]["reviewStatus"], "rejected")
        self.assertIn("Inference or opinion", " ".join(gate["F-GATE-INFERENCE-AS-FACT"]["reasons"]))
        for claim_id in ["C-PRODUCTS", "C-BUYER", "C-END-USER", "C-BUSINESS-MODEL"]:
            with self.subTest(claim_id=claim_id):
                self.assertEqual(gate[claim_id]["claimType"], "synthesis")
                self.assertEqual(gate[claim_id]["reviewStatus"], "passed")
                self.assertIn("S-MSFT-AR24", gate[claim_id]["sourceIds"])

    def test_report_bracketed_citations_resolve_to_produced_records(self):
        report = self.dossier["reportMarkdown"]
        produced_ids = {source["id"] for source in self.dossier["sources"]}
        produced_ids.update(fact["id"] for fact in self.dossier["facts"])

        emitted_ids = set()
        for bracketed in re.findall(r"\[([^\]]+)\]", report):
            emitted_ids.update(re.findall(r"\b[FDCS]-[A-Z0-9-]+\b", bracketed))

        self.assertIn("D-FCF", emitted_ids)
        self.assertNotIn("F-FCF", emitted_ids)
        self.assertTrue(emitted_ids)
        self.assertEqual(set(), emitted_ids - produced_ids)

    def test_valuation_frame_prose_inputs_are_cited_and_in_evidence_drawer(self):
        report = self.dossier["reportMarkdown"]
        section = re.search(r"## 9\. Valuation frame\n\n(?P<body>.*?)(?=\n## 10\.)", report, re.S)
        self.assertIsNotNone(section)
        body = section.group("body")
        top_level_prose = body.split("<details>", 1)[0]
        evidence_drawer = body.split("<details>", 1)[1]

        input_list = re.search(r"valuation inputs instead: (?P<inputs>[^.]+)\.", top_level_prose)
        self.assertIsNotNone(input_list)
        named_inputs = {
            item.strip().lower()
            for item in re.split(r",\s*(?:and\s+)?|\s+and\s+", input_list.group("inputs"))
            if item.strip()
        }
        supported_inputs = {
            "revenue growth": {"D-REVENUE-GROWTH"},
            "margins": {"D-GROSS-MARGIN", "D-OPERATING-MARGIN", "D-FCF-MARGIN"},
            "fcf": {"D-FCF"},
            "net cash": {"D-NET-CASH"},
            "eps": {"F-DILUTED-EPS"},
            "r&d intensity": {"D-RD-INTENSITY"},
            "capital returns": {"F-DIVIDENDS-PAID", "F-BUYBACKS"},
        }
        self.assertEqual(set(), named_inputs - set(supported_inputs))

        cited_ids = set(re.findall(r"\b[FDCS]-[A-Z0-9-]+\b", top_level_prose))
        drawer_ids = set(re.findall(r"- \*\*([FDCS]-[A-Z0-9-]+)\*\*", evidence_drawer))
        for named_input in named_inputs:
            with self.subTest(named_input=named_input):
                required_ids = supported_inputs[named_input]
                self.assertTrue(required_ids.issubset(cited_ids), required_ids - cited_ids)
                self.assertTrue(required_ids.issubset(drawer_ids), required_ids - drawer_ids)

    def test_report_uses_template_with_readable_prose_and_evidence_drawers(self):
        report = self.dossier["reportMarkdown"]
        self.assertIn("# Company Research Report: Microsoft Corporation", report)
        self.assertIn("## 1. Business summary", report)
        self.assertIn("Microsoft is a diversified software", report)
        self.assertIn("<details>", report)
        self.assertIn("<summary>Evidence: C-BUSINESS-SUMMARY</summary>", report)
        self.assertIn("Formula: `F-GROSS-PROFIT / F-REVENUE`", report)
        self.assertIn("S-MSFT-AR24", report)
        self.assertNotIn("{{", report)
        facts_by_id = {fact["id"]: fact for fact in self.dossier["facts"]}
        for claim_id in ["C-PRODUCTS", "C-BUYER", "C-END-USER", "C-BUSINESS-MODEL"]:
            with self.subTest(claim_id=claim_id):
                self.assertEqual(facts_by_id[claim_id]["reviewStatus"], "passed")
                self.assertIn(facts_by_id[claim_id]["claim"], report)
        self.assertNotIn("Enterprises, developers, public-sector customers, consumers, advertisers, and gamers pay", report)
        self.assertNotIn("Workers, developers, IT operators, gamers, LinkedIn members", report)

    def test_cli_writes_all_expected_artifacts(self):
        with tempfile.TemporaryDirectory() as tmp:
            output_dir = Path(tmp) / "dossier"
            completed = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "src.company_research_line",
                    "https://www.microsoft.com/en-us/Investor",
                    "--fixture",
                    str(FIXTURE),
                    "--output",
                    str(output_dir)
                ],
                cwd=ROOT,
                check=True,
                text=True,
                capture_output=True
            )
            self.assertIn("Wrote dossier for Microsoft Corporation", completed.stdout)
            self.assertIn("Identity confidence: confirmed", completed.stdout)
            for name in [
                "identity.json",
                "source_map.json",
                "facts.json",
                "derived_values.json",
                "source_gate.json",
                "company_report.md"
            ]:
                self.assertTrue((output_dir / name).exists(), name)

            identity = json.loads((output_dir / "identity.json").read_text(encoding="utf-8"))
            facts = json.loads((output_dir / "facts.json").read_text(encoding="utf-8"))
            derived = json.loads((output_dir / "derived_values.json").read_text(encoding="utf-8"))
            self.assertEqual(identity["matchKind"], "investor_relations_url")
            self.assertGreaterEqual(len(facts), 20)
            self.assertGreaterEqual(len(derived), 5)

    def test_frontend_streams_fixture_events_in_ui_order(self):
        events = list(stream_dossier_events("MSFT", source_mode="fixture", fixture_path=FIXTURE))
        event_types = [event["type"] for event in events]

        self.assertEqual(event_types[0], "stage")
        self.assertIn("identity", event_types)
        self.assertIn("sources", event_types)
        self.assertIn("facts", event_types)
        self.assertIn("gate", event_types)
        self.assertIn("report", event_types)
        self.assertEqual(event_types[-1], "done")
        self.assertEqual(next(event for event in events if event["type"] == "identity")["identity"]["confidence"], "confirmed")
        self.assertGreaterEqual(len(next(event for event in events if event["type"] == "sources")["sources"]), 5)

    def test_frontend_streams_live_events_from_cached_sec_payloads(self):
        events = list(
            stream_dossier_events(
                "MSFT",
                source_mode="live",
                fixture_path=FIXTURE,
                http_client=FakeHttpClient(live_sec_payloads()),
            )
        )
        identity = next(event for event in events if event["type"] == "identity")["identity"]
        sources = next(event for event in events if event["type"] == "sources")["sources"]
        facts = next(event for event in events if event["type"] == "facts")
        done = events[-1]

        self.assertEqual(identity["confidence"], "confirmed")
        self.assertEqual(identity["cik"], "0000789019")
        self.assertEqual({source["id"] for source in sources}, {"S-SEC-SUBMISSIONS", "S-SEC-LATEST-10K", "S-SEC-COMPANYFACTS"})
        self.assertIn("D-OPERATING-MARGIN", {fact["id"] for fact in facts["derivedValues"]})
        self.assertEqual(done["type"], "done")
        self.assertEqual(done["summary"]["sources"], 3)

    def test_omp_payload_parser_accepts_fenced_json_and_streams_records(self):
        text = """Working...
```json
{
  "identity": {"companyId": "acme", "canonicalName": "Acme Corp", "input": "ACME", "matchKind": "omp_agent", "confidence": "confirmed", "ambiguity": []},
  "sources": [{"id": "S-ACME-10K", "title": "Acme 10-K", "url": "https://example.com/10k", "safeFor": ["financials"]}],
  "facts": [{"id": "F-ACME-REVENUE", "claim": "Acme reported revenue.", "claimType": "fact", "sourceIds": ["S-ACME-10K"], "confidence": "high"}],
  "sourceGate": [{"id": "F-ACME-REVENUE", "claimType": "fact", "reviewStatus": "passed", "confidence": "high", "sourceIds": ["S-ACME-10K"], "reasons": ["Source is official."]}],
  "reportMarkdown": "# Company Research Report: Acme\\n\\nRevenue was reported. [F-ACME-REVENUE, S-ACME-10K]"
}
```
"""
        payload = extract_json_payload(text)
        self.assertEqual(payload["identity"]["canonicalName"], "Acme Corp")
        events = list(stream_omp_payload(payload, fallback_text=text))
        self.assertEqual(next(event for event in events if event["type"] == "identity")["identity"]["confidence"], "confirmed")
        self.assertEqual(len(next(event for event in events if event["type"] == "sources")["sources"]), 1)
        self.assertIn("F-ACME-REVENUE", next(event for event in events if event["type"] == "report")["markdown"])
        self.assertEqual(events[-1]["summary"]["sources"], 1)

    def test_omp_payload_validator_rejects_unlinked_or_malformed_records(self):
        invalid = {
            "identity": {"canonicalName": "Acme Corp", "confidence": "confirmed"},
            "sources": [{"id": "BAD", "title": "No URL"}],
            "facts": [
                {
                    "id": "F-ACME-REVENUE",
                    "claim": "Acme reported revenue.",
                    "claimType": "fact",
                    "sourceIds": ["S-MISSING"],
                    "confidence": "high",
                },
                {
                    "id": "D-ACME-MARGIN",
                    "claim": "Acme margin was calculated.",
                    "claimType": "derived",
                    "sourceIds": [],
                    "confidence": "medium",
                },
            ],
            "reportMarkdown": "Acme reported revenue without returned inline IDs.",
        }
        errors = validate_omp_payload(invalid)
        self.assertTrue(any("sources[0].id" in error for error in errors))
        self.assertTrue(any("sources[0].url" in error for error in errors))
        self.assertTrue(any("S-MISSING" in error for error in errors))
        self.assertTrue(any("formula" in error for error in errors))
        self.assertTrue(any("inline citations" in error for error in errors))

    def test_omp_payload_validator_accepts_linked_source_fact_report(self):
        valid = {
            "identity": {"canonicalName": "Acme Corp", "confidence": "confirmed"},
            "sources": [{"id": "S-ACME-10K", "title": "Acme 10-K", "url": "https://example.com/10k"}],
            "facts": [
                {
                    "id": "F-ACME-REVENUE",
                    "claim": "Acme reported revenue.",
                    "claimType": "fact",
                    "sourceIds": ["S-ACME-10K"],
                    "confidence": "high",
                }
            ],
            "sourceGate": [],
            "reportMarkdown": "Acme reported revenue. [F-ACME-REVENUE, S-ACME-10K]",
        }
        self.assertEqual(validate_omp_payload(valid), [])


if __name__ == "__main__":
    unittest.main()
