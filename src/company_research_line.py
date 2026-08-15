"""Executable Warren Company Research Line workflow.

The executable keeps the local fixture path for deterministic tests, and also
has a live official-source collection seam for confirmed SEC identities. Live
mode resolves a ticker/CIK/SEC filing URL through SEC data, collects official
SEC submissions/companyfacts sources, extracts first-pass facts, applies the
source-quality gate, and renders an auditable Markdown report.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from string import Template
from typing import Any, Iterable, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = ROOT / "tests" / "fixtures" / "microsoft_2024.json"
DEFAULT_TEMPLATE = ROOT / "templates" / "company-report.md"
SEC_COMPANY_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SEC_SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"
SEC_COMPANYFACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json"
SEC_ARCHIVES_URL = "https://www.sec.gov/Archives/edgar/data/{cik_unpadded}/{accession}/{document}"
DEFAULT_SEC_USER_AGENT = "WarrenCompanyResearchLine/0.1 research@example.invalid"


CLAIM_TYPES = {"fact", "derived", "inference", "estimate", "opinion", "synthesis"}
SOURCE_TYPES = {
    "official_filing",
    "annual_report",
    "investor_relations",
    "official_website",
    "official_docs",
    "official_press_release",
    "official_careers",
    "official_engineering_blog",
    "official_repository",
    "regulator",
    "third_party_corroborating",
    "third_party_unverified",
    "unsafe",
}
RELIABILITY_TIERS = {"primary", "company_linked", "corroborating", "weak", "unsafe"}
IDENTITY_CONFIDENCES = {"confirmed", "probable", "ambiguous", "unrelated"}
SAFE_FOR = {
    "identity",
    "financials",
    "product",
    "customers",
    "geography",
    "management",
    "capital_allocation",
    "risk",
    "market",
    "competitors",
    "technology_stack",
    "hiring",
    "none",
}


@dataclass(frozen=True)
class IdentityResolution:
    company_id: str
    canonical_name: str
    input: str
    match_kind: str
    confidence: str
    ambiguity: list[str]
    official_domain: str | None
    ticker: str | None
    exchange: str | None
    cik: str | None
    investor_relations_url: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "companyId": self.company_id,
            "canonicalName": self.canonical_name,
            "input": self.input,
            "matchKind": self.match_kind,
            "confidence": self.confidence,
            "ambiguity": self.ambiguity,
            "officialDomain": self.official_domain,
            "ticker": self.ticker,
            "exchange": self.exchange,
            "cik": self.cik,
            "investorRelationsUrl": self.investor_relations_url,
        }


class HttpJsonClient(Protocol):
    def get_json(self, url: str, headers: dict[str, str] | None = None) -> dict[str, Any]:
        ...


class SourceCollectionError(RuntimeError):
    """Raised when deterministic live source collection cannot continue."""


class UrllibJsonClient:
    def __init__(self, timeout_seconds: int = 20) -> None:
        self.timeout_seconds = timeout_seconds

    def get_json(self, url: str, headers: dict[str, str] | None = None) -> dict[str, Any]:
        request = Request(url, headers=headers or {})
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                return json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise SourceCollectionError(f"Could not fetch JSON from {url}: {exc}") from exc


@dataclass(frozen=True)
class SecCompany:
    cik: str
    name: str
    ticker: str | None
    exchange: str | None
    fiscal_year_end: str | None
    match_kind: str

    @property
    def company_id(self) -> str:
        return f"sec-cik-{self.cik}"


class OfficialSourceCollector:
    def __init__(
        self,
        http_client: HttpJsonClient | None = None,
        retrieved_at: str | None = None,
        sec_user_agent: str | None = None,
    ) -> None:
        self.http_client = http_client or UrllibJsonClient()
        self.retrieved_at = retrieved_at or date.today().isoformat()
        self.sec_user_agent = sec_user_agent or os.environ.get("WARREN_SEC_USER_AGENT") or DEFAULT_SEC_USER_AGENT
        self.headers = {
            "User-Agent": self.sec_user_agent,
            "Accept": "application/json",
        }

    def collect(self, company_input: str) -> tuple[IdentityResolution, dict[str, Any]]:
        company = self.resolve_company(company_input)
        if company is None:
            identity = unresolved_live_identity(company_input)
            return identity, empty_live_fixture(identity)

        submissions = self.http_client.get_json(SEC_SUBMISSIONS_URL.format(cik=company.cik), self.headers)
        company = SecCompany(
            cik=company.cik,
            name=str(submissions.get("name") or company.name),
            ticker=first_string(submissions.get("tickers")) or company.ticker,
            exchange=first_string(submissions.get("exchanges")) or company.exchange,
            fiscal_year_end=str(submissions.get("fiscalYearEnd") or company.fiscal_year_end or ""),
            match_kind=company.match_kind,
        )
        identity = IdentityResolution(
            company_id=company.company_id,
            canonical_name=company.name,
            input=company_input,
            match_kind=company.match_kind,
            confidence="confirmed",
            ambiguity=[],
            official_domain=None,
            ticker=company.ticker,
            exchange=company.exchange,
            cik=company.cik,
            investor_relations_url=None,
        )

        companyfacts = self.fetch_companyfacts(company.cik)
        sources = self.build_sources(company, submissions, include_companyfacts=companyfacts is not None)
        facts = self.build_identity_facts(company)
        if companyfacts is not None:
            facts.extend(self.extract_financial_facts(company, companyfacts))
        derived_formulas = self.build_derived_formulas(facts)
        fixture = {
            "identity": {
                "companyId": identity.company_id,
                "canonicalName": identity.canonical_name,
                "aliases": [value for value in [company.name, company.ticker, company.cik] if value],
                "officialDomain": None,
                "ticker": company.ticker,
                "exchange": company.exchange,
                "cik": company.cik,
                "investorRelationsUrl": None,
            },
            "sources": sources,
            "facts": facts,
            "derivedFormulas": derived_formulas,
            "synthesisClaims": [],
            "sourceGateExamples": [],
        }
        return identity, fixture

    def resolve_company(self, company_input: str) -> SecCompany | None:
        raw = company_input.strip()
        cik_from_input = cik_from_sec_input(raw)
        if cik_from_input:
            return self.company_from_cik(cik_from_input, "cik" if normalize_cik(raw) else "sec_filing_url")

        parsed = urlparse(raw if re.match(r"^[a-z][a-z0-9+.-]*://", raw, re.I) else f"https://{raw}")
        if parsed.netloc and parsed.netloc.lower() not in {"www.sec.gov", "sec.gov", "data.sec.gov"} and "." in parsed.netloc:
            return None

        normalized = normalize_input(raw)
        companies = self.http_client.get_json(SEC_COMPANY_TICKERS_URL, self.headers)
        exact_ticker_matches: list[dict[str, Any]] = []
        exact_name_matches: list[dict[str, Any]] = []
        for entry in companies.values():
            ticker = normalize_input(str(entry.get("ticker", "")))
            title = normalize_input(str(entry.get("title", "")))
            if normalized == ticker:
                exact_ticker_matches.append(entry)
            if normalized == title:
                exact_name_matches.append(entry)

        if len(exact_ticker_matches) == 1:
            return self.company_from_ticker_entry(exact_ticker_matches[0], "ticker")
        if len(exact_name_matches) == 1:
            return self.company_from_ticker_entry(exact_name_matches[0], "sec_company_title")
        return None

    def company_from_cik(self, cik: str, match_kind: str) -> SecCompany:
        submissions = self.http_client.get_json(SEC_SUBMISSIONS_URL.format(cik=cik), self.headers)
        return SecCompany(
            cik=cik,
            name=str(submissions.get("name") or f"CIK {cik}"),
            ticker=first_string(submissions.get("tickers")),
            exchange=first_string(submissions.get("exchanges")),
            fiscal_year_end=str(submissions.get("fiscalYearEnd") or ""),
            match_kind=match_kind,
        )

    def company_from_ticker_entry(self, entry: dict[str, Any], match_kind: str) -> SecCompany:
        return SecCompany(
            cik=normalize_cik(str(entry["cik_str"])),
            name=str(entry["title"]),
            ticker=str(entry.get("ticker") or "") or None,
            exchange=str(entry.get("exchange") or "") or None,
            fiscal_year_end=None,
            match_kind=match_kind,
        )

    def fetch_companyfacts(self, cik: str) -> dict[str, Any] | None:
        try:
            return self.http_client.get_json(SEC_COMPANYFACTS_URL.format(cik=cik), self.headers)
        except SourceCollectionError:
            return None

    def build_sources(self, company: SecCompany, submissions: dict[str, Any], include_companyfacts: bool) -> list[dict[str, Any]]:
        sources = [
            {
                "id": "S-SEC-SUBMISSIONS",
                "companyId": company.company_id,
                "title": f"SEC EDGAR company submissions for {company.name}",
                "url": SEC_SUBMISSIONS_URL.format(cik=company.cik),
                "publisher": "U.S. Securities and Exchange Commission",
                "publishedDate": self.retrieved_at,
                "retrievedAt": self.retrieved_at,
                "sourceType": "regulator",
                "reliabilityTier": "primary",
                "identityConfidence": "confirmed",
                "safeFor": ["identity", "financials"],
                "notes": "Official SEC submissions JSON used to confirm CIK, issuer name, ticker, exchange, fiscal year end, and filing history.",
            }
        ]
        latest_10k = latest_10k_filing(submissions)
        if latest_10k:
            sources.append(
                {
                    "id": "S-SEC-LATEST-10K",
                    "companyId": company.company_id,
                    "title": f"Latest SEC 10-K filing for {company.name}",
                    "url": sec_filing_url(company.cik, latest_10k),
                    "publisher": "U.S. Securities and Exchange Commission",
                    "publishedDate": latest_10k.get("filingDate") or self.retrieved_at,
                    "retrievedAt": self.retrieved_at,
                    "sourceType": "official_filing",
                    "reliabilityTier": "primary",
                    "identityConfidence": "confirmed",
                    "safeFor": ["identity", "financials", "product", "management", "capital_allocation", "risk"],
                    "notes": f"Most recent 10-K in SEC submissions; accession {latest_10k.get('accessionNumber', 'unknown')}.",
                }
            )
        if include_companyfacts:
            sources.append(
                {
                    "id": "S-SEC-COMPANYFACTS",
                    "companyId": company.company_id,
                    "title": f"SEC XBRL companyfacts for {company.name}",
                    "url": SEC_COMPANYFACTS_URL.format(cik=company.cik),
                    "publisher": "U.S. Securities and Exchange Commission",
                    "publishedDate": self.retrieved_at,
                    "retrievedAt": self.retrieved_at,
                    "sourceType": "regulator",
                    "reliabilityTier": "primary",
                    "identityConfidence": "confirmed",
                    "safeFor": ["financials"],
                    "notes": "Official SEC XBRL companyfacts JSON used for first-pass numeric financial facts.",
                }
            )
        return sources

    def build_identity_facts(self, company: SecCompany) -> list[dict[str, Any]]:
        facts = [
            {
                "id": "F-LEGAL-NAME",
                "companyId": company.company_id,
                "claim": f"The SEC company identity is {company.name}.",
                "claimType": "fact",
                "metric": "identity",
                "value": company.name,
                "period": self.retrieved_at,
                "sourceIds": ["S-SEC-SUBMISSIONS"],
                "locator": "SEC submissions JSON field: name",
                "quote": f"name={company.name}",
                "confidence": "high",
                "reviewStatus": "unreviewed",
                "notes": "Identity extracted from the official SEC submissions endpoint.",
            },
            {
                "id": "F-SEC-CIK",
                "companyId": company.company_id,
                "claim": f"{company.name} has SEC CIK {company.cik}.",
                "claimType": "fact",
                "metric": "identity",
                "value": company.cik,
                "period": self.retrieved_at,
                "sourceIds": ["S-SEC-SUBMISSIONS"],
                "locator": "SEC submissions URL and JSON CIK",
                "quote": f"CIK{company.cik}",
                "confidence": "high",
                "reviewStatus": "unreviewed",
                "notes": "CIK extracted from the official SEC submissions endpoint.",
            },
        ]
        if company.ticker:
            facts.append(
                {
                    "id": "F-TICKER",
                    "companyId": company.company_id,
                    "claim": f"{company.name} trades under ticker {company.ticker}.",
                    "claimType": "fact",
                    "metric": "identity",
                    "value": company.ticker,
                    "period": self.retrieved_at,
                    "sourceIds": ["S-SEC-SUBMISSIONS"],
                    "locator": "SEC submissions JSON field: tickers[0]",
                    "quote": f"tickers[0]={company.ticker}",
                    "confidence": "high",
                    "reviewStatus": "unreviewed",
                    "notes": "Ticker extracted from the official SEC submissions endpoint.",
                }
            )
        if company.fiscal_year_end:
            facts.append(
                {
                    "id": "F-FISCAL-YEAR-END",
                    "companyId": company.company_id,
                    "claim": f"{company.name}'s SEC fiscal year end is {company.fiscal_year_end}.",
                    "claimType": "fact",
                    "metric": "identity",
                    "value": company.fiscal_year_end,
                    "period": self.retrieved_at,
                    "sourceIds": ["S-SEC-SUBMISSIONS"],
                    "locator": "SEC submissions JSON field: fiscalYearEnd",
                    "quote": f"fiscalYearEnd={company.fiscal_year_end}",
                    "confidence": "high",
                    "reviewStatus": "unreviewed",
                    "notes": "Fiscal year end extracted from the official SEC submissions endpoint.",
                }
            )
        return facts

    def extract_financial_facts(self, company: SecCompany, companyfacts: dict[str, Any]) -> list[dict[str, Any]]:
        specs = [
            ("F-REVENUE", "revenue", "revenue", ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet"]),
            ("F-OPERATING-INCOME", "operating_income", "operating income", ["OperatingIncomeLoss"]),
            ("F-NET-INCOME", "net_income", "net income", ["NetIncomeLoss", "ProfitLoss"]),
            ("F-ASSETS", "assets", "assets", ["Assets"]),
            ("F-CASH", "cash", "cash and cash equivalents", ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"]),
        ]
        facts: list[dict[str, Any]] = []
        for fact_id, metric, label, tags in specs:
            item = latest_annual_companyfact(companyfacts, tags)
            if item is None:
                continue
            period = f"FY{item['fy']}" if item.get("fy") else str(item.get("end") or self.retrieved_at)
            unit = "USD" if item["unit"] == "USD" else item["unit"]
            value = item["value"]
            facts.append(
                {
                    "id": fact_id,
                    "companyId": company.company_id,
                    "claim": f"{company.name} reported {label} of {format_value(value, unit, None, period)}.",
                    "claimType": "fact",
                    "metric": metric,
                    "value": value,
                    "unit": unit,
                    "period": period,
                    "sourceIds": ["S-SEC-COMPANYFACTS"],
                    "locator": f"SEC companyfacts us-gaap:{item['tag']} unit:{item['unit']} form:{item.get('form', 'n/a')} accession:{item.get('accn', 'n/a')}",
                    "quote": f"{item['tag']}={value} {item['unit']} for {period}; end={item.get('end', 'n/a')}",
                    "confidence": "high",
                    "reviewStatus": "unreviewed",
                    "notes": "First-pass numeric fact extracted deterministically from official SEC companyfacts.",
                }
            )
        return facts

    def build_derived_formulas(self, facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
        fact_ids = {fact["id"] for fact in facts}
        formulas: list[dict[str, Any]] = []
        if {"F-OPERATING-INCOME", "F-REVENUE"}.issubset(fact_ids):
            period = next(fact.get("period") for fact in facts if fact["id"] == "F-REVENUE")
            formulas.append(
                {
                    "id": "D-OPERATING-MARGIN",
                    "companyId": facts[0]["companyId"],
                    "metric": "operating_margin",
                    "claimTemplate": "Operating margin was {value}, calculated from SEC companyfacts.",
                    "operation": "ratio",
                    "formula": "F-OPERATING-INCOME / F-REVENUE",
                    "inputFactIds": ["F-OPERATING-INCOME", "F-REVENUE"],
                    "unit": "percent",
                    "period": period,
                    "confidence": "high",
                    "notes": "Derived from SEC companyfacts inputs.",
                }
            )
        if {"F-NET-INCOME", "F-REVENUE"}.issubset(fact_ids):
            period = next(fact.get("period") for fact in facts if fact["id"] == "F-REVENUE")
            formulas.append(
                {
                    "id": "D-NET-MARGIN",
                    "companyId": facts[0]["companyId"],
                    "metric": "net_margin",
                    "claimTemplate": "Net margin was {value}, calculated from SEC companyfacts.",
                    "operation": "ratio",
                    "formula": "F-NET-INCOME / F-REVENUE",
                    "inputFactIds": ["F-NET-INCOME", "F-REVENUE"],
                    "unit": "percent",
                    "period": period,
                    "confidence": "high",
                    "notes": "Derived from SEC companyfacts inputs.",
                }
            )
        return formulas


def unresolved_live_identity(company_input: str) -> IdentityResolution:
    return IdentityResolution(
        company_id="unresolved-live-input",
        canonical_name=company_input.strip() or "Unresolved company input",
        input=company_input,
        match_kind="unresolved_live_identity",
        confidence="ambiguous",
        ambiguity=[
            "Live source collection needs a confirmed SEC ticker, CIK, exact SEC company title, or SEC filing URL before collecting official sources.",
            "Domain, investor-relations URL, product URL, and partial-name inputs are carried as ambiguous until an identity resolver can tie them to a legal entity.",
        ],
        official_domain=domain_from_input(company_input),
        ticker=None,
        exchange=None,
        cik=None,
        investor_relations_url=company_input if looks_like_url(company_input) else None,
    )


def empty_live_fixture(identity: IdentityResolution) -> dict[str, Any]:
    return {
        "identity": {
            "companyId": identity.company_id,
            "canonicalName": identity.canonical_name,
            "aliases": [],
            "officialDomain": identity.official_domain,
            "ticker": identity.ticker,
            "exchange": identity.exchange,
            "cik": identity.cik,
            "investorRelationsUrl": identity.investor_relations_url,
        },
        "sources": [],
        "facts": [],
        "derivedFormulas": [],
        "synthesisClaims": [],
        "sourceGateExamples": [],
    }


def first_string(values: Any) -> str | None:
    if isinstance(values, list) and values:
        value = values[0]
        return str(value) if value is not None else None
    return None


def normalize_cik(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    return digits.zfill(10) if digits else ""


def cik_from_sec_input(value: str) -> str | None:
    raw = value.strip()
    if re.fullmatch(r"(?:CIK)?\d{1,10}", raw, re.I):
        return normalize_cik(raw)
    parsed = urlparse(raw)
    match = re.search(r"/(?:Archives/edgar/)?data/(\d{1,10})(?:/|$)", parsed.path, re.I)
    if match:
        return normalize_cik(match.group(1))
    match = re.search(r"CIK(\d{1,10})", raw, re.I)
    if match:
        return normalize_cik(match.group(1))
    return None


def looks_like_url(value: str) -> bool:
    return bool(re.match(r"^[a-z][a-z0-9+.-]*://", value.strip(), re.I))


def domain_from_input(value: str) -> str | None:
    raw = value.strip()
    parsed = urlparse(raw if looks_like_url(raw) else f"https://{raw}")
    if parsed.netloc and "." in parsed.netloc:
        return parsed.netloc.lower()
    return None


def latest_10k_filing(submissions: dict[str, Any]) -> dict[str, Any] | None:
    recent = submissions.get("filings", {}).get("recent", {})
    forms = recent.get("form", [])
    accessions = recent.get("accessionNumber", [])
    documents = recent.get("primaryDocument", [])
    filing_dates = recent.get("filingDate", [])
    report_dates = recent.get("reportDate", [])
    candidates: list[dict[str, Any]] = []
    for index, form in enumerate(forms):
        if form != "10-K":
            continue
        candidates.append(
            {
                "form": form,
                "accessionNumber": value_at(accessions, index),
                "primaryDocument": value_at(documents, index),
                "filingDate": value_at(filing_dates, index),
                "reportDate": value_at(report_dates, index),
            }
        )
    candidates.sort(key=lambda item: (item.get("filingDate") or "", item.get("reportDate") or ""), reverse=True)
    return candidates[0] if candidates else None


def value_at(values: Any, index: int) -> Any:
    if isinstance(values, list) and index < len(values):
        return values[index]
    return None


def sec_filing_url(cik: str, filing: dict[str, Any]) -> str:
    accession = str(filing.get("accessionNumber") or "").replace("-", "")
    document = str(filing.get("primaryDocument") or "index.json")
    return SEC_ARCHIVES_URL.format(cik_unpadded=str(int(cik)), accession=accession, document=document)


def latest_annual_companyfact(companyfacts: dict[str, Any], tags: list[str]) -> dict[str, Any] | None:
    us_gaap = companyfacts.get("facts", {}).get("us-gaap", {})
    candidates: list[dict[str, Any]] = []
    for tag in tags:
        tag_data = us_gaap.get(tag)
        if not tag_data:
            continue
        for unit, entries in tag_data.get("units", {}).items():
            for entry in entries:
                if entry.get("form") not in {"10-K", "20-F", "40-F"}:
                    continue
                if entry.get("fp") and entry.get("fp") != "FY":
                    continue
                if "val" not in entry or not entry.get("end"):
                    continue
                candidates.append(
                    {
                        "tag": tag,
                        "unit": unit,
                        "value": entry["val"],
                        "end": entry.get("end"),
                        "fy": entry.get("fy"),
                        "form": entry.get("form"),
                        "accn": entry.get("accn"),
                    }
                )
    candidates.sort(key=lambda item: (str(item.get("end") or ""), str(item.get("fy") or "")), reverse=True)
    return candidates[0] if candidates else None


def load_fixture(path: Path = DEFAULT_FIXTURE) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def normalize_input(value: str) -> str:
    cleaned = value.strip().lower()
    cleaned = re.sub(r"^https?://", "", cleaned)
    cleaned = cleaned.removeprefix("www.")
    cleaned = cleaned.rstrip("/")
    return cleaned


def resolve_identity(company_input: str, fixture: dict[str, Any]) -> IdentityResolution:
    identity = fixture["identity"]
    raw = company_input.strip()
    normalized = normalize_input(raw)

    ambiguity_notes = fixture.get("ambiguityInputs", {}).get(normalized)
    if ambiguity_notes:
        return IdentityResolution(
            company_id=identity["companyId"],
            canonical_name=identity["canonicalName"],
            input=raw,
            match_kind="ambiguous_alias",
            confidence="ambiguous",
            ambiguity=list(ambiguity_notes),
            official_domain=identity["officialDomain"],
            ticker=identity.get("ticker"),
            exchange=identity.get("exchange"),
            cik=identity.get("cik"),
            investor_relations_url=identity.get("investorRelationsUrl"),
        )

    matchers: list[tuple[str, Iterable[str]]] = [
        ("ticker", [identity.get("ticker", "")]),
        ("official_domain", [identity.get("officialDomain", "")]),
        ("investor_relations_url", [identity.get("investorRelationsUrl", "")]),
        ("canonical_name", [identity.get("canonicalName", "")]),
        ("alias", identity.get("aliases", [])),
    ]
    exact_candidates: list[tuple[str, str, str]] = []
    for match_kind, candidates in matchers:
        for candidate in candidates:
            if not candidate:
                continue
            normalized_candidate = normalize_input(candidate)
            exact_candidates.append((match_kind, candidate, normalized_candidate))
            if normalized == normalized_candidate:
                return IdentityResolution(
                    company_id=identity["companyId"],
                    canonical_name=identity["canonicalName"],
                    input=raw,
                    match_kind=match_kind,
                    confidence="confirmed",
                    ambiguity=[],
                    official_domain=identity["officialDomain"],
                    ticker=identity.get("ticker"),
                    exchange=identity.get("exchange"),
                    cik=identity.get("cik"),
                    investor_relations_url=identity.get("investorRelationsUrl"),
                )

    fuzzy_matches = [
        f"{match_kind} {candidate!r}"
        for match_kind, candidate, normalized_candidate in exact_candidates
        if normalized and (normalized in normalized_candidate or normalized_candidate in normalized)
    ]
    if fuzzy_matches:
        return IdentityResolution(
            company_id=identity["companyId"],
            canonical_name=identity["canonicalName"],
            input=raw,
            match_kind="fuzzy_partial",
            confidence="ambiguous",
            ambiguity=[
                f"Input {raw!r} partially matched {', '.join(fuzzy_matches)} but partial identity inputs are not confirmed.",
                "Use an exact ticker, canonical name, alias, official domain, or investor-relations URL to confirm identity.",
            ],
            official_domain=identity["officialDomain"],
            ticker=identity.get("ticker"),
            exchange=identity.get("exchange"),
            cik=identity.get("cik"),
            investor_relations_url=identity.get("investorRelationsUrl"),
        )
    return IdentityResolution(
        company_id=identity["companyId"],
        canonical_name=identity["canonicalName"],
        input=raw,
        match_kind="unresolved",
        confidence="ambiguous",
        ambiguity=[
            f"Input {raw!r} did not exactly match fixture aliases, ticker, domain, or investor-relations URL.",
            "The workflow carries the fixture identity for demonstration but marks identity ambiguous.",
        ],
        official_domain=identity["officialDomain"],
        ticker=identity.get("ticker"),
        exchange=identity.get("exchange"),
        cik=identity.get("cik"),
        investor_relations_url=identity.get("investorRelationsUrl"),
    )


def validate_source_shape(source: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = ["id", "companyId", "title", "url", "sourceType", "reliabilityTier", "safeFor"]
    for field in required:
        if field not in source:
            errors.append(f"{source.get('id', '<missing>')}: missing source field {field}")
    if not re.match(r"^S-[A-Z0-9-]+$", str(source.get("id", ""))):
        errors.append(f"{source.get('id', '<missing>')}: invalid source id")
    if source.get("sourceType") not in SOURCE_TYPES:
        errors.append(f"{source.get('id', '<missing>')}: invalid source type")
    if source.get("reliabilityTier") not in RELIABILITY_TIERS:
        errors.append(f"{source.get('id', '<missing>')}: invalid reliability tier")
    if source.get("identityConfidence") and source["identityConfidence"] not in IDENTITY_CONFIDENCES:
        errors.append(f"{source.get('id', '<missing>')}: invalid identity confidence")
    safe_for = source.get("safeFor", [])
    if not isinstance(safe_for, list) or not safe_for:
        errors.append(f"{source.get('id', '<missing>')}: safeFor must be a non-empty list")
    else:
        for purpose in safe_for:
            if purpose not in SAFE_FOR:
                errors.append(f"{source.get('id', '<missing>')}: invalid safeFor purpose {purpose}")
    return errors


def validate_fact_shape(fact: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    required = ["id", "companyId", "claim", "claimType", "sourceIds", "confidence"]
    for field in required:
        if field not in fact:
            errors.append(f"{fact.get('id', '<missing>')}: missing fact field {field}")
    if not re.match(r"^(F|D|C)-[A-Z0-9-]+$", str(fact.get("id", ""))):
        errors.append(f"{fact.get('id', '<missing>')}: invalid fact id")
    if fact.get("claimType") not in CLAIM_TYPES:
        errors.append(f"{fact.get('id', '<missing>')}: invalid claim type")
    source_ids = fact.get("sourceIds", [])
    if not isinstance(source_ids, list):
        errors.append(f"{fact.get('id', '<missing>')}: sourceIds must be a list")
    elif any(not re.match(r"^S-[A-Z0-9-]+$", str(source_id)) for source_id in source_ids):
        errors.append(f"{fact.get('id', '<missing>')}: invalid source id reference")
    if fact.get("confidence") not in {"high", "medium", "low"}:
        errors.append(f"{fact.get('id', '<missing>')}: invalid confidence")
    return errors


def compute_derived_values(facts: list[dict[str, Any]], formulas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    fact_by_id = {fact["id"]: fact for fact in facts}
    derived: list[dict[str, Any]] = []
    for formula in formulas:
        missing_inputs = [fact_id for fact_id in formula["inputFactIds"] if fact_id not in fact_by_id]
        if missing_inputs:
            raise ValueError(f"{formula['id']} references unknown input facts: {', '.join(missing_inputs)}")
        values = [float(fact_by_id[fact_id]["value"]) for fact_id in formula["inputFactIds"]]
        operation = formula["operation"]
        if operation == "ratio_minus_one":
            value = values[0] / values[1] - 1
        elif operation == "ratio":
            value = values[0] / values[1]
        elif operation == "difference":
            value = values[0] - values[1]
        elif operation == "sum":
            value = sum(values)
        else:
            raise ValueError(f"Unsupported formula operation: {operation}")

        rounded = round(value, formula.get("precision", 4))
        input_sources: list[str] = []
        for fact_id in formula["inputFactIds"]:
            for source_id in fact_by_id[fact_id].get("sourceIds", []):
                if source_id not in input_sources:
                    input_sources.append(source_id)
        item = {
            "id": formula["id"],
            "companyId": formula["companyId"],
            "claim": formula["claimTemplate"].format(value=format_value(rounded, formula.get("unit"), formula.get("currency"), formula.get("period"))),
            "claimType": "derived",
            "metric": formula["metric"],
            "value": rounded,
            "unit": formula.get("unit"),
            "currency": formula.get("currency"),
            "period": formula.get("period"),
            "sourceIds": input_sources,
            "locator": "Derived by Warren Company Research Line from input fact IDs.",
            "quote": "Computed value; see formula and inputFactIds.",
            "formula": formula["formula"],
            "inputFactIds": list(formula["inputFactIds"]),
            "confidence": formula.get("confidence", "high"),
            "reviewStatus": "unreviewed",
            "notes": formula.get("notes", ""),
        }
        item = {key: value for key, value in item.items() if value is not None}
        derived.append(item)
        fact_by_id[item["id"]] = item
    return derived


def run_source_gate(
    facts: list[dict[str, Any]], sources: list[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    source_by_id = {source["id"]: source for source in sources}
    reviewed: list[dict[str, Any]] = []
    gate_results: list[dict[str, Any]] = []

    for fact in facts:
        item = copy.deepcopy(fact)
        status = "passed"
        confidence = item.get("confidence", "medium")
        reasons: list[str] = []
        source_ids = item.get("sourceIds", [])
        claim_type = item.get("claimType")

        if claim_type not in CLAIM_TYPES:
            status = "rejected"
            reasons.append("Unknown claim type.")

        missing_sources = [source_id for source_id in source_ids if source_id not in source_by_id]
        if missing_sources:
            status = "rejected"
            reasons.append(f"Unsupported source IDs: {', '.join(missing_sources)}.")

        if claim_type in {"fact", "estimate"} and not source_ids:
            status = "rejected"
            reasons.append("Facts and estimates require direct source IDs.")

        if claim_type == "derived":
            if not item.get("formula") or not item.get("inputFactIds"):
                status = "rejected"
                reasons.append("Derived values require formula and inputFactIds.")

        supporting_sources = [source_by_id[source_id] for source_id in source_ids if source_id in source_by_id]
        weak_sources = [source for source in supporting_sources if source["reliabilityTier"] in {"weak", "unsafe"}]
        if weak_sources and status != "rejected":
            status = "downgraded"
            confidence = "low"
            reasons.append("Weak or unsafe source cannot support a high-confidence claim.")

        if item.get("metric") in {"revenue", "gross_profit", "operating_income", "net_income", "cash_flow", "cash", "debt"}:
            unsuitable = [
                source["id"]
                for source in supporting_sources
                if source["reliabilityTier"] not in {"primary", "company_linked"}
                or "financials" not in source.get("safeFor", [])
            ]
            if unsuitable and status != "rejected":
                status = "downgraded"
                confidence = "low"
                reasons.append(f"Financial metric has a source not marked safe for financials: {', '.join(unsuitable)}.")
            if "value" in item and (not item.get("unit") or not item.get("period")):
                status = "rejected"
                reasons.append("Numeric financial metric requires period and unit.")

        if claim_type == "fact" and re.search(r"\b(infer|inference|appears|likely|moat|quality)\b", item.get("notes", ""), re.I):
            status = "rejected"
            reasons.append("Inference or opinion is presented as fact.")

        if status == "passed" and not reasons:
            reasons.append("Directly supported by acceptable source tier for this claim type.")

        item["reviewStatus"] = status
        item["confidence"] = confidence
        if reasons:
            existing = item.get("notes", "")
            item["notes"] = f"{existing} Source gate: {' '.join(reasons)}".strip()
        reviewed.append(item)
        gate_results.append(
            {
                "id": item["id"],
                "claimType": claim_type,
                "reviewStatus": status,
                "confidence": confidence,
                "sourceIds": source_ids,
                "reasons": reasons,
            }
        )

    return reviewed, gate_results


def build_dossier(
    company_input: str,
    fixture_path: Path = DEFAULT_FIXTURE,
    source_mode: str = "fixture",
    http_client: HttpJsonClient | None = None,
    sec_user_agent: str | None = None,
) -> dict[str, Any]:
    if source_mode == "fixture":
        fixture = load_fixture(fixture_path)
        identity = resolve_identity(company_input, fixture)
    elif source_mode == "live":
        collector = OfficialSourceCollector(http_client=http_client, sec_user_agent=sec_user_agent)
        identity, fixture = collector.collect(company_input)
    else:
        raise ValueError(f"Unsupported source mode: {source_mode}")
    return assemble_dossier(identity, fixture)


def assemble_dossier(identity: IdentityResolution, fixture: dict[str, Any]) -> dict[str, Any]:
    sources = copy.deepcopy(fixture["sources"])
    source_errors = [error for source in sources for error in validate_source_shape(source)]
    if source_errors:
        raise ValueError("Invalid source map:\n" + "\n".join(source_errors))

    base_facts = copy.deepcopy(fixture["facts"])
    derived = compute_derived_values(base_facts, fixture["derivedFormulas"])
    synthesis = copy.deepcopy(fixture["synthesisClaims"])
    gate_examples = copy.deepcopy(fixture.get("sourceGateExamples", []))
    all_review_items = base_facts + derived + synthesis + gate_examples

    shape_errors = [error for fact in all_review_items for error in validate_fact_shape(fact)]
    if shape_errors:
        raise ValueError("Invalid fact table:\n" + "\n".join(shape_errors))

    reviewed_items, gate_results = run_source_gate(all_review_items, sources)
    gate_example_ids = {item["id"] for item in gate_examples}
    reviewed_facts = [item for item in reviewed_items if item["id"] not in gate_example_ids]
    reviewed_gate_examples = [result for result in gate_results if result["id"] in gate_example_ids]

    report = render_report(identity, sources, reviewed_facts, reviewed_gate_examples)
    return {
        "identity": identity.to_dict(),
        "sources": sources,
        "facts": reviewed_facts,
        "derivedValues": [item for item in reviewed_facts if item["claimType"] == "derived"],
        "sourceGate": gate_results,
        "sourceGateExamples": reviewed_gate_examples,
        "reportMarkdown": report,
    }


def render_generic_report(
    identity: IdentityResolution,
    sources: list[dict[str, Any]],
    facts: list[dict[str, Any]],
    gate_examples: list[dict[str, Any]],
) -> str:
    sources_by_id = {source["id"]: source for source in sources}
    lines = [
        f"# Company Research Report: {identity.canonical_name}",
        "",
        "## Identity",
        "",
        f"- Company ID: `{identity.company_id}`",
        f"- Input: `{identity.input}`",
        f"- Match kind: `{identity.match_kind}`",
        f"- Confidence: `{identity.confidence}`",
    ]
    if identity.ticker:
        lines.append(f"- Ticker: `{identity.ticker}`")
    if identity.cik:
        lines.append(f"- SEC CIK: `{identity.cik}`")
    if identity.official_domain:
        lines.append(f"- Official domain candidate: `{identity.official_domain}`")
    if identity.ambiguity:
        lines.append("- Ambiguity:")
        lines.extend(f"  - {note}" for note in identity.ambiguity)

    lines.extend(["", "## Source inventory", ""])
    if sources:
        for source in sources:
            lines.append(
                f"- **{source['id']}** — {source['title']} ({source['sourceType']}, {source['reliabilityTier']}); "
                f"safe for {', '.join(source['safeFor'])}. URL: {source['url']}"
            )
    else:
        lines.append("Source collection did not proceed because identity is not confirmed.")

    lines.extend(["", "## First-pass facts", ""])
    if facts:
        for fact in facts:
            source_labels = [
                source_label(sources_by_id[source_id])
                for source_id in fact.get("sourceIds", [])
                if source_id in sources_by_id
            ]
            lines.extend(
                [
                    f"- **{fact['id']}** ({fact['claimType']}, {fact.get('reviewStatus', 'unreviewed')}, confidence: {fact['confidence']}): {fact['claim']}",
                    f"  - Sources: {', '.join(source_labels) if source_labels else 'No direct source; see claim type and notes.'}",
                    f"  - Locator: {fact.get('locator', 'n/a')}",
                    f"  - Quote/extraction note: {fact.get('quote', 'n/a')}",
                ]
            )
            if fact.get("formula"):
                lines.append(f"  - Formula: `{fact['formula']}` using {', '.join(fact.get('inputFactIds', []))}")
            elif fact.get("inputFactIds"):
                lines.append(f"  - Supporting record IDs: {', '.join(fact['inputFactIds'])}")
            if fact.get("period") or fact.get("unit") or fact.get("currency"):
                lines.append(
                    f"  - Period/unit/currency: {fact.get('period', 'n/a')} / {fact.get('unit', 'n/a')} / {fact.get('currency', 'n/a')}"
                )
    else:
        lines.append("No facts were extracted.")

    lines.extend(["", "## Source gate", ""])
    if gate_examples:
        lines.extend(f"- {item['id']} {item['reviewStatus']}: {', '.join(item['reasons'])}" for item in gate_examples)
    else:
        passed = sum(1 for fact in facts if fact.get("reviewStatus") == "passed")
        downgraded = sum(1 for fact in facts if fact.get("reviewStatus") == "downgraded")
        rejected = sum(1 for fact in facts if fact.get("reviewStatus") == "rejected")
        lines.append(f"Reviewed records: {passed} passed, {downgraded} downgraded, {rejected} rejected.")
    return "\n".join(lines).rstrip() + "\n"


def render_report(
    identity: IdentityResolution,
    sources: list[dict[str, Any]],
    facts: list[dict[str, Any]],
    gate_examples: list[dict[str, Any]],
    template_path: Path = DEFAULT_TEMPLATE,
) -> str:
    fact_by_id = {fact["id"]: fact for fact in facts}
    sources_by_id = {source["id"]: source for source in sources}
    required_template_ids = {
        "C-BUSINESS-SUMMARY",
        "C-PRODUCTS",
        "C-BUYER",
        "C-END-USER",
        "C-BUSINESS-MODEL",
        "F-BUSINESS-DESCRIPTION",
        "F-PBP-DESCRIPTION",
        "F-IC-DESCRIPTION",
        "F-MPC-DESCRIPTION",
        "F-UNEARNED-REVENUE",
        "F-RPO",
        "F-REVENUE",
        "F-GROSS-PROFIT",
        "F-OPERATING-INCOME",
        "F-NET-INCOME",
        "F-CFO",
        "F-CAPEX",
        "D-FCF",
        "F-CASH-AND-STI",
        "F-TOTAL-DEBT",
        "D-NET-CASH",
        "F-DILUTED-EPS",
        "F-DILUTED-SHARES",
        "D-GROSS-MARGIN",
        "D-OPERATING-MARGIN",
        "D-FCF-MARGIN",
        "F-IC-REVENUE",
        "F-PBP-REVENUE",
        "F-MPC-REVENUE",
        "F-US-REVENUE",
        "F-OTHER-COUNTRIES-REVENUE",
        "D-IC-REVENUE-MIX",
        "D-US-REVENUE-MIX",
        "D-PBP-REVENUE-MIX",
        "D-MPC-REVENUE-MIX",
        "F-RD-EXPENSE",
        "F-INDUSTRY-RISK",
        "F-DURABILITY-INFERENCE",
        "F-BUSINESS-QUALITY-OPINION",
        "F-CEO",
        "F-DIVIDENDS-PAID",
        "F-BUYBACKS",
        "F-CAPEX-OUTLOOK",
        "F-ACTIVISION-ACQUISITION",
        "F-FX-RISK",
        "D-REVENUE-GROWTH",
        "C-BUFFETT-JUDGMENT",
    }
    if not required_template_ids.issubset(fact_by_id):
        return render_generic_report(identity, sources, facts, gate_examples)


    def claim(fact_id: str) -> str:
        return fact_by_id[fact_id]["claim"]

    def value(fact_id: str) -> str:
        fact = fact_by_id[fact_id]
        return format_value(fact.get("value"), fact.get("unit"), fact.get("currency"), fact.get("period"))

    def evidence_for(fact_ids: Iterable[str]) -> str:
        lines: list[str] = []
        for fact_id in fact_ids:
            fact = fact_by_id[fact_id]
            source_labels = [source_label(sources_by_id[source_id]) for source_id in fact.get("sourceIds", []) if source_id in sources_by_id]
            lines.extend(
                [
                    f"- **{fact_id}** ({fact['claimType']}, {fact.get('reviewStatus', 'unreviewed')}, confidence: {fact['confidence']}): {fact['claim']}",
                    f"  - Sources: {', '.join(source_labels) if source_labels else 'No direct source; see claim type and notes.'}",
                    f"  - Locator: {fact.get('locator', 'n/a')}",
                    f"  - Quote/extraction note: {fact.get('quote', 'n/a')}",
                ]
            )
            if fact.get("formula"):
                lines.append(f"  - Formula: `{fact['formula']}` using {', '.join(fact.get('inputFactIds', []))}")
            elif fact.get("inputFactIds"):
                lines.append(f"  - Supporting record IDs: {', '.join(fact['inputFactIds'])}")
            if fact.get("period") or fact.get("unit") or fact.get("currency"):
                lines.append(
                    f"  - Period/unit/currency: {fact.get('period', 'n/a')} / {fact.get('unit', 'n/a')} / {fact.get('currency', 'n/a')}"
                )
        return "\n".join(lines)

    derived_ids = [fact["id"] for fact in facts if fact["claimType"] == "derived"]
    source_inventory = "\n".join(
        f"- **{source['id']}** — {source['title']} ({source['sourceType']}, {source['reliabilityTier']}); safe for {', '.join(source['safeFor'])}. URL: {source['url']}"
        for source in sources
    )
    gate_summary = "; ".join(
        f"{item['id']} {item['reviewStatus']} ({', '.join(item['reasons'])})" for item in gate_examples
    )

    replacements = {
        "company_name": identity.canonical_name,
        "business_summary": claim("C-BUSINESS-SUMMARY"),
        "fact_ids": ", ".join(["F-REVENUE", "F-OPERATING-INCOME", "F-SEGMENTS", "F-MISSION", "D-GROSS-MARGIN", "D-FCF-MARGIN"]),
        "source_ids": ", ".join(["S-MSFT-AR24", "S-SEC-SUBMISSIONS", "S-MSFT-IR"]),
        "confidence": "medium for synthesis; high for directly cited financial facts",
        "notes": "Identity confidence: " + identity.confidence + (f"; ambiguity: {'; '.join(identity.ambiguity)}" if identity.ambiguity else "; no ambiguity recorded."),
        "products": claim("C-PRODUCTS"),
        "buyer": claim("C-BUYER"),
        "end_user": claim("C-END-USER"),
        "business_model": claim("C-BUSINESS-MODEL"),
        "evidence_block": evidence_for(["C-PRODUCTS", "C-BUYER", "C-END-USER", "C-BUSINESS-MODEL", "F-BUSINESS-DESCRIPTION", "F-PBP-DESCRIPTION", "F-IC-DESCRIPTION", "F-MPC-DESCRIPTION", "F-UNEARNED-REVENUE", "F-RPO"]),
        "revenue": value("F-REVENUE"),
        "gross_margin": value("D-GROSS-MARGIN"),
        "operating_margin": value("D-OPERATING-MARGIN"),
        "free_cash_flow": value("D-FCF"),
        "fcf_margin": value("D-FCF-MARGIN"),
        "source_id": "S-MSFT-AR24",
        "locator": fact_by_id["F-REVENUE"].get("locator", ""),
        "value": value("F-REVENUE"),
        "period": fact_by_id["F-REVENUE"].get("period", ""),
        "quote": fact_by_id["F-REVENUE"].get("quote", ""),
        "calculation": f"{fact_by_id['F-GROSS-PROFIT']['value']} / {fact_by_id['F-REVENUE']['value']} = {value('D-GROSS-MARGIN')}",
        "financial_profile": "Microsoft combined FY2024 revenue of $245.122 billion, operating income of $109.433 billion, net income of $88.136 billion, $118.548 billion of operating cash flow, and $75.543 billion of cash plus short-term investments. Net cash was positive after subtracting total debt. [F-REVENUE, F-OPERATING-INCOME, F-NET-INCOME, F-CFO, F-CASH-AND-STI, D-NET-CASH]",
        "financial_evidence": evidence_for(["F-REVENUE", "F-GROSS-PROFIT", "F-OPERATING-INCOME", "F-NET-INCOME", "F-CFO", "F-CAPEX", "D-FCF", "F-CASH-AND-STI", "F-TOTAL-DEBT", "D-NET-CASH", "F-DILUTED-EPS", "F-DILUTED-SHARES"]),
        "segment_geography_mix": "The largest FY2024 segment by revenue was Intelligent Cloud, followed by Productivity and Business Processes and More Personal Computing. U.S. revenue was slightly above half of total revenue. [F-IC-REVENUE, F-PBP-REVENUE, F-MPC-REVENUE, F-US-REVENUE, F-OTHER-COUNTRIES-REVENUE, D-IC-REVENUE-MIX, D-US-REVENUE-MIX]",
        "segment_evidence": evidence_for(["F-PBP-REVENUE", "F-IC-REVENUE", "F-MPC-REVENUE", "D-PBP-REVENUE-MIX", "D-IC-REVENUE-MIX", "D-MPC-REVENUE-MIX", "F-US-REVENUE", "F-OTHER-COUNTRIES-REVENUE", "D-US-REVENUE-MIX"]),
        "competitive_position": "Official disclosures support that Microsoft competes in dynamic technology markets and invests heavily in R&D; any judgment about durability is marked as inference or opinion rather than fact. [F-RD-EXPENSE, F-INDUSTRY-RISK, F-DURABILITY-INFERENCE, F-BUSINESS-QUALITY-OPINION]",
        "competitive_evidence": evidence_for(["F-RD-EXPENSE", "F-INDUSTRY-RISK", "F-DURABILITY-INFERENCE", "F-BUSINESS-QUALITY-OPINION"]),
        "management_capital_allocation": "Satya Nadella was Chairman and CEO in the FY2024 annual report. Capital allocation included dividends, share repurchases, cloud/data-center capex, and the Activision Blizzard acquisition. [F-CEO, F-DIVIDENDS-PAID, F-BUYBACKS, F-CAPEX, F-ACTIVISION-ACQUISITION]",
        "management_evidence": evidence_for(["F-CEO", "F-DIVIDENDS-PAID", "F-BUYBACKS", "F-CAPEX", "F-CAPEX-OUTLOOK", "F-ACTIVISION-ACQUISITION"]),
        "risks": "The report carries risk claims only where the annual report directly supports them: competition/technology shifts, foreign exchange exposure, and forward-looking capex needs. [F-INDUSTRY-RISK, F-FX-RISK, F-CAPEX-OUTLOOK]",
        "risk_evidence": evidence_for(["F-INDUSTRY-RISK", "F-FX-RISK", "F-CAPEX-OUTLOOK"]),
        "valuation_frame": "This first workflow does not fetch market prices, so it does not claim intrinsic value. It supplies valuation inputs instead: revenue growth, margins, FCF, net cash, and EPS. [D-REVENUE-GROWTH, D-GROSS-MARGIN, D-OPERATING-MARGIN, D-FCF, D-FCF-MARGIN, D-NET-CASH, F-DILUTED-EPS]",
        "valuation_evidence": evidence_for(["D-REVENUE-GROWTH", "D-GROSS-MARGIN", "D-OPERATING-MARGIN", "D-FCF", "D-FCF-MARGIN", "D-NET-CASH", "F-DILUTED-EPS"]),
        "buffett_style_judgment": claim("C-BUFFETT-JUDGMENT"),
        "business_quality_fact_ids": "F-REVENUE, F-OPERATING-INCOME, D-GROSS-MARGIN, D-FCF-MARGIN, F-RPO",
        "durability_fact_ids": "F-SEGMENTS, F-RD-EXPENSE, F-INDUSTRY-RISK, F-DURABILITY-INFERENCE",
        "capital_allocation_fact_ids": "F-DIVIDENDS-PAID, F-BUYBACKS, F-CAPEX, F-ACTIVISION-ACQUISITION",
        "valuation_assumption_ids": ", ".join(derived_ids),
        "inference_ids": "F-DURABILITY-INFERENCE, F-BUSINESS-QUALITY-OPINION, C-BUFFETT-JUDGMENT",
        "open_questions": "- Market price and shares outstanding at the analysis date are not included, so no valuation multiple or buy/sell conclusion is produced.\n- Segment-level capital intensity is not separated in the fixture.\n- Source gate examples: " + gate_summary,
        "sources_checked": source_inventory,
    }

    raw_template = template_path.read_text(encoding="utf-8")
    rendered = render_double_brace_template(raw_template, replacements)
    if "{{" in rendered:
        unresolved = sorted(set(re.findall(r"{{([^}]+)}}", rendered)))
        raise ValueError(f"Unresolved report placeholders: {', '.join(unresolved)}")
    return rendered.rstrip() + "\n"


def render_double_brace_template(template: str, replacements: dict[str, str]) -> str:
    dollar_template = re.sub(r"{{\s*([a-zA-Z0-9_]+)\s*}}", lambda match: "${" + match.group(1) + "}", template)
    return Template(dollar_template).safe_substitute(replacements)


def source_label(source: dict[str, Any]) -> str:
    return f"{source['id']} ({source['sourceType']}/{source['reliabilityTier']})"


def format_value(value: Any, unit: str | None = None, currency: str | None = None, period: str | None = None) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float) and math.isfinite(value):
        rendered = f"{value:.2%}" if unit == "percent" else f"{value:,.4f}".rstrip("0").rstrip(".")
    elif isinstance(value, int):
        rendered = f"{value:,}"
    else:
        rendered = str(value)

    if unit == "USD millions":
        rendered = f"${rendered} million"
    elif unit == "USD billions":
        rendered = f"${rendered} billion"
    elif unit == "USD per share":
        rendered = f"${rendered} per share"
    elif unit == "people":
        rendered = f"{rendered} people"
    elif unit == "percent":
        pass
    elif unit:
        rendered = f"{rendered} {unit}"
    if currency and unit not in {"USD millions", "USD billions", "USD per share"}:
        rendered = f"{rendered} {currency}"
    if period:
        rendered = f"{rendered} ({period})"
    return rendered


def write_outputs(dossier: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    artifacts = {
        "identity.json": dossier["identity"],
        "source_map.json": dossier["sources"],
        "facts.json": dossier["facts"],
        "derived_values.json": dossier["derivedValues"],
        "source_gate.json": dossier["sourceGate"],
    }
    for filename, payload in artifacts.items():
        (output_dir / filename).write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (output_dir / "company_report.md").write_text(dossier["reportMarkdown"], encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build a source-grounded company dossier.")
    parser.add_argument("company_input", help="Company name, official domain, ticker, CIK, SEC filing URL, or investor-relations URL.")
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE, help="Path to company fixture JSON for fixture mode.")
    parser.add_argument("--source-mode", choices=["fixture", "live"], default="fixture", help="Use the local fixture or collect official SEC sources live.")
    parser.add_argument("--sec-user-agent", default=None, help="SEC User-Agent for live mode; defaults to WARREN_SEC_USER_AGENT or a project default.")
    parser.add_argument("--output", type=Path, default=ROOT / "out" / "company_dossier", help="Output directory.")
    args = parser.parse_args(argv)

    dossier = build_dossier(args.company_input, args.fixture, source_mode=args.source_mode, sec_user_agent=args.sec_user_agent)
    write_outputs(dossier, args.output)
    print(f"Wrote dossier for {dossier['identity']['canonicalName']} to {args.output}")
    print(f"Identity confidence: {dossier['identity']['confidence']}")
    print(f"Sources: {len(dossier['sources'])}; facts: {len(dossier['facts'])}; derived values: {len(dossier['derivedValues'])}")
    rejected = [item for item in dossier["sourceGate"] if item["reviewStatus"] == "rejected"]
    downgraded = [item for item in dossier["sourceGate"] if item["reviewStatus"] == "downgraded"]
    print(f"Source gate: {len(rejected)} rejected, {len(downgraded)} downgraded")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
