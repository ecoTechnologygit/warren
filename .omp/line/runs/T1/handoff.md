# Handoff

- Entry point: `python3 -m src.company_research_line <name|domain|ticker|ir-url> --output <dir>`.
- Focus fixture: `tests/fixtures/microsoft_2024.json` with official/company-linked Microsoft FY2024 evidence.
- Successful tests: `python3 -m unittest tests.test_company_research_line` -> `Ran 10 tests in 0.043s` / `OK`.
- CLI smoke: `python3 -m src.company_research_line MSFT --fixture tests/fixtures/microsoft_2024.json --output .omp/line/runs/T1/microsoft-smoke`.
- CLI output: `Sources: 7; facts: 58; derived values: 10`; source gate reported `2 rejected, 1 downgraded`.
- Smoke artifacts are committed under `.omp/line/runs/T1/microsoft-smoke/`.
- Report citations are now tested so every bracketed `F-*`, `D-*`, `C-*`, and `S-*` ID resolves to a produced fact/derived/synthesis/source record.
- Partial identity inputs such as `m`, `micro`, and `Investor` are deliberately `ambiguous`, not `confirmed`.
- Buyer/user/business-model report prose is sourced from reviewed `C-*` synthesis records; do not reintroduce hardcoded persona claims outside the fact table.
