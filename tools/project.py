"""Render the versioned Nextflow layout and write it to a new directory."""

import json
import os
import shutil
from pathlib import Path

from recipes import NEXTFLOW_VERSION, RECIPES, TEMPLATE_VERSION
from scaffold import parameter_properties, render_support_files
from spec import matches_version, validate_spec


def render_module(name, version):
    """Render a reusable process and its stub from a reviewed recipe version."""
    recipe = RECIPES.get(name)
    if recipe is None or not matches_version(version, recipe["version"]):
        raise ValueError("Choose a known recipe and its catalog version.")
    output = "${source.baseName}" + recipe["suffix"]
    parameter = "    val drop_blank\n" if recipe["parameter"] else ""
    return f'''process {recipe["process"]} {{
    input:
    path source
{parameter}
    output:
    path "{output}", emit: result

    script:
    """
    {recipe["command"]}
    """

    stub:
    """
    touch "{output}"
    """
}}
'''


def render_project(spec):
    """Validate a spec and return deterministic file contents without touching the filesystem."""
    validation = validate_spec(spec)
    if not validation["valid"]:
        return validation

    properties = parameter_properties(spec)
    # The schema, config defaults, and runtime types share one parameter contract.
    nextflow_types = {"string": "String", "boolean": "Boolean"}
    declarations = "\n".join(
        f"    {name}: {nextflow_types[prop['type']]}" for name, prop in properties.items()
    )

    files = {}
    includes, calls, published_channels, output_paths = [], [], [], []
    for step in spec["steps"]:
        name = step["recipe"]
        step_id = step["id"]
        alias = f"STEP_{step_id.upper()}"
        module = f"modules/local/{name}/main.nf"
        files[module] = render_module(name, step["version"])
        includes.append(f"include {{ {RECIPES[name]['process']} as {alias} }} from './{module}'")
        arguments = f"ch_{step['from']}"
        if "parameter" in step:
            arguments += f", params.{step['parameter']}"
        calls.append(f"    ch_{step_id} = {alias}({arguments}).result")
        if step_id in spec["outputs"]:
            # Publish only the outputs selected in the spec and keep the existing result paths.
            output_name = f"result_{step_id}"
            published_channels.append(f"    {output_name} = ch_{step_id}")
            output_paths.extend([f"    {output_name} {{", f"        path '{step_id}'", "    }"])

    files["main.nf"] = "\n".join(includes) + f"\n\nparams {{\n{declarations}\n}}" + '''

workflow {
    main:
    ch_input = channel.fromPath(params.input, checkIfExists: true).toList().flatMap { paths ->
        def names = paths.collect { it.name }
        if (names.any { !(it ==~ /[A-Za-z0-9_][A-Za-z0-9_.-]*[.]txt/) } ||
            names.toSet().size() != names.size()) {
            error 'Input filenames must be unique and contain only letters, digits, underscores, dots, and hyphens.'
        }
        paths
    }
''' + "\n".join(calls) + (
        "\n\n    publish:\n" + "\n".join(published_channels)
        + "\n}\n\noutput {\n" + "\n".join(output_paths) + "\n}\n"
    )
    defaults = "\n".join(
        f"params.{name} = {json.dumps(prop['default'])}" for name, prop in properties.items()
    )
    files["nextflow.config"] = f"""manifest.nextflowVersion = '{NEXTFLOW_VERSION}'
{defaults}

process.executor = 'local'
outputDir = "${{projectDir}}/results"
workflow.output.mode = 'copy'

profiles {{
    test {{
        includeConfig 'conf/test.config'
    }}
}}
"""
    # JSON numbers equal to 1 can arrive as 1.0. Emit integer versions as JavaScript did.
    canonical = {
        **spec,
        "version": int(spec["version"]),
        "steps": [{**step, "version": int(step["version"])} for step in spec["steps"]],
    }
    files["pipeline-spec.json"] = json.dumps(canonical, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    files["README.md"] = f"""# Generated Nextflow pipeline

Generated with Nextflow Author template version {TEMPLATE_VERSION}.

Requires Nextflow {NEXTFLOW_VERSION}, Java supported by that release, and awk.

Run from this directory after supplying the configured inputs:

```sh
nextflow run .
```

Override the input with `--input 'path/*.txt'`. See [usage and test instructions](docs/usage.md)
and the [output reference](docs/output.md).
"""
    files.update(render_support_files(spec, properties))
    return {"valid": True, "files": files}


def write_project(spec, destination):
    """Write an accepted spec to a new directory and remove an incomplete write if it fails."""
    project = render_project(spec)
    if not project["valid"]:
        return project
    root = Path(os.path.abspath(destination))
    root.mkdir()
    try:
        for name, content in project["files"].items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8", newline="\n") as stream:
                stream.write(content)
    except (OSError, KeyboardInterrupt):
        shutil.rmtree(root)
        raise
    return {"valid": True, "directory": str(root), "files": list(project["files"])}
