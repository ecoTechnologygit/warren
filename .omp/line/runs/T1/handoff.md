# Handoff

- Entry point: `python3 -m src.company_research_line <name|domain|ticker|ir-url> --output <dir>`.
- Focus fixture: `tests/fixtures/microsoft_2024.json` with official/company-linked Microsoft FY2024 evidence.
- Successful tests: `python3 -m unittest tests.test_company_research_line` -> `Ran 11 tests in 0.042s` / `OK`.
- CLI smoke: `python3 -m src.company_research_line MSFT --fixture tests/fixtures/microsoft_2024.json --output .omp/line/runs/T1/microsoft-smoke`.
- CLI output: `Sources: 7; facts: 58; derived values: 10`; source gate reported `2 rejected, 1 downgraded`.
- Smoke artifacts are committed under `.omp/line/runs/T1/microsoft-smoke/`.
- Report citations are tested so every bracketed `F-*`, `D-*`, `C-*`, and `S-*` ID resolves to a produced fact/derived/synthesis/source record, and section 9 valuation input prose must match both citations and evidence-drawer IDs.
- Partial identity inputs such as `m`, `micro`, and `Investor` are deliberately `ambiguous`; buyer/user/business-model report prose must stay in reviewed `C-*` synthesis records, not hardcoded persona claims.
