# Decision

Implemented the first Company Research Line as a deterministic, fixture-backed Python 3 workflow using only the standard library.

## Why this approach

- The repository had schemas, a template, and docs but no executable substrate. A single inspectable module is the smallest complete cutover from specification to runnable workflow.
- A local Microsoft FY2024 fixture keeps the first implementation auditable: every source, fact, locator, quote, period, unit, and currency is visible in one file rather than hidden behind network scraping or LLM extraction.
- The source gate is rule-based and boring: it checks source existence, claim type, source tier, safe-for purpose, financial period/unit requirements, derived-value formulas, and inference-as-fact overreach.
- The report renderer loads `templates/company-report.md` directly and fills all placeholders, preserving the readable prose plus collapsible evidence-drawer shape already chosen for the project.

## Tradeoffs

- This does not yet crawl or extract live filings. That is intentional: live collection before a trusted data model would make failures harder to inspect.
- The fixture has hand-curated official/company-linked evidence. It proves the contract and creates a target for future automation to reproduce.
- The schema validation in the workflow is lightweight and focused on the existing schema shapes; no third-party JSON Schema dependency was introduced.

## Alternatives rejected

- Adding a package manager and external validation/rendering libraries was rejected because the first repo state is empty and should stay easy to run with system Python.
- Building a scraper first was rejected because the task emphasizes source-grounded correctness and inspectability before automation complexity.
- Rendering an ad hoc report was rejected because the acceptance criterion requires using `templates/company-report.md`.

## Rework #1 decisions

- Free cash flow remains a derived value because the workflow computes it from operating cash flow minus capex; the report now cites `D-FCF` rather than inventing an unsupported `F-FCF` fact.
- Identity resolution now confirms only exact normalized ticker, domain, investor-relations URL, canonical-name, or alias matches. Partial inputs stay attached to the fixture candidate for demonstration output but are marked `ambiguous` with notes instead of `confirmed`.
- Buyer, user/operator, products, and business-model prose now comes from typed `C-*` synthesis records that pass the source gate and carry supporting `inputFactIds`; the report renderer no longer hardcodes unsupported buyer/persona categories.

## Rework #2 decisions

- The valuation frame now removes unsupported `R&D intensity` and `capital returns` from top-level section 9 instead of adding more fixture records. This is the smallest correction because section 7 already preserves sourced capital-allocation facts, while section 9 is meant to list only valuation inputs directly cited and shown in its drawer.
- The report regression test now parses valuation section top-level prose, extracts the named input list, and requires each named input to be backed by both bracket citations and evidence-drawer records. It also models `R&D intensity` and `capital returns` so reintroducing either without support fails.

## Landing rebase decision

- The landing rebase was resolved without changing product behavior: after the generated `.pyc` files that blocked replay were removed, git replayed the approved T1 implementation on top of `main` cleanly.
- Main's line gate configuration was kept as the source of truth because it is valid repository configuration added after T1 started; the rebased branch now includes `.omp/line/config.json` with the focused unit gate command.
- No new dossier workflow scope was added during rebase; the only committed changes in this pass are run-artifact updates recording the rebase plan, decision, and handoff evidence.
