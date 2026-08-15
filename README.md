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

## First executable workflow

Run the local fixture-backed dossier builder with Python 3:

```bash
python3 -m src.company_research_line MSFT --output out/microsoft
```

The input may be a company name, official domain, ticker, or investor-relations URL when the fixture contains a matching identity hint. The command writes:

- `identity.json` — canonical identity, match kind, confidence, and ambiguity notes.
- `source_map.json` — source records using `schemas/source.schema.json`.
- `facts.json` — reviewed facts, derived values, inferences, estimates, opinions, and synthesis claims using `schemas/fact.schema.json`.
- `derived_values.json` — formula-backed derived values with `inputFactIds`.
- `source_gate.json` — pass/downgrade/reject source-gate decisions.
- `company_report.md` — Markdown rendered from `templates/company-report.md` with collapsible evidence drawers.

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
