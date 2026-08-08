# Plan

## Approach

- Build a boring, inspectable Python implementation using only the standard library so the empty repo has no package-management dependency.
- Represent a company dossier as local fixture data plus deterministic pipeline stages: intake, identity resolution, source map loading, fact extraction, source gate, derived-value computation, Markdown rendering.
- Use Microsoft as the focused public-company fixture because its FY2024 Form 10-K / annual report and investor-relations pages provide official/company-linked evidence for identity, financials, segments, products, management, capital allocation, and risks.
- Keep source and fact records in the existing schema shapes; add only code, fixture data, tests, and small docs updates needed to make the executable workflow discoverable.

## Files to touch

- `src/company_research_line.py` — executable workflow and CLI.
- `tests/fixtures/microsoft_2024.json` — official/company-linked fixture with sources, facts, and source-gate cases.
- `tests/test_company_research_line.py` — focused behavioral verification.
- `README.md` and, only if needed, `docs/company-research-line-spec.md` — document the first executable command and produced artifacts.
- `.omp/line/runs/T1/{plan.md,decision.md,handoff.md}` — run artifacts required by the line.

## Test plan

- Run the focused unit tests for the workflow only: `python -m unittest tests.test_company_research_line`.
- Run the CLI against the Microsoft fixture into a temporary output directory and inspect that it writes identity, sources, facts, derived values, gate results, and Markdown report artifacts.
- Do not run broad project suites, formatters, or unrelated commands.
