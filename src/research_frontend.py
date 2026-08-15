"""Local dynamic frontend for the Warren Company Research Line."""

from __future__ import annotations

import argparse
import copy
import json
import mimetypes
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import parse_qs, urlparse

from src.company_research_line import (
    DEFAULT_FIXTURE,
    ROOT,
    SEC_SUBMISSIONS_URL,
    HttpJsonClient,
    IdentityResolution,
    OfficialSourceCollector,
    SourceCollectionError,
    assemble_dossier,
    compute_derived_values,
    empty_live_fixture,
    latest_10k_filing,
    load_fixture,
    resolve_identity,
    unresolved_live_identity,
)

FRONTEND_ROOT = ROOT / "frontend"


def stream_dossier_events(
    company_input: str,
    source_mode: str = "fixture",
    fixture_path: Path = DEFAULT_FIXTURE,
    http_client: HttpJsonClient | None = None,
    sec_user_agent: str | None = None,
) -> Iterable[dict[str, Any]]:
    """Yield UI-safe research events in dossier build order."""
    yield stage_event("intake", "Intake", "running", f"Received {company_input!r} in {source_mode} mode.")
    if source_mode == "omp":
        yield from stream_omp_research_events(company_input)
        return
    if source_mode == "fixture":
        identity, fixture = collect_fixture_inputs(company_input, fixture_path)
    elif source_mode == "live":
        identity, fixture = collect_live_inputs(company_input, http_client=http_client, sec_user_agent=sec_user_agent)
    else:
        raise ValueError(f"Unsupported source mode: {source_mode}")
    yield stage_event("intake", "Intake", "done", "Input normalized.")

    yield stage_event("identity", "Identity", "done", f"{identity.confidence} via {identity.match_kind}.")
    yield {"type": "identity", "identity": identity.to_dict()}

    yield stage_event("sources", "Source map", "done", f"{len(fixture['sources'])} sources collected.")
    yield {"type": "sources", "sources": fixture["sources"]}

    provisional_facts = copy.deepcopy(fixture["facts"])
    provisional_derived = compute_derived_values(provisional_facts, fixture["derivedFormulas"])
    yield stage_event(
        "facts",
        "Fact extraction",
        "done",
        f"{len(provisional_facts)} facts and {len(provisional_derived)} derived values prepared.",
    )

    dossier = assemble_dossier(identity, fixture)
    yield {
        "type": "facts",
        "facts": dossier["facts"],
        "derivedValues": dossier["derivedValues"],
    }
    yield stage_event("gate", "Source gate", "done", gate_summary(dossier["sourceGate"]))
    yield {"type": "gate", "sourceGate": dossier["sourceGate"]}
    yield stage_event("report", "Report", "done", "Report rendered.")
    yield {"type": "report", "markdown": dossier["reportMarkdown"]}
    yield {
        "type": "done",
        "summary": {
            "companyName": dossier["identity"]["canonicalName"],
            "identityConfidence": dossier["identity"]["confidence"],
            "sources": len(dossier["sources"]),
            "facts": len(dossier["facts"]),
            "derivedValues": len(dossier["derivedValues"]),
            "gateItems": len(dossier["sourceGate"]),
        },
    }


def stream_omp_research_events(company_input: str) -> Iterable[dict[str, Any]]:
    yield stage_event("identity", "Identity", "active", "Starting OMP agent research session.")
    proc = subprocess.Popen(
        ["omp", "--mode", "rpc"],
        cwd=ROOT,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
        bufsize=1,
    )
    try:
        ready = proc.stdout.readline() if proc.stdout else ""
        if not ready:
            raise SourceCollectionError("OMP RPC did not emit a ready frame.")
        if proc.stdin is None or proc.stdout is None:
            raise SourceCollectionError("OMP RPC pipes were not available.")

        prompt = build_omp_research_prompt(company_input)
        last_text = ""
        last_errors = ["OMP did not return a structured payload."]
        for attempt in range(3):
            if attempt == 0:
                yield stage_event("sources", "Source map", "active", "OMP agents are discovering and verifying sources.")
            else:
                yield stage_event("gate", "Source gate", "active", f"Repairing OMP payload schema, attempt {attempt} of 2.")

            text = yield from run_omp_rpc_prompt(proc, prompt, f"frontend-research-{attempt}")
            last_text = text
            payload = extract_json_payload(text)
            errors = validate_omp_payload(payload)
            if not errors:
                yield stage_event("gate", "Source gate", "done", "OMP payload passed bridge schema checks.")
                yield from stream_omp_payload(payload, fallback_text=text)
                return

            last_errors = errors
            yield {"type": "agent_event", "message": "OMP payload needs repair: " + "; ".join(errors[:4])}
            if attempt < 2:
                prompt = build_omp_repair_prompt(company_input, text, errors)

        yield stage_event("gate", "Source gate", "error", "OMP payload failed schema repair after 2 attempts.")
        yield {
            "type": "error",
            "message": "OMP returned an invalid structured payload after repair attempts: " + "; ".join(last_errors[:6]),
        }
        yield {"type": "report", "markdown": last_text or "OMP agent returned no memo text."}
        yield {
            "type": "done",
            "summary": {
                "companyName": company_input,
                "identityConfidence": "agent_unverified",
                "sources": 0,
                "facts": 0,
                "derivedValues": 0,
                "gateItems": 0,
            },
        }
    finally:
        if proc.poll() is None:
            proc.terminate()


