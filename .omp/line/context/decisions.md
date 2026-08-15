# Decisions

- Initial project shape: build a source-grounded company research line before building automation.
- Report format: readable top layer plus collapsible evidence drawers, so non-technical readers can consume the report while auditors can inspect provenance.
- Data model: facts and derived values receive stable IDs so report claims can link to source evidence and formulas.
- T1 — chose a deterministic standard-library Python workflow with curated Microsoft FY2024 fixture before live scraping — preserves inspectability while proving provenance, source-gate, derived-value, and report-rendering contracts.
- T2 — chose a deterministic repo-local project graph prototype because global `/line` harness internals are unavailable here — JSON remains source of truth, with Markdown/Mermaid views, T1 backfill, graph validation gate, and read-only parallel scout contracts.
