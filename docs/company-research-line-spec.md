# Company Research Line Spec

## Goal

Create a repeatable research loop for individual-company analysis. The line should produce a detailed, source-grounded company report with a readable top layer and an auditable evidence layer.

## Research line state machine

```text
seed -> scoped -> source_mapped -> facts_extracted -> source_gated -> modeled -> synthesized -> reviewed -> published -> archived
```

Failure states:

```text
source_gated -> rework
reviewed -> rework
blocked -> human_answer -> scoped/source_mapped/rework
```

## Stations

### 1. Intake

Inputs may be:

- company name
- official domain
- ticker
- SEC CIK
- product URL
- GitHub org
- investor-relations page

Output:

- initial company identity candidate
- ambiguity notes
- research scope

### 2. Identity resolution

Resolve:

- legal company name
- parent/subsidiary relationships
- official domain
- ticker and exchange if public
- SEC CIK if public in the United States
- main products and brands

Gate:

- no source collection proceeds until identity is unambiguous or ambiguity is explicitly carried into the report.

### 3. Source map

Collect and classify sources:

- official filings
- annual reports
- investor presentations
- official company pages
- official docs/help centers
- official press releases
- official careers pages
- official engineering blogs
- official GitHub/repos
- regulator records
- reputable third-party corroboration

Each source gets a stable source ID and reliability tier.

### 4. Fact extraction

Extract typed facts:

- revenue
- gross profit
- operating income
- net income
- free cash flow
- debt
- cash
- share count
- segment revenue
- geography revenue
- customers
- pricing model
- products
- management
- capital allocation
- competitors
- risks
- technology stack

Each fact must include source ID, locator, quote or extraction note, period, confidence, and claim type.

### 5. Source gate

Reject or downgrade claims when:

- source is not tied to the company
- source is too weak for the claim
- period is unclear
- number lacks unit/currency
- third-party claim is uncorroborated
- inference is presented as fact

### 6. Relation model

Connect facts into derived values and business relationships:

- revenue growth = current revenue / prior revenue - 1
- gross margin = gross profit / revenue
- operating margin = operating income / revenue
- FCF margin = free cash flow / revenue
- net cash = cash - debt
- return on capital when inputs are available
- segment mix = segment revenue / total revenue
- reinvestment pattern = capex, R&D, acquisitions, buybacks, dividends

Derived values must preserve formula and input fact IDs.

### 7. Synthesis

Produce a top-down report in this order:

1. Business summary
2. What the company sells
3. Who pays, who uses, who operates
4. Economic engine
5. Financial profile
6. Segment and geography mix
7. Competitive position
8. Management and capital allocation
9. Risks and fragility
10. Technology and operating model when relevant
11. Valuation frame
12. Buffett-style judgment
13. Open questions
14. Source inventory

### 8. Review

Reviewer checks:

- every material claim has provenance
- official sources are preferred where available
- inferences are marked
- derived values are reproducible
- numbers include units, currency, and period
- no unsupported competitive claims
- no source laundering through weak secondary articles

### 9. Publish

Publish artifacts:

- readable report
- source map
- fact table
- derived-value table
- review notes

### 10. Ledger

Persist reusable decisions:

- source quality rules
- extraction conventions
- report template changes
- domain-specific analysis heuristics
- common company identity pitfalls

## Acceptance criteria for the first version

The first implementation is useful when it can produce one company dossier with:

- at least 20 typed facts
- at least 5 official/company-linked sources
- at least 5 derived values with formulas
- a readable report with collapsible evidence drawers
- explicit distinction between fact, inference, estimate, opinion, and derived value
- a review checklist showing pass/fail for provenance quality

## First local implementation

The first executable implementation is `src/company_research_line.py`. It is intentionally fixture-backed and deterministic:

```bash
python3 -m src.company_research_line MSFT --output out/microsoft
```

It currently publishes `identity.json`, `source_map.json`, `facts.json`, `derived_values.json`, `source_gate.json`, and `company_report.md`. The Microsoft FY2024 fixture in `tests/fixtures/microsoft_2024.json` is the focused public-company verification case. It uses official/company-linked sources and includes intentional weak/unsupported examples so the source gate exercises pass, downgrade, and reject paths.
