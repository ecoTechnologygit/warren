"""Executable Warren Company Research Line workflow.

The first implementation is deliberately local and inspectable: it reads a
company fixture, resolves one input against fixture identity hints, applies a
small source-quality gate, computes reproducible derived values, and renders a
Markdown report from ``templates/company-report.md``.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from string import Template
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FIXTURE = ROOT / "tests" / "fixtures" / "microsoft_2024.json"
DEFAULT_TEMPLATE = ROOT / "templates" / "company-report.md"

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
    official_domain: str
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


def build_dossier(company_input: str, fixture_path: Path = DEFAULT_FIXTURE) -> dict[str, Any]:
    fixture = load_fixture(fixture_path)
    identity = resolve_identity(company_input, fixture)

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


def render_report(
    identity: IdentityResolution,
    sources: list[dict[str, Any]],
    facts: list[dict[str, Any]],
    gate_examples: list[dict[str, Any]],
    template_path: Path = DEFAULT_TEMPLATE,
) -> str:
    fact_by_id = {fact["id"]: fact for fact in facts}
    sources_by_id = {source["id"]: source for source in sources}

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
        "valuation_frame": "This first workflow does not fetch market prices, so it does not claim intrinsic value. It supplies valuation inputs instead: revenue growth, margins, FCF, net cash, EPS, R&D intensity, and capital returns. [D-REVENUE-GROWTH, D-GROSS-MARGIN, D-OPERATING-MARGIN, D-FCF, D-FCF-MARGIN, D-NET-CASH, F-DILUTED-EPS]",
        "valuation_evidence": evidence_for(["D-REVENUE-GROWTH", "D-GROSS-MARGIN", "D-OPERATING-MARGIN", "D-FCF", "D-FCF-MARGIN", "D-NET-CASH", "F-DILUTED-EPS", "F-RD-EXPENSE"]),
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
    parser = argparse.ArgumentParser(description="Build a source-grounded company dossier from a local fixture.")
    parser.add_argument("company_input", help="Company name, official domain, ticker, or investor-relations URL.")
    parser.add_argument("--fixture", type=Path, default=DEFAULT_FIXTURE, help="Path to company fixture JSON.")
    parser.add_argument("--output", type=Path, default=ROOT / "out" / "company_dossier", help="Output directory.")
    args = parser.parse_args(argv)

    dossier = build_dossier(args.company_input, args.fixture)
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
