# Handoff

- Graph CLI is `python3 -m src.line_project_graph {rebuild,validate,render,diff,scout-plan}`; JSON source of truth is `.omp/line/graph/project-graph.json`.
- `validate --graph <path>` routes through `validate_file`; malformed JSON has CLI regression coverage expecting non-zero exit and `invalid JSON` on stderr.
- Landing rebase resolved `.omp/line/config.json` by keeping `maxWorkers: 3`, scout `enabled: true` / `model: smol`, the combined `unit` command, and the separate `graph-validate` command.
- The resolved config intentionally has exactly two gates: `unit` (`python3 -m unittest tests.test_company_research_line tests.test_line_project_graph`) and `graph-validate` (`python3 -m src.line_project_graph validate`).
- Focused post-rebase verification: `python3 -m json.tool .omp/line/config.json` printed valid JSON with the preserved settings.
- Focused post-rebase verification: `python3 -m unittest tests.test_company_research_line tests.test_line_project_graph` -> `Ran 20 tests in 0.351s` / `OK`.
- Focused post-rebase verification: `python3 -m src.line_project_graph validate` -> `graph validation passed`.
- Gate evidence for this landing rework is committed at `.omp/line/runs/T2/gates.txt`.
