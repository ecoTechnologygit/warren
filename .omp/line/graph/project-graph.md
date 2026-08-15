# Line Project Graph

Project-local prototype of the global /line project graph.

Source of truth: `.omp/line/graph/project-graph.json`

Nodes: **63**  
Edges: **129**

## Node inventory

### command

- `command:diff` — line graph diff
- `command:rebuild` — line graph rebuild
- `command:render` — line graph render
- `command:scout-plan` — line graph scout-plan
- `command:validate` — line graph validate

### config

- `file:.omp/line/config.json` — Line config — `.omp/line/config.json`

### context

- `file:.omp/line/context/conventions.md` — Conventions — `.omp/line/context/conventions.md`
- `file:.omp/line/context/repo-map.md` — Repo Map — `.omp/line/context/repo-map.md`
- `file:.omp/line/context/vision.md` — Vision — `.omp/line/context/vision.md`

### decision-ledger

- `file:.omp/line/context/decisions.md` — Decisions — `.omp/line/context/decisions.md`

### doc

- `file:.omp/line/graph/project-graph.md` — Project graph Markdown view — `.omp/line/graph/project-graph.md`
- `file:.omp/line/graph/project-graph.mmd` — Project graph Mermaid view — `.omp/line/graph/project-graph.mmd`
- `file:.omp/line/graph/scout-plan.md` — Graph scout plan Markdown — `.omp/line/graph/scout-plan.md`
- `file:README.md` — Warren Company Research Line — `README.md`
- `file:docs/company-research-line-spec.md` — Company Research Line Spec — `docs/company-research-line-spec.md`

### fixture

- `file:tests/fixtures/microsoft_2024.json` — microsoft_2024.json — `tests/fixtures/microsoft_2024.json`

### flow

- `flow:T1` — T1 merged run flow

### gate

- `gate:graph-validate` — graph-validate
- `gate:unit` — unit

### improvement

- `improvement:P1` — P1 — Enforce provenance and formulas in fact records — `.omp/line/improvements/P1.md`
- `improvement:P10` — P10 — Gate claims against source-company mismatches — `.omp/line/improvements/P10.md`
- `improvement:P11` — P11 — Add sourced valuation and margin-of-safety modeling — `.omp/line/improvements/P11.md`
- `improvement:P2` — P2 — Add a claim-review checklist artifact — `.omp/line/improvements/P2.md`
- `improvement:P3` — P3 — Define a publishable dossier manifest — `.omp/line/improvements/P3.md`
- `improvement:P4` — P4 — Codify source-quality rules beyond tier labels — `.omp/line/improvements/P4.md`
- `improvement:P5` — P5 — Align the report template with the synthesis spec — `.omp/line/improvements/P5.md`
- `improvement:P6` — P6 — Capture company identity resolution as data — `.omp/line/improvements/P6.md`
- `improvement:P7` — P7 — Collect official SEC and IR sources from live inputs — `.omp/line/improvements/P7.md`
- `improvement:P8` — P8 — Gate numeric metadata across all material metrics — `.omp/line/improvements/P8.md`
- `improvement:P9` — P9 — Render reports from dossier records instead of Microsoft literals — `.omp/line/improvements/P9.md`

### project

- `project:warren` — Warren Company Research Line

### run-artifact