def run_omp_rpc_prompt(proc: subprocess.Popen[str], prompt: str, request_id: str) -> Iterable[dict[str, Any]]:
    accumulated: list[str] = []
    if proc.stdin is None or proc.stdout is None:
        raise SourceCollectionError("OMP RPC pipes were not available.")
    proc.stdin.write(json.dumps({"id": request_id, "type": "prompt", "message": prompt, "streamingBehavior": "followUp"}) + "\n")
    proc.stdin.flush()
    for line in proc.stdout:
        if not line.strip():
            continue
        try:
            frame = json.loads(line)
        except json.JSONDecodeError:
            continue
        event_type = frame.get("type")
        if event_type == "message_update":
            assistant_event = frame.get("assistantMessageEvent", {})
            if assistant_event.get("type") == "text_delta":
                delta = assistant_event.get("delta", "")
                if delta:
                    accumulated.append(delta)
                    print(delta, end="", flush=True)
                    yield {"type": "agent_delta", "delta": delta}
        elif event_type == "tool_execution_start":
            name = frame.get("toolName") or frame.get("name") or "tool"
            yield {"type": "agent_event", "message": f"OMP tool started: {name}"}
        elif event_type == "tool_execution_end":
            name = frame.get("toolName") or frame.get("name") or "tool"
            yield {"type": "agent_event", "message": f"OMP tool finished: {name}"}
        elif event_type == "subagent_lifecycle":
            yield {"type": "agent_event", "message": f"OMP subagent: {frame.get('event', 'updated')}"}
        elif event_type == "response" and frame.get("command") == "prompt" and frame.get("success") is False:
            raise SourceCollectionError(frame.get("error") or "OMP prompt failed.")
        elif event_type == "agent_end":
            break
    return "".join(accumulated).strip()


