# Vision

Build a durable company research system that produces source-grounded, Buffett-style business analysis.

The system should gather official and public information about an individual company, resolve identity, map trustworthy sources, extract facts with provenance, model relationships between values, and synthesize a top-down report that remains readable while preserving a second evidence layer for verification.

## Target user

An investor, operator, or researcher who wants to understand a company deeply without losing source traceability.

## Product shape

A project-local research line:

1. Intake a company name, domain, ticker, filing, or product URL.
2. Resolve the exact company identity and official source universe.
3. Build a source map weighted by reliability.
4. Extract typed facts from official and corroborated sources.
5. Link derived values to formulas and source facts.
6. Produce a readable analyst report with collapsible evidence drawers.
7. Review claims for provenance, confidence, and overreach.
8. Persist reusable decisions, source rules, templates, and company dossiers.

## Non-negotiables

- Every material claim has a source pointer or is explicitly marked as inference/opinion.
- Official sources outrank secondary sources.
- Revenue, margin, segment, cash flow, debt, share count, and valuation numbers must trace to official filings or investor materials when available.
- Derived values must preserve formulas and input fact IDs.
- The report must remain readable without opening evidence drawers.
- The evidence layer must be detailed enough to audit the report later.