- `file:.omp/line/graph/project-graph.json` — Project graph JSON source of truth — `.omp/line/graph/project-graph.json`
- `file:.omp/line/graph/scout-plan.json` — Graph scout plan JSON — `.omp/line/graph/scout-plan.json`
- `file:.omp/line/runs/T1/decision.md` — Decision — `.omp/line/runs/T1/decision.md`
- `file:.omp/line/runs/T1/flow.json` — flow.json — `.omp/line/runs/T1/flow.json`
- `file:.omp/line/runs/T1/flow.md` — T1 Flow — `.omp/line/runs/T1/flow.md`
- `file:.omp/line/runs/T1/flow.mmd` — flow.mmd — `.omp/line/runs/T1/flow.mmd`
- `file:.omp/line/runs/T1/gates.txt` — gate run @ c0cf23f3 — 2026-08-08T22:10:26.087Z — `.omp/line/runs/T1/gates.txt`
- `file:.omp/line/runs/T1/handoff.md` — Handoff — `.omp/line/runs/T1/handoff.md`
- `file:.omp/line/runs/T1/microsoft-smoke/company_report.md` — Company Research Report: Microsoft Corporation — `.omp/line/runs/T1/microsoft-smoke/company_report.md`
- `file:.omp/line/runs/T1/microsoft-smoke/derived_values.json` — derived_values.json — `.omp/line/runs/T1/microsoft-smoke/derived_values.json`
- `file:.omp/line/runs/T1/microsoft-smoke/facts.json` — facts.json — `.omp/line/runs/T1/microsoft-smoke/facts.json`
- `file:.omp/line/runs/T1/microsoft-smoke/identity.json` — identity.json — `.omp/line/runs/T1/microsoft-smoke/identity.json`
- `file:.omp/line/runs/T1/microsoft-smoke/source_gate.json` — source_gate.json — `.omp/line/runs/T1/microsoft-smoke/source_gate.json`
- `file:.omp/line/runs/T1/microsoft-smoke/source_map.json` — source_map.json — `.omp/line/runs/T1/microsoft-smoke/source_map.json`
- `file:.omp/line/runs/T1/plan.md` — Plan — `.omp/line/runs/T1/plan.md`
- `file:.omp/line/runs/T1/review.md` — review.md — `.omp/line/runs/T1/review.md`
- `file:.omp/line/runs/T1/task.md` — T1 — Build first source-grounded company dossier workflow — `.omp/line/runs/T1/task.md`

### schema

- `file:.omp/line/graph/schema.json` — Project graph schema — `.omp/line/graph/schema.json`
- `file:schemas/fact.schema.json` — fact.schema.json — `schemas/fact.schema.json`
- `file:schemas/source.schema.json` — source.schema.json — `schemas/source.schema.json`

### scout-slice

- `scout:docs-decisions` — Audit docs and decisions
- `scout:graph-integrity` — Audit graph integrity
- `scout:implementation-coverage` — Audit implementation coverage
- `scout:test-gate` — Audit test and gate coverage
- `scout:vision-drift` — Audit vision drift

### source-file

- `file:src/__init__.py` — __init__.py — `src/__init__.py`
- `file:src/company_research_line.py` — company_research_line.py — `src/company_research_line.py`
- `file:src/line_project_graph.py` — line_project_graph.py — `src/line_project_graph.py`

### task

- `task:T1` — T1 — Build first source-grounded company dossier workflow (merged)

### template

- `file:templates/company-report.md` — company-report.md — `templates/company-report.md`

### test

- `file:tests/test_company_research_line.py` — test_company_research_line.py — `tests/test_company_research_line.py`
- `file:tests/test_line_project_graph.py` — test_line_project_graph.py — `tests/test_line_project_graph.py`

## Edge inventory