def build_omp_research_prompt(company_input: str) -> str:
    return f"""
You are connected to the Warren Company Research Line frontend. Research `{company_input}` using OMP agents/tools, not a fixed source list.

Goal: discover as complete an official and high-quality source universe as practical, verify source-company connection, extract first-pass facts, and produce an inline-cited analyst memo.

Required behavior:
- Use OMP web/source tools and task/scout-style agents where useful for broad discovery.
- Prefer official sources first: regulator filings, annual reports, investor relations, earnings releases, official company pages, official docs, official press releases, official repositories, corporate registries.
- Add corroborating third-party sources only when useful for market, competitor, customer, or controversy context.
- Do not use search snippets as final evidence when the source page is available.
- Every source must receive a stable `S-*` ID and URL.
- Every material fact must receive a stable `F-*` or `D-*` ID, sourceIds, locator, quote or extraction note, period/as-of date when applicable, confidence, and claimType.
- Derived values must include formula and inputFactIds.
- Inline memo claims must cite IDs like `[F-REVENUE, S-10K]`, matching deterministic mode.
- If identity is ambiguous, stop and return ambiguity instead of mixing entities.

Return a concise progress explanation while working. At the end, return one final JSON object inside a fenced ```json block with this shape:
{{
  "identity": {{
    "companyId": "stable-company-id",
    "canonicalName": "Company name",
    "input": "{company_input}",
    "matchKind": "omp_agent",
    "confidence": "confirmed|probable|ambiguous|unrelated",
    "ambiguity": [],
    "officialDomain": null,
    "ticker": null,
    "exchange": null,
    "cik": null,
    "investorRelationsUrl": null
  }},
  "sources": [
    {{
      "id": "S-...",
      "companyId": "stable-company-id",
      "title": "Source title",
      "url": "https://...",
      "publisher": "Publisher",
      "publishedDate": "YYYY-MM-DD or as observed",
      "retrievedAt": "YYYY-MM-DD",
      "sourceType": "official_filing|annual_report|investor_relations|official_website|official_docs|official_press_release|official_repository|regulator|third_party_corroborating|third_party_unverified",
      "reliabilityTier": "primary|company_linked|corroborating|weak|unsafe",
      "identityConfidence": "confirmed|probable|ambiguous|unrelated",
      "safeFor": ["identity"],
      "notes": "Why this source is connected and useful"
    }}
  ],
  "facts": [
    {{
      "id": "F-...",
      "companyId": "stable-company-id",
      "claim": "Auditable claim",
      "claimType": "fact|derived|inference|estimate|opinion|synthesis",
      "metric": "metric_name",
      "value": null,
      "unit": null,
      "currency": null,
      "period": "period or as-of date",
      "sourceIds": ["S-..."],
      "locator": "page, section, table, URL fragment, or field path",
      "quote": "short exact quote or extraction note",
      "formula": null,
      "inputFactIds": [],
      "confidence": "high|medium|low",
      "reviewStatus": "passed"
    }}
  ],
  "sourceGate": [
    {{"id": "F-...", "claimType": "fact", "reviewStatus": "passed|downgraded|rejected", "confidence": "high|medium|low", "sourceIds": ["S-..."], "reasons": ["why"]}}
  ],
  "reportMarkdown": "# Company Research Report: ...\\n\\n## Business summary\\nInline citations like [F-..., S-...]"
}}
""".strip()


def build_omp_repair_prompt(company_input: str, bad_text: str, errors: list[str]) -> str:
    clipped = bad_text[-12000:] if bad_text else "(no previous text)"
    return f"""
The Warren frontend could not accept your previous OMP research payload for `{company_input}`.

Schema errors:
{chr(10).join(f"- {error}" for error in errors)}

Repair rules:
- Return ONLY one fenced ```json block.
- Preserve all valid sources, facts, source-gate decisions, and memo citations from the previous answer.
- Do not invent missing URLs, quotes, values, or source IDs. If a required field is unknown, use a truthful extraction note and lower confidence.
- Every source ID must start with `S-`.
- Every fact/derived/synthesis ID must start with `F-`, `D-`, or `C-`.
- Every fact sourceId must reference a returned source ID.
- Every derived fact must include `formula` and `inputFactIds`.
- `reportMarkdown` must include inline citations using returned IDs, e.g. `[F-REVENUE, S-10K]`.

Previous answer:
{clipped}
""".strip()


