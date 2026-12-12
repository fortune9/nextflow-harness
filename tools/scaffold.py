"""Render the parameter contract and support files for generated pipelines."""

import json
from pathlib import Path

from recipes import RECIPES

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "lines"
TEST_INPUT = "assets/test/letters.txt"


def parameter_properties(spec):
    """Describe the runtime parameters and defaults shared by the schema and Nextflow."""
    properties = {
        "input": {
            "type": "string",
            "default": spec["input"]["glob"],
            "description": "Path or glob matching text files with unique filenames.",
        }
    }
    for name, default in sorted(spec["parameters"].items()):
        descriptions = {
            RECIPES[step["recipe"]]["parameter"]["meaning"]
            for step in spec["steps"] if step.get("parameter") == name
        }
        properties[name] = {
            "type": "boolean",
            "default": default,
            "description": ", ".join(sorted(descriptions)) or f"Boolean parameter {name}.",
        }
    return properties


def render_support_files(spec, properties):
    """Render the deterministic schema, docs, repository metadata, and local test assets."""
    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": "Generated Nextflow pipeline parameters",
        "description": "Runtime parameters for this generated pipeline.",
        "type": "object",
        "properties": properties,
    }
    usage = """# Usage

Run from the generated project directory.

```sh
nextflow run . --input 'path/*.txt'
```

Each input must have a unique filename beginning with a letter, digit, or underscore.
The rest of the filename can contain letters, digits, underscores, periods, and hyphens.

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
"""
    for name, prop in properties.items():
        default = json.dumps(prop["default"])
        usage += f"| `--{name}` | {prop['type']} | `{default}` | {prop['description']} |\n"
    usage += """
## Run the bundled test

```sh
nextflow run . -profile test
```

The test profile uses the bundled synthetic text file and the pipeline's default
parameters. It publishes to `results/test/`.
"""
    output = """# Outputs

The pipeline publishes the following results under `results/`.
The test profile writes the same structure under `results/test/`.

| Directory | File suffix | Contents |
| --- | --- | --- |
"""
    steps = {step["id"]: step for step in spec["steps"]}
    for step_id in spec["outputs"]:
        recipe = RECIPES[steps[step_id]["recipe"]]
        output += f"| `{step_id}/` | `{recipe['suffix']}` | {recipe['description']} |\n"

    return {
        "nextflow_schema.json": json.dumps(schema, indent=2) + "\n",
        ".nf-core.yml": "repository_type: pipeline\n",
        ".gitignore": ".nextflow/\n.nextflow.log*\nnxf-tmp.*\nwork/\nresults/\n",
        "docs/usage.md": usage,
        "docs/output.md": output,
        "conf/test.config": (
            f'params.input = "${{projectDir}}/{TEST_INPUT}"\n'
            'outputDir = "${projectDir}/results/test"\n'
        ),
        TEST_INPUT: (EXAMPLE / "input" / "letters.txt").read_text(encoding="utf-8"),
    }
