"""Validate pipeline specs and report issues at their JSON field paths."""

import re

from recipes import RECIPES, SPEC_VERSION

# These strict-parser keywords cannot be used as typed parameter declarations.
RESERVED_PARAMETERS = frozenset({
    "as", "assert", "catch", "def", "else", "enum", "false", "if", "import",
    "instanceof", "new", "null", "return", "throw", "true", "try",
})

IDENTIFIER = re.compile(r"[a-z][a-z0-9_]*")
TEXT_GLOB = re.compile(r"[a-zA-Z0-9_./*-]+\.txt")


def matches_version(value, version):
    """Match JSON version numbers while excluding booleans, which subclass int in Python."""
    return type(value) in (int, float) and value == version


def validate_spec(spec):
    """Return field-level diagnostics for a draft without writing files."""
    diagnostics = []

    def issue(path, message):
        """Append an issue in the order in which the spec is checked."""
        diagnostics.append({"path": path, "message": message})

    def fields(value, path, allowed):
        """Require an object and report its unsupported keys."""
        if not isinstance(value, dict):
            issue(path, "Provide an object.")
            return False
        for key in value:
            if key not in allowed:
                issue(f"{path}.{key}", "Unknown field.")
        return True

    if not fields(spec, "$", {"version", "input", "parameters", "steps", "outputs"}):
        return {"valid": False, "diagnostics": diagnostics}

    if not matches_version(spec.get("version"), SPEC_VERSION):
        issue("version", "Use spec version 1.")
    source = spec.get("input")
    if fields(source, "input", {"glob"}):
        glob = source.get("glob")
        if not isinstance(glob, str) or not TEXT_GLOB.fullmatch(glob):
            issue("input.glob", "Provide a .txt path or glob without spaces.")

    parameters = set()
    defaults = spec.get("parameters")
    if fields(defaults, "parameters", defaults):
        for name, value in defaults.items():
            if name == "input" or not IDENTIFIER.fullmatch(name) or not isinstance(value, bool):
                issue(f"parameters.{name}", "Use a lowercase identifier other than input and provide a boolean default.")
            elif name in RESERVED_PARAMETERS:
                issue(f"parameters.{name}", "Choose a name that is not a Nextflow keyword.")
            else:
                parameters.add(name)

    # Register only prior steps so forward references and cycles cannot become channel wiring.
    ports = {"input": "text"}
    steps = spec.get("steps")
    if not isinstance(steps, list) or not steps:
        issue("steps", "Provide at least one step in dependency order.")
    else:
        for index, step in enumerate(steps):
            path = f"steps[{index}]"
            if not fields(step, path, {"id", "recipe", "version", "from", "parameter"}):
                continue
            name = step.get("recipe")
            recipe = RECIPES.get(name) if isinstance(name, str) else None
            if recipe is None:
                issue(f"{path}.recipe", "Choose a recipe from the catalog.")
            elif not matches_version(step.get("version"), recipe["version"]):
                issue(f"{path}.version", "Use the catalog recipe version.")

            upstream = step.get("from")
            if (not isinstance(upstream, str) or upstream not in ports
                    or (recipe and ports[upstream] != recipe["input"])):
                issue(f"{path}.from", "Reference the input or an earlier step with a compatible output.")

            parameter = step.get("parameter")
            if recipe and recipe["parameter"] and (not isinstance(parameter, str) or parameter not in parameters):
                issue(f"{path}.parameter", "Reference a declared boolean parameter.")
            if recipe and not recipe["parameter"] and "parameter" in step:
                issue(f"{path}.parameter", "This recipe takes no parameter.")

            step_id = step.get("id")
            if not isinstance(step_id, str) or not IDENTIFIER.fullmatch(step_id) or step_id in ports:
                issue(f"{path}.id", "Provide a unique lowercase identifier other than input.")
            else:
                ports[step_id] = recipe["output"] if recipe else None

    outputs = spec.get("outputs")
    if not isinstance(outputs, list) or not outputs:
        issue("outputs", "Choose at least one step output to publish.")
    else:
        seen = {"input"}
        for index, step_id in enumerate(outputs):
            if not isinstance(step_id, str) or step_id not in ports or step_id in seen:
                issue(f"outputs[{index}]", "Reference a unique step ID.")
            if isinstance(step_id, str):
                seen.add(step_id)

    return {"valid": not diagnostics, "diagnostics": diagnostics}
