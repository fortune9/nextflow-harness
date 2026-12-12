"""Tests for the model-independent Nextflow tools."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from check import check_example, check_project
from doctor import diagnose, pipeline_checks, probe
from project import render_module, render_project, write_project
from recipes import NEXTFLOW_VERSION, list_recipes
from spec import PipelineSpec, validate_spec

EXAMPLE = Path(__file__).resolve().parent.parent / "examples/lines/spec.json"


def fixture() -> PipelineSpec:
    """Load a fresh copy of the bundled fixture.

    Returns:
        Synthetic pipeline specification for one test.
    """
    spec: PipelineSpec = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    return spec


def rendered_files(spec: object) -> dict[str, str]:
    """Render an expected valid draft for file assertions.

    Args:
        spec: Pipeline draft under test.

    Returns:
        Rendered text keyed by relative path.

    Raises:
        AssertionError: The draft unexpectedly failed validation.
    """
    result = render_project(spec)
    if not result["valid"]:
        raise AssertionError(result["diagnostics"])
    return result["files"]


class ValidationTests(unittest.TestCase):
    """Check validation independently of project rendering and Nextflow."""

    def test_accepts_valid_spec_and_reports_missing_requirements(self) -> None:
        """Report missing requirements at the fields an agent can ask about."""
        self.assertEqual(validate_spec(fixture()), {"valid": True, "diagnostics": []})
        self.assertEqual(
            [item["path"] for item in validate_spec({})["diagnostics"]],
            ["version", "input", "parameters", "steps", "outputs"],
        )

    def test_rejects_bad_connections_and_unknown_recipes(self) -> None:
        """Require known recipes and compatible upstream outputs."""
        spec = fixture()
        spec["steps"][0]["from"] = "count"
        self.assertEqual(validate_spec(spec)["diagnostics"][0]["path"], "steps[0].from")
        spec["steps"][0]["from"] = "input"
        spec["steps"].append({"id": "recount", "recipe": "count_lines", "version": 1, "from": "count"})
        self.assertEqual(validate_spec(spec)["diagnostics"][0]["path"], "steps[2].from")
        spec["steps"][0]["recipe"] = "constructor"
        self.assertEqual(validate_spec(spec)["diagnostics"][0]["path"], "steps[0].recipe")

    def test_malformed_json_values_produce_diagnostics(self) -> None:
        """Return diagnostics for malformed field values instead of raising."""
        valid = fixture()
        spec = {
            **valid,
            "version": True,
            "steps": [{**valid["steps"][0], "parameter": []}, *valid["steps"][1:]],
            "outputs": [{}],
        }
        self.assertEqual(
            [item["path"] for item in validate_spec(spec)["diagnostics"]],
            ["version", "steps[0].parameter", "outputs[0]"],
        )

    def test_rejects_reserved_parameter_names_before_rendering(self) -> None:
        """Report invalid typed parameter identifiers at the spec field."""
        spec = fixture()
        spec["parameters"]["def"] = True
        result = validate_spec(spec)
        self.assertFalse(result["valid"])
        self.assertEqual(result["diagnostics"][0]["path"], "parameters.def")


class RenderingTests(unittest.TestCase):
    """Check generated artifacts and write behavior without executing Nextflow."""

    def test_recipes_render_named_outputs_and_stubs(self) -> None:
        """Check the contracts present in reusable process modules."""
        for recipe in list_recipes():
            name, version = recipe["id"], recipe["version"]
            with self.subTest(recipe=name):
                module = render_module(name, version)
                self.assertEqual(module, render_module(name, version))
                self.assertIn("emit: result", module)
                self.assertIn("stub:", module)
                self.assertEqual("val drop_blank" in module, bool(recipe["parameter"]))
                with self.assertRaises(ValueError):
                    render_module(name, version + 1)

    def test_project_render_is_deterministic_and_wires_modules(self) -> None:
        """Preserve file bytes across equivalent specs and verify channel wiring."""
        spec = fixture()
        reordered = dict(reversed(list(spec.items())))
        files = rendered_files(spec)
        self.assertEqual(files, rendered_files(reordered))
        self.assertIn("STEP_COUNT(ch_normalize).result", files["main.nf"])
        self.assertIn("./modules/local/count_lines/main.nf", files["main.nf"])
        self.assertIn("result_count = ch_count", files["main.nf"])
        self.assertIn("path 'count'", files["main.nf"])
        self.assertNotIn("publishDir", files["nextflow.config"])

        spec["outputs"] = ["count"]
        selected = rendered_files(spec)["main.nf"]
        self.assertIn("result_count = ch_count", selected)
        self.assertNotIn("result_normalize", selected)

    def test_scaffold_documents_and_configures_the_same_parameters(self) -> None:
        """Keep the runtime declarations, defaults, and user docs aligned with the schema."""
        files = rendered_files(fixture())
        properties = json.loads(files["nextflow_schema.json"])["properties"]
        self.assertEqual(properties["input"]["default"], "input/*.txt")
        self.assertEqual(properties["drop_blank"]["type"], "boolean")
        self.assertIs(properties["drop_blank"]["default"], True)
        self.assertIn("drop_blank: Boolean", files["main.nf"])
        self.assertIn("params.drop_blank = true", files["nextflow.config"])
        self.assertIn("`--drop_blank`", files["docs/usage.md"])
        self.assertIn(".count.txt", files["docs/output.md"])
        self.assertEqual(files[".nf-core.yml"], "repository_type: pipeline\n")
        self.assertIn("work/", files[".gitignore"])
        self.assertIn("includeConfig 'conf/test.config'", files["nextflow.config"])
        self.assertIn("assets/test/letters.txt", files["conf/test.config"])
        self.assertIn("assets/test/letters.txt", files)

    def test_writer_validates_before_writing_and_refuses_existing_destination(self) -> None:
        """Protect the destination from invalid specs and accidental replacement."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.assertFalse(write_project({}, root / "invalid")["valid"])
            self.assertFalse((root / "invalid").exists())
            with self.assertRaises(FileExistsError):
                write_project(fixture(), root)
            self.assertTrue(write_project(fixture(), root / "new")["valid"])