def validate_omp_payload(payload: dict[str, Any] | None) -> list[str]:
    if payload is None:
        return ["No parseable JSON object was returned."]
    errors: list[str] = []
    identity = payload.get("identity")
    if not isinstance(identity, dict):
        errors.append("`identity` must be an object.")
    else:
        if not identity.get("canonicalName"):
            errors.append("`identity.canonicalName` is required.")
        if identity.get("confidence") not in {"confirmed", "probable", "ambiguous", "unrelated", "agent"}:
            errors.append("`identity.confidence` must be confirmed, probable, ambiguous, or unrelated.")

    sources = payload.get("sources")
    if not isinstance(sources, list):
        errors.append("`sources` must be a list.")
        sources = []
    source_ids: set[str] = set()
    for index, source in enumerate(sources):
        if not isinstance(source, dict):
            errors.append(f"`sources[{index}]` must be an object.")
            continue
        source_id = source.get("id")
        if not isinstance(source_id, str) or not source_id.startswith("S-"):
            errors.append(f"`sources[{index}].id` must start with S-.")
        else:
            source_ids.add(source_id)
        if not source.get("title"):
            errors.append(f"`sources[{index}].title` is required.")
        if not source.get("url"):
            errors.append(f"`sources[{index}].url` is required.")

    facts = payload.get("facts")
    if not isinstance(facts, list):
        errors.append("`facts` must be a list.")
        facts = []
    fact_ids: set[str] = set()
    for index, fact in enumerate(facts):
        if not isinstance(fact, dict):
            errors.append(f"`facts[{index}]` must be an object.")
            continue
        fact_id = fact.get("id")
        if not isinstance(fact_id, str) or not fact_id.startswith(("F-", "D-", "C-")):
            errors.append(f"`facts[{index}].id` must start with F-, D-, or C-.")
        else:
            fact_ids.add(fact_id)
        if not fact.get("claim"):
            errors.append(f"`facts[{index}].claim` is required.")
        if fact.get("claimType") not in {"fact", "derived", "inference", "estimate", "opinion", "synthesis"}:
            errors.append(f"`facts[{index}].claimType` is invalid.")
        if fact.get("confidence") not in {"high", "medium", "low"}:
            errors.append(f"`facts[{index}].confidence` must be high, medium, or low.")
        source_ids_for_fact = fact.get("sourceIds")
        if fact.get("claimType") in {"fact", "estimate"} and not source_ids_for_fact:
            errors.append(f"`facts[{index}].sourceIds` is required for facts and estimates.")
        if source_ids_for_fact and not isinstance(source_ids_for_fact, list):
            errors.append(f"`facts[{index}].sourceIds` must be a list.")
        for source_id in source_ids_for_fact or []:
            if source_id not in source_ids:
                errors.append(f"`facts[{index}]` references missing source ID {source_id}.")
        if fact.get("claimType") == "derived":
            if not fact.get("formula"):
                errors.append(f"`facts[{index}].formula` is required for derived values.")
            input_ids = fact.get("inputFactIds")
            if not isinstance(input_ids, list) or not input_ids:
                errors.append(f"`facts[{index}].inputFactIds` is required for derived values.")

    source_gate = payload.get("sourceGate")
    if source_gate is not None and not isinstance(source_gate, list):
        errors.append("`sourceGate` must be a list when present.")

    report = payload.get("reportMarkdown")
    if not isinstance(report, str) or not report.strip():
        errors.append("`reportMarkdown` must be a non-empty string.")
    elif facts and not any(fact_id in report for fact_id in fact_ids):
        errors.append("`reportMarkdown` must include inline citations to returned fact IDs.")
    return errors[:25]


def extract_json_payload(text: str) -> dict[str, Any] | None:
    fenced = re_extract_fenced_json(text)
    candidates = [fenced, text] if fenced else [text]
    decoder = json.JSONDecoder()
    for candidate in candidates:
        for index, char in enumerate(candidate):
            if char != "{":
                continue
            try:
                obj, _ = decoder.raw_decode(candidate[index:])
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict) and ("sources" in obj or "reportMarkdown" in obj):
                return obj
    return None


def re_extract_fenced_json(text: str) -> str | None:
    start = text.find("```json")
    if start == -1:
        return None
    start = text.find("\n", start)
    end = text.find("```", start + 1)
    if start == -1 or end == -1:
        return None
    return text[start:end].strip()


def stream_omp_payload(payload: dict[str, Any], fallback_text: str) -> Iterable[dict[str, Any]]:
    identity = payload.get("identity") or {"canonicalName": "OMP research", "confidence": "agent", "matchKind": "omp_agent", "ambiguity": []}
    sources = payload.get("sources") if isinstance(payload.get("sources"), list) else []
    facts = payload.get("facts") if isinstance(payload.get("facts"), list) else []
    source_gate = payload.get("sourceGate") if isinstance(payload.get("sourceGate"), list) else []
    derived = [fact for fact in facts if fact.get("claimType") == "derived"]
    report = payload.get("reportMarkdown") or fallback_text
    yield stage_event("identity", "Identity", "done", f"{identity.get('confidence', 'agent')} via OMP agents.")
    yield {"type": "identity", "identity": identity}
    yield stage_event("sources", "Source map", "done", f"{len(sources)} OMP-discovered sources returned.")
    yield {"type": "sources", "sources": sources}
    yield stage_event("facts", "Fact extraction", "done", f"{len(facts)} OMP-extracted records returned.")
    yield {"type": "facts", "facts": facts, "derivedValues": derived}
    yield stage_event("gate", "Source gate", "done", f"{len(source_gate)} OMP source-gate decisions returned.")
    yield {"type": "gate", "sourceGate": source_gate}
    yield stage_event("report", "Report", "done", "OMP memo returned.")
    yield {"type": "report", "markdown": report}
    yield {"type": "done", "summary": {"companyName": identity.get("canonicalName") or "OMP research", "identityConfidence": identity.get("confidence", "agent"), "sources": len(sources), "facts": len(facts), "derivedValues": len(derived), "gateItems": len(source_gate)}}


