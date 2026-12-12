"""Validate pipeline specs and report issues at their JSON field paths."""

import re
from typing import Literal, TypeGuard, TypedDict

from recipes import RECIPES, SPEC_VERSION

# These strict-parser keywords cannot be used as typed parameter declarations.
RESERVED_PARAMETERS = frozenset({
    "as", "assert", "catch", "def", "else", "enum", "false", "if", "import",
    "instanceof", "new", "null", "return", "throw", "true", "try",
})

IDENTIFIER = re.compile(r"[a-z][a-z0-9_]*")
TEXT_GLOB = re.compile(r"[a-zA-Z0-9_./*-]+\.txt")


class PipelineInput(TypedDict):
    """Identify the text files consumed by the pipeline."""

    glob: str


# Functional syntax preserves the JSON key that is a Python keyword.
StepFields = TypedDict(
    "StepFields", {"id": str, "recipe": str, "version": int | float, "from": str}
)


class Step(StepFields, total=False):
    """Add a parameter reference only for configurable recipes."""

    parameter: str


class PipelineSpec(TypedDict):
    """Describe a pipeline after runtime validation."""

    version: int | float
    input: PipelineInput
    parameters: dict[str, bool]
    steps: list[Step]
    outputs: list[str]


class Diagnostic(TypedDict):
    """Locate a validation issue in the draft specification."""

    path: str
    message: str


class InvalidSpec(TypedDict):
    """Report a rejected draft for validation, rendering, or writing."""

    valid: Literal[False]
    diagnostics: list[Diagnostic]


class ValidSpec(TypedDict):
    """Report successful validation with an empty diagnostics list."""

    valid: Literal[True]
    diagnostics: list[Diagnostic]


def matches_version(value: object, version: int) -> bool:
    """Compare a JSON number with a supported version.

    Args:
        value: Unvalidated field value.
        version: Supported integer version.

    Returns:
        Whether the numbers match, excluding booleans that subclass int.
    """
    return type(value) in (int, float) and value == version


def validate_spec(spec: object) -> ValidSpec | InvalidSpec:
    """Validate a draft without writing files.

    Args:
        spec: Arbitrary decoded JSON.

    Returns:
        Validation status and field diagnostics in detection order.
    """
    diagnostics: list[Diagnostic] = []

    def issue(path: str, message: str) -> None:
        """Record a diagnostic.

        Args:
            path: Location in the draft.
            message: Suggested correction.
        """
        diagnostics.append({"path": path, "message": message})

    def fields(
        value: object, path: str, allowed: set[str] | None = None
    ) -> TypeGuard[dict[str, object]]:
        """Require a JSON object and report unsupported keys.

        Args:
            value: Candidate object.
            path: Location in the draft.
            allowed: Supported keys, or None for user-defined parameter names.

        Returns:
            Whether the value is an object whose fields can be inspected.
        """
        if not isinstance(value, dict):
            issue(path, "Provide an object.")
            return False
        if allowed is not None:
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
    if fields(defaults, "parameters"):
        for name, value in defaults.items():
            if name == "input" or not IDENTIFIER.fullmatch(name) or not isinstance(value, bool):
                issue(f"parameters.{name}", "Use a lowercase identifier other than input and provide a boolean default.")
            elif name in RESERVED_PARAMETERS:
                issue(f"parameters.{name}", "Choose a name that is not a Nextflow keyword.")
            else:
                parameters.add(name)

    # Register only prior steps so forward references and cycles cannot become channel wiring.
    ports: dict[str, str | None] = {"input": "text"}
    steps = spec.get("steps")
    if not isinstance(steps, list) or not steps:
        issue("steps", "Provide at least one step in dependency order.")
    else:
        for index, step in enumerate(steps):
            path = f"steps[{index}]"
            if not fields(step, path, {"id", "recipe", "version", "from", "parameter"}):
                continue
            recipe_name = step.get("recipe")
            recipe = RECIPES.get(recipe_name) if isinstance(recipe_name, str) else None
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

    if diagnostics:
        return {"valid": False, "diagnostics": diagnostics}
    return {"valid": True, "diagnostics": diagnostics}