class DoctorTests(unittest.TestCase):
    """Check local probes and entry-point-specific prerequisite rules."""

    def test_optional_failures_and_required_node(self) -> None:
        """Missing optional tools never fail the Python-only entry point."""
        with patch("doctor.probe", return_value=""), patch("doctor.shutil.which", return_value=None):
            report = diagnose()
            npm = diagnose("/node")
        self.assertTrue(report["passed"])
        self.assertEqual([item["name"] for item in report["groups"]["core"]], ["Python"])
        for checks in (report["groups"]["chat"], report["groups"]["pipeline"], report["groups"]["development"]):
            self.assertTrue(all(item["status"] == "warn" for item in checks))
        self.assertFalse(npm["passed"])
        self.assertEqual(npm["groups"]["core"][1]["status"], "fail")

    def test_outdated_core_versions(self) -> None:
        """Fail core checks for unsupported versions only when required."""
        with patch("doctor.probe", return_value="v20.1.0"):
            self.assertFalse(diagnose("/node")["passed"])
            self.assertTrue(diagnose()["passed"])
            with patch("doctor.sys.version_info", (3, 9, 0)):
                self.assertFalse(diagnose()["passed"])

    def test_offline_version_mismatch_and_cleanup(self) -> None:
        """Warn for a different Nextflow version without invoking pipeline tasks."""
        with patch("doctor.subprocess.run") as run:
            run.return_value.stdout = "Nextflow version 25.04.1"
            nextflow = pipeline_checks()[0]
        self.assertEqual(nextflow["status"], "warn")
        self.assertIn(NEXTFLOW_VERSION, nextflow["detail"])
        self.assertIn("25.04.1", nextflow["detail"])
        self.assertIn("check-example", nextflow["detail"])
        calls = [c for c in run.call_args_list if c.args[0][0] == "nextflow"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args[0], ("nextflow", "-version"))
        options = calls[0].kwargs
        self.assertEqual(options["env"]["NXF_OFFLINE"], "true")
        self.assertTrue(options["env"]["NXF_URL"].startswith("file:"))
        self.assertGreater(options["timeout"], 0)
        self.assertFalse(options["cwd"].exists())

    def test_probe_failures_are_contained(self) -> None:
        """Keep process errors, timeouts, and arbitrary output out of the report."""
        for error in (OSError("unavailable"), subprocess.TimeoutExpired("tool", 1),
                      subprocess.CalledProcessError(1, "tool", output="private value")):
            with self.subTest(error=error), patch("doctor.subprocess.run", side_effect=error):
                self.assertEqual(probe("tool"), "")

    def test_python_entry_point_without_node(self) -> None:
        """Exercise text, JSON, and usage with optional tools absent from PATH."""
        cli = EXAMPLE.parents[2] / "tools/nextflow-author"
        for args, code in (([], 0), (["--json"], 0), (["--bad"], 2)):
            with self.subTest(args=args):
                result = subprocess.run(
                    [sys.executable, str(cli), "doctor", *args], env={"PATH": "/nonexistent"},
                    capture_output=True, text=True, timeout=10,
                )
                self.assertEqual(result.returncode, code, result.stderr)
                if not args:
                    self.assertIn("Standalone chat", result.stdout)
                    self.assertIn("[warn] Node.js", result.stdout)
                elif code == 0:
                    self.assertTrue(json.loads(result.stdout)["passed"])


