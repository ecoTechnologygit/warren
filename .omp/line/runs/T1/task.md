# T1 — Build first source-grounded company dossier workflow

status: queued · rework: 0 · created: 2026-08-08T21:52:50.687Z

## Spec

# Goal

Build the first executable version of the Warren Company Research Line: given one company input, resolve company identity, collect official/company-linked sources, extract typed facts with provenance, compute derived values, and render a readable Markdown report with collapsible evidence drawers.

# Acceptance criteria

- Accepts a company input as name, official domain, ticker, or investor-relations URL.
- Resolves canonical company identity and records ambiguity when identity is not certain.
- Produces a source map using the `schemas/source.schema.json` shape.
- Produces at least 20 typed facts for a public company using the `schemas/fact.schema.json` shape.
- Distinguishes fact, derived, inference, estimate, opinion, and synthesis.
- Computes at least 5 derived values with formulas and input fact IDs.
- Renders a Markdown report using `templates/company-report.md` with readable top-level prose and collapsible evidence drawers.
- Includes a source gate that rejects or downgrades unsupported, weakly sourced, or overbroad claims.
- Includes focused verification using one known public company fixture and official sources.

# Constraints

- Prefer official sources: SEC filings, annual reports, investor relations, company-controlled pages, regulator records.
- Do not present inference as fact.
- Do not cite a source for a claim it does not directly support.
- Preserve source URL, source type, reliability tier, locator, quote/extraction note, period, unit, and currency where relevant.
- Keep the first implementation boring and inspectable before adding automation complexity.

# Pointers

- `README.md`
- `docs/company-research-line-spec.md`
- `templates/company-report.md`
- `schemas/fact.schema.json`
- `schemas/source.schema.json`
- `.omp/line/context/vision.md`

## Blast radius (predicted)

- README.md
- docs/
- templates/
- schemas/
- src/
- tests/
