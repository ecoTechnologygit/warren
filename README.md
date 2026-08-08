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

## Initial artifacts

- `docs/company-research-line-spec.md` — operating model for the research line.
- `templates/company-report.md` — report structure with collapsible evidence blocks.
- `schemas/fact.schema.json` — fact/provenance record shape.
- `schemas/source.schema.json` — source record shape.
- `.omp/line/context/vision.md` — long-term project vision for the line program.
