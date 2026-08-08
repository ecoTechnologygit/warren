# Handoff

- Entry point: `python3 -m src.company_research_line <name|domain|ticker|ir-url> --output <dir>`.
- Focus fixture: `tests/fixtures/microsoft_2024.json` with official/company-linked Microsoft FY2024 evidence.
- Successful tests: `python3 -m unittest tests.test_company_research_line` -> `Ran 8 tests in 0.045s` / `OK`.
- CLI smoke: `python3 -m src.company_research_line MSFT --fixture tests/fixtures/microsoft_2024.json --output .omp/line/runs/T1/microsoft-smoke`.
- CLI output: `Sources: 7; facts: 54; derived values: 10`; source gate reported `2 rejected, 1 downgraded`.
- Smoke artifacts are committed under `.omp/line/runs/T1/microsoft-smoke/`.
- Source gate examples intentionally include unsupported, weak-sourced, and inference-as-fact claims.
- Next automation should reproduce the fixture shape before replacing it with live source collection.
