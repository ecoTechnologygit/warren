import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src import line_project_graph as graph_module

ROOT = Path(__file__).resolve().parents[1]


class LineProjectGraphTest(unittest.TestCase):
    def copy_minimal_repo(self, destination: Path) -> None:
        for relative in ["README.md", ".gitignore"]:
            shutil.copy2(ROOT / relative, destination / relative)
        for relative in ["docs", "templates", "schemas", "src", "tests/fixtures"]:
            source = ROOT / relative
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        tests_dir = destination / "tests"
        tests_dir.mkdir(exist_ok=True)
        for test_file in ["test_company_research_line.py", "test_line_project_graph.py"]:
            shutil.copy2(ROOT / "tests" / test_file, tests_dir / test_file)
        for relative in [".omp/line/context", ".omp/line/improvements", ".omp/line/runs/T1"]:
            source = ROOT / relative
            target = destination / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(source, target, ignore=shutil.ignore_patterns("diff.patch", "diff.pending.patch"))
        shutil.copy2(ROOT / ".omp/line/config.json", destination / ".omp/line/config.json")
        graph_dir = destination / graph_module.GRAPH_DIR
        if graph_dir.exists():
            shutil.rmtree(graph_dir)

    def temp_repo(self):
        temporary = tempfile.TemporaryDirectory()
        root = Path(temporary.name)
        self.copy_minimal_repo(root)
        self.addCleanup(temporary.cleanup)
        return root

    def test_rebuild_writes_graph_views_schema_and_backfills_inputs(self):
        root = self.temp_repo()

        graph = graph_module.rebuild(root)
        errors = graph_module.validate_graph(graph)
        node_ids = {node["id"] for node in graph["nodes"]}

        self.assertEqual([], errors)
        self.assertTrue((root / ".omp/line/graph/project-graph.json").exists())
        self.assertTrue((root / ".omp/line/graph/project-graph.md").exists())
        self.assertTrue((root / ".omp/line/graph/project-graph.mmd").exists())
        self.assertTrue((root / ".omp/line/graph/schema.json").exists())
        self.assertIn("task:T1", node_ids)
        self.assertIn("file:.omp/line/context/vision.md", node_ids)
        self.assertIn("improvement:P1", node_ids)
        self.assertIn("file:src/company_research_line.py", node_ids)
        self.assertIn("file:tests/test_company_research_line.py", node_ids)
        self.assertIn("file:templates/company-report.md", node_ids)
        self.assertIn("file:schemas/fact.schema.json", node_ids)
        self.assertIn("file:.omp/line/runs/T1/task.md", node_ids)

        schema = json.loads((root / ".omp/line/graph/schema.json").read_text(encoding="utf-8"))
        self.assertEqual("LineProjectGraph", schema["title"])
        self.assertIn("nodes", schema["properties"])
        self.assertIn("edges", schema["properties"])
        self.assertIn("Line Project Graph", (root / ".omp/line/graph/project-graph.md").read_text(encoding="utf-8"))
        self.assertIn("flowchart LR", (root / ".omp/line/graph/project-graph.mmd").read_text(encoding="utf-8"))

    def test_render_regenerates_views_from_json_source_of_truth(self):
        root = self.temp_repo()
        graph_module.rebuild(root)
        markdown = root / ".omp/line/graph/project-graph.md"
        mermaid = root / ".omp/line/graph/project-graph.mmd"
        flow_markdown = root / ".omp/line/runs/T1/flow.md"
        markdown.write_text("stale markdown\n", encoding="utf-8")
        mermaid.write_text("stale mermaid\n", encoding="utf-8")
        flow_markdown.write_text("stale flow\n", encoding="utf-8")

        graph_module.render(root)

        self.assertIn("Source of truth: `.omp/line/graph/project-graph.json`", markdown.read_text(encoding="utf-8"))
        self.assertIn("flowchart LR", mermaid.read_text(encoding="utf-8"))
        self.assertIn("# T1 Flow", flow_markdown.read_text(encoding="utf-8"))

    def test_flow_generation_models_t1_run_sequence(self):
        root = self.temp_repo()
        graph_module.rebuild(root)

        flow = json.loads((root / ".omp/line/runs/T1/flow.json").read_text(encoding="utf-8"))
        step_ids = [step["id"] for step in flow["steps"]]
        self.assertEqual("T1", flow["runId"])
        self.assertEqual("merged", flow["status"])
        self.assertEqual(
            ["T1:task", "T1:plan", "T1:implementation", "T1:test", "T1:smoke", "T1:gate", "T1:review", "T1:decision", "T1:handoff"],
            step_ids,
        )
        self.assertEqual(len(step_ids) - 1, len(flow["edges"]))
        self.assertIn("flowchart TD", (root / ".omp/line/runs/T1/flow.mmd").read_text(encoding="utf-8"))

    def test_validation_rejects_dangling_edges(self):
        root = self.temp_repo()
        graph = graph_module.rebuild(root)
        graph["edges"].append({"id": "E-DANGLING", "from": "task:T1", "to": "missing:node", "type": "uses"})

        errors = graph_module.validate_graph(graph)

        self.assertTrue(any("dangling to endpoint: missing:node" in error for error in errors), errors)

    def test_validation_enforces_required_top_level_shape_and_properties(self):
        root = self.temp_repo()
        graph = graph_module.rebuild(root)
        del graph["project"]
        del graph["sourceOfTruth"]
        graph["unexpected"] = True
        graph["generatedViews"]["html"] = ".omp/line/graph/project-graph.html"
        graph["generatedViews"]["markdown"] = ["not", "a", "string"]

        errors = graph_module.validate_graph(graph)

        self.assertIn("graph.project is required", errors)
        self.assertIn("graph.sourceOfTruth is required", errors)
        self.assertIn("graph has unexpected property: unexpected", errors)
        self.assertIn("graph.generatedViews has unexpected property: html", errors)
        self.assertIn("graph.generatedViews.markdown must be a string", errors)

    def test_validation_enforces_node_edge_shape_and_endpoint_types(self):
        root = self.temp_repo()
        graph = graph_module.rebuild(root)
        node_index = len(graph["nodes"])
        edge_index = len(graph["edges"])
        graph["nodes"].append(
            {
                "id": "node:bad-shape",
                "type": "doc",
                "label": "Bad shape node",
                "path": 12,
                "runId": ["T2"],
                "status": False,
                "metadata": [],
                "extra": "not allowed",
            }
        )
        graph["edges"].append(
            {
                "id": "E-BAD-SHAPE",
                "from": [],
                "to": "",
                "type": "uses",
                "label": False,
                "extra": "not allowed",
            }
        )

        errors = graph_module.validate_graph(graph)

        self.assertIn(f"nodes[{node_index}] has unexpected property: extra", errors)
        self.assertIn("node node:bad-shape.path must be a string", errors)
        self.assertIn("node node:bad-shape.runId must be a string", errors)
        self.assertIn("node node:bad-shape.status must be a string", errors)
        self.assertIn("node node:bad-shape.metadata must be an object", errors)
        self.assertIn(f"edges[{edge_index}] has unexpected property: extra", errors)
        self.assertIn("edge E-BAD-SHAPE.from must be a non-empty string", errors)
        self.assertIn("edge E-BAD-SHAPE.to must be a non-empty string", errors)
        self.assertIn("edge E-BAD-SHAPE.label must be a string", errors)

    def test_cli_validate_lazily_backfills_missing_graph_and_rejects_bad_graph_file(self):
        root = self.temp_repo()
        graph_path = root / ".omp/line/graph/project-graph.json"
        self.assertFalse(graph_path.exists())

        good = subprocess.run(
            [sys.executable, "-m", "src.line_project_graph", "--root", str(root), "validate"],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(0, good.returncode, good.stderr)
        self.assertTrue(graph_path.exists())
        self.assertIn("graph validation passed", good.stdout)

        bad_graph = json.loads(graph_path.read_text(encoding="utf-8"))
        bad_graph["edges"].append({"id": "E-BAD", "from": "project:warren", "to": "missing:node", "type": "uses"})
        bad_path = root / "bad-project-graph.json"
        bad_path.write_text(json.dumps(bad_graph), encoding="utf-8")
        bad = subprocess.run(
            [sys.executable, "-m", "src.line_project_graph", "--root", str(root), "validate", "--graph", str(bad_path)],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertNotEqual(0, bad.returncode)
        self.assertIn("dangling to endpoint: missing:node", bad.stderr)

    def test_cli_validate_reports_invalid_json_graph_file(self):
        root = self.temp_repo()
        bad_path = root / "malformed-project-graph.json"
        bad_path.write_text("{ not valid JSON", encoding="utf-8")

        bad = subprocess.run(
            [sys.executable, "-m", "src.line_project_graph", "--root", str(root), "validate", "--graph", str(bad_path)],
            cwd=ROOT,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

        self.assertNotEqual(0, bad.returncode)
        self.assertIn("invalid JSON", bad.stderr)

    def test_scout_plan_defines_read_only_parallel_slice_contracts(self):
        root = self.temp_repo()
        graph = graph_module.rebuild(root)

        plan = graph_module.write_scout_plan(root, graph)
        slice_ids = {item["id"] for item in plan["slices"]}

        self.assertTrue(plan["parallel"])
        self.assertEqual("read-only scout slices do not consume builder slots", plan["slotPolicy"])
        self.assertEqual(
            {"graph-integrity", "implementation-coverage", "docs-decisions", "test-gate", "vision-drift"},
            slice_ids,
        )
        for scout_slice in plan["slices"]:
            self.assertIn("Read-only", scout_slice["contract"])
            self.assertIn("Do not edit", scout_slice["contract"])
            self.assertIn("builder slot", scout_slice["contract"])
            self.assertTrue(scout_slice["prompt"])
            self.assertTrue(scout_slice["paths"])
        self.assertTrue((root / ".omp/line/graph/scout-plan.json").exists())
        self.assertIn("# Line Graph Scout Plan", (root / ".omp/line/graph/scout-plan.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
