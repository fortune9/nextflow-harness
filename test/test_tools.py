"""Tests for the model-independent Nextflow tools."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))

from project import render_module, render_project, write_project
from recipes import list_recipes
from spec import validate_spec

EXAMPLE = Path(__file__).resolve().parent.parent / "examples/lines/spec.json"


def fixture():
    """Load a fresh copy of the synthetic pipeline spec for each test."""
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


class ValidationTests(unittest.TestCase):
    """Check validation independently of project rendering and Nextflow."""
    def test_accepts_valid_spec_and_reports_missing_requirements(self):
        """Report missing requirements at the fields an agent can ask about."""
        self.assertEqual(validate_spec(fixture()), {"valid": True, "diagnostics": []})
        self.assertEqual(
            [item["path"] for item in validate_spec({})["diagnostics"]],
            ["version", "input", "parameters", "steps", "outputs"],
        )

    def test_rejects_bad_connections_and_unknown_recipes(self):
        """Require known recipes and compatible upstream outputs."""
        spec = fixture()
        spec["steps"][0]["from"] = "count"
        self.assertEqual(validate_spec(spec)["diagnostics"][0]["path"], "steps[0].from")
        spec["steps"][0]["from"] = "input"
        spec["steps"].append({"id": "recount", "recipe": "count_lines", "version": 1, "from": "count"})
        self.assertEqual(validate_spec(spec)["diagnostics"][0]["path"], "steps[2].from")
        spec["steps"][0]["recipe"] = "constructor"
        self.assertEqual(validate_spec(spec)["diagnostics"][0]["path"], "steps[0].recipe")

    def test_malformed_json_values_produce_diagnostics(self):
        """Return diagnostics for malformed field values instead of raising."""
        spec = fixture()
        spec["version"] = True
        spec["steps"][0]["parameter"] = []
        spec["outputs"] = [{}]
        self.assertEqual(
            [item["path"] for item in validate_spec(spec)["diagnostics"]],
            ["version", "steps[0].parameter", "outputs[0]"],
        )

    def test_rejects_reserved_parameter_names_before_rendering(self):
        """Report invalid typed parameter identifiers at the spec field."""
        spec = fixture()
        spec["parameters"]["def"] = True
        result = validate_spec(spec)
        self.assertFalse(result["valid"])
        self.assertEqual(result["diagnostics"][0]["path"], "parameters.def")


class RenderingTests(unittest.TestCase):
    """Check generated artifacts and write behavior without executing Nextflow."""
    def test_recipes_render_named_outputs_and_stubs(self):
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

    def test_project_render_is_deterministic_and_wires_modules(self):
        """Preserve file bytes across equivalent specs and verify channel wiring."""
        spec = fixture()
        reordered = dict(reversed(list(spec.items())))
        files = render_project(spec)["files"]
        self.assertEqual(files, render_project(reordered)["files"])
        self.assertIn("STEP_COUNT(ch_normalize).result", files["main.nf"])
        self.assertIn("./modules/local/count_lines/main.nf", files["main.nf"])
        self.assertIn("result_count = ch_count", files["main.nf"])
        self.assertIn("path 'count'", files["main.nf"])
        self.assertNotIn("publishDir", files["nextflow.config"])

        spec["outputs"] = ["count"]
        selected = render_project(spec)["files"]["main.nf"]
        self.assertIn("result_count = ch_count", selected)
        self.assertNotIn("result_normalize", selected)

    def test_scaffold_documents_and_configures_the_same_parameters(self):
        """Keep the runtime declarations, defaults, and user docs aligned with the schema."""
        files = render_project(fixture())["files"]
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

    def test_writer_validates_before_writing_and_refuses_existing_destination(self):
        """Protect the destination from invalid specs and accidental replacement."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.assertFalse(write_project({}, root / "invalid")["valid"])
            self.assertFalse((root / "invalid").exists())
            with self.assertRaises(FileExistsError):
                write_project(fixture(), root)
            self.assertTrue(write_project(fixture(), root / "new")["valid"])


if __name__ == "__main__":
    unittest.main()