class CheckerTests(unittest.TestCase):
    """Exercise the Nextflow version policy without requiring a real installation."""

    def test_example_warns_before_lint_only_for_a_different_version(self) -> None:
        """Run the fixture with the detected version and flush any warning before lint."""
        for version in (NEXTFLOW_VERSION, "25.04.1", "27.01.0-edge"):
            with self.subTest(version=version), patch("sys.stderr") as stderr:
                commands: list[list[str]] = []

                def run(command: list[str], *, cwd: Path, **kwargs: object) -> subprocess.CompletedProcess[str]:
                    """Simulate the three Nextflow commands and publish expected files.

                    Args:
                        command: Nextflow executable and arguments.
                        cwd: Temporary project root.
                        **kwargs: Other subprocess options.

                    Returns:
                        Successful process result with version text for the probe.
                    """
                    commands.append(command)
                    if command[1] == "lint" and version != NEXTFLOW_VERSION:
                        stderr.flush.assert_called_once_with()
                        warning = stderr.write.call_args_list[0].args[0]
                        self.assertIn(version, warning)
                        self.assertIn(NEXTFLOW_VERSION, warning)
                        self.assertIn("results may differ", warning.lower())
                    if command[1] == "run":
                        root = cwd / "results/test"
                        (root / "normalize").mkdir(parents=True)
                        (root / "count").mkdir()
                        (root / "normalize/letters.normalized.txt").write_bytes(b"alpha\nbeta\n")
                        (root / "count/letters.normalized.count.txt").write_bytes(b"2\n")
                    output = f"version {version} build 123" if command[1] == "-version" else ""
                    return subprocess.CompletedProcess(command, 0, stdout=output)

                with patch("check.subprocess.run", side_effect=run):
                    self.assertEqual(check_example(), {"passed": True, "nextflow": version, "fixture": "lines"})
                self.assertEqual(commands, [
                    ["nextflow", "-version"],
                    ["nextflow", "lint", "."],
                    ["nextflow", "run", ".", "-profile", "test"],
                ])
                if version == NEXTFLOW_VERSION:
                    stderr.write.assert_not_called()

    def test_lint_only_requires_the_pinned_version(self) -> None:
        """Reject a mismatch before linting a user-supplied specification."""
        with patch("check.subprocess.run") as run, patch("sys.stderr") as stderr:
            run.return_value.stdout = "version 25.04.1"
            self.assertEqual(check_project(fixture()), {
                "passed": False, "message": f"The checker requires Nextflow {NEXTFLOW_VERSION}.",
            })
            run.assert_called_once()
            stderr.write.assert_not_called()

    def test_unreadable_version_stops_the_example(self) -> None:
        """Fail the probe when no readable version is available."""
        for output in ("", "version unknown"):
            with self.subTest(output=output), patch("check.subprocess.run") as run:
                run.return_value.stdout = output
                self.assertFalse(check_example()["passed"])
                run.assert_called_once()

    def test_version_warning_preserves_downstream_failures(self) -> None:
        """Keep lint, execution, and missing output failures after a warning."""
        probe = subprocess.CompletedProcess(["nextflow", "-version"], 0, stdout="version 25.04.1")
        success = subprocess.CompletedProcess(["nextflow"], 0, stdout="")
        for phase in ("lint", "run", "missing"):
            with self.subTest(phase=phase), patch("check.subprocess.run") as run, patch("sys.stderr"):
                failure = subprocess.CalledProcessError(1, ["nextflow", phase], stderr="failed")
                run.side_effect = [probe, failure if phase == "lint" else success,
                                   failure if phase == "run" else success]
                result = check_example()
                self.assertFalse(result["passed"])
                self.assertIn("letters.normalized.txt" if phase == "missing" else "failed", str(result))


if __name__ == "__main__":
    unittest.main()
