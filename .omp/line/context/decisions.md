# Decisions

- Initial project shape: build a source-grounded company research line before building automation.
- Report format: readable top layer plus collapsible evidence drawers, so non-technical readers can consume the report while auditors can inspect provenance.
- Data model: facts and derived values receive stable IDs so report claims can link to source evidence and formulas.
- T1 — chose a deterministic standard-library Python workflow with curated Microsoft FY2024 fixture before live scraping — preserves inspectability while proving provenance, source-gate, derived-value, and report-rendering contracts.
- T2 — chose a deterministic repo-local project graph prototype because global `/line` harness internals are unavailable here — JSON remains source of truth, with Markdown/Mermaid views, T1 backfill, graph validation gate, and read-only parallel scout contracts.
- Live source acquisition seam — added standard-library SEC collection behind `--source-mode live`: confirmed ticker/CIK/exact SEC title/filing URL inputs collect SEC submissions, latest 10-K, and companyfacts sources; ambiguous domain/IR/product/partial inputs emit an ambiguous dossier instead of falling back to fixtures.
- Dynamic frontend seam — added a dependency-free local UI served by `python3 -m src.research_frontend`; it consumes `/api/stream` Server-Sent Events and renders only server-produced identity, sources, facts, gate decisions, and report Markdown as they arrive.
- Memo-first frontend v1 — replaced the crowded artifact cockpit with a Focus-mode analyst memo canvas; provenance remains one click away in an Audit drawer rather than occupying the default reading surface.
- OMP agent research mode — added an `OMP Agents` frontend source mode backed by `omp --mode rpc`; frontend prompts now stream through an OMP agent session, mirror working text to the server terminal, and accept structured source/fact/report JSON with deterministic-style inline IDs.
- OMP payload hardening — the frontend bridge now validates OMP agent JSON for identity, sources, fact IDs, source links, derived formulas, source-gate shape, and inline report citations; malformed payloads trigger up to two same-session repair prompts before completion.