- `E-0001` `command:rebuild` → `file:.omp/line/context/conventions.md` (`backfills`)
- `E-0002` `command:rebuild` → `file:.omp/line/context/decisions.md` (`backfills`)
- `E-0003` `command:rebuild` → `file:.omp/line/context/repo-map.md` (`backfills`)
- `E-0004` `command:rebuild` → `file:.omp/line/context/vision.md` (`backfills`)
- `E-0005` `command:rebuild` → `file:.omp/line/graph/project-graph.json` (`generates`)
- `E-0006` `command:rebuild` → `file:.omp/line/graph/project-graph.md` (`generates`)
- `E-0007` `command:rebuild` → `file:.omp/line/graph/project-graph.mmd` (`generates`)
- `E-0008` `command:rebuild` → `file:.omp/line/graph/schema.json` (`generates`)
- `E-0009` `command:rebuild` → `file:.omp/line/graph/scout-plan.json` (`generates`)
- `E-0010` `command:rebuild` → `file:.omp/line/graph/scout-plan.md` (`generates`)
- `E-0011` `command:rebuild` → `file:.omp/line/runs/T1/decision.md` (`backfills`)
- `E-0012` `command:rebuild` → `file:.omp/line/runs/T1/flow.json` (`backfills`)
- `E-0013` `command:rebuild` → `file:.omp/line/runs/T1/flow.md` (`backfills`)
- `E-0014` `command:rebuild` → `file:.omp/line/runs/T1/flow.mmd` (`backfills`)
- `E-0015` `command:rebuild` → `file:.omp/line/runs/T1/gates.txt` (`backfills`)
- `E-0016` `command:rebuild` → `file:.omp/line/runs/T1/handoff.md` (`backfills`)
- `E-0017` `command:rebuild` → `file:.omp/line/runs/T1/microsoft-smoke/company_report.md` (`backfills`)
- `E-0018` `command:rebuild` → `file:.omp/line/runs/T1/microsoft-smoke/derived_values.json` (`backfills`)
- `E-0019` `command:rebuild` → `file:.omp/line/runs/T1/microsoft-smoke/facts.json` (`backfills`)
- `E-0020` `command:rebuild` → `file:.omp/line/runs/T1/microsoft-smoke/identity.json` (`backfills`)
- `E-0021` `command:rebuild` → `file:.omp/line/runs/T1/microsoft-smoke/source_gate.json` (`backfills`)
- `E-0022` `command:rebuild` → `file:.omp/line/runs/T1/microsoft-smoke/source_map.json` (`backfills`)
- `E-0023` `command:rebuild` → `file:.omp/line/runs/T1/plan.md` (`backfills`)
- `E-0024` `command:rebuild` → `file:.omp/line/runs/T1/review.md` (`backfills`)
- `E-0025` `command:rebuild` → `file:.omp/line/runs/T1/task.md` (`backfills`)
- `E-0026` `command:rebuild` → `file:README.md` (`backfills`)
- `E-0027` `command:rebuild` → `file:docs/company-research-line-spec.md` (`backfills`)
- `E-0028` `command:rebuild` → `file:schemas/fact.schema.json` (`backfills`)
- `E-0029` `command:rebuild` → `file:schemas/source.schema.json` (`backfills`)
- `E-0030` `command:rebuild` → `file:src/__init__.py` (`backfills`)
- `E-0031` `command:rebuild` → `file:src/company_research_line.py` (`backfills`)
- `E-0032` `command:rebuild` → `file:src/line_project_graph.py` (`backfills`)
- `E-0033` `command:rebuild` → `file:templates/company-report.md` (`backfills`)
- `E-0034` `command:rebuild` → `flow:T1` (`generates`)
- `E-0035` `command:rebuild` → `improvement:P1` (`backfills`)
- `E-0036` `command:rebuild` → `improvement:P10` (`backfills`)
- `E-0037` `command:rebuild` → `improvement:P11` (`backfills`)
- `E-0038` `command:rebuild` → `improvement:P2` (`backfills`)
- `E-0039` `command:rebuild` → `improvement:P3` (`backfills`)
- `E-0040` `command:rebuild` → `improvement:P4` (`backfills`)
- `E-0041` `command:rebuild` → `improvement:P5` (`backfills`)
- `E-0042` `command:rebuild` → `improvement:P6` (`backfills`)
- `E-0043` `command:rebuild` → `improvement:P7` (`backfills`)
- `E-0044` `command:rebuild` → `improvement:P8` (`backfills`)
- `E-0045` `command:rebuild` → `improvement:P9` (`backfills`)
- `E-0046` `command:rebuild` → `task:T1` (`backfills`)
- `E-0047` `command:render` → `file:.omp/line/graph/project-graph.json` (`renders`)
- `E-0048` `command:scout-plan` → `file:.omp/line/graph/scout-plan.json` (`generates`)
- `E-0049` `command:scout-plan` → `scout:docs-decisions` (`generates`)
- `E-0050` `command:scout-plan` → `scout:graph-integrity` (`generates`)
- `E-0051` `command:scout-plan` → `scout:implementation-coverage` (`generates`)
- `E-0052` `command:scout-plan` → `scout:test-gate` (`generates`)
- `E-0053` `command:scout-plan` → `scout:vision-drift` (`generates`)
- `E-0054` `command:validate` → `file:.omp/line/graph/project-graph.json` (`validates`)
- `E-0055` `file:.omp/line/config.json` → `gate:graph-validate` (`contains`)
- `E-0056` `file:.omp/line/config.json` → `gate:unit` (`contains`)
- `E-0057` `file:src/company_research_line.py` → `file:schemas/fact.schema.json` (`uses`)
- `E-0058` `file:src/company_research_line.py` → `file:schemas/source.schema.json` (`uses`)
- `E-0059` `file:src/company_research_line.py` → `file:templates/company-report.md` (`uses`)
- `E-0060` `file:src/line_project_graph.py` → `command:diff` (`implements`)
- `E-0061` `file:src/line_project_graph.py` → `command:rebuild` (`implements`)
- `E-0062` `file:src/line_project_graph.py` → `command:render` (`implements`)
- `E-0063` `file:src/line_project_graph.py` → `command:scout-plan` (`implements`)
- `E-0064` `file:src/line_project_graph.py` → `command:validate` (`implements`)
- `E-0065` `file:tests/test_company_research_line.py` → `file:tests/fixtures/microsoft_2024.json` (`uses`)
- `E-0066` `file:tests/test_company_research_line.py` → `task:T1` (`tests`)
- `E-0067` `file:tests/test_line_project_graph.py` → `file:src/line_project_graph.py` (`tests`)
- `E-0068` `flow:T1` → `file:.omp/line/runs/T1/flow.json` (`generates`)
- `E-0069` `flow:T1` → `file:.omp/line/runs/T1/flow.md` (`generates`)
- `E-0070` `flow:T1` → `file:.omp/line/runs/T1/flow.mmd` (`generates`)
- `E-0071` `gate:graph-validate` → `file:src/line_project_graph.py` (`validates`)
- `E-0072` `gate:graph-validate` → `project:warren` (`guards`)
- `E-0073` `gate:unit` → `file:src/line_project_graph.py` (`validates`)
- `E-0074` `gate:unit` → `project:warren` (`guards`)
- `E-0075` `project:warren` → `command:diff` (`contains`)
- `E-0076` `project:warren` → `command:rebuild` (`contains`)
- `E-0077` `project:warren` → `command:render` (`contains`)
- `E-0078` `project:warren` → `command:scout-plan` (`contains`)
- `E-0079` `project:warren` → `command:validate` (`contains`)
- `E-0080` `project:warren` → `file:.omp/line/config.json` (`contains`)
- `E-0081` `project:warren` → `file:.omp/line/context/conventions.md` (`documents`)
- `E-0082` `project:warren` → `file:.omp/line/context/decisions.md` (`documents`)
- `E-0083` `project:warren` → `file:.omp/line/context/repo-map.md` (`documents`)
- `E-0084` `project:warren` → `file:.omp/line/context/vision.md` (`documents`)
- `E-0085` `project:warren` → `file:README.md` (`documents`)
- `E-0086` `project:warren` → `file:docs/company-research-line-spec.md` (`documents`)
- `E-0087` `project:warren` → `file:src/__init__.py` (`implements`)
- `E-0088` `project:warren` → `file:src/company_research_line.py` (`implements`)
- `E-0089` `project:warren` → `file:src/line_project_graph.py` (`implements`)
- `E-0090` `project:warren` → `file:tests/test_company_research_line.py` (`tests`)
- `E-0091` `project:warren` → `file:tests/test_line_project_graph.py` (`tests`)
- `E-0092` `project:warren` → `improvement:P1` (`proposes`)
- `E-0093` `project:warren` → `improvement:P10` (`proposes`)
- `E-0094` `project:warren` → `improvement:P11` (`proposes`)
- `E-0095` `project:warren` → `improvement:P2` (`proposes`)
- `E-0096` `project:warren` → `improvement:P3` (`proposes`)
- `E-0097` `project:warren` → `improvement:P4` (`proposes`)
- `E-0098` `project:warren` → `improvement:P5` (`proposes`)
- `E-0099` `project:warren` → `improvement:P6` (`proposes`)
- `E-0100` `project:warren` → `improvement:P7` (`proposes`)
- `E-0101` `project:warren` → `improvement:P8` (`proposes`)
- `E-0102` `project:warren` → `improvement:P9` (`proposes`)
- `E-0103` `project:warren` → `task:T1` (`contains`)
- `E-0104` `scout:docs-decisions` → `project:warren` (`audits`)
- `E-0105` `scout:graph-integrity` → `project:warren` (`audits`)
- `E-0106` `scout:implementation-coverage` → `project:warren` (`audits`)
- `E-0107` `scout:test-gate` → `project:warren` (`audits`)
- `E-0108` `scout:vision-drift` → `project:warren` (`audits`)
- `E-0109` `task:T1` → `file:.omp/line/runs/T1/decision.md` (`has-run-artifact`)
- `E-0110` `task:T1` → `file:.omp/line/runs/T1/flow.json` (`has-run-artifact`)
- `E-0111` `task:T1` → `file:.omp/line/runs/T1/flow.md` (`has-run-artifact`)
- `E-0112` `task:T1` → `file:.omp/line/runs/T1/flow.mmd` (`has-run-artifact`)
- `E-0113` `task:T1` → `file:.omp/line/runs/T1/gates.txt` (`has-run-artifact`)
- `E-0114` `task:T1` → `file:.omp/line/runs/T1/handoff.md` (`has-run-artifact`)
- `E-0115` `task:T1` → `file:.omp/line/runs/T1/microsoft-smoke/company_report.md` (`has-run-artifact`)
- `E-0116` `task:T1` → `file:.omp/line/runs/T1/microsoft-smoke/derived_values.json` (`has-run-artifact`)
- `E-0117` `task:T1` → `file:.omp/line/runs/T1/microsoft-smoke/facts.json` (`has-run-artifact`)
- `E-0118` `task:T1` → `file:.omp/line/runs/T1/microsoft-smoke/identity.json` (`has-run-artifact`)
- `E-0119` `task:T1` → `file:.omp/line/runs/T1/microsoft-smoke/source_gate.json` (`has-run-artifact`)
- `E-0120` `task:T1` → `file:.omp/line/runs/T1/microsoft-smoke/source_map.json` (`has-run-artifact`)
- `E-0121` `task:T1` → `file:.omp/line/runs/T1/plan.md` (`has-run-artifact`)
- `E-0122` `task:T1` → `file:.omp/line/runs/T1/review.md` (`has-run-artifact`)
- `E-0123` `task:T1` → `file:.omp/line/runs/T1/task.md` (`has-run-artifact`)
- `E-0124` `task:T1` → `file:schemas/fact.schema.json` (`uses`)
- `E-0125` `task:T1` → `file:schemas/source.schema.json` (`uses`)
- `E-0126` `task:T1` → `file:src/company_research_line.py` (`implements`)
- `E-0127` `task:T1` → `file:templates/company-report.md` (`uses`)
- `E-0128` `task:T1` → `file:tests/fixtures/microsoft_2024.json` (`uses`)
- `E-0129` `task:T1` → `flow:T1` (`has-flow-step`)

## Scout slices

- `graph-integrity` — Read-only. Verify graph/source-of-truth consistency, node IDs, edge endpoints, generated views, and schema coverage. Do not edit files or consume a builder slot.
- `implementation-coverage` — Read-only. Compare graph nodes and edges against source modules, tests, templates, schemas, and committed run artifacts. Do not edit files or consume a builder slot.
- `docs-decisions` — Read-only. Compare project graph claims with README, docs, context, decisions, and task handoffs. Do not edit files or consume a builder slot.
- `test-gate` — Read-only. Inspect focused tests and configured gates for graph behavior coverage. Do not edit files, run broad suites, or consume a builder slot.
- `vision-drift` — Read-only. Compare graph and scout plan against the Warren vision and open improvements. Do not edit files or consume a builder slot.
