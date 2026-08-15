# Decision

Implemented the `/line` project graph prototype as a project-local, deterministic Python standard-library module rather than attempting to modify unavailable global Oh My Pi harness internals.

## Why this approach

- The task requires modeling global `/line` behavior inside Warren. A repo-local module (`src/line_project_graph.py`) gives the line a runnable prototype without depending on hidden harness code.
- JSON is treated as the source of truth: `.omp/line/graph/project-graph.json` owns graph state, while Markdown and Mermaid are rendered views. This keeps agents/auditors from hand-editing readable artifacts.
- Rebuild performs lazy backfill from the committed repository state: T1 run records and smoke artifacts, line context, decisions, improvements, README/docs, current source files, tests, fixtures, templates, schemas, config, gates, graph commands, generated graph artifacts, per-run flow, and scout slices.
- The T1 flow is a separate per-run graph so reviewers can inspect task -> plan -> implementation -> test -> smoke -> gate -> review -> decision -> handoff without overloading the project-wide graph.
- Scout planning is deterministic data, not work scheduling. The five slices are read-only contracts that explicitly do not edit files and do not consume builder slots.
- Rework #2 keeps malformed JSON handling in the existing `validate_file` source path and adds CLI coverage for it, because the observable contract is the command failing cleanly with `invalid JSON` on stderr rather than leaking a `JSONDecodeError` traceback or accepting the file.

## Tradeoffs

- The graph schema is emitted as JSON Schema, but validation is implemented directly with standard-library Python rather than adding a JSON Schema dependency. It mirrors the emitted schema shape: required top-level graph fields, no unexpected top-level/node/edge properties, optional field type checks, duplicate IDs, valid node/edge types, labels, endpoint string validation, dangling endpoints, and malformed JSON reporting through `validate_file`.
- The backfill is intentionally repository-shape aware instead of generic filesystem crawling. That makes the graph stable and meaningful for Warren's current line artifacts while preserving deterministic output.
- Large T1 diff artifacts are omitted from graph node hashing to keep the graph useful and lightweight; the rest of `.omp/line/runs/T1/` is represented, including task, gates, review, smoke outputs, decisions, handoff, and generated flow artifacts.
- Gate evidence is committed as a run artifact because this rework specifically requires reviewer-visible proof that the configured `unit` and `graph-validate` gates ran from the current rework head.

## Alternatives rejected

- Editing global `/line` internals was rejected because they are unavailable in this repo and listed as a non-goal.
- Hand-written Markdown/Mermaid graph files were rejected because the acceptance criteria require deterministic generated views from JSON source of truth.
- Dispatching scout agents was rejected because the card only asks to define prompts/contracts and deterministic planning output, not to consume builder capacity.
- Adding a direct unit-only malformed JSON test was rejected as insufficient for the review item because the requested coverage is specifically `validate --graph` / `validate_file` through the CLI path.

## Landing rebase resolution

The `.omp/line/config.json` conflict was resolved conservatively rather than regenerating product behavior: keep main's configured `maxWorkers: 3`, scout `enabled: true` / `model: smol`, the combined unit gate command, and the separate graph validation gate. The duplicate graph-gate shape produced by the conflict was rejected because the accepted behavior is one unit gate plus one graph gate, with no feature expansion during landing rework.
