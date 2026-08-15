# Warren Company Research Line

A source-grounded company research system for building Buffett-style business analysis reports with a readable top layer and a verifiable evidence layer.

## Purpose

The project turns public and official company information into detailed company reports where every material claim connects back to sources. The report should read cleanly for humans while preserving a second layer of evidence for revenue numbers, segment data, management claims, market claims, valuation inputs, risks, and inferred relationships.

## Core workflow

```text
intake -> identity resolution -> source map -> fact extraction -> source gate -> relation model -> synthesis -> review -> publish -> ledger
```

## Design principles

- Official sources first: SEC filings, annual reports, investor relations, company pages, official docs, official press releases.
- Every material claim has provenance.
- Readable report first; collapsible evidence second.
- Separate fact, inference, estimate, and opinion.
- Preserve formulas and dependencies for derived values.
- Prefer fewer high-confidence claims over many weak claims.
- Make source quality visible to the reader.

## First executable workflows

Run the deterministic fixture-backed dossier builder with Python 3:

```bash
python3 -m src.company_research_line MSFT --output out/microsoft
```

Run the live official-source collector for a confirmed SEC ticker, CIK, exact SEC company title, or SEC filing URL:

```bash
python3 -m src.company_research_line MSFT --source-mode live --output out/microsoft-live
```

Live mode uses SEC company tickers, submissions, and companyfacts JSON with a deterministic extractor. Domain, investor-relations URL, product URL, and partial-name inputs are refused for source collection until they are tied to a confirmed SEC identity; the output carries the ambiguity instead of silently falling back to the Microsoft fixture.

Fixture mode accepts a company name, official domain, ticker, or investor-relations URL when the fixture contains a matching identity hint. Both modes write:

- `identity.json` — canonical identity, match kind, confidence, and ambiguity notes.
- `source_map.json` — source records using `schemas/source.schema.json`.
- `facts.json` — reviewed facts, derived values, inferences, estimates, opinions, and synthesis claims using `schemas/fact.schema.json`.
- `derived_values.json` — formula-backed derived values with `inputFactIds`.
- `source_gate.json` — pass/downgrade/reject source-gate decisions.
- `company_report.md` — Markdown report with evidence drawers or a live first-pass evidence inventory.

## Local memo frontend

Serve the minimal analyst-memo UI:

```bash
python3 -m src.research_frontend --port 8765
```

Open:

```text
http://127.0.0.1:8765
```

The browser connects to `/api/stream` with Server-Sent Events. The default view is a clean memo canvas; source maps, fact records, formulas, and source-gate decisions live in an Audit drawer so evidence remains available without crowding the analysis. Modes are `Fixture`, `Live SEC`, and `OMP Agents`; OMP Agents starts an `omp --mode rpc` session, streams the agent's working text back to the browser and server terminal, validates the final structured source/fact/report payload, and asks the OMP agent to repair malformed JSON up to two times before completing. The frontend has no package-manager dependency.

Focused verification:

```bash
python3 -m unittest tests.test_company_research_line
```

## Line project graph

The project-local `/line` graph prototype keeps JSON as the machine-readable source of truth and renders Markdown/Mermaid views for inspection:

```bash
python3 -m src.line_project_graph rebuild
python3 -m src.line_project_graph validate
python3 -m src.line_project_graph render
python3 -m src.line_project_graph diff
python3 -m src.line_project_graph scout-plan
```

- `rebuild` backfills T1 history plus current context, improvements, source, test, template, and schema files into `.omp/line/graph/project-graph.json`, then writes `.md` and `.mmd` views.
- `validate` rejects duplicate nodes, invalid shapes, and dangling graph edges.
- `render` regenerates human-readable graph/flow views from JSON source artifacts.
- `diff` shows whether the committed graph JSON is stale relative to a deterministic rebuild.
- `scout-plan` writes read-only parallel audit prompts for graph integrity, implementation coverage, docs/decisions, tests/gates, and vision drift without creating builder work.

## Initial artifacts

- `docs/company-research-line-spec.md` — operating model for the research line.
- `templates/company-report.md` — report structure with collapsible evidence blocks.
- `schemas/fact.schema.json` — fact/provenance record shape.
- `schemas/source.schema.json` — source record shape.
- `.omp/line/context/vision.md` — long-term project vision for the line program.
