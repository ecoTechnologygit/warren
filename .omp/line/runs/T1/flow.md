# T1 Flow

Status: `merged`

Backfilled per-run flow for the merged T1 company research workflow.

## Steps

| Order | Step | Type | Artifact |
| ---: | --- | --- | --- |
| 1 | `T1:task` — Task card | `task` | `.omp/line/runs/T1/task.md` |
| 2 | `T1:plan` — Builder plan | `plan` | `.omp/line/runs/T1/plan.md` |
| 3 | `T1:implementation` — Company research implementation | `implementation` | `src/company_research_line.py` |
| 4 | `T1:test` — Focused company research tests | `test` | `tests/test_company_research_line.py` |
| 5 | `T1:smoke` — Committed Microsoft smoke artifacts | `smoke` | `.omp/line/runs/T1/microsoft-smoke/company_report.md` |
| 6 | `T1:gate` — Focused unit gate | `gate` | `.omp/line/runs/T1/gates.txt` |
| 7 | `T1:review` — Line review | `review` | `.omp/line/runs/T1/review.md` |
| 8 | `T1:decision` — Decision record | `decision` | `.omp/line/runs/T1/decision.md` |
| 9 | `T1:handoff` — Handoff | `handoff` | `.omp/line/runs/T1/handoff.md` |

## Edges

- `T1:task` → `T1:plan` (`follows`)
- `T1:plan` → `T1:implementation` (`follows`)
- `T1:implementation` → `T1:test` (`follows`)
- `T1:test` → `T1:smoke` (`follows`)
- `T1:smoke` → `T1:gate` (`follows`)
- `T1:gate` → `T1:review` (`follows`)
- `T1:review` → `T1:decision` (`follows`)
- `T1:decision` → `T1:handoff` (`follows`)
