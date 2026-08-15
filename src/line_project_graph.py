"""Project-local prototype for the /line project graph.

The editable global Oh My Pi harness is intentionally unavailable in this repo, so
this module models the intended /line behavior with deterministic, repo-local
artifacts.  The JSON graph is the source of truth; Markdown and Mermaid are
rendered views.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
GRAPH_DIR = Path(".omp/line/graph")
PROJECT_GRAPH_JSON = GRAPH_DIR / "project-graph.json"
PROJECT_GRAPH_MD = GRAPH_DIR / "project-graph.md"
PROJECT_GRAPH_MMD = GRAPH_DIR / "project-graph.mmd"
PROJECT_GRAPH_SCHEMA = GRAPH_DIR / "schema.json"
SCOUT_PLAN_JSON = GRAPH_DIR / "scout-plan.json"
SCOUT_PLAN_MD = GRAPH_DIR / "scout-plan.md"

FLOW_JSON = Path(".omp/line/runs/T1/flow.json")
FLOW_MD = Path(".omp/line/runs/T1/flow.md")
FLOW_MMD = Path(".omp/line/runs/T1/flow.mmd")

NODE_TYPES = {
    "project",
    "task",
    "run-artifact",
    "flow",
    "context",
    "decision-ledger",
    "improvement",
    "source-file",
    "test",
    "fixture",
    "template",
    "schema",
    "doc",
    "config",
    "gate",
    "command",
    "scout-slice",
}
EDGE_TYPES = {
    "contains",
    "documents",
    "implements",
    "tests",
    "uses",
    "generates",
    "validates",
    "renders",
    "backfills",
    "has-run-artifact",
    "has-flow-step",
    "follows",
    "proposes",
    "guards",
    "audits",
}

SCOUT_SLICES = [
    {
        "id": "graph-integrity",
        "title": "Audit graph integrity",
        "contract": "Read-only. Verify graph/source-of-truth consistency, node IDs, edge endpoints, generated views, and schema coverage. Do not edit files or consume a builder slot.",
        "paths": [".omp/line/graph/project-graph.json", ".omp/line/graph/schema.json", ".omp/line/runs/*/flow.json"],
        "prompt": "Audit the line project graph for dangling edges, duplicate IDs, missing generated views, schema drift, and inconsistent per-run flow links. Return evidence-backed findings only.",
    },
    {
        "id": "implementation-coverage",
        "title": "Audit implementation coverage",
        "contract": "Read-only. Compare graph nodes and edges against source modules, tests, templates, schemas, and committed run artifacts. Do not edit files or consume a builder slot.",
        "paths": ["src/", "tests/", "templates/", "schemas/", ".omp/line/runs/"],
        "prompt": "Check whether the graph backfill accounts for the current implementation, tests, templates, schemas, fixtures, and historical run artifacts. Report missing coverage with exact paths.",
    },
    {
        "id": "docs-decisions",
        "title": "Audit docs and decisions",
        "contract": "Read-only. Compare project graph claims with README, docs, context, decisions, and task handoffs. Do not edit files or consume a builder slot.",
        "paths": ["README.md", "docs/", ".omp/line/context/", ".omp/line/runs/*/{decision.md,handoff.md,task.md}"],
        "prompt": "Inspect whether documented commands, decisions, handoffs, and graph descriptions agree. Flag stale or contradictory documentation with source lines.",
    },
    {
        "id": "test-gate",
        "title": "Audit test and gate coverage",
        "contract": "Read-only. Inspect focused tests and configured gates for graph behavior coverage. Do not edit files, run broad suites, or consume a builder slot.",
        "paths": ["tests/test_line_project_graph.py", "tests/test_company_research_line.py", ".omp/line/config.json", ".omp/line/runs/*/gates.txt"],
        "prompt": "Evaluate whether tests and gates prove graph rebuild, validation, rendering, backfill, flow generation, dangling-edge rejection, and scout-plan generation. Return concrete gaps only.",
    },
    {
        "id": "vision-drift",
        "title": "Audit vision drift",
        "contract": "Read-only. Compare graph and scout plan against the Warren vision and open improvements. Do not edit files or consume a builder slot.",
        "paths": [".omp/line/context/vision.md", ".omp/line/improvements/", ".omp/line/graph/project-graph.json"],
        "prompt": "Check whether the graph/scout prototype supports the stated company-research vision without distracting from provenance, official-source priority, and readable evidence layers.",
    },
]


@dataclass(frozen=True)
class GraphPaths:
    root: Path

    def abs(self, relative: Path | str) -> Path:
        return self.root / Path(relative)


def repo_path(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def read_text_if_exists(root: Path, relative: str) -> str:
    path = root / relative
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


def file_metadata(root: Path, relative: str) -> dict[str, Any]:
    path = root / relative
    data = path.read_bytes()
    text = data.decode("utf-8", errors="replace")
    return {
        "path": relative,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
        "lines": text.count("\n") + (0 if not text or text.endswith("\n") else 1),
    }


def sorted_existing_files(root: Path, *patterns: str) -> list[str]:
    found: set[str] = set()
    for pattern in patterns:
        for path in root.glob(pattern):
            if path.is_file():
                found.add(repo_path(path, root))
    return sorted(found)


def title_from_markdown(root: Path, relative: str) -> str:
    for line in read_text_if_exists(root, relative).splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return Path(relative).name


def improvement_metadata(root: Path, relative: str) -> dict[str, Any]:
    text = read_text_if_exists(root, relative)
    metadata = file_metadata(root, relative)
    header = text.splitlines()[0] if text else Path(relative).name
    status_line = next((line for line in text.splitlines() if line.startswith("status:")), "")
    for key in ("status", "rank", "category", "effort"):
        match = re.search(rf"{key}:\s*([^·]+)", status_line)
        if match:
            metadata[key] = match.group(1).strip()
    metadata["title"] = header.removeprefix("# ").strip()
    return metadata


def add_node(nodes: dict[str, dict[str, Any]], node_id: str, node_type: str, label: str, **extra: Any) -> None:
    if node_type not in NODE_TYPES:
        raise ValueError(f"unknown node type {node_type!r}")
    node = {"id": node_id, "type": node_type, "label": label}
    node.update({key: value for key, value in extra.items() if value not in (None, [], {})})
    nodes[node_id] = node


def add_file_node(nodes: dict[str, dict[str, Any]], root: Path, relative: str, node_type: str, label: str | None = None, **extra: Any) -> None:
    metadata = file_metadata(root, relative)
    metadata.update(extra)
    add_node(nodes, f"file:{relative}", node_type, label or Path(relative).name, path=relative, metadata=metadata)


def add_edge(edges: list[dict[str, Any]], source: str, target: str, edge_type: str, label: str | None = None) -> None:
    if edge_type not in EDGE_TYPES:
        raise ValueError(f"unknown edge type {edge_type!r}")
    edge = {"from": source, "to": target, "type": edge_type}
    if label:
        edge["label"] = label
    edges.append(edge)


def finalize_edges(edges: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    unique: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    for edge in edges:
        key = (edge["from"], edge["to"], edge["type"], edge.get("label", ""))
        unique[key] = dict(edge)
    finalized: list[dict[str, Any]] = []
    for index, edge in enumerate(sorted(unique.values(), key=lambda item: (item["from"], item["to"], item["type"], item.get("label", ""))), start=1):
        edge["id"] = f"E-{index:04d}"
        finalized.append(edge)
    return finalized


def flow_steps_for_t1(root: Path) -> list[dict[str, Any]]:
    step_specs = [
        ("T1:task", "task", "Task card", ".omp/line/runs/T1/task.md"),
        ("T1:plan", "plan", "Builder plan", ".omp/line/runs/T1/plan.md"),
        ("T1:implementation", "implementation", "Company research implementation", "src/company_research_line.py"),
        ("T1:test", "test", "Focused company research tests", "tests/test_company_research_line.py"),
        ("T1:smoke", "smoke", "Committed Microsoft smoke artifacts", ".omp/line/runs/T1/microsoft-smoke/company_report.md"),
        ("T1:gate", "gate", "Focused unit gate", ".omp/line/runs/T1/gates.txt"),
        ("T1:review", "review", "Line review", ".omp/line/runs/T1/review.md"),
        ("T1:decision", "decision", "Decision record", ".omp/line/runs/T1/decision.md"),
        ("T1:handoff", "handoff", "Handoff", ".omp/line/runs/T1/handoff.md"),
    ]
    steps = []
    for order, (step_id, step_type, label, artifact) in enumerate(step_specs, start=1):
        step: dict[str, Any] = {"id": step_id, "type": step_type, "label": label, "order": order, "artifact": artifact}
        if (root / artifact).exists():
            step["artifactSha256"] = file_metadata(root, artifact)["sha256"]
        steps.append(step)
    return steps


def build_t1_flow(root: Path) -> dict[str, Any]:
    steps = flow_steps_for_t1(root)
    edges = []
    for index, pair in enumerate(zip(steps, steps[1:]), start=1):
        prior, current = pair
        edges.append({"id": f"FE-{index:04d}", "from": prior["id"], "to": current["id"], "type": "follows"})
    return {
        "version": 1,
        "runId": "T1",
        "status": "merged",
        "title": title_from_markdown(root, ".omp/line/runs/T1/task.md"),
        "description": "Backfilled per-run flow for the merged T1 company research workflow.",
        "steps": steps,
        "edges": edges,
    }


def render_flow_markdown(flow: dict[str, Any]) -> str:
    lines = [
        f"# {flow['runId']} Flow",
        "",
        f"Status: `{flow['status']}`",
        "",
        flow["description"],
        "",
        "## Steps",
        "",
        "| Order | Step | Type | Artifact |",
        "| ---: | --- | --- | --- |",
    ]
    for step in flow["steps"]:
        lines.append(f"| {step['order']} | `{step['id']}` — {step['label']} | `{step['type']}` | `{step['artifact']}` |")
    lines.extend(["", "## Edges", ""])
    for edge in flow["edges"]:
        lines.append(f"- `{edge['from']}` → `{edge['to']}` (`{edge['type']}`)")
    return "\n".join(lines).rstrip() + "\n"


def mermaid_id(raw: str) -> str:
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]
    return f"N{digest}"


def render_flow_mermaid(flow: dict[str, Any]) -> str:
    labels = {step["id"]: f"{step['order']}. {step['label']}" for step in flow["steps"]}
    lines = ["flowchart TD"]
    for step in flow["steps"]:
        lines.append(f"  {mermaid_id(step['id'])}[\"{labels[step['id']]}\"]")
    for edge in flow["edges"]:
        lines.append(f"  {mermaid_id(edge['from'])} --> {mermaid_id(edge['to'])}")
    return "\n".join(lines).rstrip() + "\n"


def write_t1_flow(root: Path) -> dict[str, Any]:
    flow = build_t1_flow(root)
    write_json(root / FLOW_JSON, flow)
    (root / FLOW_MD).write_text(render_flow_markdown(flow), encoding="utf-8")
    (root / FLOW_MMD).write_text(render_flow_mermaid(flow), encoding="utf-8")
    return flow


def build_project_graph(root: Path) -> dict[str, Any]:
    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []

    add_node(nodes, "project:warren", "project", "Warren Company Research Line", metadata={"root": "."})

    commands = {
        "rebuild": "Rebuild graph JSON, generated views, schema, and run flows.",
        "validate": "Validate graph shape, uniqueness, and edge endpoint integrity.",
        "render": "Render Markdown and Mermaid views from graph JSON source of truth.",
        "diff": "Compare current graph JSON with a deterministic rebuild without writing.",
        "scout-plan": "Write read-only parallel scout slice prompts/contracts.",
    }
    for command, description in commands.items():
        add_node(nodes, f"command:{command}", "command", f"line graph {command}", metadata={"description": description})
        add_edge(edges, "project:warren", f"command:{command}", "contains")

    for relative in sorted_existing_files(root, ".omp/line/context/*.md"):
        node_type = "decision-ledger" if relative.endswith("decisions.md") else "context"
        add_file_node(nodes, root, relative, node_type, title_from_markdown(root, relative))
        add_edge(edges, "project:warren", f"file:{relative}", "documents")
        add_edge(edges, "command:rebuild", f"file:{relative}", "backfills")

    for relative in sorted_existing_files(root, ".omp/line/improvements/*.md"):
        metadata = improvement_metadata(root, relative)
        add_node(nodes, f"improvement:{Path(relative).stem}", "improvement", metadata["title"], path=relative, metadata=metadata)
        add_edge(edges, "project:warren", f"improvement:{Path(relative).stem}", "proposes")
        add_edge(edges, "command:rebuild", f"improvement:{Path(relative).stem}", "backfills")

    add_node(
        nodes,
        "task:T1",
        "task",
        title_from_markdown(root, ".omp/line/runs/T1/task.md"),
        runId="T1",
        status="merged",
        metadata={"runDir": ".omp/line/runs/T1"},
    )
    add_edge(edges, "project:warren", "task:T1", "contains")
    add_edge(edges, "command:rebuild", "task:T1", "backfills")

    for relative in sorted_existing_files(root, ".omp/line/runs/T1/**/*"):
        if relative.endswith("diff.patch") or relative.endswith("diff.pending.patch"):
            # Diffs are large evidence artifacts; the run artifact node is enough for graph history.
            continue
        add_file_node(nodes, root, relative, "run-artifact", title_from_markdown(root, relative))
        add_edge(edges, "task:T1", f"file:{relative}", "has-run-artifact")
        add_edge(edges, "command:rebuild", f"file:{relative}", "backfills")

    add_node(nodes, "flow:T1", "flow", "T1 merged run flow", runId="T1", metadata={"json": FLOW_JSON.as_posix(), "markdown": FLOW_MD.as_posix(), "mermaid": FLOW_MMD.as_posix()})
    add_edge(edges, "task:T1", "flow:T1", "has-flow-step")
    add_edge(edges, "command:rebuild", "flow:T1", "generates")
    for flow_file in (FLOW_JSON, FLOW_MD, FLOW_MMD):
        add_edge(edges, "flow:T1", f"file:{flow_file.as_posix()}", "generates")

    implementation_files = sorted_existing_files(root, "src/**/*.py")
    for relative in implementation_files:
        add_file_node(nodes, root, relative, "source-file")
        add_edge(edges, "project:warren", f"file:{relative}", "implements")
        add_edge(edges, "command:rebuild", f"file:{relative}", "backfills")
    if "src/company_research_line.py" in implementation_files:
        add_edge(edges, "task:T1", "file:src/company_research_line.py", "implements")
    if "src/line_project_graph.py" in implementation_files:
        for command in commands:
            add_edge(edges, "file:src/line_project_graph.py", f"command:{command}", "implements")

    for relative in sorted_existing_files(root, "tests/test_*.py"):
        add_file_node(nodes, root, relative, "test")
        add_edge(edges, "project:warren", f"file:{relative}", "tests")
        if relative == "tests/test_company_research_line.py":
            add_edge(edges, f"file:{relative}", "task:T1", "tests")
        if relative == "tests/test_line_project_graph.py":
            add_edge(edges, f"file:{relative}", "file:src/line_project_graph.py", "tests")

    for relative in sorted_existing_files(root, "tests/fixtures/**/*.json"):
        add_file_node(nodes, root, relative, "fixture")
        add_edge(edges, "file:tests/test_company_research_line.py", f"file:{relative}", "uses")
        add_edge(edges, "task:T1", f"file:{relative}", "uses")

    for relative in sorted_existing_files(root, "templates/**/*"):
        add_file_node(nodes, root, relative, "template")
        add_edge(edges, "file:src/company_research_line.py", f"file:{relative}", "uses")
        add_edge(edges, "task:T1", f"file:{relative}", "uses")
        add_edge(edges, "command:rebuild", f"file:{relative}", "backfills")

    for relative in sorted_existing_files(root, "schemas/**/*.json"):
        add_file_node(nodes, root, relative, "schema")
        add_edge(edges, "file:src/company_research_line.py", f"file:{relative}", "uses")
        add_edge(edges, "task:T1", f"file:{relative}", "uses")
        add_edge(edges, "command:rebuild", f"file:{relative}", "backfills")

    for relative in sorted_existing_files(root, "README.md", "docs/**/*.md"):
        add_file_node(nodes, root, relative, "doc", title_from_markdown(root, relative))
        add_edge(edges, "project:warren", f"file:{relative}", "documents")
        add_edge(edges, "command:rebuild", f"file:{relative}", "backfills")

    if (root / ".omp/line/config.json").exists():
        add_file_node(nodes, root, ".omp/line/config.json", "config", "Line config")
        add_edge(edges, "project:warren", "file:.omp/line/config.json", "contains")
        try:
            config = json.loads(read_text_if_exists(root, ".omp/line/config.json"))
        except json.JSONDecodeError:
            config = {"gates": []}
        for gate in config.get("gates", []):
            gate_id = f"gate:{gate.get('name', 'unnamed')}"
            add_node(nodes, gate_id, "gate", str(gate.get("name", "unnamed")), metadata={"cmd": gate.get("cmd"), "fast": bool(gate.get("fast"))})
            add_edge(edges, "file:.omp/line/config.json", gate_id, "contains")
            add_edge(edges, gate_id, "project:warren", "guards")
            if "line_project_graph" in str(gate.get("cmd", "")):
                add_edge(edges, gate_id, "file:src/line_project_graph.py", "validates")

    generated_artifacts = {
        PROJECT_GRAPH_JSON.as_posix(): ("run-artifact", "Project graph JSON source of truth"),
        PROJECT_GRAPH_MD.as_posix(): ("doc", "Project graph Markdown view"),
        PROJECT_GRAPH_MMD.as_posix(): ("doc", "Project graph Mermaid view"),
        PROJECT_GRAPH_SCHEMA.as_posix(): ("schema", "Project graph schema"),
        SCOUT_PLAN_JSON.as_posix(): ("run-artifact", "Graph scout plan JSON"),
        SCOUT_PLAN_MD.as_posix(): ("doc", "Graph scout plan Markdown"),
    }
    for relative, (node_type, label) in generated_artifacts.items():
        add_node(nodes, f"file:{relative}", node_type, label, path=relative, metadata={"generated": True})
        add_edge(edges, "command:rebuild", f"file:{relative}", "generates")

    for slice_contract in SCOUT_SLICES:
        node_id = f"scout:{slice_contract['id']}"
        add_node(nodes, node_id, "scout-slice", slice_contract["title"], metadata={"contract": slice_contract["contract"], "paths": slice_contract["paths"]})
        add_edge(edges, "command:scout-plan", node_id, "generates")
        add_edge(edges, node_id, "project:warren", "audits")

    add_edge(edges, "command:render", f"file:{PROJECT_GRAPH_JSON.as_posix()}", "renders")
    add_edge(edges, "command:validate", f"file:{PROJECT_GRAPH_JSON.as_posix()}", "validates")
    add_edge(edges, "command:scout-plan", f"file:{SCOUT_PLAN_JSON.as_posix()}", "generates")

    graph = {
        "version": 1,
        "project": "warren",
        "description": "Project-local prototype of the global /line project graph.",
        "sourceOfTruth": PROJECT_GRAPH_JSON.as_posix(),
        "generatedViews": {
            "markdown": PROJECT_GRAPH_MD.as_posix(),
            "mermaid": PROJECT_GRAPH_MMD.as_posix(),
            "schema": PROJECT_GRAPH_SCHEMA.as_posix(),
        },
        "nodes": sorted(nodes.values(), key=lambda node: node["id"]),
        "edges": finalize_edges(edges),
        "scoutPlan": {
            "slotPolicy": "read-only scout slices do not consume builder slots",
            "parallel": True,
            "slices": SCOUT_SLICES,
        },
    }
    return graph


def graph_schema() -> dict[str, Any]:
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://warren.local/schemas/line-project-graph.schema.json",
        "title": "LineProjectGraph",
        "type": "object",
        "required": ["version", "project", "sourceOfTruth", "nodes", "edges"],
        "properties": {
            "version": {"type": "integer", "const": 1},
            "project": {"type": "string"},
            "description": {"type": "string"},
            "sourceOfTruth": {"type": "string"},
            "generatedViews": {
                "type": "object",
                "required": ["markdown", "mermaid", "schema"],
                "properties": {
                    "markdown": {"type": "string"},
                    "mermaid": {"type": "string"},
                    "schema": {"type": "string"},
                },
                "additionalProperties": False,
            },
            "nodes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["id", "type", "label"],
                    "properties": {
                        "id": {"type": "string"},
                        "type": {"type": "string", "enum": sorted(NODE_TYPES)},
                        "label": {"type": "string"},
                        "path": {"type": "string"},
                        "runId": {"type": "string"},
                        "status": {"type": "string"},
                        "metadata": {"type": "object"},
                    },
                    "additionalProperties": False,
                },
            },
            "edges": {
                "type": "array",
                "items": {
                    "type": "object",
                    "required": ["id", "from", "to", "type"],
                    "properties": {
                        "id": {"type": "string"},
                        "from": {"type": "string"},
                        "to": {"type": "string"},
                        "type": {"type": "string", "enum": sorted(EDGE_TYPES)},
                        "label": {"type": "string"},
                    },
                    "additionalProperties": False,
                },
            },
            "scoutPlan": {"type": "object"},
        },
        "additionalProperties": False,
    }


def validate_graph(graph: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(graph, dict):
        return ["graph must be an object"]

    top_level_properties = {"version", "project", "description", "sourceOfTruth", "generatedViews", "nodes", "edges", "scoutPlan"}
    required_top_level = {"version", "project", "sourceOfTruth", "nodes", "edges"}
    node_properties = {"id", "type", "label", "path", "runId", "status", "metadata"}
    edge_properties = {"id", "from", "to", "type", "label"}

    for key in sorted(set(graph) - top_level_properties):
        errors.append(f"graph has unexpected property: {key}")
    for key in sorted(required_top_level - set(graph)):
        errors.append(f"graph.{key} is required")

    if graph.get("version") != 1:
        errors.append("graph.version must be 1")
    if "project" in graph and not isinstance(graph["project"], str):
        errors.append("graph.project must be a string")
    if "sourceOfTruth" in graph and not isinstance(graph["sourceOfTruth"], str):
        errors.append("graph.sourceOfTruth must be a string")
    if "description" in graph and not isinstance(graph["description"], str):
        errors.append("graph.description must be a string")
    if "scoutPlan" in graph and not isinstance(graph["scoutPlan"], dict):
        errors.append("graph.scoutPlan must be an object")
    if "generatedViews" in graph:
        generated_views = graph["generatedViews"]
        if not isinstance(generated_views, dict):
            errors.append("graph.generatedViews must be an object")
        else:
            generated_view_properties = {"markdown", "mermaid", "schema"}
            for key in sorted(set(generated_views) - generated_view_properties):
                errors.append(f"graph.generatedViews has unexpected property: {key}")
            for key in sorted(generated_view_properties - set(generated_views)):
                errors.append(f"graph.generatedViews.{key} is required")
            for key in sorted(generated_view_properties & set(generated_views)):
                if not isinstance(generated_views[key], str):
                    errors.append(f"graph.generatedViews.{key} must be a string")

    if not isinstance(graph.get("nodes"), list):
        errors.append("graph.nodes must be a list")
        nodes = []
    else:
        nodes = graph["nodes"]
    if not isinstance(graph.get("edges"), list):
        errors.append("graph.edges must be a list")
        edges = []
    else:
        edges = graph["edges"]

    node_ids: set[str] = set()
    for index, node in enumerate(nodes):
        if not isinstance(node, dict):
            errors.append(f"nodes[{index}] must be an object")
            continue
        for key in sorted(set(node) - node_properties):
            errors.append(f"nodes[{index}] has unexpected property: {key}")
        for key in sorted({"id", "type", "label"} - set(node)):
            errors.append(f"nodes[{index}].{key} is required")
        node_id = node.get("id")
        if not isinstance(node_id, str) or not node_id:
            errors.append(f"nodes[{index}].id must be a non-empty string")
            node_name = f"nodes[{index}]"
        else:
            node_name = node_id
            if node_id in node_ids:
                errors.append(f"duplicate node id: {node_id}")
            node_ids.add(node_id)
        if node.get("type") not in NODE_TYPES:
            errors.append(f"node {node_name} has invalid type {node.get('type')!r}")
        if not isinstance(node.get("label"), str) or not node.get("label"):
            errors.append(f"node {node_name} requires a non-empty label")
        for key in ("path", "runId", "status"):
            if key in node and not isinstance(node[key], str):
                errors.append(f"node {node_name}.{key} must be a string")
        if "metadata" in node and not isinstance(node["metadata"], dict):
            errors.append(f"node {node_name}.metadata must be an object")

    edge_ids: set[str] = set()
    for index, edge in enumerate(edges):
        if not isinstance(edge, dict):
            errors.append(f"edges[{index}] must be an object")
            continue
        for key in sorted(set(edge) - edge_properties):
            errors.append(f"edges[{index}] has unexpected property: {key}")
        for key in sorted({"id", "from", "to", "type"} - set(edge)):
            errors.append(f"edges[{index}].{key} is required")
        edge_id = edge.get("id")
        if not isinstance(edge_id, str) or not edge_id:
            errors.append(f"edges[{index}].id must be a non-empty string")
            edge_name = f"edges[{index}]"
        else:
            edge_name = edge_id
            if edge_id in edge_ids:
                errors.append(f"duplicate edge id: {edge_id}")
            edge_ids.add(edge_id)
        source = edge.get("from")
        target = edge.get("to")
        if not isinstance(source, str) or not source:
            errors.append(f"edge {edge_name}.from must be a non-empty string")
        elif source not in node_ids:
            errors.append(f"edge {edge_name} has dangling from endpoint: {source}")
        if not isinstance(target, str) or not target:
            errors.append(f"edge {edge_name}.to must be a non-empty string")
        elif target not in node_ids:
            errors.append(f"edge {edge_name} has dangling to endpoint: {target}")
        if edge.get("type") not in EDGE_TYPES:
            errors.append(f"edge {edge_name} has invalid type {edge.get('type')!r}")
        if "label" in edge and not isinstance(edge["label"], str):
            errors.append(f"edge {edge_name}.label must be a string")
    return errors


def write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def render_project_markdown(graph: dict[str, Any]) -> str:
    nodes = graph["nodes"]
    edges = graph["edges"]
    by_type: dict[str, list[dict[str, Any]]] = {}
    for node in nodes:
        by_type.setdefault(node["type"], []).append(node)
    lines = [
        "# Line Project Graph",
        "",
        graph.get("description", ""),
        "",
        f"Source of truth: `{graph['sourceOfTruth']}`",
        "",
        f"Nodes: **{len(nodes)}**  ",
        f"Edges: **{len(edges)}**",
        "",
        "## Node inventory",
        "",
    ]
    for node_type in sorted(by_type):
        lines.append(f"### {node_type}")
        lines.append("")
        for node in sorted(by_type[node_type], key=lambda item: item["id"]):
            path = f" — `{node['path']}`" if node.get("path") else ""
            status = f" ({node['status']})" if node.get("status") else ""
            lines.append(f"- `{node['id']}` — {node['label']}{status}{path}")
        lines.append("")
    lines.extend(["## Edge inventory", ""])
    for edge in sorted(edges, key=lambda item: item["id"]):
        label = f" — {edge['label']}" if edge.get("label") else ""
        lines.append(f"- `{edge['id']}` `{edge['from']}` → `{edge['to']}` (`{edge['type']}`){label}")
    lines.extend(["", "## Scout slices", ""])
    for scout_slice in graph.get("scoutPlan", {}).get("slices", []):
        lines.append(f"- `{scout_slice['id']}` — {scout_slice['contract']}")
    return "\n".join(lines).rstrip() + "\n"


def render_project_mermaid(graph: dict[str, Any]) -> str:
    node_by_id = {node["id"]: node for node in graph["nodes"]}
    lines = ["flowchart LR"]
    for node in sorted(graph["nodes"], key=lambda item: item["id"]):
        label = f"{node['type']}: {node['label']}".replace('"', "'")
        lines.append(f"  {mermaid_id(node['id'])}[\"{label}\"]")
    for edge in sorted(graph["edges"], key=lambda item: item["id"]):
        if edge["from"] in node_by_id and edge["to"] in node_by_id:
            label = edge["type"].replace("-", " ")
            lines.append(f"  {mermaid_id(edge['from'])} -- \"{label}\" --> {mermaid_id(edge['to'])}")
    return "\n".join(lines).rstrip() + "\n"


def render_scout_plan_markdown(plan: dict[str, Any]) -> str:
    lines = [
        "# Line Graph Scout Plan",
        "",
        f"Slot policy: {plan['slotPolicy']}.",
        "",
        "All slices are read-only and may run in parallel as audit prompts; they are not builder tasks.",
        "",
    ]
    for scout_slice in plan["slices"]:
        lines.extend(
            [
                f"## {scout_slice['id']}",
                "",
                f"**Title:** {scout_slice['title']}",
                "",
                f"**Contract:** {scout_slice['contract']}",
                "",
                "**Paths:**",
                "",
            ]
        )
        for path in scout_slice["paths"]:
            lines.append(f"- `{path}`")
        lines.extend(["", "**Prompt:**", "", scout_slice["prompt"], ""])
    return "\n".join(lines).rstrip() + "\n"


def write_project_views(root: Path, graph: dict[str, Any]) -> None:
    (root / GRAPH_DIR).mkdir(parents=True, exist_ok=True)
    (root / PROJECT_GRAPH_MD).write_text(render_project_markdown(graph), encoding="utf-8")
    (root / PROJECT_GRAPH_MMD).write_text(render_project_mermaid(graph), encoding="utf-8")


def write_scout_plan(root: Path, graph: dict[str, Any] | None = None) -> dict[str, Any]:
    if graph is None:
        graph = load_or_backfill_graph(root)
    plan = graph["scoutPlan"]
    write_json(root / SCOUT_PLAN_JSON, plan)
    (root / SCOUT_PLAN_MD).write_text(render_scout_plan_markdown(plan), encoding="utf-8")
    return plan


def rebuild(root: Path = ROOT) -> dict[str, Any]:
    root = root.resolve()
    write_t1_flow(root)
    graph = build_project_graph(root)
    errors = validate_graph(graph)
    if errors:
        raise ValueError("generated graph is invalid:\n" + "\n".join(errors))
    write_json(root / PROJECT_GRAPH_JSON, graph)
    write_json(root / PROJECT_GRAPH_SCHEMA, graph_schema())
    write_project_views(root, graph)
    write_scout_plan(root, graph)
    return graph


def load_or_backfill_graph(root: Path = ROOT) -> dict[str, Any]:
    graph_path = root / PROJECT_GRAPH_JSON
    if not graph_path.exists():
        return rebuild(root)
    return json.loads(graph_path.read_text(encoding="utf-8"))


def render(root: Path = ROOT) -> dict[str, Any]:
    graph = load_or_backfill_graph(root)
    errors = validate_graph(graph)
    if errors:
        raise ValueError("cannot render invalid graph:\n" + "\n".join(errors))
    write_project_views(root, graph)
    for flow_path in sorted((root / ".omp/line/runs").glob("*/flow.json")):
        flow = json.loads(flow_path.read_text(encoding="utf-8"))
        flow_dir = flow_path.parent
        (flow_dir / "flow.md").write_text(render_flow_markdown(flow), encoding="utf-8")
        (flow_dir / "flow.mmd").write_text(render_flow_mermaid(flow), encoding="utf-8")
    return graph


def validate_file(path: Path) -> list[str]:
    try:
        graph = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [f"graph file not found: {path}"]
    except json.JSONDecodeError as exc:
        return [f"invalid JSON: {exc}"]
    return validate_graph(graph)


def diff_current(root: Path = ROOT) -> str:
    root = root.resolve()
    current_path = root / PROJECT_GRAPH_JSON
    current = current_path.read_text(encoding="utf-8") if current_path.exists() else ""
    write_t1_flow(root)
    expected = json.dumps(build_project_graph(root), indent=2, sort_keys=True) + "\n"
    return "".join(
        difflib.unified_diff(
            current.splitlines(keepends=True),
            expected.splitlines(keepends=True),
            fromfile=PROJECT_GRAPH_JSON.as_posix(),
            tofile="deterministic-rebuild",
        )
    )


def cmd_rebuild(args: argparse.Namespace) -> int:
    graph = rebuild(args.root)
    print(f"rebuilt {PROJECT_GRAPH_JSON.as_posix()} with {len(graph['nodes'])} nodes and {len(graph['edges'])} edges")
    print(f"wrote {PROJECT_GRAPH_MD.as_posix()} and {PROJECT_GRAPH_MMD.as_posix()}")
    print(f"wrote {FLOW_JSON.as_posix()}, {FLOW_MD.as_posix()}, and {FLOW_MMD.as_posix()}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    if args.graph is not None:
        errors = validate_file(args.graph)
    else:
        graph = load_or_backfill_graph(args.root)
        errors = validate_graph(graph)
    if errors:
        print("graph validation failed", file=sys.stderr)
        for error in errors:
            print(f"- {error}", file=sys.stderr)
        return 1
    print("graph validation passed")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    graph = render(args.root)
    print(f"rendered graph views for {len(graph['nodes'])} nodes and {len(graph['edges'])} edges")
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    diff = diff_current(args.root)
    if diff:
        print(diff, end="")
        return 1
    print("project graph is up to date")
    return 0


def cmd_scout_plan(args: argparse.Namespace) -> int:
    plan = write_scout_plan(args.root)
    print(f"wrote {SCOUT_PLAN_JSON.as_posix()} with {len(plan['slices'])} read-only parallel scout slices")
    print(f"wrote {SCOUT_PLAN_MD.as_posix()}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build and inspect the Warren line project graph.")
    parser.add_argument("--root", type=Path, default=ROOT, help="Repository root; defaults to the current Warren checkout.")
    subparsers = parser.add_subparsers(dest="command", required=True)

    rebuild_parser = subparsers.add_parser("rebuild", help="rebuild graph JSON, views, schema, and T1 flow artifacts")
    rebuild_parser.set_defaults(func=cmd_rebuild)

    validate_parser = subparsers.add_parser("validate", help="validate the graph JSON source of truth")
    validate_parser.add_argument("--graph", type=Path, help="validate this graph JSON file instead of the project graph")
    validate_parser.set_defaults(func=cmd_validate)

    render_parser = subparsers.add_parser("render", help="render Markdown and Mermaid from graph JSON")
    render_parser.set_defaults(func=cmd_render)

    diff_parser = subparsers.add_parser("diff", help="show deterministic rebuild diff without writing project graph JSON")
    diff_parser.set_defaults(func=cmd_diff)

    scout_parser = subparsers.add_parser("scout-plan", help="write read-only parallel scout prompt contracts")
    scout_parser.set_defaults(func=cmd_scout_plan)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    args.root = args.root.resolve()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