def collect_fixture_inputs(company_input: str, fixture_path: Path) -> tuple[IdentityResolution, dict[str, Any]]:
    fixture = load_fixture(fixture_path)
    return resolve_identity(company_input, fixture), fixture


def collect_live_inputs(
    company_input: str,
    http_client: HttpJsonClient | None = None,
    sec_user_agent: str | None = None,
) -> tuple[IdentityResolution, dict[str, Any]]:
    collector = OfficialSourceCollector(http_client=http_client, sec_user_agent=sec_user_agent)
    company = collector.resolve_company(company_input)
    if company is None:
        identity = unresolved_live_identity(company_input)
        return identity, empty_live_fixture(identity)

    submissions = collector.http_client.get_json(SEC_SUBMISSIONS_URL.format(cik=company.cik), collector.headers)
    company = type(company)(
        cik=company.cik,
        name=str(submissions.get("name") or company.name),
        ticker=first_value(submissions.get("tickers")) or company.ticker,
        exchange=first_value(submissions.get("exchanges")) or company.exchange,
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

    companyfacts = collector.fetch_companyfacts(company.cik)
    sources = collector.build_sources(company, submissions, include_companyfacts=companyfacts is not None)
    facts = collector.build_identity_facts(company)
    if companyfacts is not None:
        facts.extend(collector.extract_financial_facts(company, companyfacts))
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
        "derivedFormulas": collector.build_derived_formulas(facts),
        "synthesisClaims": [],
        "sourceGateExamples": [],
    }
    latest_10k_filing(submissions)
    return identity, fixture


def first_value(values: Any) -> str | None:
    if isinstance(values, list) and values:
        return str(values[0]) if values[0] is not None else None
    return None


def stage_event(stage_id: str, label: str, status: str, message: str) -> dict[str, str]:
    return {"type": "stage", "id": stage_id, "label": label, "status": status, "message": message}


def gate_summary(source_gate: list[dict[str, Any]]) -> str:
    rejected = sum(1 for item in source_gate if item["reviewStatus"] == "rejected")
    downgraded = sum(1 for item in source_gate if item["reviewStatus"] == "downgraded")
    passed = sum(1 for item in source_gate if item["reviewStatus"] == "passed")
    return f"{passed} passed, {downgraded} downgraded, {rejected} rejected."


class ResearchFrontendHandler(BaseHTTPRequestHandler):
    server_version = "WarrenResearchFrontend/0.1"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/stream":
            self.handle_stream(parsed.query)
            return
        self.serve_static(parsed.path)

    def handle_stream(self, query: str) -> None:
        params = parse_qs(query)
        company_input = params.get("company_input", ["MSFT"])[0]
        source_mode = params.get("source_mode", ["fixture"])[0]
        sec_user_agent = params.get("sec_user_agent", [None])[0]
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()
        try:
            for event in stream_dossier_events(company_input, source_mode=source_mode, sec_user_agent=sec_user_agent):
                self.write_event(event)
        except (ValueError, SourceCollectionError, OSError) as exc:
            self.write_event({"type": "error", "message": str(exc)})

    def write_event(self, event: dict[str, Any]) -> None:
        payload = json.dumps(event, sort_keys=True)
        self.wfile.write(f"data: {payload}\n\n".encode("utf-8"))
        self.wfile.flush()

    def serve_static(self, path: str) -> None:
        if path in {"", "/"}:
            relative = "index.html"
        elif path.startswith("/frontend/"):
            relative = path.removeprefix("/frontend/")
        else:
            relative = path.removeprefix("/")
        target = (FRONTEND_ROOT / relative).resolve()
        if not target.is_file() or FRONTEND_ROOT.resolve() not in target.parents:
            self.send_error(404)
            return
        content_type = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
        body = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"{self.address_string()} - {format % args}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve the Warren Company Research Line frontend.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    server = ThreadingHTTPServer((args.host, args.port), ResearchFrontendHandler)
    print(f"Serving Warren frontend at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Shutting down Warren frontend.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
